#!/usr/bin/env python3
"""
Helper script to prepare PyHelios for wheel building.
This script builds native libraries and copies them to the correct location for packaging.
"""

import sys
import platform
import shutil
import glob
import os
from pathlib import Path
import subprocess
import ctypes


def _load_wheel_excluded_plugins():
    """Read the plug-ins left out of wheels (in_wheels=False) from pyhelios/config/plugin_metadata.py."""
    metadata_globals = {'__builtins__': __builtins__, '__name__': 'plugin_metadata'}
    metadata_path = Path(__file__).resolve().parent.parent / 'pyhelios' / 'config' / 'plugin_metadata.py'
    with open(metadata_path, 'r') as f:
        exec(f.read(), metadata_globals)
    return metadata_globals['get_wheel_excluded_plugins']()


# Plug-ins built by default but not shipped in wheels. physicsengine bundles MuJoCo as a third-party shared
# library, whose packaging through auditwheel, delocate and delvewheel has not been verified on every platform;
# robotics depends on it.
WHEEL_EXCLUDED_PLUGINS = _load_wheel_excluded_plugins()


def add_wheel_exclusions(build_args):
    """Return build_args with WHEEL_EXCLUDED_PLUGINS added to its --exclude list (build_helios.py keeps only the last --exclude)."""
    if '--plugins' in build_args or any(arg.startswith('--plugins=') for arg in build_args):
        # An explicit plug-in list is the caller's choice
        return list(build_args)
    args = []
    excluded = []
    i = 0
    while i < len(build_args):
        arg = build_args[i]
        if arg == '--exclude':
            i += 1
            while i < len(build_args) and not build_args[i].startswith('-'):
                excluded.extend(p for p in build_args[i].split(',') if p)
                i += 1
            continue
        if arg.startswith('--exclude='):
            excluded.extend(p for p in arg.split('=', 1)[1].split(',') if p)
        else:
            args.append(arg)
        i += 1
    for plugin in WHEEL_EXCLUDED_PLUGINS:
        if plugin not in excluded:
            excluded.append(plugin)
    return args + ['--exclude'] + excluded


def validate_library(lib_path):
    """
    Validate that library is a proper PyHelios library that can be loaded.
    
    Args:
        lib_path: Path to the library file
        
    Returns:
        bool: True if library is valid and loadable, False otherwise
    """
    try:
        # Check file exists and has reasonable size
        if not lib_path.exists():
            print(f"Library file does not exist: {lib_path}")
            return False
            
        file_size = lib_path.stat().st_size
        if file_size < 1024:  # Less than 1KB is suspicious
            print(f"Library file suspiciously small ({file_size} bytes): {lib_path}")
            return False
            
        # Try to load the library
        system = platform.system()
        if system == 'Windows':
            lib = ctypes.WinDLL(str(lib_path))
        else:
            lib = ctypes.CDLL(str(lib_path))

        # Basic library loading is sufficient validation - don't check internal symbols
        # which may not be consistently exported across all PyHelios plugins
        print(f"[OK] Library validated: {lib_path.name}")
        return True

    except OSError as e:
        print(f"[ERROR] Cannot load library {lib_path.name}: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Error validating library {lib_path.name}: {e}")
        return False

def find_windows_dll_dependencies(lib_path, project_root):
    """
    Find and collect all required DLL dependencies for Windows wheels.

    Args:
        lib_path: Path to the main library (libhelios.dll)
        project_root: Path to project root directory

    Returns:
        List of Path objects for all required DLLs
    """
    if platform.system() != 'Windows':
        return []

    print(f"\nScanning Windows DLL dependencies for {lib_path.name}...")

    dependencies = []

    # 1. OptiX DLL (if radiation plugin is built)
    # PyHelios CMake copies OptiX DLL to build/lib/ directory for wheel packaging
    build_lib_dir = project_root / 'pyhelios_build' / 'build' / 'lib'
    optix_dlls = ['optix.6.5.0.dll', 'optix.51.dll']  # Support both versions

    for optix_dll in optix_dlls:
        optix_path = build_lib_dir / optix_dll
        if optix_path.exists():
            dependencies.append(optix_path)
            print(f"[FOUND] OptiX dependency: {optix_dll}")
            break

    # 2. CUDA Runtime DLLs (from CI environment)
    # Check common CUDA installation paths
    cuda_paths = [
        'C:\\Program Files\\NVIDIA GPU Computing Toolkit\\CUDA',
        'C:\\Program Files (x86)\\NVIDIA GPU Computing Toolkit\\CUDA'
    ]

    cuda_dlls = ['cudart64_12.dll', 'cudart64_11.dll', 'cudart64_10.dll']  # Common versions
    for cuda_path in cuda_paths:
        cuda_root = Path(cuda_path)
        if cuda_root.exists():
            for version_dir in cuda_root.glob('v*'):
                bin_dir = version_dir / 'bin'
                if bin_dir.exists():
                    for cuda_dll in cuda_dlls:
                        cuda_dll_path = bin_dir / cuda_dll
                        if cuda_dll_path.exists():
                            dependencies.append(cuda_dll_path)
                            print(f"[FOUND] CUDA Runtime: {cuda_dll}")
                            break
                    break
            break

    # 3. Visual C++ Runtime (from Windows SDK/Visual Studio)
    vcruntime_dlls = ['vcruntime140.dll', 'msvcp140.dll', 'concrt140.dll']

    # Check system directories and Visual Studio installations
    system_paths = [
        'C:\\Windows\\System32',
        'C:\\Program Files (x86)\\Microsoft Visual Studio\\2019\\Enterprise\\VC\\Redist\\MSVC',
        'C:\\Program Files (x86)\\Microsoft Visual Studio\\2022\\Enterprise\\VC\\Redist\\MSVC',
        'C:\\Program Files\\Microsoft Visual Studio\\2019\\Enterprise\\VC\\Redist\\MSVC',
        'C:\\Program Files\\Microsoft Visual Studio\\2022\\Enterprise\\VC\\Redist\\MSVC'
    ]

    for vc_dll in vcruntime_dlls:
        found = False
        for base_path in system_paths:
            base_path = Path(base_path)
            if base_path.exists():
                # Check direct path and subdirectories
                for dll_path in [base_path / vc_dll] + list(base_path.rglob(vc_dll)):
                    if dll_path.exists() and dll_path.is_file():
                        dependencies.append(dll_path)
                        print(f"[FOUND] VC++ Runtime: {vc_dll}")
                        found = True
                        break
                if found:
                    break

    # 4. Additional OptiX dependencies if found in NVIDIA directories
    nvidia_paths = [
        'C:\\Program Files\\NVIDIA Corporation\\OptiX SDK 6.5.0\\bin64',
        'C:\\ProgramData\\NVIDIA Corporation\\OptiX\\cache'
    ]

    for nvidia_path in nvidia_paths:
        nvidia_path = Path(nvidia_path)
        if nvidia_path.exists():
            for optix_file in nvidia_path.glob('*.dll'):
                if 'optix' in optix_file.name.lower():
                    dependencies.append(optix_file)
                    print(f"[FOUND] Additional OptiX: {optix_file.name}")

    print(f"Found {len(dependencies)} Windows DLL dependencies")
    return dependencies

def copy_assets_for_packaging(project_root):
    """
    Organize Helios assets in pyhelios_build/build/assets_for_wheel for packaging in wheels.

    This keeps all generated files in pyhelios_build/ and out of the source tree.

    Args:
        project_root: Path to project root directory
    """
    print("\nOrganizing assets for packaging...")

    # Source directories
    build_dir = project_root / 'pyhelios_build' / 'build'
    helios_core = project_root / 'helios-core'

    # Destination: pyhelios_build/build/assets_for_wheel (keeps generated files out of source tree)
    dest_assets_dir = project_root / 'pyhelios_build' / 'build' / 'assets_for_wheel'
    dest_assets_dir.mkdir(parents=True, exist_ok=True)
    
    total_copied = 0
    
    # 1. Copy core lib/images directory from build
    core_images_src = build_dir / 'lib' / 'images'
    if core_images_src.exists():
        core_images_dest = dest_assets_dir / 'lib' / 'images'
        if core_images_dest.exists():
            shutil.rmtree(core_images_dest)
        shutil.copytree(core_images_src, core_images_dest)
        image_count = len(list(core_images_dest.glob('*')))
        print(f"[OK] Copied {image_count} core images to lib/images/")
        total_copied += image_count
    else:
        print(f"Warning: No core images found at {core_images_src}")
    
    # 2. Copy plugin assets from helios-core source
    if not helios_core.exists():
        print(f"Warning: helios-core directory not found at {helios_core}")
        return
    
    plugins_src_dir = helios_core / 'plugins'
    plugins_dest_dir = dest_assets_dir / 'plugins'
    
    if plugins_dest_dir.exists():
        shutil.rmtree(plugins_dest_dir)
    plugins_dest_dir.mkdir(parents=True, exist_ok=True)
    
    # Asset types to look for in each plugin
    asset_patterns = {
        'shaders': ['*.glsl', '*.vert', '*.frag', '*.geom', '*.comp'],
        'textures': ['*.png', '*.jpg', '*.jpeg', '*.tiff', '*.bmp'],
        'fonts': ['*.ttf', '*.otf', '*.woff', '*.woff2'],
        'leaves': ['*.xml', '*.obj', '*.ply'],
        'wood': ['*.xml', '*.obj', '*.ply'],
        'xml': ['*.xml'],
        'spectral_data': ['*.csv', '*.txt', '*.dat', '*.xml'],
        'data': ['*.csv', '*.txt', '*.dat', '*.json'],
        'ssolar_goa': ['*.txt'],
        'atmosphere_lut': ['*.bin'],
        'thermal_atmosphere_lut': ['*.bin'],
        'ozone_climatology': ['*.txt'],
        'camera_light_models': ['*.obj', '*.mtl']
    }

    # Plugin-specific asset directory mappings (actual directory names in helios-core)
    # Only include plugins that are integrated with PyHelios
    plugin_asset_dirs = {
        'weberpenntree': ['leaves', 'wood', 'xml'],
        'visualizer': ['textures', 'shaders', 'fonts'],
        'plantarchitecture': ['assets/textures', 'assets/obj'],
        # addSoilVisualization(SoilColorMode.TEXTURE) loads "plugins/soiltransport/assets/textures/dirt.jpg"
        'soiltransport': ['assets/textures'],
        'leafoptics': ['spectral_data'],
        'lidar': ['xml', 'data'],
        # SolarPosition opens its data tables by hardcoded relative path with the
        # "assets/" level dropped -- "plugins/solarposition/ssolar_goa/wehrli85.txt"
        # (spectral solar model), ".../atmosphere_lut/atmosphere_lut.bin" and
        # ".../thermal_atmosphere_lut/thermal_atmosphere_lut.bin" (sensor
        # atmosphere), ".../ozone_climatology/sbuv_total_ozone_climatology.txt" --
        # so each assets/<dir> source must be flattened to <dir> at the
        # destination (see flatten_asset_dirs below).
        # enablePragueSkyModel() loads the ~26 MB dataset from
        # "plugins/solarposition/lib/prague_sky_model", so that nested path is
        # preserved verbatim at the destination.
        'solarposition': ['assets/ssolar_goa', 'assets/atmosphere_lut', 'assets/thermal_atmosphere_lut',
                          'assets/ozone_climatology', 'lib/prague_sky_model'],
        # NOTE: canopygenerator is not integrated with PyHelios - assets not needed
    }

    # Source subdirectories that must NOT keep their full nested path at the
    # destination, because the C++ runtime looks them up without the prefix.
    flatten_asset_dirs = {
        'solarposition': {
            'assets/ssolar_goa': 'ssolar_goa',
            'assets/atmosphere_lut': 'atmosphere_lut',
            'assets/thermal_atmosphere_lut': 'thermal_atmosphere_lut',
            'assets/ozone_climatology': 'ozone_climatology',
        },
    }

    # Add radiation assets (Vulkan works on all platforms, OptiX on Windows/Linux)
    radiation_assets = []

    # Add spectral data if it exists
    if Path(plugins_src_dir / 'radiation' / 'spectral_data').exists():
        radiation_assets.append('spectral_data')

    # setCameraSpectralResponseFromLibrary() resolves
    # "plugins/radiation/camera_library/camera_library.xml" at runtime, so the directory must
    # ship even though nothing else references it at build time.
    if Path(plugins_src_dir / 'radiation' / 'camera_library').exists():
        radiation_assets.append('camera_library')

    # enableLightModelVisualization()/enableCameraModelVisualization() load
    # "plugins/radiation/camera_light_models/<model>.obj" (and its .mtl) at runtime.
    if Path(plugins_src_dir / 'radiation' / 'camera_light_models').exists():
        radiation_assets.append('camera_light_models')

    # Copy generated GPU backend files from build directory
    radiation_build_dir = build_dir / 'plugins' / 'radiation'
    if radiation_build_dir.exists():
        plugin_dest = dest_assets_dir / 'plugins' / 'radiation'
        plugin_dest.mkdir(parents=True, exist_ok=True)

        # Copy compiled SPIR-V shaders for Vulkan backend
        spv_files = list(radiation_build_dir.glob('*.spv'))
        if spv_files:
            spv_copied = 0
            for spv_file in spv_files:
                try:
                    shutil.copy2(spv_file, plugin_dest / spv_file.name)
                    print(f"[OK] Copied SPIR-V shader: {spv_file.name}")
                    spv_copied += 1
                except Exception as e:
                    print(f"[ERROR] Failed to copy SPIR-V shader {spv_file.name}: {e}")

            if spv_copied > 0:
                print(f"[OK] Successfully copied {spv_copied} SPIR-V shaders for radiation plugin")
                total_copied += spv_copied

        # Copy generated PTX files for OptiX 6.5 backend (Windows/Linux only)
        ptx_files = list(radiation_build_dir.glob('*.ptx'))
        if ptx_files:
            ptx_copied = 0
            for ptx_file in ptx_files:
                try:
                    shutil.copy2(ptx_file, plugin_dest / ptx_file.name)
                    print(f"[OK] Copied PTX file: {ptx_file.name}")
                    ptx_copied += 1
                except Exception as e:
                    print(f"[ERROR] Failed to copy PTX file {ptx_file.name}: {e}")

            if ptx_copied > 0:
                print(f"[OK] Successfully copied {ptx_copied} PTX files for radiation plugin")
                total_copied += ptx_copied

        # Copy generated OptiXIR files for OptiX 8 backend (Windows/Linux only)
        optixir_files = list(radiation_build_dir.glob('*.optixir'))
        if optixir_files:
            optixir_copied = 0
            for optixir_file in optixir_files:
                try:
                    shutil.copy2(optixir_file, plugin_dest / optixir_file.name)
                    print(f"[OK] Copied OptiXIR file: {optixir_file.name}")
                    optixir_copied += 1
                except Exception as e:
                    print(f"[ERROR] Failed to copy OptiXIR file {optixir_file.name}: {e}")

            if optixir_copied > 0:
                print(f"[OK] Successfully copied {optixir_copied} OptiXIR files for radiation plugin")
                total_copied += optixir_copied
    else:
        print(f"[WARNING] Radiation build directory not found: {radiation_build_dir}")

    if radiation_assets:
        plugin_asset_dirs['radiation'] = radiation_assets

    # Bundle Vulkan runtime libraries on macOS for wheel distribution
    # The Vulkan loader (libvulkan) is linked directly and delocate handles it,
    # but MoltenVK (the Metal-to-Vulkan translation layer) is loaded at runtime
    # via the ICD mechanism and must be bundled explicitly.
    if platform.system() == 'Darwin':
        vulkan_sdk = os.environ.get('VULKAN_SDK', '')
        if vulkan_sdk:
            vulkan_lib_dir = Path(vulkan_sdk) / 'lib'
            vulkan_icd_dir = Path(vulkan_sdk) / 'share' / 'vulkan' / 'icd.d'
            vulkan_dest = dest_assets_dir / 'vulkan'
            vulkan_dest.mkdir(parents=True, exist_ok=True)

            # Copy MoltenVK library
            moltenvk = vulkan_lib_dir / 'libMoltenVK.dylib'
            if moltenvk.exists():
                shutil.copy2(moltenvk, vulkan_dest / moltenvk.name)
                print(f"[OK] Bundled MoltenVK: {moltenvk.name}")
                total_copied += 1
            else:
                print(f"[WARNING] MoltenVK not found at {moltenvk}")

            # Copy and patch ICD JSON for Vulkan loader to find bundled MoltenVK
            icd_json = vulkan_icd_dir / 'MoltenVK_icd.json'
            if icd_json.exists():
                icd_dest = vulkan_dest / 'icd.d'
                icd_dest.mkdir(parents=True, exist_ok=True)

                # Read, patch library_path to point to bundled MoltenVK, and write
                import json
                with open(icd_json, 'r') as f:
                    icd_data = json.load(f)
                # Path relative from icd.d/ to parent vulkan/ dir where libMoltenVK.dylib lives
                icd_data['ICD']['library_path'] = '../libMoltenVK.dylib'
                with open(icd_dest / icd_json.name, 'w') as f:
                    json.dump(icd_data, f, indent=4)
                print(f"[OK] Bundled Vulkan ICD (patched): {icd_json.name}")
                total_copied += 1
            else:
                print(f"[WARNING] Vulkan ICD JSON not found at {icd_json}")

    # Process each plugin directory
    for plugin_dir in plugins_src_dir.iterdir():
        if not plugin_dir.is_dir():
            continue
            
        plugin_name = plugin_dir.name
        plugin_assets_copied = 0
        
        # Get asset directories for this plugin
        asset_dirs = plugin_asset_dirs.get(plugin_name, [])
        if not asset_dirs:
            continue
            
        plugin_dest = plugins_dest_dir / plugin_name
        plugin_dest.mkdir(exist_ok=True)
        
        # Copy assets from each specified directory
        for asset_dir_path in asset_dirs:
            asset_src = plugin_dir / asset_dir_path
            if not asset_src.exists():
                continue

            # Some plugins need a nested source path collapsed at the destination
            # so it matches the path the C++ runtime actually opens.
            flattened = flatten_asset_dirs.get(plugin_name, {}).get(asset_dir_path)
            if flattened:
                asset_dest = plugin_dest / flattened
            # For nested paths, preserve the directory structure
            elif '/' in asset_dir_path:
                # Create nested destination path to preserve structure
                asset_dest = plugin_dest / asset_dir_path
            else:
                # Use just the final directory name for flat directories
                asset_dir_name = asset_dir_path.split('/')[-1]
                asset_dest = plugin_dest / asset_dir_name

            # Ensure parent directories exist
            asset_dest.parent.mkdir(parents=True, exist_ok=True)

            if asset_dest.exists():
                shutil.rmtree(asset_dest)
            shutil.copytree(asset_src, asset_dest)
            
            # Count files copied
            files_copied = sum(1 for _ in asset_dest.rglob('*') if _.is_file())
            plugin_assets_copied += files_copied
        
        if plugin_assets_copied > 0:
            print(f"[OK] Copied {plugin_assets_copied} assets from {plugin_name} plugin")
            total_copied += plugin_assets_copied
    
    if total_copied > 0:
        print(f"[OK] Successfully copied {total_copied} total assets for packaging")
    else:
        print("Warning: No assets found to copy")

    # Note: Asset directories should NOT have __init__.py files as they are data directories,
    # not Python packages. setuptools handles them correctly via package_data configuration.

    print(f"[OK] Assets packaged in {dest_assets_dir}")

def build_and_prepare(build_args):
    """Build native libraries and organize assets for wheel packaging.

    All generated files remain in pyhelios_build/ - nothing is copied to source tree.
    """
    print("Building native libraries for wheel...")

    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    # Validate environment
    print(f"Script directory: {script_dir}")
    print(f"Project root: {project_root}")
    print(f"Platform: {platform.system()}")
    print(f"Python executable: {sys.executable}")
    
    # Check required files exist
    build_script = script_dir / 'build_helios.py'
    if not build_script.exists():
        print(f"ERROR: build_helios.py not found at {build_script}")
        sys.exit(1)
    
    helios_core = project_root / 'helios-core'
    if not helios_core.exists():
        print(f"ERROR: helios-core submodule not found at {helios_core}")
        print("Available directories:")
        for item in project_root.iterdir():
            if item.is_dir():
                print(f"  {item.name}/")
        sys.exit(1)
    
    # Build native libraries
    # A wheel links (and delocate bundles) its own OpenMP runtime instead of relying on one recorded on the build machine
    build_cmd = [sys.executable, str(build_script)] + build_args + ['--cmake-args=-DPYHELIOS_SHARE_OPENMP_RUNTIME=OFF']
    print(f"Running build command: {' '.join(build_cmd)}")
    
    try:
        result = subprocess.run(build_cmd, check=True, capture_output=True, text=True, cwd=project_root)
        print("Native libraries built successfully")
        if result.stdout:
            print("Build stdout:", result.stdout[-500:])  # Last 500 chars
    except subprocess.CalledProcessError as e:
        print(f"Build failed: {e}")
        print(f"Return code: {e.returncode}")
        if e.stdout:
            print(f"Build stdout: {e.stdout}")
        if e.stderr:
            print(f"Build stderr: {e.stderr}")
        sys.exit(1)
    
    # Validate built libraries exist (but don't copy them to source tree)
    build_lib_dir = project_root / 'pyhelios_build' / 'build' / 'lib'

    if not build_lib_dir.exists():
        print(f"ERROR: Build directory {build_lib_dir} does not exist")
        sys.exit(1)

    # Platform-specific library extensions
    system = platform.system()
    if system == 'Windows':
        patterns = ['*.dll']
    elif system == 'Darwin':  # macOS
        patterns = ['*.dylib']
    else:  # Linux and others
        patterns = ['*.so', '*.so.*']

    # Find and validate libraries (they stay in pyhelios_build/build/lib/)
    found_libraries = []
    for pattern in patterns:
        for lib_file in build_lib_dir.glob(pattern):
            found_libraries.append(lib_file)

    if not found_libraries:
        print(f"ERROR: No libraries found matching patterns {patterns} in {build_lib_dir}")
        print("Available files in build directory:")
        try:
            for item in build_lib_dir.iterdir():
                print(f"  - {item.name}")
        except:
            print("  (cannot list directory contents)")
        sys.exit(1)

    # Validate libraries (but keep them in build directory)
    validated_count = 0
    failed_count = 0

    for lib_file in found_libraries:
        print(f"\nValidating library: {lib_file.name}")

        # Validate library
        if not validate_library(lib_file):
            print(f"[WARNING] Invalid library: {lib_file.name}")
            failed_count += 1
            continue

        validated_count += 1

    # Summary
    print(f"\n=== Library Validation Summary ===")
    print(f"Found: {len(found_libraries)} libraries in {build_lib_dir}")
    print(f"Validated: {validated_count} libraries")
    print(f"Failed: {failed_count} libraries")

    if validated_count == 0:
        print("ERROR: No valid libraries were found!")
        sys.exit(1)
    elif failed_count > 0:
        print(f"WARNING: {failed_count} libraries could not be validated")

    print(f"[OK] Libraries remain in build directory for wheel packaging: {build_lib_dir}")

    # Note: Windows DLL dependencies will be handled by setup.py during wheel packaging
    # No need to copy them to source tree

    # Copy assets for packaging
    copy_assets_for_packaging(project_root)

def main():
    """Main entry point."""
    if len(sys.argv) < 2 or '--help' in sys.argv or '-h' in sys.argv:
        print("prepare_wheel.py - Build PyHelios native libraries and prepare for wheel packaging")
        print()
        print("Usage: python prepare_wheel.py <build_args...>")
        print("Examples:")
        print("  python prepare_wheel.py --buildmode release --nogpu --verbose")
        print("  python prepare_wheel.py --plugins weberpenntree,visualizer")
        print("  python prepare_wheel.py --exclude radiation --buildmode debug")
        print()
        print("This script:")
        print("  1. Calls build_scripts/build_helios.py with the provided arguments")
        print("  2. Validates built libraries in pyhelios_build/build/lib/")
        print("  3. Organizes assets in pyhelios_build/build/assets_for_wheel/")
        print("  4. ALL files remain in pyhelios_build/ (NOT copied to source tree)")
        print("  5. setup.py copies files from pyhelios_build/ during wheel creation")
        print()
        print("Common build arguments:")
        print("  --buildmode {debug,release,relwithdebinfo}  CMake build type")
        print("  --nogpu                                     Exclude GPU plugins")
        print("  --novis                                     Exclude visualization plugins")
        print("  --plugins <plugin1,plugin2,...>            Specific plugins to build")
        print("  --exclude <plugin1,plugin2,...>            Plugins to exclude")
        print("  --clean                                     Clean build artifacts first")
        print("  --verbose                                   Verbose output")
        print()
        print("For complete build argument options, run:")
        print("  python build_scripts/build_helios.py --help")
        print()
        print("For list of integrated plugins, run:")
        print("  python build_scripts/build_helios.py --list-plugins")
        print("For list of all helios-core plugins, run:")
        print("  python build_scripts/build_helios.py --list-all-plugins")
        sys.exit(0 if '--help' in sys.argv or '-h' in sys.argv else 1)
    
    build_args = add_wheel_exclusions(sys.argv[1:])
    build_and_prepare(build_args)

if __name__ == '__main__':
    main()