"""
Cross-platform library loader for PyHelios.

This module provides dynamic loading of Helios native libraries across
Windows, macOS, and Linux platforms with graceful fallback mechanisms.
"""

import os
import re
import sys
import platform
import ctypes
import importlib.util
from typing import Optional, Dict, Any, Callable, List
import logging

# Configure logging
logger = logging.getLogger(__name__)


class LibraryLoadError(Exception):
    """Raised when native library cannot be loaded."""
    pass


# LLVM (libomp) and Intel (libiomp5) OpenMP runtimes share the KMP code base, which
# aborts the process with "OMP: Error #15" when a second copy initializes. GNU libgomp
# copies coexist without that check, so they are deliberately not matched. The optional
# "-<hex>" suffix covers copies renamed by auditwheel when bundled into a wheel.
_KMP_OPENMP_RUNTIME_RE = re.compile(r'^lib(?:omp|iomp5)(?:-[0-9a-f]+)?\.(?:dylib|so(?:\.\d+)*)$')


def _is_kmp_openmp_runtime(path: str) -> bool:
    """Whether ``path`` names an LLVM or Intel OpenMP runtime library."""
    return bool(_KMP_OPENMP_RUNTIME_RE.match(os.path.basename(path)))


def _loaded_shared_libraries() -> List[str]:
    """Paths of the shared libraries currently loaded into this process.

    Implemented for macOS (dyld image list) and Linux (/proc/self/maps); other
    platforms return an empty list.
    """
    system = platform.system()
    if system == 'Darwin':
        libsystem = ctypes.CDLL('/usr/lib/libSystem.B.dylib')
        libsystem._dyld_image_count.restype = ctypes.c_uint32
        libsystem._dyld_image_count.argtypes = []
        libsystem._dyld_get_image_name.restype = ctypes.c_char_p
        libsystem._dyld_get_image_name.argtypes = [ctypes.c_uint32]
        names = []
        for i in range(libsystem._dyld_image_count()):
            name = libsystem._dyld_get_image_name(i)
            if name:
                names.append(os.fsdecode(name))
        return names
    if system == 'Linux':
        names = []
        try:
            with open('/proc/self/maps') as maps:
                for line in maps:
                    fields = line.split(None, 5)
                    if len(fields) == 6 and fields[5].startswith('/'):
                        names.append(fields[5].strip())
        except OSError:
            return []
        return names
    return []


def _loaded_openmp_runtimes() -> List[str]:
    """Distinct (symlink-resolved) LLVM/Intel OpenMP runtimes loaded in this process."""
    runtimes = []
    for path in _loaded_shared_libraries():
        if _is_kmp_openmp_runtime(path):
            resolved = os.path.realpath(path)
            if resolved not in runtimes:
                runtimes.append(resolved)
    return runtimes


# Written beside libhelios by macOS source builds, which do not link a particular OpenMP
# runtime: the path of the libomp the library was built with.
OPENMP_RUNTIME_RECORD = 'openmp_runtime.txt'


def _installed_package_dir(name: str) -> Optional[str]:
    """Directory of an installed package, found without importing it, or None."""
    try:
        spec = importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return None
    if spec is None or not spec.submodule_search_locations:
        return None
    return list(spec.submodule_search_locations)[0]


def _openmp_runtime_candidates(recorded: str) -> List[str]:
    """OpenMP runtimes libhelios can use, in order of preference.

    A runtime already in the process is the only choice, since adding another aborts the
    process. Otherwise PyTorch's comes first, because it loads its own copy whenever it
    is imported, which may be after PyHelios.
    """
    loaded = _loaded_openmp_runtimes()
    if loaded:
        return loaded[:1]
    candidates = []
    torch_dir = _installed_package_dir('torch')
    if torch_dir:
        candidates.append(os.path.join(torch_dir, 'lib', 'libomp.dylib'))
    candidates.append(os.path.join(sys.prefix, 'lib', 'libomp.dylib'))
    candidates = [path for path in candidates if os.path.exists(path)]
    if recorded not in candidates:
        candidates.append(recorded)
    return candidates


def provide_openmp_runtime(library_dir: str) -> Optional[str]:
    """Make an OpenMP runtime available to the libhelios in ``library_dir``.

    Must run before that library is loaded. Returns the runtime's path, or None when the
    library links its own runtime or has none (wheels, Linux, Windows, OpenMP disabled).
    """
    record = os.path.join(library_dir, OPENMP_RUNTIME_RECORD)
    if not os.path.exists(record):
        return None
    with open(record, encoding='utf-8') as f:
        recorded = f.read().strip()

    failures = []
    for path in _openmp_runtime_candidates(recorded):
        try:
            # Global, so that libhelios finds its symbols. For a runtime that is already
            # loaded this only makes them visible.
            ctypes.CDLL(path, mode=ctypes.RTLD_GLOBAL)
        except OSError as e:
            logger.warning(f"Could not load the OpenMP runtime {path}: {e}")
            failures.append(f"  {path}\n    {e}")
        else:
            logger.info(f"Using OpenMP runtime: {path}")
            return path

    raise LibraryLoadError(
        "No usable OpenMP runtime for the Helios library. Tried:\n" + "\n".join(failures) + "\n\n"
        "To fix this, install libomp (brew install libomp), or rebuild PyHelios:\n"
        "  build_scripts/build_helios --clean\n"
    )


class MockLibrary:
    """Mock library that provides no-op implementations of all functions."""
    
    def __init__(self):
        self._functions = {}
        logger.info("Using mock library mode - no native Helios functionality available")
    
    def __getattr__(self, name: str) -> Callable:
        """Return a mock function for any requested function."""
        if name not in self._functions:
            def mock_function(*args, **kwargs):
                raise RuntimeError(
                    f"Cannot call '{name}' - PyHelios is running in mock mode. "
                    f"Native Helios library not available on this platform. "
                    f"Install platform-appropriate Helios binaries to enable full functionality."
                )
            
            mock_function.__name__ = f"mock_{name}"
            self._functions[name] = mock_function
        
        return self._functions[name]


class CrossPlatformLibraryLoader:
    """Cross-platform loader for Helios native libraries."""
    
    def __init__(self, plugin_dir: str):
        """
        Initialize the library loader.
        
        Args:
            plugin_dir: Directory containing native library files
        """
        self.plugin_dir = plugin_dir
        self.platform_name = platform.system()
        self.library = None
        self.is_mock = False
        
        # Platform-specific library configurations
        # Define these at runtime to avoid importing platform-specific modules
        self._library_config = self._get_library_config()
        
        logger.info(f"Initializing PyHelios library loader for platform: {self.platform_name}")
    
    def _get_library_config(self) -> Dict[str, Any]:
        """Get platform-specific library configuration."""
        config = {}
        
        if self.platform_name == 'Windows':
            # Only try to use WinDLL if we're actually on Windows
            try:
                config['Windows'] = {
                    'primary': 'CHelios.dll',
                    'loader': ctypes.WinDLL,
                    'alternatives': ['libhelios.dll', 'helios.dll'],
                    'dependencies': ['optix.6.5.0.dll']  # Optional GPU dependency
                }
            except AttributeError:
                # Fallback if WinDLL not available (shouldn't happen on Windows)
                config['Windows'] = {
                    'primary': 'CHelios.dll', 
                    'loader': ctypes.CDLL,
                    'alternatives': ['libhelios.dll', 'helios.dll'],
                    'dependencies': ['optix.6.5.0.dll']
                }
        
        config['Darwin'] = {  # macOS
            'primary': 'libCHelios.dylib',
            'loader': ctypes.CDLL,
            'alternatives': ['libhelios.dylib', 'CHelios.dylib'],
            'dependencies': []
        }
        
        config['Linux'] = {
            'primary': 'libCHelios.so',
            'loader': ctypes.CDLL,
            'alternatives': ['libhelios.so', 'CHelios.so'],
            'dependencies': []
        }
        
        return config
    
    @property
    def LIBRARY_CONFIG(self):
        """Access library configuration (for backward compatibility)."""
        return self._library_config
    
    def get_library_paths(self) -> Dict[str, str]:
        """Get all possible library paths for current platform."""
        if self.platform_name not in self.LIBRARY_CONFIG:
            return {}
        
        config = self.LIBRARY_CONFIG[self.platform_name]
        paths = {}
        
        # Primary library path
        paths['primary'] = os.path.join(self.plugin_dir, config['primary'])
        
        # Alternative library paths
        for i, alt in enumerate(config['alternatives']):
            paths[f'alt_{i}'] = os.path.join(self.plugin_dir, alt)
        
        # Dependency paths
        for i, dep in enumerate(config['dependencies']):
            paths[f'dep_{i}'] = os.path.join(self.plugin_dir, dep)
        
        return paths
    
    def check_dependencies(self) -> bool:
        """Check if optional dependencies are available."""
        if self.platform_name not in self.LIBRARY_CONFIG:
            return True
        
        config = self.LIBRARY_CONFIG[self.platform_name]
        missing_deps = []
        
        for dep in config['dependencies']:
            dep_path = os.path.join(self.plugin_dir, dep)
            if not os.path.exists(dep_path):
                missing_deps.append(dep)
        
        if missing_deps:
            logger.warning(f"Optional dependencies not found: {missing_deps}")
            logger.warning("Some features (e.g., GPU ray tracing) may not be available")
        
        return True  # Dependencies are optional for core functionality
    
    def _setup_library_path(self) -> None:
        """Automatically configure LD_LIBRARY_PATH for Linux/macOS to include plugin directory."""
        env_var = 'LD_LIBRARY_PATH' if self.platform_name == 'Linux' else 'DYLD_LIBRARY_PATH'
        current_path = os.environ.get(env_var, '')

        # Check if plugin directory is already in the path
        if self.plugin_dir not in current_path:
            if current_path:
                new_path = f"{self.plugin_dir}:{current_path}"
            else:
                new_path = self.plugin_dir

            os.environ[env_var] = new_path
            logger.debug(f"Automatically configured {env_var} to include: {self.plugin_dir}")

        # On macOS, configure Vulkan ICD path for bundled MoltenVK if present
        if self.platform_name == 'Darwin' and not os.environ.get('VK_ICD_FILENAMES'):
            assets_dir = os.path.join(os.path.dirname(self.plugin_dir), 'assets', 'build')
            bundled_icd = os.path.join(assets_dir, 'vulkan', 'icd.d', 'MoltenVK_icd.json')
            if os.path.exists(bundled_icd):
                os.environ['VK_ICD_FILENAMES'] = bundled_icd
                # Also add bundled Vulkan libs to DYLD path
                vulkan_lib_dir = os.path.join(assets_dir, 'vulkan')
                dyld_path = os.environ.get('DYLD_LIBRARY_PATH', '')
                if vulkan_lib_dir not in dyld_path:
                    os.environ['DYLD_LIBRARY_PATH'] = f"{vulkan_lib_dir}:{dyld_path}" if dyld_path else vulkan_lib_dir
                logger.debug(f"Configured VK_ICD_FILENAMES for bundled MoltenVK: {bundled_icd}")
    
    def load_library(self, force_mock: bool = False) -> ctypes.CDLL:
        """
        Load the appropriate native library for the current platform.
        
        Args:
            force_mock: If True, use mock library regardless of availability
            
        Returns:
            Loaded library or mock library
            
        Raises:
            LibraryLoadError: If library loading fails and mock mode is disabled
        """
        # Check for explicit mock mode enabling
        mock_mode_enabled = (
            force_mock or 
            os.getenv('PYHELIOS_MOCK_MODE', '').lower() in ('1', 'true', 'yes', 'on') or
            os.getenv('PYHELIOS_DEV_MODE', '').lower() in ('1', 'true', 'yes', 'on')
        )
        
        if mock_mode_enabled:
            logger.info("Mock mode explicitly enabled")
            self.library = MockLibrary()
            self.is_mock = True
            return self.library
        
        # Check if platform is supported
        if self.platform_name not in self.LIBRARY_CONFIG:
            raise LibraryLoadError(
                f"Platform '{self.platform_name}' is not officially supported by PyHelios. "
                f"Supported platforms: {list(self.LIBRARY_CONFIG.keys())}. "
                f"To enable development mode without native libraries, set PYHELIOS_DEV_MODE=1"
            )
        
        config = self.LIBRARY_CONFIG[self.platform_name]
        paths = self.get_library_paths()
        
        # Automatically configure library path for Linux/macOS
        if self.platform_name in ['Linux', 'Darwin']:
            self._setup_library_path()
        
        # Check dependencies
        self.check_dependencies()
        
        # Track why each present library failed to load, so the error reports the
        # actual cause (e.g. a missing system dependency) rather than implying
        # the library file itself is absent.
        load_failures = []

        # Try to load primary library
        openmp_runtimes_before = _loaded_openmp_runtimes()

        if self.platform_name == 'Darwin':
            provide_openmp_runtime(self.plugin_dir)

        primary_path = paths.get('primary')
        if primary_path and os.path.exists(primary_path):
            try:
                self.library = config['loader'](primary_path)
            except Exception as e:
                logger.warning(f"Failed to load primary library {primary_path}: {e}")
                load_failures.append((primary_path, e))
            else:
                logger.info(f"Successfully loaded primary library: {primary_path}")
                self._check_openmp_runtime_conflict(openmp_runtimes_before, primary_path)
                return self.library

        # Try alternative libraries
        for key, alt_path in paths.items():
            if key.startswith('alt_') and os.path.exists(alt_path):
                try:
                    self.library = config['loader'](alt_path)
                except Exception as e:
                    logger.warning(f"Failed to load alternative library {alt_path}: {e}")
                    load_failures.append((alt_path, e))
                else:
                    logger.info(f"Successfully loaded alternative library: {alt_path}")
                    self._check_openmp_runtime_conflict(openmp_runtimes_before, alt_path)
                    return self.library

        # No library could be loaded - raise error
        available_files = [f for f in os.listdir(self.plugin_dir) if f.endswith(('.dll', '.dylib', '.so'))] if os.path.exists(self.plugin_dir) else []

        error_msg = (
            f"Failed to load native Helios library for platform '{self.platform_name}'.\n"
        )

        if load_failures:
            # The library file exists but could not be loaded. Report the real
            # loader error; a rebuild will not fix a missing system dependency.
            error_msg += "\nThe library file was found but could not be loaded:\n"
            for lib_path, exc in load_failures:
                error_msg += f"  {lib_path}\n    {exc}\n"

            missing_libs = self._extract_missing_libraries(load_failures)
            if missing_libs:
                error_msg += (
                    f"\nThis indicates missing system libraries: {', '.join(missing_libs)}\n"
                    f"{self._missing_library_hint(missing_libs)}"
                )
            else:
                error_msg += (
                    "\nThis usually means a required system library is missing or "
                    "incompatible, not that PyHelios is installed incorrectly.\n"
                )
        else:
            error_msg += (
                f"Expected files: {config['primary']} or {config['alternatives']}. "
            )
            if available_files:
                error_msg += f"Available library files: {available_files}. "
            else:
                error_msg += "No library files found in plugin directory. "
            error_msg += (
                f"\nTo fix this issue:\n"
                f"1. Build native libraries: python build_scripts/build_helios.py\n"
                f"2. Or enable development mode: set PYHELIOS_DEV_MODE=1\n"
            )

        error_msg += f"Plugin directory: {self.plugin_dir}"

        raise LibraryLoadError(error_msg)

    @staticmethod
    def _check_openmp_runtime_conflict(runtimes_before: List[str], library_path: str) -> None:
        """Fail if loading ``library_path`` brought a second LLVM/Intel OpenMP runtime.

        Two such runtimes in one process abort it with "OMP: Error #15" at the first
        OpenMP region of the second one, with no Python traceback. Initialization is
        lazy, so raising here, before any Helios code runs, replaces that abort with
        an actionable error. A conflict between runtimes loaded by other packages is
        not PyHelios's to report.
        """
        runtimes_after = _loaded_openmp_runtimes()
        added = [r for r in runtimes_after if r not in runtimes_before]
        if not added or len(runtimes_after) < 2:
            return

        existing = [r for r in runtimes_after if r not in added]
        if os.getenv('KMP_DUPLICATE_LIB_OK', '').lower() in ('1', 'true', 'yes', 'on'):
            logger.warning(
                f"Multiple OpenMP runtimes are loaded ({', '.join(runtimes_after)}); "
                f"continuing because KMP_DUPLICATE_LIB_OK is set."
            )
            return

        target = existing[0]
        prefix = os.path.dirname(os.path.dirname(target))
        include_dir = os.path.join(prefix, 'include')
        if not os.path.exists(os.path.join(include_dir, 'omp.h')):
            include_dir = '<directory containing omp.h>'

        raise LibraryLoadError(
            f"Conflicting OpenMP runtimes: the Helios library {library_path} links\n"
            f"  {', '.join(added)}\n"
            f"but this Python process had already loaded a different OpenMP runtime:\n"
            f"  {', '.join(existing)}\n\n"
            f"Two OpenMP runtimes in one process abort it (\"OMP: Error #15\") the first time "
            f"both are used, so PyHelios stopped here instead.\n\n"
            f"To fix this, rebuild PyHelios against the runtime already in use:\n"
            f"  build_scripts/build_helios --clean \\\n"
            f"    \"--cmake-args=-DOpenMP_CXX_FLAGS=-Xpreprocessor -fopenmp\" \\\n"
            f"    --cmake-args=-DOpenMP_CXX_LIB_NAMES=omp \\\n"
            f"    --cmake-args=-DOpenMP_omp_LIBRARY={target} \\\n"
            f"    --cmake-args=-DOpenMP_CXX_INCLUDE_DIR={include_dir}\n"
            f"or build without OpenMP (single-threaded Helios):\n"
            f"  build_scripts/build_helios --clean --cmake-args=-DENABLE_OPENMP=OFF\n"
        )

    @staticmethod
    def _extract_missing_libraries(load_failures) -> list:
        """Extract missing shared library names from loader error messages.

        Linux dlopen reports 'libGL.so.1: cannot open shared object file', and
        macOS dyld reports 'Library not loaded: <path>'. Pulling the name out
        lets the error name the actual missing dependency.
        """
        missing = []
        for _, exc in load_failures:
            message = str(exc)
            match = re.search(r'([\w.+-]+\.so(?:\.\d+)*): cannot open shared object file', message)
            if not match:
                match = re.search(r'Library not loaded:\s*(\S+)', message)
            if match:
                name = os.path.basename(match.group(1))
                if name not in missing:
                    missing.append(name)
        return missing

    @staticmethod
    def _missing_library_hint(missing_libs) -> str:
        """Build an actionable hint for installing missing system libraries."""
        packages = {
            'libGL.so.1': ('libgl1', 'mesa-libGL'),
            'libGLU.so.1': ('libglu1-mesa', 'mesa-libGLU'),
            'libX11.so.6': ('libx11-6', 'libX11'),
            'libXext.so.6': ('libxext6', 'libXext'),
            'libSM.so.6': ('libsm6', 'libSM'),
            'libICE.so.6': ('libice6', 'libICE'),
        }
        debian = sorted({packages[lib][0] for lib in missing_libs if lib in packages})
        rpm = sorted({packages[lib][1] for lib in missing_libs if lib in packages})

        if not debian:
            return (
                "Install the missing system libraries using your platform's package manager.\n"
            )

        return (
            f"Install them with:\n"
            f"  Debian/Ubuntu: apt-get install -y {' '.join(debian)}\n"
            f"  RHEL/Fedora:   yum install -y {' '.join(rpm)}\n"
            f"\nIf you installed PyHelios from a wheel, this is a packaging bug - "
            f"please report it at https://github.com/PlantSimulationLab/PyHelios/issues\n"
        )
    
    def get_library_info(self) -> Dict[str, Any]:
        """Get information about the loaded library."""
        info = {
            'platform': self.platform_name,
            'is_mock': self.is_mock,
            'plugin_dir': self.plugin_dir,
            'library_type': type(self.library).__name__ if self.library else None,
        }
        
        if not self.is_mock and self.library:
            # Try to get library path (if available)
            try:
                if hasattr(self.library, '_name'):
                    info['library_path'] = self.library._name
            except:
                pass
        
        # Check available library files
        info['available_files'] = []
        if os.path.exists(self.plugin_dir):
            for file in os.listdir(self.plugin_dir):
                if file.endswith(('.dll', '.dylib', '.so')):
                    info['available_files'].append(file)
        
        return info
    
    def validate_library(self) -> bool:
        """
        Validate that the loaded library has expected functions.
        
        Returns:
            True if library appears to be valid, False otherwise
        """
        if self.is_mock:
            return True  # Mock library is always "valid"
        
        if not self.library:
            return False
        
        # List of core functions that should be available
        core_functions = [
            'createContext',
            'destroyContext',
            'addPatchWithCenterAndSize',
            'getPrimitiveCount',
            'getPrimitiveType',
            'markGeometryClean',
            'markGeometryDirty',
            'isGeometryDirty'
        ]
        
        missing_functions = []
        for func_name in core_functions:
            try:
                func = getattr(self.library, func_name)
                if not callable(func):
                    missing_functions.append(func_name)
            except AttributeError:
                missing_functions.append(func_name)
        
        if missing_functions:
            logger.error(f"Library validation failed - missing functions: {missing_functions}")
            return False
        
        logger.info("Library validation passed - all core functions available")
        return True


# Global loader instance
_loader_instance: Optional[CrossPlatformLibraryLoader] = None

# Stand-in plugin directory used when the loader is built for mock mode. It is never
# read: load_library() returns a MockLibrary before any path is resolved.
_MOCK_PLUGIN_DIR = "<mock-mode: no native library directory>"


def get_loader(plugin_dir: str = None) -> CrossPlatformLibraryLoader:
    """Get the global library loader instance."""
    global _loader_instance
    
    if _loader_instance is None:
        if plugin_dir is None:
            # Find the correct library directory or fail explicitly
            plugin_dir = _find_library_directory()
        
        _loader_instance = CrossPlatformLibraryLoader(plugin_dir)
    
    return _loader_instance


def _find_library_directory() -> str:
    """
    Find the directory containing the built Helios library.
    
    Returns:
        Path to directory containing library files
        
    Raises:
        LibraryLoadError: If no library directory can be found
    """
    # Start from the current file location
    current_dir = os.path.dirname(os.path.abspath(__file__))
    pyhelios_root = os.path.dirname(os.path.dirname(current_dir))  # Go up to PyHelios root
    
    platform_name = platform.system()
    if platform_name == 'Darwin':  # macOS
        library_names = ['libhelios.dylib', 'libCHelios.dylib', 'CHelios.dylib']
    elif platform_name == 'Windows':
        library_names = ['libhelios.dll', 'CHelios.dll', 'helios.dll']
    elif platform_name == 'Linux':
        library_names = ['libhelios.so', 'libCHelios.so', 'CHelios.so']
    else:
        raise LibraryLoadError(
            f"Platform '{platform_name}' is not supported by PyHelios. "
            f"Supported platforms: Windows, macOS, Linux"
        )
    
    # Try multiple locations in order of priority
    search_locations = [
        # 1. Packaged wheel location (for pip-installed PyHelios)
        current_dir,  # This is pyhelios/plugins/ when installed as wheel
        # 2. Development location (for local development)
        os.path.join(pyhelios_root, 'pyhelios_build', 'build', 'lib')
    ]
    
    for location in search_locations:
        if os.path.exists(location):
            for lib_name in library_names:
                lib_path = os.path.join(location, lib_name)
                if os.path.exists(lib_path):
                    logger.debug(f"Found library at: {lib_path}")
                    return location
    
    # Library not found in any location - provide clear error with actionable solution
    raise LibraryLoadError(
        f"Native Helios library not found in any expected location.\n"
        f"Searched locations: {search_locations}\n"
        f"Expected library files: {', '.join(library_names)}\n\n"
        f"To fix this issue:\n"
        f"1. Build native libraries: ./build_scripts/build_helios --plugins visualizer\n"
        f"2. Or enable development mode: set PYHELIOS_DEV_MODE=1\n\n"
        f"PyHelios follows a fail-fast philosophy - if you expected a native library "
        f"to be available but it's not, something is wrong and needs to be fixed."
    )


def load_helios_library(force_mock: bool = False) -> ctypes.CDLL:
    """
    Load the Helios native library for the current platform.
    
    Args:
        force_mock: Force mock mode even if native library is available
        
    Returns:
        Loaded library or mock library
    """
    # Check if dev mode is explicitly enabled via environment variable
    # If so, force mock mode regardless of force_mock parameter
    dev_mode_enabled = os.getenv('PYHELIOS_DEV_MODE', '').lower() in ('1', 'true', 'yes', 'on')
    if dev_mode_enabled:
        force_mock = True

    # In mock mode there is no library directory to find, and requiring one would make
    # PYHELIOS_DEV_MODE=1 impossible to use on the machines that need it most -- those
    # with no native library at all, which is exactly what the "not found" error tells
    # the user to do. Pass a placeholder so the loader is constructed without searching;
    # load_library() returns the mock before it ever reads plugin_dir.
    if force_mock:
        loader = get_loader(plugin_dir=_MOCK_PLUGIN_DIR)
    else:
        loader = get_loader()
    return loader.load_library(force_mock=force_mock)


def get_library_info() -> Dict[str, Any]:
    """Get information about the currently loaded library."""
    loader = get_loader()
    return loader.get_library_info()


def is_native_library_available() -> bool:
    """Check if a native library is available (not in mock mode)."""
    loader = get_loader()
    if loader.library is None:
        # Try to load library to check availability
        loader.load_library()
    return not loader.is_mock


def validate_library() -> bool:
    """Validate the currently loaded library."""
    loader = get_loader()
    if loader.library is None:
        loader.load_library()
    return loader.validate_library()


def detect_available_plugins() -> List[str]:
    """
    Detect which plugins are available in the currently loaded library.
    
    Returns:
        List of available plugin names
    """
    available_plugins = []
    
    # Basic plugins that should always be available if native library is loaded
    if is_native_library_available():
        # Check for basic plugins by trying to access their functions
        loader = get_loader()
        library = loader.library
        
        # Check for all plugins using the actual function names from wrappers
        plugin_checks = {
            'weberpenntree': ['createWeberPennTree', 'buildTree'],
            'canopygenerator': ['buildCanopy', 'generateCanopy'],
            'visualizer': ['createVisualizer', 'createVisualizerWithAntialiasing'],
            'radiation': ['createRadiationModel'],
            'energybalance': ['createEnergyBalanceModel'],
            'photosynthesis': ['createPhotosynthesisModel'],
            'leafoptics': ['createLeafOptics', 'destroyLeafOptics'],
            'stomatalconductance': ['createStomatalConductanceModel'],
            'boundarylayerconductance': ['createBoundaryLayerConductanceModel'],
            'planthydraulics': ['createPlantHydraulicsModel'],
            'soiltransport': ['createSoilTransportModel'],
            'physicsengine': ['createPhysicsEngine'],
            'robotics': ['createFruitHarvestTask'],
            'lidar': ['createLiDARcloud', 'addLiDARScan'],
            'aeriallidar': ['createAerialLiDARmodel'],
            'plantarchitecture': ['createPlantArchitecture'],
            'simplecanopy': ['createSimpleCanopyModel'],
            'voxelintersection': ['voxelIntersection'],
            'syntheticannotation': ['createSyntheticAnnotation'],
            'parameteroptimization': ['createParameterOptimization'],
            'projectbuilder': ['createProjectBuilder'],
            'collisiondetection': ['createCollisionDetection'],
            'solarposition': ['createSolarPosition', 'getSunElevation']
        }
        
        for plugin_name, function_names in plugin_checks.items():
            if any(hasattr(library, func_name) for func_name in function_names):
                available_plugins.append(plugin_name)
    
    return available_plugins


def is_plugin_available(plugin_name: str) -> bool:
    """
    Check if a specific plugin is available.
    
    Args:
        plugin_name: Name of the plugin to check
        
    Returns:
        True if plugin is available, False otherwise
    """
    available_plugins = detect_available_plugins()
    return plugin_name in available_plugins


def get_plugin_capabilities() -> Dict[str, Dict[str, Any]]:
    """
    Get capabilities information for all available plugins.
    
    Returns:
        Dictionary mapping plugin names to their capabilities
    """
    capabilities = {}
    available_plugins = detect_available_plugins()
    
    for plugin in available_plugins:
        capabilities[plugin] = {
            'name': plugin,
            'available': True,
            'description': f'{plugin.title()} plugin',
            'gpu_required': plugin in ['radiation'],  # Only radiation requires GPU
            'dependencies': []
        }
    
    return capabilities


