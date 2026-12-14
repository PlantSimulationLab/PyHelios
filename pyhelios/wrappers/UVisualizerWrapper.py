"""
Ctypes wrapper for Visualizer C++ bindings.

This module provides low-level ctypes bindings to interface with 
the native Helios Visualizer plugin via the C++ wrapper layer.
"""

import ctypes
import sys
from typing import List, Optional, Tuple

import numpy as np

from ..plugins import helios_lib
from ..exceptions import check_helios_error

# Define the UVisualizer struct
class UVisualizer(ctypes.Structure):
    pass

# Import UContext from main wrapper to avoid type conflicts
from .UContextWrapper import UContext

# Try to set up Visualizer function prototypes
try:
    # Visualizer creation and destruction
    helios_lib.createVisualizer.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_bool]
    helios_lib.createVisualizer.restype = ctypes.POINTER(UVisualizer)
    
    # Add errcheck to automatically handle errors and nulls
    def _check_visualizer_creation(result, func, args):
        if _ERROR_MANAGEMENT_AVAILABLE:
            check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)
        if not result:
            raise RuntimeError(
                "Failed to create Visualizer. This may indicate:\n"
                "1. OpenGL/graphics initialization problems in headless environments\n"
                "2. Missing graphics drivers or display support\n" 
                "3. Insufficient system resources for graphics context creation\n"
                "4. XQuartz or display server configuration issues on macOS/Linux"
            )
        return result
    
    helios_lib.createVisualizer.errcheck = _check_visualizer_creation

    helios_lib.createVisualizerWithAntialiasing.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_bool]
    helios_lib.createVisualizerWithAntialiasing.restype = ctypes.POINTER(UVisualizer)
    helios_lib.createVisualizerWithAntialiasing.errcheck = _check_visualizer_creation

    helios_lib.destroyVisualizer.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.destroyVisualizer.restype = None

    # Context geometry building
    helios_lib.buildContextGeometry.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(UContext)]
    helios_lib.buildContextGeometry.restype = None

    helios_lib.buildContextGeometryUUIDs.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(UContext), ctypes.POINTER(ctypes.c_uint32), ctypes.c_size_t]
    helios_lib.buildContextGeometryUUIDs.restype = None

    # Visualization functions
    helios_lib.plotInteractive.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.plotInteractive.restype = None

    helios_lib.plotUpdate.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.plotUpdate.restype = None

    helios_lib.printWindow.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p]
    helios_lib.printWindow.restype = None

    helios_lib.closeWindow.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.closeWindow.restype = None

    # Camera control
    helios_lib.setCameraPosition.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float)]
    helios_lib.setCameraPosition.restype = None

    helios_lib.setCameraPositionSpherical.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float)]
    helios_lib.setCameraPositionSpherical.restype = None

    # Scene configuration
    helios_lib.setBackgroundColor.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
    helios_lib.setBackgroundColor.restype = None

    helios_lib.setLightDirection.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
    helios_lib.setLightDirection.restype = None

    helios_lib.setLightingModel.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_uint32]
    helios_lib.setLightingModel.restype = None

    # Primitive coloring functions
    helios_lib.colorContextPrimitivesByData.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p]
    helios_lib.colorContextPrimitivesByData.restype = None
    
    helios_lib.colorContextPrimitivesByDataUUIDs.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32]
    helios_lib.colorContextPrimitivesByDataUUIDs.restype = None

    # Camera Control Functions
    helios_lib.setCameraFieldOfView.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_float]
    helios_lib.setCameraFieldOfView.restype = None

    helios_lib.getCameraPosition.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float)]
    helios_lib.getCameraPosition.restype = None

    helios_lib.getBackgroundColor.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
    helios_lib.getBackgroundColor.restype = None

    # Lighting Control Functions
    helios_lib.setLightIntensityFactor.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_float]
    helios_lib.setLightIntensityFactor.restype = None

    # Window and Display Functions
    helios_lib.getWindowSize.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint)]
    helios_lib.getWindowSize.restype = None

    helios_lib.getFramebufferSize.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint)]
    helios_lib.getFramebufferSize.restype = None

    helios_lib.printWindowDefault.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.printWindowDefault.restype = None

    helios_lib.displayImageFromPixels.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_ubyte), ctypes.c_uint, ctypes.c_uint]
    helios_lib.displayImageFromPixels.restype = None

    helios_lib.displayImageFromFile.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p]
    helios_lib.displayImageFromFile.restype = None

    # Annotation overlay viewers and exact-color mode (helios-core 1.3.82)
    helios_lib.displayImageWithBoundingBoxes.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
        ctypes.c_float, ctypes.c_uint,
    ]
    helios_lib.displayImageWithBoundingBoxes.restype = None

    helios_lib.displayImageWithSegmentationMasks.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.c_char_p,
        ctypes.c_float, ctypes.c_float, ctypes.c_uint, ctypes.c_bool,
    ]
    helios_lib.displayImageWithSegmentationMasks.restype = None

    helios_lib.enableExactColorMode.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.enableExactColorMode.restype = None

    helios_lib.disableExactColorMode.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.disableExactColorMode.restype = None

    helios_lib.getTextboxSize.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.c_uint, ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
    ]
    helios_lib.getTextboxSize.restype = None

    # Rendering pipeline / material controls (helios-core 1.3.83)
    for _fn in ("enableLinearPipeline", "disableLinearPipeline",
                "enableSmoothShading", "disableSmoothShading"):
        getattr(helios_lib, _fn).argtypes = [ctypes.POINTER(UVisualizer)]
        getattr(helios_lib, _fn).restype = None

    for _fn in ("isLinearPipelineEnabled", "isSmoothShadingEnabled",
                "isHeadlessMultisamplingActive"):
        getattr(helios_lib, _fn).argtypes = [ctypes.POINTER(UVisualizer)]
        getattr(helios_lib, _fn).restype = ctypes.c_bool

    helios_lib.setExposure.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_float]
    helios_lib.setExposure.restype = None

    helios_lib.getExposure.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.getExposure.restype = ctypes.c_float

    helios_lib.setPhongMaterial.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ]
    helios_lib.setPhongMaterial.restype = None

    helios_lib.getPhongMaterial.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
    ]
    helios_lib.getPhongMaterial.restype = None

    helios_lib.setAmbientColors.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
    ]
    helios_lib.setAmbientColors.restype = None

    for _fn in ("getAmbientSkyColor", "getAmbientGroundColor"):
        getattr(helios_lib, _fn).argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
        getattr(helios_lib, _fn).restype = None

    # Window Data Access Functions
    helios_lib.getWindowPixelsRGB.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint)]
    helios_lib.getWindowPixelsRGB.restype = None

    helios_lib.getWindowPixelsRGB_sized.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint)]
    helios_lib.getWindowPixelsRGB_sized.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.getDepthMap.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.POINTER(ctypes.c_float)), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint)]
    helios_lib.getDepthMap.restype = None

    helios_lib.plotDepthMap.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.plotDepthMap.restype = None

    # Geometry Management Functions
    helios_lib.clearGeometry.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.clearGeometry.restype = None

    helios_lib.clearContextGeometry.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.clearContextGeometry.restype = None

    helios_lib.deleteGeometry.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_uint]
    helios_lib.deleteGeometry.restype = None

    helios_lib.updateContextPrimitiveColors.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.updateContextPrimitiveColors.restype = None

    # Coordinate Axes and Grid Functions
    helios_lib.addCoordinateAxes.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.addCoordinateAxes.restype = None

    helios_lib.addCoordinateAxesCustom.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.c_char_p]
    helios_lib.addCoordinateAxesCustom.restype = None

    helios_lib.disableCoordinateAxes.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.disableCoordinateAxes.restype = None

    helios_lib.addGridWireFrame.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int)]
    helios_lib.addGridWireFrame.restype = None

    # Colorbar Control Functions
    helios_lib.enableColorbar.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.enableColorbar.restype = None

    helios_lib.disableColorbar.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.disableColorbar.restype = None

    helios_lib.setColorbarPosition.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
    helios_lib.setColorbarPosition.restype = None

    helios_lib.setColorbarSize.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
    helios_lib.setColorbarSize.restype = None

    helios_lib.setColorbarRange.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_float, ctypes.c_float]
    helios_lib.setColorbarRange.restype = None

    helios_lib.setColorbarTicks.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.c_uint]
    helios_lib.setColorbarTicks.restype = None

    helios_lib.setColorbarTitle.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p]
    helios_lib.setColorbarTitle.restype = None

    helios_lib.setColorbarFontColor.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
    helios_lib.setColorbarFontColor.restype = None

    helios_lib.setColorbarFontSize.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_uint]
    helios_lib.setColorbarFontSize.restype = None

    # Colormap Functions
    helios_lib.setColormap.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_uint]
    helios_lib.setColormap.restype = None

    helios_lib.setCustomColormap.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.c_uint]
    helios_lib.setCustomColormap.restype = None

    # Object/Primitive Coloring Functions
    helios_lib.colorContextPrimitivesByObjectData.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p]
    helios_lib.colorContextPrimitivesByObjectData.restype = None

    helios_lib.colorContextPrimitivesByObjectDataIDs.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint), ctypes.c_uint]
    helios_lib.colorContextPrimitivesByObjectDataIDs.restype = None

    helios_lib.colorContextPrimitivesRandomly.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint), ctypes.c_uint]
    helios_lib.colorContextPrimitivesRandomly.restype = None

    helios_lib.colorContextObjectsRandomly.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint), ctypes.c_uint]
    helios_lib.colorContextObjectsRandomly.restype = None

    helios_lib.clearColor.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.clearColor.restype = None

    # Watermark Control Functions
    helios_lib.hideWatermark.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.hideWatermark.restype = None

    helios_lib.showWatermark.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.showWatermark.restype = None

    helios_lib.updateWatermark.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.updateWatermark.restype = None

    # Performance and Utility Functions
    helios_lib.enableMessages.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.enableMessages.restype = None

    helios_lib.disableMessages.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.disableMessages.restype = None

    helios_lib.plotOnce.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_bool]
    helios_lib.plotOnce.restype = None

    helios_lib.plotUpdateWithVisibility.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_bool]
    helios_lib.plotUpdateWithVisibility.restype = None

    # v1.3.53 Background Control Functions
    helios_lib.setBackgroundTransparent.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.setBackgroundTransparent.restype = None

    helios_lib.setBackgroundImage.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p]
    helios_lib.setBackgroundImage.restype = None

    helios_lib.setBackgroundSkyTexture.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.c_uint]
    helios_lib.setBackgroundSkyTexture.restype = None

    # v1.3.53 Navigation Gizmo Functions
    helios_lib.hideNavigationGizmo.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.hideNavigationGizmo.restype = None

    helios_lib.showNavigationGizmo.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.showNavigationGizmo.restype = None

    # v1.3.53 Geometry Vertex Manipulation Functions
    helios_lib.getGeometryVertices.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_size_t, ctypes.POINTER(ctypes.POINTER(ctypes.c_float)), ctypes.POINTER(ctypes.c_size_t)]
    helios_lib.getGeometryVertices.restype = None

    helios_lib.setGeometryVertices.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_size_t, ctypes.POINTER(ctypes.c_float), ctypes.c_size_t]
    helios_lib.setGeometryVertices.restype = None

    # v1.3.53 Enhanced printWindow with format support
    helios_lib.printWindowWithFormat.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.c_char_p]
    helios_lib.printWindowWithFormat.restype = None

    # v1.3.54 Point Culling and LOD Functions
    helios_lib.setPointCullingEnabled.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_bool]
    helios_lib.setPointCullingEnabled.restype = None

    helios_lib.setPointCullingThreshold.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_size_t]
    helios_lib.setPointCullingThreshold.restype = None

    helios_lib.setPointMaxRenderDistance.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_float]
    helios_lib.setPointMaxRenderDistance.restype = None

    helios_lib.setPointLODFactor.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_float]
    helios_lib.setPointLODFactor.restype = None

    helios_lib.getPointRenderingMetrics.argtypes = [
        ctypes.POINTER(UVisualizer),
        ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(ctypes.c_float)
    ]
    helios_lib.getPointRenderingMetrics.restype = None

    # Error management functions availability check
    try:
        helios_lib.getLastErrorCode.restype = ctypes.c_int
        helios_lib.getLastErrorMessage.restype = ctypes.c_char_p
        # Must name the symbol the library actually exports and that
        # _check_for_helios_error() calls below. Probing a name that does not exist
        # raises AttributeError here and silently disables error checking for every
        # visualizer call, turning C++ failures into zero-valued results.
        helios_lib.clearError.restype = None
        _ERROR_MANAGEMENT_AVAILABLE = True
    except AttributeError:
        _ERROR_MANAGEMENT_AVAILABLE = False

    _VISUALIZER_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _VISUALIZER_FUNCTIONS_AVAILABLE = False
    _ERROR_MANAGEMENT_AVAILABLE = False

# Annotation and depth image functions (helios-core 1.3.91). Registered separately so a library
# built before they existed keeps the rest of the visualizer instead of falling back to mock mode.
try:
    helios_lib.visualizerGetDepthImage.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint),
    ]
    helios_lib.visualizerGetDepthImage.restype = ctypes.POINTER(ctypes.c_float)

    helios_lib.visualizerGetPixelUUIDs.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint),
    ]
    helios_lib.visualizerGetPixelUUIDs.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.visualizerWriteImageBoundingBoxes.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_char_p), ctypes.c_size_t, ctypes.POINTER(ctypes.c_uint),
        ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_bool,
    ]
    helios_lib.visualizerWriteImageBoundingBoxes.restype = None

    helios_lib.visualizerWriteImageSegmentationMasks.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_char_p), ctypes.c_size_t, ctypes.POINTER(ctypes.c_uint),
        ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_char_p), ctypes.c_size_t, ctypes.c_bool, ctypes.c_bool,
    ]
    helios_lib.visualizerWriteImageSegmentationMasks.restype = None

    for _fn in ("visualizerWriteDepthImageData", "visualizerWriteDepthImageDataEXR"):
        getattr(helios_lib, _fn).argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p]
        getattr(helios_lib, _fn).restype = None

    helios_lib.visualizerWriteNormDepthImage.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_char_p, ctypes.c_float]
    helios_lib.visualizerWriteNormDepthImage.restype = None

    _ANNOTATION_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _ANNOTATION_FUNCTIONS_AVAILABLE = False

# Camera up direction and principal point (helios-core 1.3.96). Registered separately so a library
# built before they existed keeps the rest of the visualizer.
_CAMERA_1396_FUNCTIONS_AVAILABLE = False
try:
    helios_lib.visualizerSetCameraUpDirection.argtypes = [ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.c_float)]
    helios_lib.visualizerSetCameraUpDirection.restype = None
    helios_lib.visualizerClearCameraUpDirection.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.visualizerClearCameraUpDirection.restype = None
    helios_lib.visualizerSetCameraPrincipalPoint.argtypes = [ctypes.POINTER(UVisualizer), ctypes.c_float, ctypes.c_float]
    helios_lib.visualizerSetCameraPrincipalPoint.restype = None
    _CAMERA_1396_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _CAMERA_1396_FUNCTIONS_AVAILABLE = False

# Rectangle and combined annotation read-back (helios-core 1.3.97). Registered separately so a
# library built before they existed keeps the rest of the visualizer.
_ANNOTATION_1397_FUNCTIONS_AVAILABLE = False
try:
    helios_lib.visualizerGetPixelUUIDsRegion.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_uint),
    ]
    helios_lib.visualizerGetPixelUUIDsRegion.restype = ctypes.POINTER(ctypes.c_uint)

    helios_lib.visualizerGetDepthImageRegion.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_uint),
    ]
    helios_lib.visualizerGetDepthImageRegion.restype = ctypes.POINTER(ctypes.c_float)

    helios_lib.visualizerGetPixelUUIDsAndDepth.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.POINTER(ctypes.POINTER(ctypes.c_uint)), ctypes.POINTER(ctypes.POINTER(ctypes.c_float)),
        ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint),
    ]
    helios_lib.visualizerGetPixelUUIDsAndDepth.restype = None

    helios_lib.visualizerGetPixelUUIDsAndDepthRegion.argtypes = [
        ctypes.POINTER(UVisualizer), ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(ctypes.POINTER(ctypes.c_uint)), ctypes.POINTER(ctypes.POINTER(ctypes.c_float)), ctypes.POINTER(ctypes.c_uint),
    ]
    helios_lib.visualizerGetPixelUUIDsAndDepthRegion.restype = None
    _ANNOTATION_1397_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _ANNOTATION_1397_FUNCTIONS_AVAILABLE = False

# Normal and bump map shading (helios-core 1.3.97). Registered separately so a library built
# before they existed keeps the rest of the visualizer.
_NORMAL_MAP_FUNCTIONS_AVAILABLE = False
try:
    for _fn in ("visualizerEnableNormalMaps", "visualizerDisableNormalMaps"):
        getattr(helios_lib, _fn).argtypes = [ctypes.POINTER(UVisualizer)]
        getattr(helios_lib, _fn).restype = None
    helios_lib.visualizerAreNormalMapsEnabled.argtypes = [ctypes.POINTER(UVisualizer)]
    helios_lib.visualizerAreNormalMapsEnabled.restype = ctypes.c_bool
    _NORMAL_MAP_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _NORMAL_MAP_FUNCTIONS_AVAILABLE = False

# Light color, light sources, depth pre-pass, geometry preparation and path tracing (helios-core
# 1.3.101). Registered separately so a library built before they existed keeps the rest of the visualizer.
_VISUALIZER_13101_FUNCTIONS_AVAILABLE = False
try:
    _V = ctypes.POINTER(UVisualizer)
    _F = ctypes.POINTER(ctypes.c_float)
    _U = ctypes.c_uint

    def _proto(name, argtypes, restype=None):
        function = getattr(helios_lib, name)
        function.argtypes = argtypes
        function.restype = restype

    _proto("visualizerGetLightDirection", [_V, _F])
    _proto("visualizerSetLightColor", [_V, _F])
    _proto("visualizerGetLightColor", [_V, _F])

    _proto("visualizerAddSphereLightSource", [_V, _F, ctypes.c_float], _U)
    _proto("visualizerAddRectangleLightSource", [_V, _F, _F, _F], _U)
    _proto("visualizerAddDiskLightSource", [_V, _F, ctypes.c_float, _F], _U)
    _proto("visualizerDeleteLightSource", [_V, _U])
    _proto("visualizerDoesLightSourceExist", [_V, _U], ctypes.c_bool)
    _proto("visualizerGetAllLightSourceIDs", [_V, ctypes.POINTER(_U)], ctypes.POINTER(_U))
    _proto("visualizerGetLightSourceType", [_V, _U], ctypes.c_int)
    for _name in ("Position", "Rotation", "Size", "Color"):
        _proto(f"visualizerSetLightSource{_name}", [_V, _U, _F])
        _proto(f"visualizerGetLightSource{_name}", [_V, _U, _F])
    for _name in ("Radius", "Intensity"):
        _proto(f"visualizerSetLightSource{_name}", [_V, _U, ctypes.c_float])
        _proto(f"visualizerGetLightSource{_name}", [_V, _U], ctypes.c_float)
    for _name in ("visualizerEnableLightSource", "visualizerDisableLightSource",
                  "visualizerEnableLightSourceShadows", "visualizerDisableLightSourceShadows"):
        _proto(_name, [_V, _U])
    _proto("visualizerIsLightSourceEnabled", [_V, _U], ctypes.c_bool)
    _proto("visualizerIsLightSourceShadowEnabled", [_V, _U], ctypes.c_bool)
    _proto("visualizerSetLightSourceShadowResolution", [_V, _U])
    _proto("visualizerGetLightSourceShadowResolution", [_V], _U)

    _proto("visualizerEnableDepthPrepass", [_V])
    _proto("visualizerDisableDepthPrepass", [_V])
    _proto("visualizerIsDepthPrepassEnabled", [_V], ctypes.c_bool)

    _proto("visualizerPrepareContextGeometry", [_V])
    _proto("visualizerMakeContextCurrent", [_V])

    _proto("visualizerSetPathTraceSkyUniform", [_V, _F, ctypes.c_float])
    _proto("visualizerSetPathTraceSkyNishita", [
        _V, ctypes.c_float, ctypes.c_float, ctypes.c_bool, ctypes.c_float, ctypes.c_float, ctypes.c_float,
        ctypes.c_float, ctypes.c_float, _F, ctypes.c_bool,
    ])
    _proto("visualizerSetPathTraceSkyNishitaDefault", [_V])
    _proto("visualizerSetPathTraceSun", [_V, _F, ctypes.c_float, ctypes.c_float])
    _proto("visualizerDisablePathTraceSun", [_V])
    _proto("visualizerRenderPathTraced", [
        _V, ctypes.c_char_p, _U, _U, ctypes.c_float, _U, ctypes.c_int, ctypes.c_bool, ctypes.c_int, ctypes.c_int,
        ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_bool, ctypes.c_bool, ctypes.c_bool,
    ])
    _proto("visualizerGetLastPathTraceDevice", [_V], ctypes.c_char_p)

    _VISUALIZER_13101_FUNCTIONS_AVAILABLE = True
except AttributeError:
    _VISUALIZER_13101_FUNCTIONS_AVAILABLE = False

def _check_for_helios_error():
    """Check for and raise Helios errors if error management is available."""
    if _ERROR_MANAGEMENT_AVAILABLE:
        check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)


# GLFW init hint values (GLFW 3.3, plugins/visualizer/lib/glfw-3.3.2/include/GLFW/glfw3.h)
_GLFW_COCOA_CHDIR_RESOURCES = 0x00051001
_GLFW_FALSE = 0


def _suppress_glfw_cocoa_chdir():
    """Stop GLFW from changing the process working directory during glfwInit() on macOS.

    GLFW's ``GLFW_COCOA_CHDIR_RESOURCES`` init hint defaults to true, which makes glfwInit()
    chdir into the host application bundle's Contents/Resources. A framework-build Python
    interpreter is such a bundle, so creating a visualizer would move the host process's working
    directory.

    helios-core sets this hint itself in VisualizerCore.cpp, so this call is redundant with current
    builds. Setting the hint is idempotent, only affects the next glfwInit(), and is ignored on
    non-Cocoa platforms.
    """
    if sys.platform != 'darwin':
        return
    try:
        helios_lib.glfwInitHint(ctypes.c_int(_GLFW_COCOA_CHDIR_RESOURCES), ctypes.c_int(_GLFW_FALSE))
    except AttributeError:
        # GLFW not statically linked into this build; nothing to suppress.
        pass


# Wrapper functions

def create_visualizer(width: int, height: int, headless: bool = False) -> Optional[ctypes.POINTER(UVisualizer)]:
    """
    Create a new Visualizer instance.
    
    Args:
        width: Window width in pixels
        height: Window height in pixels
        headless: Enable headless mode (no window display)
        
    Returns:
        Pointer to UVisualizer or None if not available
        
    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If visualizer creation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    _suppress_glfw_cocoa_chdir()

    try:
        # The errcheck callback will handle error checking and null pointer validation
        visualizer = helios_lib.createVisualizer(
            ctypes.c_uint32(width),
            ctypes.c_uint32(height),
            ctypes.c_bool(headless)
        )
        return visualizer
    except OSError as e:
        # Handle low-level system errors (e.g., graphics context failures)
        raise RuntimeError(
            f"Visualizer plugin failed to initialize due to system error: {e}. "
            "This may indicate missing graphics drivers, OpenGL issues, or "
            "incompatible system configuration. Try building with different options "
            "or check system requirements."
        )

def create_visualizer_with_antialiasing(width: int, height: int, antialiasing_samples: int, headless: bool = False) -> Optional[ctypes.POINTER(UVisualizer)]:
    """
    Create a new Visualizer instance with antialiasing.
    
    Args:
        width: Window width in pixels
        height: Window height in pixels
        antialiasing_samples: Number of antialiasing samples
        headless: Enable headless mode (no window display)
        
    Returns:
        Pointer to UVisualizer or None if not available
        
    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If visualizer creation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    _suppress_glfw_cocoa_chdir()

    try:
        # The errcheck callback will handle error checking and null pointer validation
        visualizer = helios_lib.createVisualizerWithAntialiasing(
            ctypes.c_uint32(width),
            ctypes.c_uint32(height),
            ctypes.c_uint32(antialiasing_samples),
            ctypes.c_bool(headless)
        )
        return visualizer
    except OSError as e:
        # Handle low-level system errors (e.g., graphics context failures)
        raise RuntimeError(
            f"Visualizer plugin failed to initialize due to system error: {e}. "
            "This may indicate missing graphics drivers, OpenGL issues, or "
            "incompatible system configuration. Try building with different options "
            "or check system requirements."
        )

def destroy_visualizer(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """
    Destroy a Visualizer instance.
    
    Args:
        visualizer: Pointer to UVisualizer to destroy
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        return  # Silent no-op for cleanup
    
    if visualizer:
        helios_lib.destroyVisualizer(visualizer)
        _check_for_helios_error()

def build_context_geometry(visualizer: ctypes.POINTER(UVisualizer), context: ctypes.POINTER(UContext)) -> None:
    """
    Build Context geometry in the visualizer.
    
    Args:
        visualizer: Pointer to UVisualizer
        context: Pointer to UContext
        
    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If geometry building fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if not context:
        raise ValueError("Context pointer is null")
    
    helios_lib.buildContextGeometry(visualizer, context)
    _check_for_helios_error()

def build_context_geometry_uuids(visualizer: ctypes.POINTER(UVisualizer), context: ctypes.POINTER(UContext), uuids: List[int]) -> None:
    """
    Build specific Context geometry UUIDs in the visualizer.
    
    Args:
        visualizer: Pointer to UVisualizer
        context: Pointer to UContext
        uuids: List of primitive UUIDs to visualize
        
    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If geometry building fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if not context:
        raise ValueError("Context pointer is null")
    if not uuids:
        raise ValueError("UUIDs list cannot be empty")
    
    # Convert Python list to ctypes array
    uuid_array = (ctypes.c_uint32 * len(uuids))(*uuids)
    
    helios_lib.buildContextGeometryUUIDs(visualizer, context, uuid_array, ctypes.c_size_t(len(uuids)))
    _check_for_helios_error()

def plot_interactive(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """
    Open interactive visualization window.
    
    Args:
        visualizer: Pointer to UVisualizer
        
    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If visualization fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    
    helios_lib.plotInteractive(visualizer)
    _check_for_helios_error()

def plot_update(visualizer: ctypes.POINTER(UVisualizer), hide_window: bool = False) -> None:
    """
    Update visualization (non-interactive).

    Args:
        visualizer: Pointer to UVisualizer
        hide_window: Whether to hide the window during update (use True for headless mode)

    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If visualization update fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    # Use plotUpdateWithVisibility to properly handle headless mode
    helios_lib.plotUpdateWithVisibility(visualizer, ctypes.c_bool(hide_window))
    _check_for_helios_error()

def print_window(visualizer: ctypes.POINTER(UVisualizer), filename: str) -> None:
    """
    Save current visualization to image file.
    
    Args:
        visualizer: Pointer to UVisualizer
        filename: Output filename for image
        
    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If image saving fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if not filename:
        raise ValueError("Filename cannot be empty")
    
    filename_encoded = filename.encode('utf-8')
    helios_lib.printWindow(visualizer, filename_encoded)
    _check_for_helios_error()

def close_window(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """
    Close visualization window.
    
    Args:
        visualizer: Pointer to UVisualizer
        
    Raises:
        NotImplementedError: If visualizer functions not available
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    
    helios_lib.closeWindow(visualizer)
    _check_for_helios_error()

def set_camera_position(visualizer: ctypes.POINTER(UVisualizer), position: List[float], look_at: List[float]) -> None:
    """
    Set camera position using Cartesian coordinates.
    
    Args:
        visualizer: Pointer to UVisualizer
        position: Camera position [x, y, z]
        look_at: Camera look-at point [x, y, z]
        
    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If camera positioning fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    
    # Check if objects have the required methods instead of isinstance
    if not (hasattr(position, 'to_list') and hasattr(position, 'x') and hasattr(position, 'y') and hasattr(position, 'z')):
        raise ValueError(f"Position must be a vec3 object, got {type(position).__name__}")
    if not (hasattr(look_at, 'to_list') and hasattr(look_at, 'x') and hasattr(look_at, 'y') and hasattr(look_at, 'z')):
        raise ValueError(f"Look-at must be a vec3 object, got {type(look_at).__name__}")
    
    # Convert vec3 objects to ctypes arrays
    pos_array = (ctypes.c_float * 3)(*position.to_list())
    look_array = (ctypes.c_float * 3)(*look_at.to_list())
    
    helios_lib.setCameraPosition(visualizer, pos_array, look_array)
    _check_for_helios_error()

def set_camera_position_spherical(visualizer: ctypes.POINTER(UVisualizer), angle: List[float], look_at: List[float]) -> None:
    """
    Set camera position using spherical coordinates.
    
    Args:
        visualizer: Pointer to UVisualizer
        angle: Camera position [radius, zenith, azimuth]
        look_at: Camera look-at point [x, y, z]
        
    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If camera positioning fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    
    # Check if objects have the required methods instead of isinstance
    if not (hasattr(angle, 'to_list') and hasattr(angle, 'radius') and hasattr(angle, 'elevation') and hasattr(angle, 'azimuth')):
        raise ValueError(f"Angle must be a SphericalCoord object, got {type(angle).__name__}")
    if not (hasattr(look_at, 'to_list') and hasattr(look_at, 'x') and hasattr(look_at, 'y') and hasattr(look_at, 'z')):
        raise ValueError(f"Look-at must be a vec3 object, got {type(look_at).__name__}")
    
    # Convert SphericalCoord and vec3 objects to ctypes arrays
    # SphericalCoord.to_list() returns [radius, elevation, zenith, azimuth] but we need [radius, elevation, azimuth]
    angle_list = [angle.radius, angle.elevation, angle.azimuth]
    angle_array = (ctypes.c_float * 3)(*angle_list)
    look_array = (ctypes.c_float * 3)(*look_at.to_list())
    
    helios_lib.setCameraPositionSpherical(visualizer, angle_array, look_array)
    _check_for_helios_error()

def set_background_color(visualizer: ctypes.POINTER(UVisualizer), color: List[float]) -> None:
    """
    Set background color.
    
    Args:
        visualizer: Pointer to UVisualizer
        color: Background color [r, g, b]
        
    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If color setting fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    
    # Check if object has the required methods instead of isinstance
    if not (hasattr(color, 'to_list') and hasattr(color, 'r') and hasattr(color, 'g') and hasattr(color, 'b')):
        raise ValueError(f"Color must be an RGBcolor object, got {type(color).__name__}")
    
    # Convert RGBcolor object to ctypes array
    color_array = (ctypes.c_float * 3)(*color.to_list())
    
    helios_lib.setBackgroundColor(visualizer, color_array)
    _check_for_helios_error()

def set_light_direction(visualizer: ctypes.POINTER(UVisualizer), direction) -> None:
    """
    Set light direction.
    
    Args:
        visualizer: Pointer to UVisualizer
        direction: Light direction vector as vec3
        
    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If light direction setting fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    
    # Check if object has the required methods instead of isinstance
    if not (hasattr(direction, 'to_list') and hasattr(direction, 'x') and hasattr(direction, 'y') and hasattr(direction, 'z')):
        raise ValueError(f"Direction must be a vec3 object, got {type(direction).__name__}")
    
    # Convert vec3 object to ctypes array
    dir_array = (ctypes.c_float * 3)(*direction.to_list())
    
    helios_lib.setLightDirection(visualizer, dir_array)
    _check_for_helios_error()

def set_lighting_model(visualizer: ctypes.POINTER(UVisualizer), lighting_model: int) -> None:
    """
    Set lighting model.
    
    Args:
        visualizer: Pointer to UVisualizer
        lighting_model: Lighting model (0=NONE, 1=PHONG, 2=PHONG_SHADOWED)
        
    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If lighting model setting fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if lighting_model not in [0, 1, 2]:
        raise ValueError("Lighting model must be 0 (NONE), 1 (PHONG), or 2 (PHONG_SHADOWED)")
    
    helios_lib.setLightingModel(visualizer, ctypes.c_uint32(lighting_model))
    _check_for_helios_error()

def color_context_primitives_by_data(visualizer: ctypes.POINTER(UVisualizer), data_name: str) -> None:
    """
    Color context primitives based on primitive data values.
    
    Args:
        visualizer: Pointer to UVisualizer
        data_name: Name of primitive data to use for coloring
        
    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If coloring fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if not data_name:
        raise ValueError("Data name cannot be empty")
    
    data_name_bytes = data_name.encode('utf-8')
    helios_lib.colorContextPrimitivesByData(visualizer, data_name_bytes)
    _check_for_helios_error()

def color_context_primitives_by_data_uuids(visualizer: ctypes.POINTER(UVisualizer), data_name: str, uuids: List[int]) -> None:
    """
    Color specific context primitives based on primitive data values.
    
    Args:
        visualizer: Pointer to UVisualizer
        data_name: Name of primitive data to use for coloring
        uuids: List of primitive UUIDs to color
        
    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If coloring fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if not data_name:
        raise ValueError("Data name cannot be empty")
    if not uuids:
        raise ValueError("UUID list cannot be empty")
    
    data_name_bytes = data_name.encode('utf-8')
    uuid_array = (ctypes.c_uint32 * len(uuids))(*uuids)
    helios_lib.colorContextPrimitivesByDataUUIDs(visualizer, data_name_bytes, uuid_array, len(uuids))
    _check_for_helios_error()

def set_background_transparent(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """
    Enable transparent background mode.

    Args:
        visualizer: Pointer to UVisualizer

    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If background setting fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    helios_lib.setBackgroundTransparent(visualizer)
    _check_for_helios_error()

def set_background_image(visualizer: ctypes.POINTER(UVisualizer), texture_file: str) -> None:
    """
    Set custom background image.

    Args:
        visualizer: Pointer to UVisualizer
        texture_file: Path to texture image file

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If background setting fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if not texture_file:
        raise ValueError("Texture file path cannot be empty")

    texture_file_bytes = texture_file.encode('utf-8')
    helios_lib.setBackgroundImage(visualizer, texture_file_bytes)
    _check_for_helios_error()

def set_background_sky_texture(visualizer: ctypes.POINTER(UVisualizer), texture_file: Optional[str] = None, divisions: int = 50) -> None:
    """
    Set sky sphere texture background with automatic scaling.

    Args:
        visualizer: Pointer to UVisualizer
        texture_file: Path to spherical/equirectangular texture (None for default)
        divisions: Number of divisions for sphere tessellation

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If background setting fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if divisions <= 0:
        raise ValueError("Divisions must be positive")

    # Use nullptr for default texture, encoded path otherwise
    if texture_file:
        texture_bytes = texture_file.encode('utf-8')
    else:
        texture_bytes = None

    helios_lib.setBackgroundSkyTexture(visualizer, texture_bytes, ctypes.c_uint(divisions))
    _check_for_helios_error()

def hide_navigation_gizmo(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """
    Hide navigation gizmo (coordinate axes indicator).

    Args:
        visualizer: Pointer to UVisualizer

    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    helios_lib.hideNavigationGizmo(visualizer)
    _check_for_helios_error()

def show_navigation_gizmo(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """
    Show navigation gizmo (coordinate axes indicator).

    Args:
        visualizer: Pointer to UVisualizer

    Raises:
        NotImplementedError: If visualizer functions not available
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    helios_lib.showNavigationGizmo(visualizer)
    _check_for_helios_error()

def display_image_with_bounding_boxes(visualizer: ctypes.POINTER(UVisualizer),
                                      image_file: str, bbox_file: str,
                                      classes_file: str = "", line_width: float = 2.0,
                                      fontsize: int = 12) -> None:
    """
    Display an image with YOLO bounding boxes overlaid.

    Args:
        visualizer: Pointer to UVisualizer
        image_file: Path to the image file (JPEG or PNG)
        bbox_file: Path to the YOLO-format bounding box annotation file
        classes_file: Path to the class name file. Empty looks for "classes.txt"
            beside bbox_file, falling back to numeric class IDs.
        line_width: Width of the box outlines in screen pixels
        fontsize: Size of the class label font in points

    Note:
        Blocks until the window is closed, and clears any existing geometry.
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    helios_lib.displayImageWithBoundingBoxes(
        visualizer, image_file.encode('utf-8'), bbox_file.encode('utf-8'),
        (classes_file or "").encode('utf-8'), ctypes.c_float(line_width), ctypes.c_uint(fontsize))
    _check_for_helios_error()


def display_image_with_segmentation_masks(visualizer: ctypes.POINTER(UVisualizer),
                                          image_file: str, mask_file: str,
                                          fill_opacity: float = 0.4, line_width: float = 2.0,
                                          fontsize: int = 12, show_labels: bool = True) -> None:
    """
    Display an image with COCO segmentation masks overlaid.

    Args:
        visualizer: Pointer to UVisualizer
        image_file: Path to the image file (JPEG or PNG)
        mask_file: Path to the COCO JSON segmentation mask file
        fill_opacity: Opacity of the translucent fill, 0 to 1 (0 draws outlines only)
        line_width: Width of the mask outlines in screen pixels
        fontsize: Size of the class label font in points
        show_labels: Whether to draw the class name chip on each mask

    Note:
        Blocks until the window is closed, and clears any existing geometry.
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    helios_lib.displayImageWithSegmentationMasks(
        visualizer, image_file.encode('utf-8'), mask_file.encode('utf-8'),
        ctypes.c_float(fill_opacity), ctypes.c_float(line_width),
        ctypes.c_uint(fontsize), ctypes.c_bool(show_labels))
    _check_for_helios_error()


def enable_exact_color_mode(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Render primitive colors exactly as set in the Context, without brightening."""
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    helios_lib.enableExactColorMode(visualizer)
    _check_for_helios_error()


def disable_exact_color_mode(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Restore the default brightening of primitive colors."""
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    helios_lib.disableExactColorMode(visualizer)
    _check_for_helios_error()


def _require_visualizer(visualizer) -> None:
    """Guard shared by the 1.3.83 rendering-control wrappers."""
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")


def enable_linear_pipeline(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Enable the physically-based linear-light rendering pipeline."""
    _require_visualizer(visualizer)
    helios_lib.enableLinearPipeline(visualizer)
    _check_for_helios_error()


def disable_linear_pipeline(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Disable the linear-light pipeline, restoring sRGB-space shading."""
    _require_visualizer(visualizer)
    helios_lib.disableLinearPipeline(visualizer)
    _check_for_helios_error()


def is_linear_pipeline_enabled(visualizer: ctypes.POINTER(UVisualizer)) -> bool:
    """Return True if the linear-light pipeline is enabled."""
    _require_visualizer(visualizer)
    result = helios_lib.isLinearPipelineEnabled(visualizer)
    _check_for_helios_error()
    return bool(result)


def set_exposure(visualizer: ctypes.POINTER(UVisualizer), exposure: float) -> None:
    """Set the linear exposure multiplier applied before tone mapping."""
    _require_visualizer(visualizer)
    helios_lib.setExposure(visualizer, ctypes.c_float(exposure))
    _check_for_helios_error()


def get_exposure(visualizer: ctypes.POINTER(UVisualizer)) -> float:
    """Get the linear exposure multiplier applied before tone mapping."""
    _require_visualizer(visualizer)
    result = helios_lib.getExposure(visualizer)
    _check_for_helios_error()
    return float(result)


def set_phong_material(visualizer: ctypes.POINTER(UVisualizer), ambient: float,
                       diffuse: float, specular_roughness: float, specular_n: float) -> None:
    """Set the material parameters used to shade Context primitives."""
    _require_visualizer(visualizer)
    helios_lib.setPhongMaterial(visualizer, ctypes.c_float(ambient), ctypes.c_float(diffuse),
                                ctypes.c_float(specular_roughness), ctypes.c_float(specular_n))
    _check_for_helios_error()


def get_phong_material(visualizer: ctypes.POINTER(UVisualizer)) -> Tuple[float, float, float, float]:
    """Get the material parameters as (ambient, diffuse, specular_roughness, specular_n)."""
    _require_visualizer(visualizer)
    ambient = ctypes.c_float()
    diffuse = ctypes.c_float()
    specular_roughness = ctypes.c_float()
    specular_n = ctypes.c_float()
    helios_lib.getPhongMaterial(visualizer, ctypes.byref(ambient), ctypes.byref(diffuse),
                                ctypes.byref(specular_roughness), ctypes.byref(specular_n))
    _check_for_helios_error()
    return (ambient.value, diffuse.value, specular_roughness.value, specular_n.value)


def set_ambient_colors(visualizer: ctypes.POINTER(UVisualizer),
                       sky_color: Tuple[float, float, float],
                       ground_color: Tuple[float, float, float]) -> None:
    """Set the hemispheric ambient sky and ground-bounce colors."""
    _require_visualizer(visualizer)
    sky = (ctypes.c_float * 3)(*sky_color)
    ground = (ctypes.c_float * 3)(*ground_color)
    helios_lib.setAmbientColors(visualizer, sky, ground)
    _check_for_helios_error()


def get_ambient_sky_color(visualizer: ctypes.POINTER(UVisualizer)) -> Tuple[float, float, float]:
    """Get the hemispheric ambient sky color as (r, g, b)."""
    _require_visualizer(visualizer)
    color = (ctypes.c_float * 3)()
    helios_lib.getAmbientSkyColor(visualizer, color)
    _check_for_helios_error()
    return (color[0], color[1], color[2])


def get_ambient_ground_color(visualizer: ctypes.POINTER(UVisualizer)) -> Tuple[float, float, float]:
    """Get the hemispheric ambient ground-bounce color as (r, g, b)."""
    _require_visualizer(visualizer)
    color = (ctypes.c_float * 3)()
    helios_lib.getAmbientGroundColor(visualizer, color)
    _check_for_helios_error()
    return (color[0], color[1], color[2])


def enable_smooth_shading(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Enable smooth per-vertex-normal shading."""
    _require_visualizer(visualizer)
    helios_lib.enableSmoothShading(visualizer)
    _check_for_helios_error()


def disable_smooth_shading(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Select flat (per-face) shading."""
    _require_visualizer(visualizer)
    helios_lib.disableSmoothShading(visualizer)
    _check_for_helios_error()


def is_smooth_shading_enabled(visualizer: ctypes.POINTER(UVisualizer)) -> bool:
    """Return True if smooth shading is enabled."""
    _require_visualizer(visualizer)
    result = helios_lib.isSmoothShadingEnabled(visualizer)
    _check_for_helios_error()
    return bool(result)


def is_headless_multisampling_active(visualizer: ctypes.POINTER(UVisualizer)) -> bool:
    """Return True if headless rendering obtained multisampled framebuffer attachments."""
    _require_visualizer(visualizer)
    result = helios_lib.isHeadlessMultisamplingActive(visualizer)
    _check_for_helios_error()
    return bool(result)


def get_textbox_size(visualizer: ctypes.POINTER(UVisualizer), textstring: str,
                     fontsize: int, fontname: str) -> Tuple[float, float]:
    """
    Measure the rendered size of a text string without adding it to the visualizer.

    Returns:
        (width, height) in window-normalized units.
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    width = ctypes.c_float()
    height = ctypes.c_float()
    helios_lib.getTextboxSize(visualizer, textstring.encode('utf-8'), ctypes.c_uint(fontsize),
                              fontname.encode('utf-8'), ctypes.byref(width), ctypes.byref(height))
    _check_for_helios_error()
    return (width.value, height.value)


def get_geometry_vertices(visualizer: ctypes.POINTER(UVisualizer), geometry_id: int) -> List[List[float]]:
    """
    Get vertices of a geometry primitive.

    Args:
        visualizer: Pointer to UVisualizer
        geometry_id: Unique identifier of the geometry

    Returns:
        List of vertices as [[x,y,z], [x,y,z], ...]

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if geometry_id < 0:
        raise ValueError("Geometry ID must be non-negative")

    # Prepare output parameters
    vertices_ptr = ctypes.POINTER(ctypes.c_float)()
    vertex_count = ctypes.c_size_t()

    helios_lib.getGeometryVertices(
        visualizer,
        ctypes.c_size_t(geometry_id),
        ctypes.byref(vertices_ptr),
        ctypes.byref(vertex_count)
    )
    _check_for_helios_error()

    # Convert flat array to list of [x,y,z] vectors
    if not vertices_ptr or vertex_count.value == 0:
        return []

    vertices = []
    for i in range(0, vertex_count.value, 3):
        vertices.append([vertices_ptr[i], vertices_ptr[i+1], vertices_ptr[i+2]])

    return vertices

def set_geometry_vertices(visualizer: ctypes.POINTER(UVisualizer), geometry_id: int, vertices: List[List[float]]) -> None:
    """
    Set vertices of a geometry primitive.

    Args:
        visualizer: Pointer to UVisualizer
        geometry_id: Unique identifier of the geometry
        vertices: List of vertices as [[x,y,z], [x,y,z], ...] or list of vec3 objects

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if geometry_id < 0:
        raise ValueError("Geometry ID must be non-negative")
    if not vertices:
        raise ValueError("Vertices list cannot be empty")

    # Flatten vertices to single array
    flattened = []
    for vertex in vertices:
        # Handle both vec3 objects and [x,y,z] lists
        if hasattr(vertex, 'to_list'):
            flattened.extend(vertex.to_list())
        elif isinstance(vertex, (list, tuple)) and len(vertex) == 3:
            flattened.extend(vertex)
        else:
            raise ValueError("Each vertex must be a vec3 object or [x,y,z] list")

    # Convert to ctypes array
    vertices_array = (ctypes.c_float * len(flattened))(*flattened)

    helios_lib.setGeometryVertices(
        visualizer,
        ctypes.c_size_t(geometry_id),
        vertices_array,
        ctypes.c_size_t(len(flattened))
    )
    _check_for_helios_error()

def print_window_with_format(visualizer: ctypes.POINTER(UVisualizer), filename: str, image_format: str) -> None:
    """
    Save current visualization to image file with specified format.

    Args:
        visualizer: Pointer to UVisualizer
        filename: Output filename for image
        image_format: Image format ("jpeg" or "png")

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If parameters are invalid
        RuntimeError: If image saving fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if not filename:
        raise ValueError("Filename cannot be empty")
    if image_format.lower() not in ['jpeg', 'png']:
        raise ValueError("Image format must be 'jpeg' or 'png'")

    filename_bytes = filename.encode('utf-8')
    format_bytes = image_format.lower().encode('utf-8')

    helios_lib.printWindowWithFormat(visualizer, filename_bytes, format_bytes)
    _check_for_helios_error()

def set_point_culling_enabled(visualizer: ctypes.POINTER(UVisualizer), enabled: bool) -> None:
    """
    Enable or disable point cloud culling optimization.

    Args:
        visualizer: Pointer to UVisualizer
        enabled: True to enable culling, false to disable

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If visualizer pointer is null
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    helios_lib.setPointCullingEnabled(visualizer, ctypes.c_bool(enabled))
    _check_for_helios_error()

def set_point_culling_threshold(visualizer: ctypes.POINTER(UVisualizer), threshold: int) -> None:
    """
    Set the minimum number of points required to trigger culling.

    Args:
        visualizer: Pointer to UVisualizer
        threshold: Point count threshold for enabling culling

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If visualizer pointer is null or threshold is invalid
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if threshold < 0:
        raise ValueError("Point culling threshold must be non-negative")

    helios_lib.setPointCullingThreshold(visualizer, ctypes.c_size_t(threshold))
    _check_for_helios_error()

def set_point_max_render_distance(visualizer: ctypes.POINTER(UVisualizer), distance: float) -> None:
    """
    Set the maximum rendering distance for points.

    Args:
        visualizer: Pointer to UVisualizer
        distance: Maximum distance in world units (0 = auto-calculate based on scene size)

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If visualizer pointer is null or distance is invalid
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if distance < 0.0:
        raise ValueError("Point max render distance cannot be negative")

    helios_lib.setPointMaxRenderDistance(visualizer, ctypes.c_float(distance))
    _check_for_helios_error()

def set_point_lod_factor(visualizer: ctypes.POINTER(UVisualizer), factor: float) -> None:
    """
    Set the level-of-detail factor for distance-based culling.

    Args:
        visualizer: Pointer to UVisualizer
        factor: LOD factor (higher values = more aggressive culling)

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If visualizer pointer is null or factor is invalid
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")
    if factor <= 0.0:
        raise ValueError("Point LOD factor must be positive")

    helios_lib.setPointLODFactor(visualizer, ctypes.c_float(factor))
    _check_for_helios_error()

def get_point_rendering_metrics(visualizer: ctypes.POINTER(UVisualizer)) -> dict:
    """
    Get point cloud rendering performance metrics.

    Args:
        visualizer: Pointer to UVisualizer

    Returns:
        Dictionary with keys:
            - 'total_points': Total point count in scene
            - 'rendered_points': Number of points actually rendered after culling
            - 'culling_time_ms': Time spent on culling in milliseconds

    Raises:
        NotImplementedError: If visualizer functions not available
        ValueError: If visualizer pointer is null
        RuntimeError: If operation fails
    """
    if not _VISUALIZER_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer functions not available in current Helios library. "
            "Rebuild with visualizer plugin enabled."
        )

    if not visualizer:
        raise ValueError("Visualizer pointer is null")

    # Prepare output parameters
    total_points = ctypes.c_size_t()
    rendered_points = ctypes.c_size_t()
    culling_time_ms = ctypes.c_float()

    helios_lib.getPointRenderingMetrics(
        visualizer,
        ctypes.byref(total_points),
        ctypes.byref(rendered_points),
        ctypes.byref(culling_time_ms)
    )
    _check_for_helios_error()

    return {
        'total_points': total_points.value,
        'rendered_points': rendered_points.value,
        'culling_time_ms': culling_time_ms.value
    }


def _require_annotation(visualizer) -> None:
    """Guard shared by the 1.3.91 annotation and depth image wrappers."""
    if not _ANNOTATION_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer annotation and depth image functions are not available in the current Helios library. "
            "Rebuild PyHelios with the visualizer plugin against helios-core 1.3.91 or later: build_scripts/build_helios --clean"
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")


def _encode_string_array(strings: List[str]):
    """Build a ctypes char* array from a list of Python strings."""
    return (ctypes.c_char_p * len(strings))(*[s.encode('utf-8') for s in strings])


def get_depth_image(visualizer: ctypes.POINTER(UVisualizer)) -> Tuple[np.ndarray, int, int]:
    """Return (depth_pixels, width, height) of the current view as a flat float32 array, row 0 at the top, -1 where nothing is visible."""
    _require_annotation(visualizer)
    width = ctypes.c_uint()
    height = ctypes.c_uint()
    size = ctypes.c_uint()
    ptr = helios_lib.visualizerGetDepthImage(visualizer, ctypes.byref(width), ctypes.byref(height), ctypes.byref(size))
    _check_for_helios_error()
    if not ptr or size.value == 0:
        raise RuntimeError(f"getDepthImage() returned no data; the framebuffer reported {width.value}x{height.value}")
    # Copied: the native buffer is reused by the next call.
    return (np.ctypeslib.as_array(ptr, shape=(size.value,)).copy(), width.value, height.value)


def get_pixel_uuids(visualizer: ctypes.POINTER(UVisualizer)) -> Tuple[np.ndarray, int, int]:
    """Return (pixel_UUIDs, width, height) of the current view as a flat uint32 array: UUID+1 per pixel, 0 where none, row 0 at the top."""
    _require_annotation(visualizer)
    width = ctypes.c_uint()
    height = ctypes.c_uint()
    size = ctypes.c_uint()
    ptr = helios_lib.visualizerGetPixelUUIDs(visualizer, ctypes.byref(width), ctypes.byref(height), ctypes.byref(size))
    _check_for_helios_error()
    if not ptr or size.value == 0:
        raise RuntimeError(f"getPixelUUIDs() returned no data; the framebuffer reported {width.value}x{height.value}")
    # Copied: the native buffer is reused by the next call.
    return (np.ctypeslib.as_array(ptr, shape=(size.value,)).copy(), width.value, height.value)


def write_image_bounding_boxes(visualizer: ctypes.POINTER(UVisualizer), data_labels: List[str], object_class_ids: List[int],
                               image_file: str, classes_txt_file: str, image_path: str, use_object_data: bool) -> None:
    """Write YOLO bounding boxes for the current view from primitive (or object) data labels."""
    _require_annotation(visualizer)
    if len(data_labels) != len(object_class_ids):
        raise ValueError("data_labels and object_class_ids must have the same length")
    label_array = _encode_string_array(data_labels)
    class_array = (ctypes.c_uint * len(object_class_ids))(*object_class_ids)
    helios_lib.visualizerWriteImageBoundingBoxes(visualizer, label_array, len(data_labels), class_array,
                                                 image_file.encode('utf-8'), classes_txt_file.encode('utf-8'),
                                                 image_path.encode('utf-8'), bool(use_object_data))
    _check_for_helios_error()


def write_image_segmentation_masks(visualizer: ctypes.POINTER(UVisualizer), data_labels: List[str], object_class_ids: List[int],
                                   json_filename: str, image_file: str, data_attribute_labels: List[str],
                                   append_file: bool, use_object_data: bool) -> None:
    """Write COCO segmentation masks for the current view from primitive (or object) data labels."""
    _require_annotation(visualizer)
    if len(data_labels) != len(object_class_ids):
        raise ValueError("data_labels and object_class_ids must have the same length")
    label_array = _encode_string_array(data_labels)
    class_array = (ctypes.c_uint * len(object_class_ids))(*object_class_ids)
    attribute_array = _encode_string_array(data_attribute_labels) if data_attribute_labels else None
    helios_lib.visualizerWriteImageSegmentationMasks(visualizer, label_array, len(data_labels), class_array,
                                                     json_filename.encode('utf-8'), image_file.encode('utf-8'),
                                                     attribute_array, len(data_attribute_labels),
                                                     bool(append_file), bool(use_object_data))
    _check_for_helios_error()


def write_depth_image_data(visualizer: ctypes.POINTER(UVisualizer), filename: str) -> None:
    """Write the depth image of the current view to a text file."""
    _require_annotation(visualizer)
    helios_lib.visualizerWriteDepthImageData(visualizer, filename.encode('utf-8'))
    _check_for_helios_error()


def write_depth_image_data_exr(visualizer: ctypes.POINTER(UVisualizer), filename: str) -> None:
    """Write the depth image of the current view to an EXR file."""
    _require_annotation(visualizer)
    helios_lib.visualizerWriteDepthImageDataEXR(visualizer, filename.encode('utf-8'))
    _check_for_helios_error()


def write_norm_depth_image(visualizer: ctypes.POINTER(UVisualizer), filename: str, max_depth: float) -> None:
    """Write the depth image of the current view as a normalized grayscale JPEG."""
    _require_annotation(visualizer)
    helios_lib.visualizerWriteNormDepthImage(visualizer, filename.encode('utf-8'), float(max_depth))
    _check_for_helios_error()


def _require_camera_1396(visualizer) -> None:
    """Guard shared by the 1.3.96 camera up direction and principal point wrappers."""
    if not _CAMERA_1396_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer camera up direction and principal point are not available in the current Helios library. "
            "Rebuild PyHelios with the visualizer plugin against helios-core 1.3.96 or later: build_scripts/build_helios --clean"
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")


def set_camera_up_direction(visualizer: ctypes.POINTER(UVisualizer), up: List[float]) -> None:
    """Set the world direction that appears up in the image."""
    _require_camera_1396(visualizer)
    arr = (ctypes.c_float * 3)(float(up[0]), float(up[1]), float(up[2]))
    helios_lib.visualizerSetCameraUpDirection(visualizer, arr)
    _check_for_helios_error()


def clear_camera_up_direction(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Return to choosing the camera's up direction automatically."""
    _require_camera_1396(visualizer)
    helios_lib.visualizerClearCameraUpDirection(visualizer)
    _check_for_helios_error()


def set_camera_principal_point(visualizer: ctypes.POINTER(UVisualizer), column: float, row: float) -> None:
    """Set the pixel where the camera's optical axis meets the image."""
    _require_camera_1396(visualizer)
    helios_lib.visualizerSetCameraPrincipalPoint(visualizer, float(column), float(row))
    _check_for_helios_error()


def _require_annotation_1397(visualizer) -> None:
    """Guard shared by the 1.3.97 rectangle and combined annotation read-back wrappers."""
    if not _ANNOTATION_1397_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer rectangle read-back and getPixelUUIDsAndDepth() are not available in the current Helios library. "
            "Rebuild PyHelios with the visualizer plugin against helios-core v1.3.97 or later: build_scripts/build_helios --clean"
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")


def get_pixel_uuids_region(visualizer: ctypes.POINTER(UVisualizer), x0: int, y0: int, width: int, height: int) -> np.ndarray:
    """Return the flat uint32 pixel-to-primitive map (UUID+1, 0 where none) of a rectangle, row 0 at its top."""
    _require_annotation_1397(visualizer)
    size = ctypes.c_uint()
    ptr = helios_lib.visualizerGetPixelUUIDsRegion(visualizer, x0, y0, width, height, ctypes.byref(size))
    _check_for_helios_error()
    if not ptr or size.value != width * height:
        raise RuntimeError(f"getPixelUUIDs() returned {size.value} values for a {width}x{height} rectangle")
    # Copied: the native buffer is reused by the next call.
    return np.ctypeslib.as_array(ptr, shape=(size.value,)).copy()


def get_depth_image_region(visualizer: ctypes.POINTER(UVisualizer), x0: int, y0: int, width: int, height: int) -> np.ndarray:
    """Return the flat float32 depth image (-1 where nothing is visible) of a rectangle, row 0 at its top."""
    _require_annotation_1397(visualizer)
    size = ctypes.c_uint()
    ptr = helios_lib.visualizerGetDepthImageRegion(visualizer, x0, y0, width, height, ctypes.byref(size))
    _check_for_helios_error()
    if not ptr or size.value != width * height:
        raise RuntimeError(f"getDepthImage() returned {size.value} values for a {width}x{height} rectangle")
    return np.ctypeslib.as_array(ptr, shape=(size.value,)).copy()


def get_pixel_uuids_and_depth(visualizer: ctypes.POINTER(UVisualizer)) -> Tuple[np.ndarray, np.ndarray, int, int]:
    """Return (pixel_UUIDs, depth_pixels, width, height) of the current view from a single render."""
    _require_annotation_1397(visualizer)
    uuid_ptr = ctypes.POINTER(ctypes.c_uint)()
    depth_ptr = ctypes.POINTER(ctypes.c_float)()
    width = ctypes.c_uint()
    height = ctypes.c_uint()
    size = ctypes.c_uint()
    helios_lib.visualizerGetPixelUUIDsAndDepth(visualizer, ctypes.byref(uuid_ptr), ctypes.byref(depth_ptr),
                                               ctypes.byref(width), ctypes.byref(height), ctypes.byref(size))
    _check_for_helios_error()
    if not uuid_ptr or not depth_ptr or size.value == 0:
        raise RuntimeError(f"getPixelUUIDsAndDepth() returned no data; the framebuffer reported {width.value}x{height.value}")
    return (np.ctypeslib.as_array(uuid_ptr, shape=(size.value,)).copy(),
            np.ctypeslib.as_array(depth_ptr, shape=(size.value,)).copy(),
            width.value, height.value)


def get_pixel_uuids_and_depth_region(visualizer: ctypes.POINTER(UVisualizer), x0: int, y0: int, width: int, height: int) -> Tuple[np.ndarray, np.ndarray]:
    """Return (pixel_UUIDs, depth_pixels) of a rectangle of the current view from a single render."""
    _require_annotation_1397(visualizer)
    uuid_ptr = ctypes.POINTER(ctypes.c_uint)()
    depth_ptr = ctypes.POINTER(ctypes.c_float)()
    size = ctypes.c_uint()
    helios_lib.visualizerGetPixelUUIDsAndDepthRegion(visualizer, x0, y0, width, height,
                                                     ctypes.byref(uuid_ptr), ctypes.byref(depth_ptr), ctypes.byref(size))
    _check_for_helios_error()
    if not uuid_ptr or not depth_ptr or size.value != width * height:
        raise RuntimeError(f"getPixelUUIDsAndDepth() returned {size.value} values for a {width}x{height} rectangle")
    return (np.ctypeslib.as_array(uuid_ptr, shape=(size.value,)).copy(),
            np.ctypeslib.as_array(depth_ptr, shape=(size.value,)).copy())


def _require_normal_maps(visualizer) -> None:
    """Guard shared by the 1.3.97 normal-map shading wrappers."""
    if not _NORMAL_MAP_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer normal-map shading controls are not available in the current Helios library. "
            "Rebuild PyHelios with the visualizer plugin against helios-core v1.3.97 or later: build_scripts/build_helios --clean"
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")


def enable_normal_maps(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Shade surfaces with the normal and bump maps of their materials (the default)."""
    _require_normal_maps(visualizer)
    helios_lib.visualizerEnableNormalMaps(visualizer)
    _check_for_helios_error()


def disable_normal_maps(visualizer: ctypes.POINTER(UVisualizer)) -> None:
    """Ignore normal and bump maps; the maps stay on the GPU."""
    _require_normal_maps(visualizer)
    helios_lib.visualizerDisableNormalMaps(visualizer)
    _check_for_helios_error()


def are_normal_maps_enabled(visualizer: ctypes.POINTER(UVisualizer)) -> bool:
    """Return whether surfaces are shaded with their normal and bump maps."""
    _require_normal_maps(visualizer)
    result = helios_lib.visualizerAreNormalMapsEnabled(visualizer)
    _check_for_helios_error()
    return bool(result)


def _require_13101(visualizer) -> None:
    """Guard shared by the helios-core 1.3.101 light source, depth pre-pass and path tracing wrappers."""
    if not _VISUALIZER_13101_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Visualizer light sources, light color, depth pre-pass, prepareContextGeometry() and path tracing are not "
            "available in the current Helios library. Rebuild PyHelios with the visualizer plugin against helios-core "
            "v1.3.101 or later: build_scripts/build_helios --clean"
        )
    if not visualizer:
        raise ValueError("Visualizer pointer is null")


def _floats(values) -> ctypes.Array:
    """Build a ctypes float array from a sequence of numbers."""
    return (ctypes.c_float * len(values))(*[float(v) for v in values])


def _call(visualizer, name: str, *args):
    """Call a 1.3.101 entry point and raise any error it reported."""
    _require_13101(visualizer)
    result = getattr(helios_lib, name)(visualizer, *args)
    _check_for_helios_error()
    return result


def _read_floats(visualizer, name: str, count: int, *args) -> Tuple[float, ...]:
    """Call a 1.3.101 getter that writes ``count`` floats into an output array."""
    out = (ctypes.c_float * count)()
    _call(visualizer, name, *args, out)
    return tuple(out)


def get_light_direction(visualizer) -> Tuple[float, float, float]:
    """Return the unit vector pointing from the scene toward the directional light."""
    return _read_floats(visualizer, "visualizerGetLightDirection", 3)


def set_light_color(visualizer, color) -> None:
    """Set the color of the directional light from an (r, g, b) sequence."""
    _call(visualizer, "visualizerSetLightColor", _floats(color))


def get_light_color(visualizer) -> Tuple[float, float, float]:
    """Return the (r, g, b) color of the directional light."""
    return _read_floats(visualizer, "visualizerGetLightColor", 3)


def add_sphere_light_source(visualizer, position, radius: float) -> int:
    """Add a sphere light source and return its identifier."""
    return int(_call(visualizer, "visualizerAddSphereLightSource", _floats(position), float(radius)))


def add_rectangle_light_source(visualizer, position, size, rotation_rad) -> int:
    """Add a rectangular light source and return its identifier."""
    return int(_call(visualizer, "visualizerAddRectangleLightSource", _floats(position), _floats(size), _floats(rotation_rad)))


def add_disk_light_source(visualizer, position, radius: float, rotation_rad) -> int:
    """Add a disk light source and return its identifier."""
    return int(_call(visualizer, "visualizerAddDiskLightSource", _floats(position), float(radius), _floats(rotation_rad)))


def delete_light_source(visualizer, light_id: int) -> None:
    _call(visualizer, "visualizerDeleteLightSource", light_id)


def does_light_source_exist(visualizer, light_id: int) -> bool:
    return bool(_call(visualizer, "visualizerDoesLightSourceExist", light_id))


def get_all_light_source_ids(visualizer) -> List[int]:
    """Return the identifiers of all light sources, in increasing order."""
    count = ctypes.c_uint()
    ptr = _call(visualizer, "visualizerGetAllLightSourceIDs", ctypes.byref(count))
    if not ptr or count.value == 0:
        return []
    return [int(ptr[i]) for i in range(count.value)]


def get_light_source_type(visualizer, light_id: int) -> int:
    return int(_call(visualizer, "visualizerGetLightSourceType", light_id))


def set_light_source_vector(visualizer, light_id: int, quantity: str, values) -> None:
    """Set the Position, Rotation, Size or Color of a light source from a sequence of floats."""
    _call(visualizer, f"visualizerSetLightSource{quantity}", light_id, _floats(values))


def get_light_source_vector(visualizer, light_id: int, quantity: str, count: int) -> Tuple[float, ...]:
    """Get the Position, Rotation, Size or Color of a light source as a tuple of ``count`` floats."""
    return _read_floats(visualizer, f"visualizerGetLightSource{quantity}", count, light_id)


def set_light_source_scalar(visualizer, light_id: int, quantity: str, value: float) -> None:
    """Set the Radius or Intensity of a light source."""
    _call(visualizer, f"visualizerSetLightSource{quantity}", light_id, float(value))


def get_light_source_scalar(visualizer, light_id: int, quantity: str) -> float:
    """Get the Radius or Intensity of a light source."""
    return float(_call(visualizer, f"visualizerGetLightSource{quantity}", light_id))


def light_source_switch(visualizer, name: str, light_id: int):
    """Call one of the per-source enable/disable/query entry points, e.g. ``"EnableLightSourceShadows"``."""
    return _call(visualizer, f"visualizer{name}", light_id)


def set_light_source_shadow_resolution(visualizer, resolution: int) -> None:
    _call(visualizer, "visualizerSetLightSourceShadowResolution", resolution)


def get_light_source_shadow_resolution(visualizer) -> int:
    return int(_call(visualizer, "visualizerGetLightSourceShadowResolution"))


def call_no_argument(visualizer, name: str):
    """Call a 1.3.101 entry point that takes only the visualizer, e.g. ``"EnableDepthPrepass"``."""
    return _call(visualizer, f"visualizer{name}")


def set_path_trace_sky_uniform(visualizer, color, strength: float) -> None:
    _call(visualizer, "visualizerSetPathTraceSkyUniform", _floats(color), float(strength))


def set_path_trace_sky_nishita(visualizer, strength: float, sun_intensity: float, sun_disc: bool,
                               sun_angular_diameter_degrees: float, altitude: float, air_density: float,
                               dust_density: float, ozone_density: float, ground_color, fade_ground_in_view: bool) -> None:
    _call(visualizer, "visualizerSetPathTraceSkyNishita", float(strength), float(sun_intensity), bool(sun_disc),
          float(sun_angular_diameter_degrees), float(altitude), float(air_density), float(dust_density),
          float(ozone_density), _floats(ground_color), bool(fade_ground_in_view))


def set_path_trace_sky_nishita_default(visualizer) -> None:
    _call(visualizer, "visualizerSetPathTraceSkyNishitaDefault")


def set_path_trace_sun(visualizer, color, irradiance: float, angular_diameter_degrees: float) -> None:
    _call(visualizer, "visualizerSetPathTraceSun", _floats(color), float(irradiance), float(angular_diameter_degrees))


def disable_path_trace_sun(visualizer) -> None:
    _call(visualizer, "visualizerDisablePathTraceSun")


def render_path_traced(visualizer, output_file: str, samples_per_pixel: int, max_bounces: int, exposure_stops: float,
                       seed: int, device: int, hardware_ray_tracing: bool, view_transform: int, pixel_filter: int,
                       filter_width: float, aperture_diameter: float, focus_distance: float, write_aovs: bool,
                       denoise: bool, draw_overlays: bool) -> None:
    """Render the current view by path tracing to ``output_file`` (the PathTraceSettings fields passed flat)."""
    _call(visualizer, "visualizerRenderPathTraced", output_file.encode('utf-8'), samples_per_pixel, max_bounces,
          float(exposure_stops), seed, int(device), bool(hardware_ray_tracing), int(view_transform), int(pixel_filter),
          float(filter_width), float(aperture_diameter), float(focus_distance), bool(write_aovs), bool(denoise),
          bool(draw_overlays))


def get_last_path_trace_device(visualizer) -> str:
    """Return the device the last path-traced render ran on, or "" before the first render."""
    result = _call(visualizer, "visualizerGetLastPathTraceDevice")
    return result.decode('utf-8') if result else ""


# Mock implementations when visualizer is not available
if not _VISUALIZER_FUNCTIONS_AVAILABLE:
    def _mock_function(*args, **kwargs):
        raise RuntimeError(
            "Mock mode: Visualizer plugin not available. "
            "This would perform visualization with native Helios library. "
            "To enable visualizer functionality:\n"
            "1. Build PyHelios with visualizer plugin: build_scripts/build_helios --plugins visualizer\n"
            "2. Ensure OpenGL, GLFW, and graphics dependencies are available\n"
            "3. Rebuild PyHelios with graphics system support"
        )
    
    # Replace all wrapper functions with mock
    create_visualizer = _mock_function
    create_visualizer_with_antialiasing = _mock_function
    display_image_with_bounding_boxes = _mock_function
    display_image_with_segmentation_masks = _mock_function
    enable_exact_color_mode = _mock_function
    disable_exact_color_mode = _mock_function
    enable_linear_pipeline = _mock_function
    disable_linear_pipeline = _mock_function
    is_linear_pipeline_enabled = _mock_function
    set_exposure = _mock_function
    get_exposure = _mock_function
    set_phong_material = _mock_function
    get_phong_material = _mock_function
    set_ambient_colors = _mock_function
    get_ambient_sky_color = _mock_function
    get_ambient_ground_color = _mock_function
    enable_smooth_shading = _mock_function
    disable_smooth_shading = _mock_function
    is_smooth_shading_enabled = _mock_function
    is_headless_multisampling_active = _mock_function
    get_textbox_size = _mock_function
    build_context_geometry = _mock_function
    build_context_geometry_uuids = _mock_function
    plot_interactive = _mock_function
    plot_update = _mock_function
    print_window = _mock_function
    close_window = _mock_function
    set_camera_position = _mock_function
    set_camera_position_spherical = _mock_function
    set_background_color = _mock_function
    set_light_direction = _mock_function
    set_lighting_model = _mock_function
    color_context_primitives_by_data = _mock_function
    color_context_primitives_by_data_uuids = _mock_function