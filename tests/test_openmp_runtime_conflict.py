"""Tests for keeping a single OpenMP runtime in the process (issue #23).

PyTorch, scikit-learn and conda each bring their own libomp on macOS. Two of them in
one process abort it with ``OMP: Error #15`` at the first OpenMP region of the second.

What is tested here:
- a macOS source build does not link a particular libomp. It records the one it was
  built with, and the loader supplies the runtime: the one already in the process,
  else the one another installed package will load, else the recorded one;
- the loader raises ``LibraryLoadError`` when loading the Helios library still adds a
  second LLVM/Intel OpenMP runtime, instead of letting the process abort later;
- the build script uses the libomp of the Python environment doing the build when
  that environment has one.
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


@pytest.mark.cross_platform
class TestOpenMPRuntimeCandidates:
    """Which libomp the loader supplies to a library that does not link one itself."""

    RECORDED = '/opt/homebrew/opt/libomp/lib/libomp.dylib'

    @pytest.fixture(autouse=True)
    def no_environment_libomp(self, tmp_path, monkeypatch):
        monkeypatch.setattr(loader_module.sys, 'prefix', str(tmp_path / 'prefix'))
        monkeypatch.setattr(loader_module, '_installed_package_dir', lambda name: None)

    def _install_torch(self, tmp_path, monkeypatch, with_libomp=True):
        package = tmp_path / 'site-packages' / 'torch'
        (package / 'lib').mkdir(parents=True)
        if with_libomp:
            (package / 'lib' / 'libomp.dylib').write_bytes(b'')
        monkeypatch.setattr(loader_module, '_installed_package_dir',
                            lambda name: str(package) if name == 'torch' else None)
        return str(package / 'lib' / 'libomp.dylib')

    def test_a_loaded_runtime_is_the_only_candidate(self, tmp_path, monkeypatch):
        """Anything else would put a second runtime in the process."""
        self._install_torch(tmp_path, monkeypatch)
        with patch.object(loader_module, '_loaded_openmp_runtimes', return_value=['/conda/lib/libomp.dylib']):
            assert loader_module._openmp_runtime_candidates(self.RECORDED) == ['/conda/lib/libomp.dylib']

    def test_torch_comes_before_the_recorded_runtime(self, tmp_path, monkeypatch):
        """torch may be imported after pyhelios, and always loads its own copy."""
        torch_libomp = self._install_torch(tmp_path, monkeypatch)
        with patch.object(loader_module, '_loaded_openmp_runtimes', return_value=[]):
            assert loader_module._openmp_runtime_candidates(self.RECORDED) == [torch_libomp, self.RECORDED]

    def test_torch_without_its_own_copy_uses_the_environment(self, tmp_path, monkeypatch):
        """conda's torch uses the environment's llvm-openmp."""
        self._install_torch(tmp_path, monkeypatch, with_libomp=False)
        environment = tmp_path / 'prefix' / 'lib' / 'libomp.dylib'
        environment.parent.mkdir(parents=True)
        environment.write_bytes(b'')
        with patch.object(loader_module, '_loaded_openmp_runtimes', return_value=[]):
            assert loader_module._openmp_runtime_candidates(self.RECORDED) == [str(environment), self.RECORDED]

    def test_recorded_runtime_when_nothing_else_is_installed(self):
        with patch.object(loader_module, '_loaded_openmp_runtimes', return_value=[]):
            assert loader_module._openmp_runtime_candidates(self.RECORDED) == [self.RECORDED]

    def test_no_usable_runtime_is_an_actionable_error(self, tmp_path):
        """E.g. Homebrew's libomp was uninstalled after the build."""
        missing = tmp_path / 'gone' / 'libomp.dylib'
        (tmp_path / loader_module.OPENMP_RUNTIME_RECORD).write_text(str(missing))
        with patch.object(loader_module, '_loaded_openmp_runtimes', return_value=[]):
            with pytest.raises(LibraryLoadError) as excinfo:
                loader_module.provide_openmp_runtime(str(tmp_path))
        assert str(missing) in str(excinfo.value)
        assert 'brew install libomp' in str(excinfo.value)

    def test_nothing_is_loaded_without_a_record(self, tmp_path):
        """Wheels, Linux and Windows builds link their runtime (or none) themselves."""
        with patch.object(loader_module.ctypes, 'CDLL', side_effect=AssertionError("must not load anything")):
            assert loader_module.provide_openmp_runtime(str(tmp_path)) is None


def _recorded_libomp():
    """The libomp the built libhelios.dylib was compiled against, or None (OpenMP disabled, or no build)."""
    lib_dir = REPO_ROOT / 'pyhelios_build' / 'build' / 'lib'
    record = lib_dir / 'openmp_runtime.txt'
    if not (lib_dir / 'libhelios.dylib').exists() or not record.exists():
        return None
    return record.read_text(encoding='utf-8').strip()


def _copy_libomp(source, destination):
    """
    A distinct copy of libomp, as another package would bundle. dyld treats images with the same install name as one library, so
    the copy needs its own install name (and a fresh ad-hoc signature).
    """
    destination.parent.mkdir(parents=True)
    shutil.copy2(source, destination)
    subprocess.run(['install_name_tool', '-id', str(destination), str(destination)], check=True, capture_output=True)
    subprocess.run(['codesign', '-f', '-s', '-', str(destination)], check=True, capture_output=True)


# Grows a plant, which runs Helios's OpenMP regions
_USE_HELIOS = """
import os
from pyhelios import Context, PlantArchitecture
from pyhelios.plugins.loader import _loaded_openmp_runtimes
from pyhelios.types import vec3
with Context() as context:
    context.seedRandomGenerator(4)
    plants = PlantArchitecture(context)
    plants.loadPlantModelFromLibrary("tomato")
    plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 20)
"""


@pytest.mark.native_only
@pytest.mark.macos_only
@pytest.mark.skipif(platform.system() != 'Darwin', reason="two OpenMP runtimes only clash on macOS")
class TestSharesOneRuntime:
    """End to end: Helios and another package's libomp, in both import orders, with one runtime in the process."""

    @pytest.fixture
    def recorded(self):
        recorded = _recorded_libomp()
        if recorded is None:
            pytest.skip("no source build of libhelios.dylib with OpenMP")
        return recorded

    @staticmethod
    def _run(script, pythonpath=()):
        env = {k: v for k, v in os.environ.items() if k not in ('PYHELIOS_DEV_MODE', 'PYHELIOS_MOCK_MODE', 'KMP_DUPLICATE_LIB_OK')}
        env['PYTHONPATH'] = os.pathsep.join([str(p) for p in pythonpath] + [str(REPO_ROOT)])
        result = subprocess.run([sys.executable, '-c', script], env=env, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=300)
        assert result.returncode == 0, f"exit code {result.returncode}\nstdout:\n{result.stdout[-2000:]}\nstderr:\n{result.stderr[-4000:]}"
        return result.stdout

    def test_library_links_no_particular_runtime(self, recorded):
        library = REPO_ROOT / 'pyhelios_build' / 'build' / 'lib' / 'libhelios.dylib'
        linked = subprocess.run(['otool', '-L', str(library)], capture_output=True, text=True, check=True).stdout
        assert 'omp.dylib' not in linked and 'libiomp5' not in linked

    def test_library_loads_with_an_older_runtime(self, recorded):
        """scikit-learn's libomp has no __kmpc_dispatch_deinit, which newer compilers call: Helios must bring its own."""
        library = REPO_ROOT / 'pyhelios_build' / 'build' / 'lib' / 'libhelios.dylib'
        undefined = subprocess.run(['nm', '-u', str(library)], capture_output=True, text=True, check=True).stdout.split()
        assert any(symbol.startswith('___kmpc_') for symbol in undefined), "expected an OpenMP build"
        assert '___kmpc_dispatch_deinit' not in undefined

    def test_runtime_loaded_before_pyhelios(self, recorded, tmp_path):
        foreign = tmp_path / 'foreign' / 'libomp.dylib'
        _copy_libomp(recorded, foreign)
        self._run(f"import ctypes\nforeign = ctypes.CDLL({str(foreign)!r})\nforeign.omp_get_max_threads()\n" + _USE_HELIOS + textwrap.dedent(f"""
            assert _loaded_openmp_runtimes() == [os.path.realpath({str(foreign)!r})], _loaded_openmp_runtimes()
            foreign.omp_get_max_threads()
        """))

    def test_torch_imported_after_pyhelios(self, recorded, tmp_path):
        """A stand-in for PyTorch: a package that loads its own libomp when it is imported."""
        torch_libomp = tmp_path / 'site' / 'torch' / 'lib' / 'libomp.dylib'
        _copy_libomp(recorded, torch_libomp)
        (tmp_path / 'site' / 'torch' / '__init__.py').write_text(
            "import ctypes, os\n_omp = ctypes.CDLL(os.path.join(os.path.dirname(__file__), 'lib', 'libomp.dylib'))\n_omp.omp_get_max_threads()\n")
        self._run(_USE_HELIOS + textwrap.dedent(f"""
            import sys
            assert 'torch' not in sys.modules, "pyhelios must not import torch"
            import torch
            assert _loaded_openmp_runtimes() == [os.path.realpath({str(torch_libomp)!r})], _loaded_openmp_runtimes()
        """), pythonpath=[tmp_path / 'site'])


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

    def test_runtime_sharing_option_is_not_a_choice_of_runtime(self, build_helios, tmp_path):
        prefix = self._make_prefix(tmp_path / 'env')
        args = build_helios.environment_openmp_cmake_args('Darwin', [str(prefix)], ['-DPYHELIOS_SHARE_OPENMP_RUNTIME=OFF'])
        assert f"-DOpenMP_omp_LIBRARY={prefix / 'lib' / 'libomp.dylib'}" in args

    def test_not_applied_off_macos(self, build_helios, tmp_path):
        prefix = self._make_prefix(tmp_path / 'env')
        assert build_helios.environment_openmp_cmake_args('Linux', [str(prefix)], []) == []
