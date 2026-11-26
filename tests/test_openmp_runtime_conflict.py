"""Tests for guarding against two OpenMP runtimes in one process (issue #23).

A source build on macOS links Homebrew's libomp. When PyHelios is imported into
a Python that already loaded a different libomp (conda's llvm-openmp, a copy
bundled in another package), both runtimes end up in the process and the
first OpenMP region in the second one aborts it with ``OMP: Error #15``.

Two guards are tested here:
- the loader raises ``LibraryLoadError`` when loading the Helios library adds a
  second LLVM/Intel OpenMP runtime, instead of letting the process abort later;
- the build script links the libomp of the Python environment doing the build
  when that environment has one.
"""

import os
import platform
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from unittest.mock import patch

import pytest

from pyhelios.plugins import loader as loader_module
from pyhelios.plugins.loader import CrossPlatformLibraryLoader, LibraryLoadError


REPO_ROOT = Path(__file__).resolve().parent.parent


def _loader_with_stub_library(tmp_path):
    """A Linux-configured loader whose primary library 'loads' successfully."""
    loader = CrossPlatformLibraryLoader(str(tmp_path))
    loader.platform_name = 'Linux'
    (tmp_path / 'libhelios.so').write_bytes(b'\x7fELF stub')

    loaded = object()
    loader._library_config['Linux'] = {
        'primary': 'libhelios.so',
        'loader': lambda path: loaded,
        'alternatives': [],
        'dependencies': [],
    }
    return loader, loaded


@pytest.mark.cross_platform
class TestOpenMPRuntimeConflictDetection:
    """Loading the library must fail loudly when it brings a second OpenMP runtime."""

    FOREIGN = '/opt/conda/envs/x/lib/libomp.dylib'
    OURS = '/opt/homebrew/opt/libomp/lib/libomp.dylib'

    def _load(self, tmp_path, before, after, monkeypatch, env=None):
        monkeypatch.delenv('PYHELIOS_DEV_MODE', raising=False)
        monkeypatch.delenv('PYHELIOS_MOCK_MODE', raising=False)
        monkeypatch.delenv('KMP_DUPLICATE_LIB_OK', raising=False)
        for key, value in (env or {}).items():
            monkeypatch.setenv(key, value)
        loader, loaded = _loader_with_stub_library(tmp_path)
        with patch.object(loader, '_setup_library_path'), \
             patch.object(loader_module, '_loaded_openmp_runtimes', side_effect=[before, after]):
            return loader.load_library(), loaded

    def test_raises_when_load_adds_second_runtime(self, tmp_path, monkeypatch):
        with pytest.raises(LibraryLoadError) as excinfo:
            self._load(tmp_path, [self.FOREIGN], [self.FOREIGN, self.OURS], monkeypatch)

        message = str(excinfo.value)
        assert self.FOREIGN in message
        assert self.OURS in message
        assert 'OpenMP' in message
        assert 'ENABLE_OPENMP=OFF' in message
        assert f'-DOpenMP_omp_LIBRARY={self.FOREIGN}' in message

    def test_no_error_when_runtime_already_shared(self, tmp_path, monkeypatch):
        library, loaded = self._load(tmp_path, [self.OURS], [self.OURS], monkeypatch)
        assert library is loaded

    def test_no_error_when_only_runtime_is_ours(self, tmp_path, monkeypatch):
        library, loaded = self._load(tmp_path, [], [self.OURS], monkeypatch)
        assert library is loaded

    def test_no_error_for_preexisting_conflict_we_did_not_add(self, tmp_path, monkeypatch):
        runtimes = [self.FOREIGN, '/other/libiomp5.dylib']
        library, loaded = self._load(tmp_path, runtimes, runtimes, monkeypatch)
        assert library is loaded

    def test_kmp_duplicate_lib_ok_is_an_explicit_opt_out(self, tmp_path, monkeypatch, caplog):
        with caplog.at_level('WARNING', logger=loader_module.logger.name):
            library, loaded = self._load(
                tmp_path, [self.FOREIGN], [self.FOREIGN, self.OURS], monkeypatch,
                env={'KMP_DUPLICATE_LIB_OK': 'TRUE'})
        assert library is loaded
        assert self.FOREIGN in caplog.text and self.OURS in caplog.text


@pytest.mark.cross_platform
class TestOpenMPRuntimeNameMatching:
    """Only LLVM/Intel (KMP) runtimes abort on duplicates; GNU libgomp copies coexist."""

    @pytest.mark.parametrize('name', [
        'libomp.dylib', 'libomp.so', 'libomp.so.5', 'libiomp5.dylib', 'libiomp5.so',
        'libomp-4d1b8e2f.so.5',
    ])
    def test_kmp_runtimes_match(self, name):
        assert loader_module._is_kmp_openmp_runtime(f'/some/dir/{name}')

    @pytest.mark.parametrize('name', [
        'libgomp.so.1', 'libgomp-a34b3233.so.1', 'libgomp.1.dylib', 'libomptarget.so',
        'libhelios.dylib', 'libompstub.dylib',
    ])
    def test_other_libraries_do_not_match(self, name):
        assert not loader_module._is_kmp_openmp_runtime(f'/some/dir/{name}')


def _find_libomp():
    """Locate a real libomp on this machine, or None."""
    candidates = []
    if platform.system() == 'Darwin':
        brew = shutil.which('brew')
        if brew:
            try:
                prefix = subprocess.run([brew, '--prefix', 'libomp'], capture_output=True,
                                        text=True, timeout=30).stdout.strip()
                candidates.append(os.path.join(prefix, 'lib', 'libomp.dylib'))
            except (OSError, subprocess.SubprocessError):
                pass
        candidates.append('/opt/homebrew/opt/libomp/lib/libomp.dylib')
        candidates.append('/usr/local/opt/libomp/lib/libomp.dylib')
    elif platform.system() == 'Linux':
        candidates += ['/usr/lib/x86_64-linux-gnu/libomp.so.5', '/usr/lib/aarch64-linux-gnu/libomp.so.5',
                       '/usr/lib64/libomp.so', '/usr/lib/llvm/lib/libomp.so']
    for candidate in candidates:
        if os.path.exists(candidate):
            return os.path.realpath(candidate)
    return None


@pytest.mark.cross_platform
@pytest.mark.skipif(platform.system() not in ('Darwin', 'Linux'),
                    reason="loaded-image enumeration is implemented for macOS and Linux")
class TestLoadedRuntimeEnumeration:
    """_loaded_openmp_runtimes() must see a libomp actually loaded in the process."""

    def test_sees_a_loaded_libomp(self):
        libomp = _find_libomp()
        if libomp is None:
            pytest.skip("no libomp installed on this machine")

        script = textwrap.dedent(f"""
            import ctypes, os, sys
            from pyhelios.plugins.loader import _loaded_openmp_runtimes
            ctypes.CDLL({libomp!r})
            found = [os.path.realpath(p) for p in _loaded_openmp_runtimes()]
            sys.exit(0 if {libomp!r} in found else 1)
        """)
        env = dict(os.environ, PYHELIOS_DEV_MODE='1')
        result = subprocess.run([sys.executable, '-c', script], env=env, cwd=str(REPO_ROOT),
                                capture_output=True, text=True, timeout=120)
        assert result.returncode == 0, result.stdout + result.stderr


def _native_library_libomp():
    """The libomp the built libhelios.dylib links, or None."""
    lib = REPO_ROOT / 'pyhelios_build' / 'build' / 'lib' / 'libhelios.dylib'
    if not lib.exists() or not shutil.which('otool'):
        return None
    out = subprocess.run(['otool', '-L', str(lib)], capture_output=True, text=True).stdout
    for line in out.splitlines()[1:]:
        path = line.strip().split(' (')[0]
        if os.path.basename(path) == 'libomp.dylib' and os.path.exists(path):
            return path
    return None


@pytest.mark.native_only
@pytest.mark.macos_only
@pytest.mark.skipif(platform.system() != 'Darwin', reason="macOS dyld install-name test")
class TestImportWithForeignRuntimeLoaded:
    """End to end: a second libomp loaded before import must fail the import, not abort later."""

    def test_import_raises_instead_of_aborting(self, tmp_path):
        ours = _native_library_libomp()
        if ours is None:
            pytest.skip("libhelios.dylib is not linked against a libomp (OpenMP disabled build)")

        # A distinct copy of libomp. dyld treats images with the same install name as one
        # library, so the copy needs its own install name (and a fresh ad-hoc signature).
        foreign = tmp_path / 'foreign' / 'libomp.dylib'
        foreign.parent.mkdir()
        shutil.copy2(ours, foreign)
        subprocess.run(['install_name_tool', '-id', str(foreign), str(foreign)],
                       check=True, capture_output=True)
        subprocess.run(['codesign', '-f', '-s', '-', str(foreign)], check=True, capture_output=True)

        script = textwrap.dedent(f"""
            import ctypes, sys
            foreign = ctypes.CDLL({str(foreign)!r})
            foreign.omp_get_max_threads()          # initialize the foreign runtime
            try:
                import pyhelios.plugins
            except Exception as e:
                print(type(e).__name__)
                print(e)
                sys.exit(3)
            # Without the guard, using our runtime now aborts the process (OMP: Error #15).
            ours = ctypes.CDLL({ours!r})
            ours.omp_get_max_threads()
            sys.exit(0)
        """)
        env = {k: v for k, v in os.environ.items()
               if k not in ('PYHELIOS_DEV_MODE', 'PYHELIOS_MOCK_MODE', 'KMP_DUPLICATE_LIB_OK')}
        result = subprocess.run([sys.executable, '-c', script], env=env, cwd=str(REPO_ROOT),
                                capture_output=True, text=True, timeout=300)

        assert result.returncode == 3, (
            f"expected the import to raise; exit code {result.returncode}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
        assert 'LibraryLoadError' in result.stdout
        assert os.path.realpath(foreign) in result.stdout
        assert os.path.realpath(ours) in result.stdout


@pytest.mark.cross_platform
class TestBuildUsesEnvironmentLibomp:
    """The build links the libomp of the Python environment running it, when one exists."""

    @pytest.fixture
    def build_helios(self):
        if not (REPO_ROOT / 'build_scripts' / 'build_helios.py').exists():
            pytest.skip("build_scripts/build_helios.py not found (wheel testing environment)")
        from build_scripts import build_helios
        return build_helios

    @staticmethod
    def _make_prefix(root, with_header=True):
        (root / 'lib').mkdir(parents=True)
        (root / 'lib' / 'libomp.dylib').write_bytes(b'')
        if with_header:
            (root / 'include').mkdir()
            (root / 'include' / 'omp.h').write_text('')
        return root

    def test_uses_environment_libomp_on_macos(self, build_helios, tmp_path):
        prefix = self._make_prefix(tmp_path / 'env')
        args = build_helios.environment_openmp_cmake_args('Darwin', [str(prefix)], [])
        assert f"-DOpenMP_omp_LIBRARY={prefix / 'lib' / 'libomp.dylib'}" in args
        assert f"-DOpenMP_CXX_INCLUDE_DIR={prefix / 'include'}" in args
        assert '-DOpenMP_CXX_LIB_NAMES=omp' in args
        assert '-DOpenMP_CXX_FLAGS=-Xpreprocessor -fopenmp' in args

    def test_first_prefix_with_libomp_wins(self, build_helios, tmp_path):
        empty = tmp_path / 'venv'
        empty.mkdir()
        prefix = self._make_prefix(tmp_path / 'conda')
        args = build_helios.environment_openmp_cmake_args('Darwin', [str(empty), str(prefix)], [])
        assert f"-DOpenMP_omp_LIBRARY={prefix / 'lib' / 'libomp.dylib'}" in args

    def test_no_args_without_environment_libomp(self, build_helios, tmp_path):
        empty = tmp_path / 'venv'
        empty.mkdir()
        assert build_helios.environment_openmp_cmake_args('Darwin', [str(empty)], []) == []

    def test_no_args_without_header(self, build_helios, tmp_path):
        prefix = self._make_prefix(tmp_path / 'env', with_header=False)
        assert build_helios.environment_openmp_cmake_args('Darwin', [str(prefix)], []) == []

    @pytest.mark.parametrize('user_arg', [
        '-DENABLE_OPENMP=OFF', '-DOpenMP_omp_LIBRARY=/x/libomp.dylib',
    ])
    def test_user_openmp_args_take_precedence(self, build_helios, tmp_path, user_arg):
        prefix = self._make_prefix(tmp_path / 'env')
        assert build_helios.environment_openmp_cmake_args('Darwin', [str(prefix)], [user_arg]) == []

    def test_not_applied_off_macos(self, build_helios, tmp_path):
        prefix = self._make_prefix(tmp_path / 'env')
        assert build_helios.environment_openmp_cmake_args('Linux', [str(prefix)], []) == []
