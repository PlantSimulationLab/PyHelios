"""
Plugin metadata and dependency information for PyHelios.

This module defines metadata for all available Helios plugins including
dependencies, platform support, and hardware requirements.
"""

import platform
from typing import Dict, List, Optional, Set
from dataclasses import dataclass


@dataclass
class PluginMetadata:
    """Metadata for a Helios plugin."""
    name: str
    description: str
    system_dependencies: List[str]
    plugin_dependencies: List[str]
    platforms: List[str]
    gpu_required: bool
    optional: bool
    test_symbols: List[str]  # Functions to test for plugin availability
    in_wheels: bool = True  # False for a plugin built by default but left out of the PyPI wheels


# Comprehensive metadata for all available Helios plugins
PLUGIN_METADATA: Dict[str, PluginMetadata] = {
    "weberpenntree": PluginMetadata(
        name="weberpenntree",
        description="Procedural tree generation using Weber-Penn algorithms",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=False,
        test_symbols=["buildTree", "setTreeParameters"]
    ),
    
    "radiation": PluginMetadata(
        name="radiation",
        description="GPU-accelerated ray tracing and radiation modeling with runtime backend auto-detection (OptiX 8/6, Vulkan)",
        system_dependencies=["vulkan"],  # Vulkan loader (macOS/Linux only; bundled on Windows); CUDA/OptiX optional for NVIDIA
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],  # Vulkan backend supports all platforms
        gpu_required=True,
        optional=True,
        test_symbols=["createRadiationModel", "runRadiationModel"]
    ),
    
    "visualizer": PluginMetadata(
        name="visualizer",
        description="OpenGL-based 3D visualization and rendering",
        system_dependencies=["opengl"],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["validateTextureFile", "_ZN10Visualizer10initializeEjjibb"]
    ),
    
    "lidar": PluginMetadata(
        name="lidar",
        description="LiDAR simulation and point cloud processing with synthetic scanning, triangulation, and leaf area calculations",
        system_dependencies=[],  # GPU optional, not required
        plugin_dependencies=[],  # CollisionDetection dependency handled at C++ level, not exposed in Python API
        platforms=["windows", "linux", "macos"],
        gpu_required=False,  # GPU is optional via enableGPUAcceleration()
        optional=True,
        test_symbols=["createLiDARcloud", "destroyLiDARcloud", "addLiDARScan", "addLiDARHitPoint"]
    ),
    
    "energybalance": PluginMetadata(
        name="energybalance",
        description="Plant energy balance calculations and thermal modeling with optional GPU acceleration",
        system_dependencies=[],  # CUDA is optional - uses three-tier execution: GPU (CUDA), OpenMP (parallel CPU), or serial CPU
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],  # Now supports all platforms with CPU fallback
        gpu_required=False,  # GPU acceleration is optional
        optional=True,
        test_symbols=["createEnergyBalanceModel", "runEnergyBalance"]
    ),
    
    "photosynthesis": PluginMetadata(
        name="photosynthesis",
        description="Photosynthesis modeling and carbon assimilation",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["runPhotosynthesisModel", "setPhotosynthesisParameters"]
    ),
    
    "leafoptics": PluginMetadata(
        name="leafoptics",
        description="Leaf optical properties modeling using PROSPECT model",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createLeafOptics", "destroyLeafOptics"]
    ),
    
    "stomatalconductance": PluginMetadata(
        name="stomatalconductance",
        description="Stomatal conductance modeling and gas exchange",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createStomatalConductanceModel", "runStomatalConductanceModel"]
    ),
    
    "boundarylayerconductance": PluginMetadata(
        name="boundarylayerconductance",
        description="Boundary layer conductance modeling for heat and mass transfer",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createBoundaryLayerConductanceModel", "runBoundaryLayerModel", "setBoundaryLayerModel"]
    ),

    "planthydraulics": PluginMetadata(
        name="planthydraulics",
        description="Plant hydraulics modeling of soil, root, stem and leaf water potentials",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createPlantHydraulicsModel", "runPlantHydraulicsModel"]
    ),

    "soiltransport": PluginMetadata(
        name="soiltransport",
        description="Variably saturated soil water transport (Richards equation) with root water uptake and optional GPU acceleration",
        system_dependencies=[],  # CUDA is optional - the full 3D solver falls back to OpenMP on the CPU
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createSoilTransportModel", "runSoilTransportModel"]
    ),
    
    "physicsengine": PluginMetadata(
        name="physicsengine",
        description="MuJoCo-based simulation of rigid and articulated bodies, including plants as articulations, in many parallel instances",
        system_dependencies=[],  # MuJoCo 3.16.0 is downloaded and built by CMake unless mujoco_DIR points at an installed copy
        plugin_dependencies=[],  # plant support is compiled when plantarchitecture is also in the build
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createPhysicsEngine", "destroyPhysicsEngine"],
        in_wheels=False  # MuJoCo packaging in wheels is not yet verified on every platform
    ),

    "robotics": PluginMetadata(
        name="robotics",
        description="Robot arms, end effectors and parallel robot simulations on the physics engine, with the fruit harvest reinforcement learning task",
        system_dependencies=[],
        plugin_dependencies=["physicsengine", "plantarchitecture"],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createFruitHarvestTask", "fruitHarvestTaskTreeHasReachableFruit"],
        in_wheels=False  # MuJoCo packaging in wheels is not yet verified on every platform
    ),

    "plantarchitecture": PluginMetadata(
        name="plantarchitecture",
        description="Advanced plant structure and architecture modeling with procedural plant library",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createPlantArchitecture", "loadPlantModelFromLibrary", "buildPlantInstanceFromLibrary"]
    ),
    
    "simplecanopy": PluginMetadata(
        name="simplecanopy",
        description="Per-plant absorbed radiation, sunlit/shaded leaf fractions and leaf exchange from crown envelopes and path-length distributions",
        system_dependencies=[],
        plugin_dependencies=["plantarchitecture", "boundarylayerconductance"],  # collisiondetection is linked at the C++ level
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createSimpleCanopyModel", "simpleCanopyRun"]
    ),

    "solarposition": PluginMetadata(
        name="solarposition",
        description="Solar position calculations and sun angle modeling",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createSolarPosition", "getSunElevation", "getSolarFlux"]
    ),

    "parameteroptimization": PluginMetadata(
        name="parameteroptimization",
        description="Parameter optimization for model calibration with genetic algorithm, Bayesian optimization, CMA-ES, Adam, and derivative-free local search",
        system_dependencies=[],
        plugin_dependencies=[],
        platforms=["windows", "linux", "macos"],
        gpu_required=False,
        optional=True,
        test_symbols=["createParameterOptimization", "runParameterOptimization"]
    ),

}


def get_plugin_metadata(plugin_name: str) -> Optional[PluginMetadata]:
    """Get metadata for a specific plugin."""
    return PLUGIN_METADATA.get(plugin_name)


def get_all_plugin_names() -> List[str]:
    """Get list of all available plugin names."""
    return list(PLUGIN_METADATA.keys())




def get_platform_compatible_plugins() -> List[str]:
    """Get plugins compatible with the current platform."""
    current_platform = platform.system().lower()
    platform_map = {
        "windows": "windows",
        "linux": "linux", 
        "darwin": "macos"
    }
    
    mapped_platform = platform_map.get(current_platform, current_platform)
    
    compatible_plugins = []
    for name, metadata in PLUGIN_METADATA.items():
        if mapped_platform in metadata.platforms:
            compatible_plugins.append(name)
    
    return compatible_plugins


def get_wheel_plugins() -> List[str]:
    """Get the plugins a PyPI wheel for the current platform ships."""
    return [name for name in get_platform_compatible_plugins() if PLUGIN_METADATA[name].in_wheels]


def get_wheel_excluded_plugins() -> List[str]:
    """Get the plugins built by default but left out of the PyPI wheels."""
    return [name for name, metadata in PLUGIN_METADATA.items() if not metadata.in_wheels]


def get_gpu_dependent_plugins() -> List[str]:
    """Get plugins that require GPU support."""
    return [name for name, metadata in PLUGIN_METADATA.items() if metadata.gpu_required]


def get_core_plugins() -> List[str]:
    """Get core plugins that are typically always included."""
    return [name for name, metadata in PLUGIN_METADATA.items() if not metadata.optional]