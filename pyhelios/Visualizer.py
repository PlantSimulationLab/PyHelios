"""
High-level Visualizer interface for PyHelios.

This module provides a user-friendly interface to the 3D visualization
capabilities with graceful plugin handling and informative error messages.
"""

import logging
import math
import numbers
import ctypes
from dataclasses import dataclass, field
from enum import IntEnum
from typing import List, Optional, Union, Tuple

import numpy as np

from .plugins.registry import get_plugin_registry
from .plugins import helios_lib
from .wrappers import UVisualizerWrapper as visualizer_wrapper
from .wrappers.DataTypes import vec2, vec3, RGBcolor, SphericalCoord
from .Context import Context, check_context_alive
from .validation.plugin_decorators import validate_build_geometry_params, validate_print_window_params

logger = logging.getLogger(__name__)

# Type references for type checking (avoids doxygen parsing issues)
_INT_TYPE = int
_NUMERIC_TYPES = (int, float)


def _resolve_user_path(path: str) -> str:
    """
    Resolve a user-provided path to an absolute path against the caller's working directory.

    Native file lookup falls back to the HELIOS_BUILD directory when a relative path is not found in
    the working directory, so a user's file is made absolute first.

    Args:
        path: User-provided file path (absolute or relative)

    Returns:
        Absolute path resolved from the caller's working directory
    """
    from pathlib import Path

    path_obj = Path(path)
    if path_obj.is_absolute():
        return str(path_obj)
    else:
        # Resolve relative to the user's current working directory
        return str(Path.cwd().resolve() / path_obj)

class VisualizerError(Exception):
    """Raised when Visualizer operations fail."""
    pass


class LightSourceType(IntEnum):
    """Shape of a Visualizer light source (helios-core v1.3.101+), as returned by
    :meth:`Visualizer.getLightSourceType`."""
    #: Sphere that emits uniformly from its surface in all directions
    SPHERE = 0
    #: Rectangle that emits from one face (toward +z before rotation)
    RECTANGLE = 1
    #: Disk that emits from one face (toward +z before rotation)
    DISK = 2


class PathTraceDevice(IntEnum):
    """Device a path-traced render runs on (:attr:`PathTraceSettings.device`)."""
    #: A GPU when a usable one is found (through Vulkan), otherwise the CPU
    AUTO = 0
    #: The CPU, on all its cores
    CPU = 1
    #: A GPU through Vulkan compute; raises an error, giving the reason, if no usable Vulkan GPU is found
    VULKAN = 2


class PathTraceViewTransform(IntEnum):
    """How a path-traced PNG or JPEG image turns radiance into displayed colors
    (:attr:`PathTraceSettings.view_transform`)."""
    #: Exposure, then clip to 1 and sRGB-encode. Colors below 1 are reproduced exactly (suits colormaps).
    STANDARD = 0
    #: Approximation of Blender's default "AgX" view: highlights roll off toward white instead of clipping
    AGX = 1


class PathTracePixelFilter(IntEnum):
    """How the samples of a path-traced pixel are spread over the image (:attr:`PathTraceSettings.pixel_filter`)."""
    #: Uniformly over the pixel
    BOX = 0
    #: Over the pixel and its neighbours with Blackman-Harris weights (Cycles' default)
    BLACKMAN_HARRIS = 1


_UINT32_MAX = 2**32 - 1


def _is_real(value) -> bool:
    """True for a real number (including numpy scalars) that is not a bool."""
    return isinstance(value, numbers.Real) and not isinstance(value, (bool, np.bool_))


def _check_real(value, name: str) -> None:
    if not _is_real(value):
        raise ValueError(f"{name} must be a number, got {type(value).__name__}")


def _check_bool(value, name: str) -> None:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a bool, got {type(value).__name__}")


def _check_uint(value, name: str) -> None:
    """Reject what ctypes would silently wrap into an unsigned 32-bit integer."""
    if not isinstance(value, numbers.Integral) or isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name} must be an integer, got {type(value).__name__}")
    if value < 0 or value > _UINT32_MAX:
        raise ValueError(f"{name} must lie between 0 and {_UINT32_MAX}, got {value}")


def _coerce_enum(value, enum_type, name: str):
    """Return ``value`` as a member of ``enum_type``, accepting the member itself or its integer value."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a {enum_type.__name__}, got {type(value).__name__}")
    try:
        return enum_type(value)
    except ValueError:
        valid = ", ".join(f"{member.name}={member.value}" for member in enum_type)
        raise ValueError(f"{name} must be one of {valid}, got {value}") from None


@dataclass
class PathTraceSettings:
    """Settings of a path-traced render, for :meth:`Visualizer.renderPathTraced` (helios-core v1.3.101+).

    The defaults are those of the C++ ``Visualizer::PathTraceSettings``.

    Attributes:
        samples_per_pixel: Number of light paths traced through each pixel (default 64). The noise falls
            as one over the square root of the number.
        max_bounces: Number of times a light path may be reflected or transmitted after the first surface
            it meets (default 8). 0 gives direct lighting only.
        exposure_stops: Exposure in stops applied before the view transform of a PNG or JPEG image, each
            stop doubling the brightness (default 0). Not applied to an EXR image. The OpenGL exposure set by
            :meth:`Visualizer.setExposure` does not affect path-traced images.
        seed: Seed of the random numbers (default 0). The same scene, view, lighting and settings give the
            same image on the same device.
        device: :class:`PathTraceDevice` to render on (default AUTO: a usable Vulkan GPU, else the CPU).
            :meth:`Visualizer.getLastPathTraceDevice` reports the device a render used.
        hardware_ray_tracing: Whether a GPU with ray-tracing hardware (Vulkan ray queries) uses it (default True).
        view_transform: :class:`PathTraceViewTransform` of a PNG or JPEG image (default AGX). Use STANDARD
            when colors carry meaning, such as primitives colored by data with a colormap.
        pixel_filter: :class:`PathTracePixelFilter` (default BLACKMAN_HARRIS).
        filter_width: Half-width in pixels of the Blackman-Harris filter (default 1.5); must be positive.
        aperture_diameter: Diameter of the lens aperture in scene units (default 0, a pinhole with everything
            in focus); a larger aperture gives depth of field.
        focus_distance: Distance along the viewing direction to the plane in focus, in scene units (default 0,
            which focuses on the camera's look-at point).
        write_aovs: Whether an EXR image also holds albedo, shading normal, depth ("Z") and Context UUID plus
            one ("primitive") channels (default False). Only for EXR images.
        denoise: Whether to pass the image through the Visualizer's own denoiser (default True).
        draw_overlays: Whether a PNG or JPEG image shows the Visualizer's overlays (colorbar, text, watermark)
            over the rendered scene (default True). EXR images never have them.

    Example:
        >>> settings = PathTraceSettings(samples_per_pixel=128, exposure_stops=-5.0)
        >>> settings.device = PathTraceDevice.CPU
    """
    samples_per_pixel: int = 64
    max_bounces: int = 8
    exposure_stops: float = 0.0
    seed: int = 0
    device: PathTraceDevice = PathTraceDevice.AUTO
    hardware_ray_tracing: bool = True
    view_transform: PathTraceViewTransform = PathTraceViewTransform.AGX
    pixel_filter: PathTracePixelFilter = PathTracePixelFilter.BLACKMAN_HARRIS
    filter_width: float = 1.5
    aperture_diameter: float = 0.0
    focus_distance: float = 0.0
    write_aovs: bool = False
    denoise: bool = True
    draw_overlays: bool = True

    def __post_init__(self):
        self.validate()

    def validate(self) -> None:
        """Check the field types, and convert integer enum values to their enum members.

        Value ranges that need the scene (for example a positive ``filter_width``) are checked by the
        native library when rendering.

        Raises:
            ValueError: If a field has the wrong type, an unsigned field is negative or too large, or an
                enum field is not one of its values
        """
        for name in ("samples_per_pixel", "max_bounces", "seed"):
            _check_uint(getattr(self, name), f"PathTraceSettings.{name}")
        for name in ("exposure_stops", "filter_width", "aperture_diameter", "focus_distance"):
            _check_real(getattr(self, name), f"PathTraceSettings.{name}")
        for name in ("hardware_ray_tracing", "write_aovs", "denoise", "draw_overlays"):
            _check_bool(getattr(self, name), f"PathTraceSettings.{name}")
        self.device = _coerce_enum(self.device, PathTraceDevice, "PathTraceSettings.device")
        self.view_transform = _coerce_enum(self.view_transform, PathTraceViewTransform, "PathTraceSettings.view_transform")
        self.pixel_filter = _coerce_enum(self.pixel_filter, PathTracePixelFilter, "PathTraceSettings.pixel_filter")


def _default_ground_color() -> RGBcolor:
    return RGBcolor(0.55, 0.45, 0.35)


@dataclass
class PathTraceNishitaSky:
    """Settings of the physical sky of path-traced renders, for :meth:`Visualizer.setPathTraceSkyNishita`
    (helios-core v1.3.101+).

    The parameters have the meanings of those of the Nishita sky texture in Blender. The sun lies in the
    direction set by :meth:`Visualizer.setLightDirection`. The defaults are those of the C++
    ``Visualizer::PathTraceNishitaSky``: a clear day at sea level.

    Attributes:
        strength: Multiplier of the whole sky, sun included (default 1).
        sun_intensity: Multiplier of the sun disc only (default 1). 0.8 brings the sunlight close to Blender's.
        sun_disc: Whether the sky includes the sun disc, which then lights the scene and is seen by the
            camera (default True).
        sun_angular_diameter_degrees: Angular diameter of the sun disc in **degrees** (default 0.545), which
            sets how soft shadow edges are. Must lie strictly between 0 and 180.
        altitude: Height of the observer above sea level in meters, from 0 to below 60 km (default 0).
        air_density: Multiplier of the density of air molecules (default 1). Not negative.
        dust_density: Multiplier of the density of aerosols (default 1, a clear day); larger values give a
            hazier sky and a dimmer sun. Not negative.
        ozone_density: Multiplier of the density of ozone (default 1). Not negative.
        ground_color: RGBcolor (sRGB-encoded) of the ground below the horizon, used as its albedo (default a
            mid soil brown, RGBcolor(0.55, 0.45, 0.35)).
        fade_ground_in_view: Whether the camera, looking below the horizon past the scene, sees the horizon's
            color fade to black as in Blender rather than the ground itself (default True). Light reaching
            surfaces from the ground is the same either way.

    Example:
        >>> sky = PathTraceNishitaSky(dust_density=2.0)  # a little hazier than a clear day
        >>> vis.setPathTraceSkyNishita(sky)
    """
    strength: float = 1.0
    sun_intensity: float = 1.0
    sun_disc: bool = True
    sun_angular_diameter_degrees: float = 0.545
    altitude: float = 0.0
    air_density: float = 1.0
    dust_density: float = 1.0
    ozone_density: float = 1.0
    ground_color: RGBcolor = field(default_factory=_default_ground_color)
    fade_ground_in_view: bool = True

    def __post_init__(self):
        self.validate()

    def validate(self) -> None:
        """Check the field types. Value ranges are checked by the native library.

        Raises:
            ValueError: If a field has the wrong type
        """
        for name in ("strength", "sun_intensity", "sun_angular_diameter_degrees", "altitude", "air_density",
                     "dust_density", "ozone_density"):
            _check_real(getattr(self, name), f"PathTraceNishitaSky.{name}")
        for name in ("sun_disc", "fade_ground_in_view"):
            _check_bool(getattr(self, name), f"PathTraceNishitaSky.{name}")
        if not isinstance(self.ground_color, RGBcolor):
            raise ValueError(f"PathTraceNishitaSky.ground_color must be an RGBcolor, got {type(self.ground_color).__name__}")


class Visualizer:
    """
    High-level interface for 3D visualization and rendering.
    
    This class provides a user-friendly wrapper around the native Helios
    visualizer plugin with automatic plugin availability checking and
    graceful error handling.
    
    The visualizer provides OpenGL-based 3D rendering with interactive controls,
    image export, and comprehensive scene configuration options.
    """
    
    # Lighting model constants
    LIGHTING_NONE = 0
    LIGHTING_PHONG = 1
    LIGHTING_PHONG_SHADOWED = 2
    
    # Colormap constants (matching C++ enum values)
    COLORMAP_HOT = 0
    COLORMAP_COOL = 1
    COLORMAP_RAINBOW = 2
    COLORMAP_LAVA = 3
    COLORMAP_PARULA = 4
    COLORMAP_GRAY = 5
    COLORMAP_LINES = 7
    COLORMAP_ALGAE = 8
    COLORMAP_GREEN = 9
    
    def __init__(self, width: int, height: int, antialiasing_samples: int = 4, headless: bool = False):
        """
        Initialize Visualizer with graceful plugin handling.

        Args:
            width: Window width in pixels
            height: Window height in pixels
            antialiasing_samples: Number of antialiasing samples (default: 4). Pass 0 to
                disable antialiasing, which is required for exact color reproduction --
                see :meth:`enableExactColorMode`.
            headless: Enable headless mode for offscreen rendering (default: False)

        Raises:
            VisualizerError: If visualizer plugin is not available
            ValueError: If parameters are invalid
        """
        # Validate parameter types first
        if not isinstance(width, _INT_TYPE):
            raise ValueError(f"Width must be an integer, got {type(width).__name__}")
        if not isinstance(height, _INT_TYPE):
            raise ValueError(f"Height must be an integer, got {type(height).__name__}")
        if not isinstance(antialiasing_samples, _INT_TYPE):
            raise ValueError(f"Antialiasing samples must be an integer, got {type(antialiasing_samples).__name__}")
        if not isinstance(headless, bool):
            raise ValueError(f"Headless must be a boolean, got {type(headless).__name__}")

        # Validate parameter values
        if width <= 0 or height <= 0:
            raise ValueError("Width and height must be positive integers")
        if antialiasing_samples < 0:
            raise ValueError(
                f"Antialiasing samples must be non-negative, got {antialiasing_samples}. "
                "Pass 0 to disable antialiasing.")
        
        self.width = width
        self.height = height
        self.antialiasing_samples = antialiasing_samples
        self.headless = headless
        self.visualizer = None
        
        # Check plugin availability using registry
        registry = get_plugin_registry()
        
        if not registry.is_plugin_available('visualizer'):
            # Get helpful information about the missing plugin
            available_plugins = registry.get_available_plugins()
            
            error_msg = (
                "Visualizer requires the 'visualizer' plugin which is not available.\n\n"
                "The visualizer plugin provides OpenGL-based 3D rendering and visualization.\n"
                "System requirements:\n"
                "- OpenGL 3.3 or higher\n"
                "- GLFW library for window management\n"
                "- FreeType library for text rendering\n"
                "- Display/graphics drivers (X11 on Linux, native on Windows/macOS)\n\n"
                "To enable visualization:\n"
                "1. Build PyHelios with visualizer plugin:\n"
                "   build_scripts/build_helios --plugins visualizer\n"
                f"\nCurrently available plugins: {available_plugins}"
            )
            
            # Add platform-specific installation hints
            import platform
            system = platform.system().lower()
            if 'linux' in system:
                error_msg += (
                    "\n\nLinux installation hints:\n"
                    "- Ubuntu/Debian: sudo apt-get install libx11-dev xorg-dev libgl1-mesa-dev libglu1-mesa-dev\n"
                    "- CentOS/RHEL: sudo yum install libX11-devel mesa-libGL-devel mesa-libGLU-devel"
                )
            elif 'darwin' in system:
                error_msg += (
                    "\n\nmacOS installation hints:\n"
                    "- Install XQuartz: brew install --cask xquartz\n"
                    "- OpenGL should be available by default"
                )
            elif 'windows' in system:
                error_msg += (
                    "\n\nWindows installation hints:\n"
                    "- OpenGL drivers should be provided by graphics card drivers\n"
                    "- Visual Studio runtime may be required"
                )
            
            raise VisualizerError(error_msg)
        
        try:
            # Always use the explicit-sample constructor: create_visualizer()
            # hardcodes 4 samples on the C++ side, so routing through it would
            # silently ignore the requested count (including a request to disable
            # antialiasing, which exact color mode depends on).
            self.visualizer = visualizer_wrapper.create_visualizer_with_antialiasing(
                width, height, antialiasing_samples, headless
            )

                
            if self.visualizer is None:
                raise VisualizerError(
                    "Failed to create Visualizer instance. "
                    "This may indicate a problem with graphics drivers or OpenGL initialization."
                )
            logger.info(f"Visualizer created successfully ({width}x{height}, AA:{antialiasing_samples}, headless:{headless})")
            
        except Exception as e:
            raise VisualizerError(f"Failed to initialize Visualizer: {e}")
    
    def _check_context_alive(self):
        """Raise if a Context was loaded and has since been destroyed."""
        if getattr(self, "_context", None) is not None:
            check_context_alive(self._context, "Visualizer")

    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_value, traceback):
        """Context manager exit with proper cleanup."""
        if self.visualizer is not None:
            try:
                visualizer_wrapper.destroy_visualizer(self.visualizer)
                logger.debug("Visualizer destroyed successfully")
            except Exception as e:
                logger.warning(f"Error destroying Visualizer: {e}")
            finally:
                self.visualizer = None
    
    @validate_build_geometry_params
    def buildContextGeometry(self, context: Context, uuids: Optional[List[int]] = None) -> None:
        """
        Build Context geometry in the visualizer.
        
        This method loads geometry from a Helios Context into the visualizer
        for rendering. If no UUIDs are specified, all geometry is loaded.
        
        Args:
            context: Helios Context instance containing geometry
            uuids: Optional list of primitive UUIDs to visualize (default: all)
            
        Raises:
            VisualizerError: If geometry building fails
            ValueError: If parameters are invalid
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        if not isinstance(context, Context):
            raise ValueError("context must be a Context instance")

        # Retain a reference to the Context. The native visualizer stores the raw
        # Context* and only dereferences it later, at render time, so without this
        # a temporary Context (e.g. buildContextGeometry(make_scene())) would be
        # garbage collected before the first plot call and crash the interpreter.
        self._context = context

        try:
            if uuids is None:
                # Load all geometry
                visualizer_wrapper.build_context_geometry(self.visualizer, context.getNativePtr())
                logger.debug("Built all Context geometry in visualizer")
            else:
                # Load specific UUIDs
                if not uuids:
                    raise ValueError("UUIDs list cannot be empty")
                visualizer_wrapper.build_context_geometry_uuids(
                    self.visualizer, context.getNativePtr(), uuids
                )
                logger.debug(f"Built {len(uuids)} primitives in visualizer")
                
        except Exception as e:
            raise VisualizerError(f"Failed to build Context geometry: {e}")
    
    def plotInteractive(self) -> None:
        """
        Open interactive visualization window.
        
        This method opens a window with the current scene and allows user
        interaction (camera rotation, zooming, etc.). The program will pause
        until the window is closed by the user.
        
        Interactive controls:
        - Mouse scroll: Zoom in/out
        - Left mouse + drag: Rotate camera
        - Right mouse + drag: Pan camera
        - Arrow keys: Camera movement
        - +/- keys: Zoom in/out
        
        Raises:
            VisualizerError: If visualization fails, or if the Visualizer was
                constructed with ``headless=True`` (helios-core 1.3.85+ raises rather
                than driving a window that was never shown or does not exist)
        """
        self._check_context_alive()
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        
        try:
            visualizer_wrapper.plot_interactive(self.visualizer)
            logger.debug("Interactive visualization completed")
        except Exception as e:
            raise VisualizerError(f"Interactive visualization failed: {e}")
    
    def plotUpdate(self) -> None:
        """
        Update visualization (non-interactive).

        This method updates the visualization window without user interaction.
        The program continues immediately after rendering. Useful for batch
        processing or creating image sequences.

        In headless mode, automatically hides the window to prevent graphics driver crashes on some platforms.

        Raises:
            VisualizerError: If visualization update fails
        """
        self._check_context_alive()
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")

        try:
            # In headless mode, hide the window to avoid OpenGL/Metal crashes on macOS
            visualizer_wrapper.plot_update(self.visualizer, hide_window=self.headless)
            logger.debug("Visualization updated")
        except Exception as e:
            raise VisualizerError(f"Visualization update failed: {e}")
    
    @validate_print_window_params
    def printWindow(self, filename: str, image_format: Optional[str] = None) -> None:
        """
        Save current visualization to image file.

        This method exports the current visualization to an image file.
        Starting from v1.3.53, supports both JPEG and PNG formats.

        The frame is rendered as part of the capture (helios-core 1.3.85+), so it is
        not necessary to call :meth:`plotUpdate` beforehand: handing the Visualizer a
        Context with :meth:`buildContextGeometry` and calling this straight away
        produces a correct image. Calling :meth:`plotUpdate` first is harmless but
        redundant. The navigation gizmo is always absent from the captured image.

        Args:
            filename: Output filename for image
                     Can be absolute or relative to user's current working directory
                     Extension (.jpg, .png) is recommended but not required
            image_format: Image format - "jpeg" or "png" (v1.3.53+).
                         If None, automatically detects from filename extension.
                         Defaults to "jpeg" if not detectable from extension.

        Raises:
            VisualizerError: If image saving fails
            ValueError: If filename or format is invalid

        Note:
            PNG format is required to preserve transparent backgrounds when using
            setBackgroundTransparent(). JPEG format will render transparent areas as black.

        Example:
            >>> visualizer.printWindow("output.jpg")  # Auto-detects JPEG
            >>> visualizer.printWindow("output.png")  # Auto-detects PNG
            >>> visualizer.printWindow("output.img", image_format="png")  # Explicit PNG
        """
        self._check_context_alive()
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        if not filename:
            raise ValueError("Filename cannot be empty")

        # Resolve filename relative to user's working directory
        resolved_filename = _resolve_user_path(filename)

        # Auto-detect format from extension if not specified
        if image_format is None:
            if resolved_filename.lower().endswith('.png'):
                image_format = 'png'
            elif resolved_filename.lower().endswith(('.jpg', '.jpeg')):
                image_format = 'jpeg'
            else:
                # Default to jpeg for backward compatibility
                image_format = 'jpeg'
                logger.debug(f"No format specified and extension not recognized, defaulting to JPEG")

        # Validate format
        if image_format.lower() not in ['jpeg', 'png']:
            raise ValueError(f"Image format must be 'jpeg' or 'png', got '{image_format}'")

        try:
            # Try using the new format-aware function (v1.3.53+)
            try:
                visualizer_wrapper.print_window_with_format(
                    self.visualizer,
                    resolved_filename,
                    image_format
                )
                logger.debug(f"Visualization saved to {resolved_filename} ({image_format.upper()} format)")
            except (AttributeError, NotImplementedError):
                # Fallback to old function for older Helios versions
                if image_format.lower() != 'jpeg':
                    logger.warning(
                        "PNG format requested but not available in current Helios version. "
                        "Falling back to JPEG format. Update to Helios v1.3.53+ for PNG support."
                    )
                visualizer_wrapper.print_window(self.visualizer, resolved_filename)
                logger.debug(f"Visualization saved to {resolved_filename} (JPEG format - legacy mode)")
        except Exception as e:
            raise VisualizerError(f"Failed to save image: {e}")
    
    def closeWindow(self) -> None:
        """
        Close visualization window.
        
        This method closes any open visualization window. It's safe to call
        even if no window is open.
        
        Raises:
            VisualizerError: If window closing fails
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        
        try:
            visualizer_wrapper.close_window(self.visualizer)
            logger.debug("Visualization window closed")
        except Exception as e:
            raise VisualizerError(f"Failed to close window: {e}")
    
    def setCameraPosition(self, position: vec3, lookAt: vec3) -> None:
        """
        Set camera position using Cartesian coordinates.
        
        Args:
            position: Camera position as vec3 in world coordinates
            lookAt: Camera look-at point as vec3 in world coordinates
            
        Raises:
            VisualizerError: If camera positioning fails
            ValueError: If parameters are invalid
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        
        # Validate DataType parameters
        if not isinstance(position, vec3):
            raise ValueError(f"Position must be a vec3, got {type(position).__name__}")
        if not isinstance(lookAt, vec3):
            raise ValueError(f"LookAt must be a vec3, got {type(lookAt).__name__}")
        
        try:
            visualizer_wrapper.set_camera_position(self.visualizer, position, lookAt)
            logger.debug(f"Camera position set to ({position.x}, {position.y}, {position.z}), looking at ({lookAt.x}, {lookAt.y}, {lookAt.z})")
        except Exception as e:
            raise VisualizerError(f"Failed to set camera position: {e}")
    
    def setCameraPositionSpherical(self, angle: SphericalCoord, lookAt: vec3) -> None:
        """
        Set camera position using spherical coordinates.
        
        Args:
            angle: Camera position as SphericalCoord (radius, elevation, azimuth)
            lookAt: Camera look-at point as vec3 in world coordinates
            
        Raises:
            VisualizerError: If camera positioning fails
            ValueError: If parameters are invalid
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        
        # Validate DataType parameters
        if not isinstance(angle, SphericalCoord):
            raise ValueError(f"Angle must be a SphericalCoord, got {type(angle).__name__}")
        if not isinstance(lookAt, vec3):
            raise ValueError(f"LookAt must be a vec3, got {type(lookAt).__name__}")
        
        try:
            visualizer_wrapper.set_camera_position_spherical(self.visualizer, angle, lookAt)
            logger.debug(f"Camera position set to spherical (r={angle.radius}, el={angle.elevation}, az={angle.azimuth}), looking at ({lookAt.x}, {lookAt.y}, {lookAt.z})")
        except Exception as e:
            raise VisualizerError(f"Failed to set camera position (spherical): {e}")
    
    def setBackgroundColor(self, color: RGBcolor) -> None:
        """
        Set background color.
        
        Args:
            color: Background color as RGBcolor with values in range [0, 1]
            
        Raises:
            VisualizerError: If color setting fails
            ValueError: If color values are invalid
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        
        # Validate DataType parameter
        if not isinstance(color, RGBcolor):
            raise ValueError(f"Color must be an RGBcolor, got {type(color).__name__}")
        
        # Validate color range
        if not (0 <= color.r <= 1 and 0 <= color.g <= 1 and 0 <= color.b <= 1):
            raise ValueError(f"Color components ({color.r}, {color.g}, {color.b}) must be in range [0, 1]")
        
        try:
            visualizer_wrapper.set_background_color(self.visualizer, color)
            logger.debug(f"Background color set to ({color.r}, {color.g}, {color.b})")
        except Exception as e:
            raise VisualizerError(f"Failed to set background color: {e}")

    def setBackgroundTransparent(self) -> None:
        """
        Enable transparent background mode (v1.3.53+).

        Sets the background to transparent with checkerboard pattern display.
        Requires PNG output format to preserve transparency.

        Note: When using transparent background, use printWindow() with PNG
        format to save transparent images.

        Raises:
            VisualizerError: If transparent background setting fails
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")

        try:
            visualizer_wrapper.set_background_transparent(self.visualizer)
            logger.debug("Background set to transparent mode")
        except Exception as e:
            raise VisualizerError(f"Failed to set transparent background: {e}")

    def setBackgroundImage(self, texture_file: str) -> None:
        """
        Set custom background image texture (v1.3.53+).

        Args:
            texture_file: Path to background image file
                         Can be absolute or relative to working directory

        Raises:
            VisualizerError: If background image setting fails
            ValueError: If texture file path is invalid
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")

        if not texture_file or not isinstance(texture_file, str):
            raise ValueError("Texture file path must be a non-empty string")

        # Resolve texture file path relative to user's working directory
        resolved_path = _resolve_user_path(texture_file)

        try:
            visualizer_wrapper.set_background_image(self.visualizer, resolved_path)
            logger.debug(f"Background image set to {resolved_path}")
        except Exception as e:
            raise VisualizerError(f"Failed to set background image: {e}")

    def setBackgroundSkyTexture(self, texture_file: Optional[str] = None, divisions: int = 50) -> None:
        """
        Set sky sphere texture background with automatic scaling (v1.3.53+).

        Creates a sky sphere that automatically scales with the scene.
        Replaces the deprecated addSkyDomeByCenter() method.

        Args:
            texture_file: Path to spherical/equirectangular texture image
                         If None, uses default gradient sky texture
            divisions: Number of sphere tessellation divisions (default: 50)
                      Higher values create smoother sphere but use more GPU

        Raises:
            VisualizerError: If sky texture setting fails
            ValueError: If parameters are invalid

        Example:
            >>> visualizer.setBackgroundSkyTexture()  # Default gradient sky
            >>> visualizer.setBackgroundSkyTexture("sky_hdri.jpg", divisions=100)
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")

        if not isinstance(divisions, _INT_TYPE) or divisions <= 0:
            raise ValueError("Divisions must be a positive integer")

        # Resolve texture file path if provided
        resolved_path = None
        if texture_file:
            if not isinstance(texture_file, str):
                raise ValueError("Texture file must be a string")
            resolved_path = _resolve_user_path(texture_file)

        try:
            # resolved_path is already absolute when the caller supplied one; the
            # default sky texture is a packaged asset the native code resolves
            # through HELIOS_BUILD.
            visualizer_wrapper.set_background_sky_texture(
                self.visualizer,
                resolved_path,
                divisions
            )
            if resolved_path:
                logger.debug(f"Sky texture background set: {resolved_path}, divisions={divisions}")
            else:
                logger.debug(f"Default sky texture background set with divisions={divisions}")
        except Exception as e:
            raise VisualizerError(f"Failed to set sky texture background: {e}")

    def setLightDirection(self, direction: vec3) -> None:
        """
        Set light direction.

        Args:
            direction: Vector pointing from the scene toward the light source; for example,
                ``vec3(0, 0, 1)`` places the light directly overhead. It does not need to be a
                unit vector.
            
        Raises:
            VisualizerError: If light direction setting fails
            ValueError: If direction is invalid
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        
        # Validate DataType parameter
        if not isinstance(direction, vec3):
            raise ValueError(f"Direction must be a vec3, got {type(direction).__name__}")
        
        # Check for zero vector
        if direction.x == 0 and direction.y == 0 and direction.z == 0:
            raise ValueError("Light direction cannot be zero vector")
        
        try:
            visualizer_wrapper.set_light_direction(self.visualizer, direction)
            logger.debug(f"Light direction set to ({direction.x}, {direction.y}, {direction.z})")
        except Exception as e:
            raise VisualizerError(f"Failed to set light direction: {e}")
    
    def setLightingModel(self, lighting_model: Union[int, str]) -> None:
        """
        Set lighting model.
        
        Args:
            lighting_model: Lighting model, either:
                - 0 or "none": No lighting
                - 1 or "phong": Phong shading
                - 2 or "phong_shadowed": Phong shading with shadows
            
        Raises:
            VisualizerError: If lighting model setting fails
            ValueError: If lighting model is invalid
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        
        # Convert string to integer if needed
        if isinstance(lighting_model, str):
            lighting_model_lower = lighting_model.lower()
            if lighting_model_lower in ['none', 'no', 'off']:
                lighting_model = self.LIGHTING_NONE
            elif lighting_model_lower in ['phong', 'phong_lighting']:
                lighting_model = self.LIGHTING_PHONG
            elif lighting_model_lower in ['phong_shadowed', 'phong_shadows', 'shadowed']:
                lighting_model = self.LIGHTING_PHONG_SHADOWED
            else:
                raise ValueError(f"Unknown lighting model string: {lighting_model}")
        
        # Validate integer value
        if lighting_model not in [self.LIGHTING_NONE, self.LIGHTING_PHONG, self.LIGHTING_PHONG_SHADOWED]:
            raise ValueError(f"Lighting model must be 0 (NONE), 1 (PHONG), or 2 (PHONG_SHADOWED), got {lighting_model}")
        
        try:
            visualizer_wrapper.set_lighting_model(self.visualizer, lighting_model)
            model_names = {0: "NONE", 1: "PHONG", 2: "PHONG_SHADOWED"}
            logger.debug(f"Lighting model set to {model_names.get(lighting_model, lighting_model)}")
        except Exception as e:
            raise VisualizerError(f"Failed to set lighting model: {e}")
    
    def colorContextPrimitivesByData(self, data_name: str, uuids: Optional[List[int]] = None) -> None:
        """
        Color context primitives based on primitive data values.
        
        This method maps primitive data values to colors using the current colormap.
        The visualization will be updated to show data variations across primitives.
        
        The data must have been previously set on the primitives in the Context using
        context.setPrimitiveDataFloat(UUID, data_name, value) before calling this method.
        
        Args:
            data_name: Name of the primitive data to use for coloring.
                      This should match the data label used with setPrimitiveDataFloat().
            uuids: Optional list of specific primitive UUIDs to color.
                   If None, all primitives in context will be colored.
                   
        Raises:
            VisualizerError: If visualizer is not initialized or operation fails
            ValueError: If data_name is invalid or UUIDs are malformed
            
        Example:
            >>> # Set data on primitives in context
            >>> context.setPrimitiveDataFloat(patch_uuid, "radiation_flux_SW", 450.2)
            >>> context.setPrimitiveDataFloat(triangle_uuid, "radiation_flux_SW", 320.1)
            >>> 
            >>> # Build geometry and color by data
            >>> visualizer.buildContextGeometry(context)
            >>> visualizer.colorContextPrimitivesByData("radiation_flux_SW")
            >>> visualizer.plotInteractive()
            
            >>> # Color only specific primitives
            >>> visualizer.colorContextPrimitivesByData("temperature", [uuid1, uuid2, uuid3])
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not data_name or not isinstance(data_name, str):
            raise ValueError("Data name must be a non-empty string")
        
        try:
            if uuids is None:
                # Color all primitives
                visualizer_wrapper.color_context_primitives_by_data(self.visualizer, data_name)
                logger.debug(f"Colored all primitives by data: {data_name}")
            else:
                # Color specific primitives
                if not isinstance(uuids, (list, tuple)) or not uuids:
                    raise ValueError("UUIDs must be a non-empty list or tuple")
                if not all(isinstance(uuid, _INT_TYPE) and uuid >= 0 for uuid in uuids):
                    raise ValueError("All UUIDs must be non-negative integers")
                
                visualizer_wrapper.color_context_primitives_by_data_uuids(self.visualizer, data_name, list(uuids))
                logger.debug(f"Colored {len(uuids)} primitives by data: {data_name}")
        
        except ValueError:
            # Re-raise ValueError as is
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to color primitives by data '{data_name}': {e}")

    # Camera Control Methods

    def setCameraFieldOfView(self, angle_FOV: float) -> None:
        """
        Set the camera's vertical field of view in degrees. The default is 45 degrees.

        The angle spans the image from its top edge to its bottom edge; the horizontal field of
        view follows from the framebuffer's aspect ratio. A pinhole camera with a focal length of
        f pixels and an image H pixels high has a vertical field of view of 2*atan(H/(2f)).

        Args:
            angle_FOV: Vertical field of view angle in degrees
            
        Raises:
            ValueError: If angle is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        try:
            float(angle_FOV)
        except (TypeError, ValueError):
            raise ValueError("Field of view angle must be numeric")
        if angle_FOV <= 0 or angle_FOV >= 180:
            raise ValueError("Field of view angle must be between 0 and 180 degrees")
        
        try:
            helios_lib.setCameraFieldOfView(self.visualizer, ctypes.c_float(angle_FOV))
        except Exception as e:
            raise VisualizerError(f"Failed to set camera field of view: {e}")

    def setCameraUpDirection(self, up: vec3) -> None:
        """
        Set the world direction that appears up in the image, fixing the camera's roll.

        By default the roll is chosen automatically: world +z is up in the image, except for a
        camera looking within about 2.6 degrees of straight up or down, where world +y is up
        instead. That rule cannot express every camera, so a camera reproducing a real one sets
        its up direction here. Only the component perpendicular to the viewing direction matters.
        It must not be parallel to the viewing direction when the frame is rendered, or rendering
        raises an error.

        Args:
            up: Direction, in world coordinates, that should point toward the top of the image.
                Need not be a unit vector.

        Raises:
            ValueError: If ``up`` is not a vec3, or is zero or non-finite
            NotImplementedError: If the native library predates helios-core v1.3.96
            VisualizerError: If the operation fails

        Example:
            >>> vis.setCameraPosition(vec3(0, -5, 1), vec3(0, 0, 1))
            >>> vis.setCameraUpDirection(vec3(1, 0, 0))   # camera rolled 90 degrees
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(up, vec3):
            raise ValueError(f"up must be a vec3, got {type(up).__name__}")
        if not all(math.isfinite(c) for c in (up.x, up.y, up.z)):
            raise ValueError("up must have finite components")
        if up.x == 0 and up.y == 0 and up.z == 0:
            raise ValueError("up must not be the zero vector")
        try:
            visualizer_wrapper.set_camera_up_direction(self.visualizer, [up.x, up.y, up.z])
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to set camera up direction: {e}")

    def clearCameraUpDirection(self) -> None:
        """
        Return to choosing the camera's up direction automatically (the default).

        See :meth:`setCameraUpDirection`.

        Raises:
            NotImplementedError: If the native library predates helios-core v1.3.96
            VisualizerError: If the operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.clear_camera_up_direction(self.visualizer)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to clear camera up direction: {e}")

    def setCameraPrincipalPoint(self, column: float, row: float) -> None:
        """
        Set where the camera's optical axis meets the image, in framebuffer pixels.

        By default the optical axis passes through the centre of the image. A calibrated camera's
        principal point is usually a few pixels off centre, and a crop moves it further. The
        position is given in the pixel coordinates of the images and maps the Visualizer reads
        back: column from the left edge and row from the top edge, so that
        ``(width/2, height/2)`` is the default. The field of view set by
        :meth:`setCameraFieldOfView` keeps its meaning as the angle subtended by the image
        height; only where the image is centred changes.

        Together with :meth:`setCameraFieldOfView` and :meth:`setCameraUpDirection` this lets the
        Visualizer reproduce a real pinhole camera.

        Args:
            column: Horizontal position of the principal point in pixels, from the left edge
            row: Vertical position of the principal point in pixels, from the top edge

        Raises:
            ValueError: If ``column`` or ``row`` is not a finite number
            NotImplementedError: If the native library predates helios-core v1.3.96
            VisualizerError: If the operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        for name, v in (("column", column), ("row", row)):
            if isinstance(v, bool) or not isinstance(v, numbers.Real) or not math.isfinite(v):
                raise ValueError(f"{name} must be a finite number, got {v!r}")
        try:
            visualizer_wrapper.set_camera_principal_point(self.visualizer, float(column), float(row))
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to set camera principal point: {e}")

    def getCameraPosition(self) -> Tuple[vec3, vec3]:
        """
        Get current camera position and look-at point.
        
        Returns:
            Tuple of (camera_position, look_at_point) as vec3 objects
            
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            # Prepare output arrays
            camera_pos = (ctypes.c_float * 3)()
            look_at = (ctypes.c_float * 3)()
            
            helios_lib.getCameraPosition(self.visualizer, camera_pos, look_at)
            
            return (vec3(camera_pos[0], camera_pos[1], camera_pos[2]),
                    vec3(look_at[0], look_at[1], look_at[2]))
        except Exception as e:
            raise VisualizerError(f"Failed to get camera position: {e}")

    def getBackgroundColor(self) -> RGBcolor:
        """
        Get current background color.
        
        Returns:
            Background color as RGBcolor object
            
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            # Prepare output array
            color = (ctypes.c_float * 3)()
            
            helios_lib.getBackgroundColor(self.visualizer, color)
            
            return RGBcolor(color[0], color[1], color[2])
        except Exception as e:
            raise VisualizerError(f"Failed to get background color: {e}")

    # Lighting Control Methods

    def setLightIntensityFactor(self, intensity_factor: float) -> None:
        """
        Set light intensity scaling factor.

        Scales the directional light and the ambient light. It does **not** scale the sphere,
        rectangle and disk light sources (helios-core v1.3.101+), whose brightness is set for each
        one with :meth:`setLightSourceIntensity`. :meth:`setExposure` brightens or darkens the whole
        image.

        Args:
            intensity_factor: Light intensity scaling factor (typically 0.1 to 10.0)
            
        Raises:
            ValueError: If intensity factor is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(intensity_factor, _NUMERIC_TYPES):
            raise ValueError("Light intensity factor must be numeric")
        if intensity_factor <= 0:
            raise ValueError("Light intensity factor must be positive")
        
        try:
            helios_lib.setLightIntensityFactor(self.visualizer, ctypes.c_float(intensity_factor))
        except Exception as e:
            raise VisualizerError(f"Failed to set light intensity factor: {e}")

    # Window and Display Methods

    def getWindowSize(self) -> Tuple[int, int]:
        """
        Get window size in pixels.
        
        Returns:
            Tuple of (width, height) in pixels
            
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            width = ctypes.c_uint()
            height = ctypes.c_uint()
            
            helios_lib.getWindowSize(self.visualizer, ctypes.byref(width), ctypes.byref(height))
            
            return (width.value, height.value)
        except Exception as e:
            raise VisualizerError(f"Failed to get window size: {e}")

    def getFramebufferSize(self) -> Tuple[int, int]:
        """
        Get framebuffer size in pixels.
        
        Returns:
            Tuple of (width, height) in pixels
            
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            width = ctypes.c_uint()
            height = ctypes.c_uint()
            
            helios_lib.getFramebufferSize(self.visualizer, ctypes.byref(width), ctypes.byref(height))
            
            return (width.value, height.value)
        except Exception as e:
            raise VisualizerError(f"Failed to get framebuffer size: {e}")

    def printWindowDefault(self) -> None:
        """
        Print window with default filename.
        
        Raises:
            VisualizerError: If operation fails
        """
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.printWindowDefault(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to print window: {e}")

    def displayImageFromPixels(self, pixel_data: List[int], width: int, height: int) -> None:
        """
        Display image from RGBA pixel data.
        
        Args:
            pixel_data: RGBA pixel data as list of integers (0-255)
            width: Image width in pixels
            height: Image height in pixels
            
        Raises:
            ValueError: If parameters are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(pixel_data, (list, tuple)):
            raise ValueError("Pixel data must be a list or tuple")
        if not isinstance(width, _INT_TYPE) or width <= 0:
            raise ValueError("Width must be a positive integer")
        if not isinstance(height, _INT_TYPE) or height <= 0:
            raise ValueError("Height must be a positive integer")
        
        expected_size = width * height * 4  # RGBA format
        if len(pixel_data) != expected_size:
            raise ValueError(f"Pixel data size mismatch: expected {expected_size}, got {len(pixel_data)}")
        
        try:
            # Convert to ctypes array
            pixel_array = (ctypes.c_ubyte * len(pixel_data))(*pixel_data)
            helios_lib.displayImageFromPixels(self.visualizer, pixel_array, width, height)
        except Exception as e:
            raise VisualizerError(f"Failed to display image from pixels: {e}")

    def displayImageFromFile(self, filename: str) -> None:
        """
        Display image from file.
        
        Args:
            filename: Path to image file
            
        Raises:
            ValueError: If filename is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Filename must be a non-empty string")
        
        try:
            helios_lib.displayImageFromFile(self.visualizer, filename.encode('utf-8'))
        except Exception as e:
            raise VisualizerError(f"Failed to display image from file '{filename}': {e}")

    def displayImageWithBoundingBoxes(self, image_file: str, bbox_file: str,
                                      classes_file: str = "", line_width: float = 2.0,
                                      fontsize: int = 12) -> None:
        """
        Display an image with YOLO bounding boxes overlaid.

        Each box is drawn as a colored outline with its class name on a filled chip in
        the box's top-left corner. Boxes are colored by class ID from a fixed palette of
        seven colors, so classes whose IDs differ by a multiple of seven share a color.

        This reads the annotation format written by
        :meth:`pyhelios.RadiationModel.writeImageBoundingBoxes`.

        Args:
            image_file: Path to the image file (JPEG or PNG)
            bbox_file: Path to the YOLO-format bounding box annotation file
            classes_file: Path to the class name file. If empty (the default), a file
                named "classes.txt" beside ``bbox_file`` is used when one exists;
                otherwise boxes are labeled with their numeric class ID.
            line_width: Width of the box outlines in screen pixels
            fontsize: Size of the class label font in points

        Raises:
            ValueError: If a path is not a non-empty string, or a numeric argument is out of range
            VisualizerError: If the operation fails

        Note:
            Like :meth:`displayImageFromFile`, this clears any existing geometry and does
            not return until the window is closed.

        Example:
            >>> vis.displayImageWithBoundingBoxes("scene.jpeg", "scene.txt")
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        if not isinstance(image_file, str) or not image_file.strip():
            raise ValueError("Image file must be a non-empty string")
        if not isinstance(bbox_file, str) or not bbox_file.strip():
            raise ValueError("Bounding box file must be a non-empty string")
        if classes_file and not isinstance(classes_file, str):
            raise ValueError(
                f"Classes file must be a string, got {type(classes_file).__name__}")
        if line_width <= 0:
            raise ValueError(f"Line width must be positive, got {line_width}")
        if not isinstance(fontsize, _INT_TYPE) or fontsize <= 0:
            raise ValueError(f"Font size must be a positive integer, got {fontsize}")

        try:
            visualizer_wrapper.display_image_with_bounding_boxes(
                self.visualizer,
                _resolve_user_path(image_file),
                _resolve_user_path(bbox_file),
                _resolve_user_path(classes_file) if classes_file else "",
                float(line_width), int(fontsize))
        except Exception as e:
            raise VisualizerError(
                f"Failed to display image '{image_file}' with bounding boxes: {e}")

    def displayImageWithSegmentationMasks(self, image_file: str, mask_file: str,
                                          fill_opacity: float = 0.4, line_width: float = 2.0,
                                          fontsize: int = 12, show_labels: bool = True) -> None:
        """
        Display an image with COCO segmentation masks overlaid.

        Each mask is drawn as a translucent filled polygon with a solid outline and its
        class name on a filled chip. Masks are colored by their position in the file
        rather than by class, so two touching objects of the same class stay
        distinguishable.

        This reads the annotation format written by
        :meth:`pyhelios.RadiationModel.writeImageSegmentationMasks`.

        Args:
            image_file: Path to the image file (JPEG or PNG)
            mask_file: Path to the COCO JSON segmentation mask file
            fill_opacity: Opacity of the translucent fill, between 0 and 1. A value of 0
                draws the outline without a fill.
            line_width: Width of the mask outlines in screen pixels
            fontsize: Size of the class label font in points
            show_labels: Whether to draw the class name chip on each mask. Pass False to
                see the masks alone, which helps when many overlapping chips would cover
                the image.

        Raises:
            ValueError: If a path is not a non-empty string, or a numeric argument is out of range
            VisualizerError: If the operation fails

        Note:
            Like :meth:`displayImageFromFile`, this clears any existing geometry and does
            not return until the window is closed.

        Example:
            >>> vis.displayImageWithSegmentationMasks("scene.jpeg", "annotations.json")
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        if not isinstance(image_file, str) or not image_file.strip():
            raise ValueError("Image file must be a non-empty string")
        if not isinstance(mask_file, str) or not mask_file.strip():
            raise ValueError("Mask file must be a non-empty string")
        if not 0.0 <= fill_opacity <= 1.0:
            raise ValueError(f"Fill opacity must be between 0 and 1, got {fill_opacity}")
        if line_width <= 0:
            raise ValueError(f"Line width must be positive, got {line_width}")
        if not isinstance(fontsize, _INT_TYPE) or fontsize <= 0:
            raise ValueError(f"Font size must be a positive integer, got {fontsize}")
        if not isinstance(show_labels, bool):
            raise ValueError(
                f"Show labels must be a boolean, got {type(show_labels).__name__}")

        try:
            visualizer_wrapper.display_image_with_segmentation_masks(
                self.visualizer,
                _resolve_user_path(image_file),
                _resolve_user_path(mask_file),
                float(fill_opacity), float(line_width), int(fontsize), show_labels)
        except Exception as e:
            raise VisualizerError(
                f"Failed to display image '{image_file}' with segmentation masks: {e}")

    def enableExactColorMode(self) -> None:
        """
        Render primitive colors exactly as they are set in the Context.

        By default the fragment shader multiplies primitive colors by 1.5, which
        brightens ordinary renders but means a color read back out of the framebuffer is
        not the color that was set. This mode disables that multiplier, which is required
        when the framebuffer carries data rather than an image -- for example when object
        IDs are encoded as RGB values and decoded from the rendered pixels.

        Exact reproduction additionally requires that no lighting be applied (see
        :meth:`setLightingModel` with ``LIGHTING_NONE``, the default) and that the
        Visualizer was constructed with ``antialiasing_samples=0``, since antialiasing
        blends colors at primitive edges and produces pixels that decode to meaningless
        IDs.

        This also disables the linear-light pipeline (see :meth:`disableLinearPipeline`),
        since tone mapping would likewise alter the values read back.

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis = Visualizer(800, 600, antialiasing_samples=0)
            >>> vis.enableExactColorMode()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.enable_exact_color_mode(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to enable exact color mode: {e}")

    def disableExactColorMode(self) -> None:
        """
        Restore the default brightening of primitive colors.

        This also restores the linear-light pipeline (see :meth:`enableLinearPipeline`).

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.disableExactColorMode()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.disable_exact_color_mode(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to disable exact color mode: {e}")

    def enableLinearPipeline(self) -> None:
        """
        Enable the physically-based linear-light rendering pipeline.

        This is the default. Albedo is decoded from sRGB to linear light before shading,
        and the shaded radiance is tone-mapped through an ACES filmic curve and
        re-encoded to sRGB. Compared with shading directly on non-linear sRGB values,
        mid-tones are brighter, shadow terminators are smoother, and bright surfaces roll
        off rather than clipping flat against the 8-bit framebuffer.

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.enableLinearPipeline()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.enable_linear_pipeline(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to enable linear pipeline: {e}")

    def disableLinearPipeline(self) -> None:
        """
        Disable the linear-light pipeline, shading directly in sRGB space.

        This reproduces the rendering behavior of helios-core versions before 1.3.83.

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.disableLinearPipeline()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.disable_linear_pipeline(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to disable linear pipeline: {e}")

    def isLinearPipelineEnabled(self) -> bool:
        """
        Check whether the linear-light rendering pipeline is enabled.

        Returns:
            True if the linear pipeline is enabled

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.isLinearPipelineEnabled()
            True
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            return visualizer_wrapper.is_linear_pipeline_enabled(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to query linear pipeline state: {e}")

    def setExposure(self, exposure: float) -> None:
        """
        Set the linear exposure multiplier applied before tone mapping.

        Only has an effect while the linear pipeline is enabled.

        Args:
            exposure: Exposure multiplier; must be positive

        Raises:
            ValueError: If exposure is not positive
            VisualizerError: If the operation fails

        Example:
            >>> vis.setExposure(1.5)
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(exposure, (int, float)) or isinstance(exposure, bool):
            raise ValueError(f"Exposure must be a number, got {type(exposure).__name__}")
        if exposure <= 0:
            raise ValueError(f"Exposure must be positive, got {exposure}")
        try:
            visualizer_wrapper.set_exposure(self.visualizer, float(exposure))
        except Exception as e:
            raise VisualizerError(f"Failed to set exposure: {e}")

    def getExposure(self) -> float:
        """
        Get the linear exposure multiplier applied before tone mapping.

        Returns:
            Current exposure multiplier

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.getExposure()
            1.0
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            return visualizer_wrapper.get_exposure(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to get exposure: {e}")

    def setPhongMaterial(self, ambient: float, diffuse: float, specular_roughness: float,
                         specular_n: float) -> None:
        """
        Set the material parameters used to shade Context primitives.

        Surfaces are shaded as ``ambient*A*albedo + diffuse*max(0, N.L)*albedo +
        pi*f_s*max(0, N.L)``, where ``A`` is the hemispheric ambient term set by
        :meth:`setAmbientColors` and ``f_s`` is a GGX microfacet specular lobe with the
        given roughness and the Fresnel reflectance of a dielectric of refractive index
        ``specular_n``. The highlight takes the color of the light, not of the surface.
        Has no effect under ``LIGHTING_NONE``.

        The two specular parameters mean the same as the ``specular_roughness`` and
        ``specular_n`` material data of the radiation plug-in's specular surface layer, so
        a render previews what a radiation camera shows. A Blinn-Phong exponent ``k``
        corresponds roughly to a roughness of ``sqrt(2/(k+2))``.

        Individual materials can override any of these parameters by attaching
        ``phong_ambient``, ``phong_diffuse``, ``specular_roughness`` or ``specular_n``
        material data with :meth:`Context.setMaterialDataFloat`; each parameter falls
        back individually to the value set here. The ``phong_specular`` and
        ``phong_shininess`` material data of earlier versions are no longer supported and
        raise an error when the geometry is built.

        Args:
            ambient: Ambient reflectance weight (non-negative)
            diffuse: Diffuse reflectance weight (non-negative)
            specular_roughness: GGX roughness of the highlight, from 0.05 (glossy, a small
                bright highlight) to 1 (a broad, faint sheen)
            specular_n: Refractive index of the surface, from 1 to 3; 1.5 reflects 4% at
                normal incidence, and 1 removes the highlight

        Raises:
            VisualizerError: If a value is out of range or the operation fails

        Example:
            >>> vis.setPhongMaterial(1.0, 0.8, 0.12, 1.5)  # glossier, wet-looking leaves
            >>> vis.setPhongMaterial(1.0, 0.8, 0.25, 1.0)  # no specular highlight
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.set_phong_material(self.visualizer, float(ambient),
                                                  float(diffuse), float(specular_roughness),
                                                  float(specular_n))
        except Exception as e:
            raise VisualizerError(f"Failed to set Phong material: {e}")

    def getPhongMaterial(self) -> Tuple[float, float, float, float]:
        """
        Get the material parameters used to shade Context primitives.

        Returns:
            Tuple of (ambient, diffuse, specular_roughness, specular_n). The defaults are
            (1.0, 0.8, 0.25, 1.5).

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> ambient, diffuse, specular_roughness, specular_n = vis.getPhongMaterial()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            return visualizer_wrapper.get_phong_material(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to get Phong material: {e}")

    def setAmbientColors(self, sky_color: RGBcolor, ground_color: RGBcolor) -> None:
        """
        Set the hemispheric ambient sky and ground-bounce colors.

        Ambient light is blended between the two according to surface orientation:
        upward-facing surfaces pick up ``sky_color``, downward-facing surfaces
        ``ground_color``. Setting both to the same value recovers the single constant
        ambient term used before helios-core 1.3.83.

        Args:
            sky_color: Color of light arriving from above
            ground_color: Color of light bouncing from below

        Raises:
            ValueError: If either argument is not an RGBcolor
            VisualizerError: If the operation fails

        Example:
            >>> vis.setAmbientColors(RGBcolor(0.5, 0.6, 0.75), RGBcolor(0.35, 0.3, 0.22))
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(sky_color, RGBcolor):
            raise ValueError(f"sky_color must be an RGBcolor, got {type(sky_color).__name__}")
        if not isinstance(ground_color, RGBcolor):
            raise ValueError(f"ground_color must be an RGBcolor, got {type(ground_color).__name__}")
        try:
            visualizer_wrapper.set_ambient_colors(
                self.visualizer,
                (sky_color.r, sky_color.g, sky_color.b),
                (ground_color.r, ground_color.g, ground_color.b),
            )
        except Exception as e:
            raise VisualizerError(f"Failed to set ambient colors: {e}")

    def getAmbientSkyColor(self) -> RGBcolor:
        """
        Get the hemispheric ambient sky color.

        Returns:
            Color of ambient light arriving from above

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.getAmbientSkyColor()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            r, g, b = visualizer_wrapper.get_ambient_sky_color(self.visualizer)
            return RGBcolor(r, g, b)
        except Exception as e:
            raise VisualizerError(f"Failed to get ambient sky color: {e}")

    def getAmbientGroundColor(self) -> RGBcolor:
        """
        Get the hemispheric ambient ground-bounce color.

        Returns:
            Color of ambient light bouncing from below

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.getAmbientGroundColor()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            r, g, b = visualizer_wrapper.get_ambient_ground_color(self.visualizer)
            return RGBcolor(r, g, b)
        except Exception as e:
            raise VisualizerError(f"Failed to get ambient ground color: {e}")

    def enableSmoothShading(self) -> None:
        """
        Enable smooth per-vertex-normal shading.

        This is the default. Only geometry that supplies distinct vertex normals is
        affected: Sphere, Tube and Cone objects, and Polymesh objects loaded from an OBJ
        or PLY file that carries them. Patches, triangles and voxels added directly to
        the Context carry the face normal replicated across their vertices and render
        identically either way.

        The setting applies to the OpenGL view and to path-traced renders
        (:meth:`renderPathTraced`), which smooth the same geometry; in path-traced renders
        it removes the pattern of triangles from the highlights of leaves.

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.enableSmoothShading()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.enable_smooth_shading(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to enable smooth shading: {e}")

    def disableSmoothShading(self) -> None:
        """
        Select flat (per-face) shading.

        Useful for alpha-masked cutout geometry such as leaf textures, where interpolated
        normals can look worse than a single flat normal per face. Applies to the OpenGL view
        and to path-traced renders (:meth:`renderPathTraced`).

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.disableSmoothShading()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.disable_smooth_shading(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to disable smooth shading: {e}")

    def isSmoothShadingEnabled(self) -> bool:
        """
        Check whether smooth per-vertex-normal shading is enabled.

        Returns:
            True if smooth shading is enabled

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.isSmoothShadingEnabled()
            True
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            return visualizer_wrapper.is_smooth_shading_enabled(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to query smooth shading state: {e}")

    def enableNormalMaps(self) -> None:
        """
        Shade surfaces with the normal and bump maps of their Context materials.

        This is the default (helios-core v1.3.97+). A primitive whose material has a normal or
        bump map is lit with the shading normal the map gives at each pixel, tilted from the
        geometric (or, with smooth shading, the interpolated) normal in the tangent frame of the
        primitive's texture coordinates. Only the lit terms change: the shadow test keeps the
        geometric normal, and with ``LIGHTING_NONE`` the maps have no effect.

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.97
            VisualizerError: If the operation fails

        Example:
            >>> vis.enableNormalMaps()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.enable_normal_maps(self.visualizer)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to enable normal maps: {e}")

    def disableNormalMaps(self) -> None:
        """
        Ignore normal and bump maps, shading every surface with its geometric (or smooth-shading) normal.

        The maps stay on the GPU, so :meth:`enableNormalMaps` turns them back on without uploading
        them again; this is convenient for comparing a scene with and without its relief.

        In helios-core v1.3.97 switching the maps does not mark the last rendered frame as out of
        date, so call :meth:`plotUpdate` after switching before :meth:`printWindow` or
        :meth:`getWindowPixelsRGB`, or they can return the frame rendered before the switch.

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.97
            VisualizerError: If the operation fails

        Example:
            >>> vis.disableNormalMaps()
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            visualizer_wrapper.disable_normal_maps(self.visualizer)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to disable normal maps: {e}")

    def areNormalMapsEnabled(self) -> bool:
        """
        Check whether surfaces are shaded with their normal and bump maps.

        Returns:
            True if normal maps are enabled (the default)

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.97
            VisualizerError: If the operation fails

        Example:
            >>> vis.areNormalMapsEnabled()
            True
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            return visualizer_wrapper.are_normal_maps_enabled(self.visualizer)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to query normal map state: {e}")

    def isHeadlessMultisamplingActive(self) -> bool:
        """
        Check whether headless rendering obtained multisampled framebuffer attachments.

        Headless rendering draws into a multisampled framebuffer using the sample count
        given to the constructor and resolves it before readback, so saved images are
        anti-aliased. The requested count is clamped to the driver maximum, and a driver
        that refuses the attachments falls back silently -- this query is how to detect
        that.

        Returns:
            True if multisampled attachments were obtained

        Note:
            macOS drives OpenGL through a translation layer that accepts the attachments
            but does not rasterize into them, so this can report True while the saved
            image is not actually anti-aliased.

        Raises:
            VisualizerError: If the operation fails

        Example:
            >>> vis.isHeadlessMultisamplingActive()
            True
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            return visualizer_wrapper.is_headless_multisampling_active(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to query headless multisampling state: {e}")

    def getTextboxSize(self, textstring: str, fontsize: int, fontname: str) -> vec2:
        """
        Measure the rendered size of a text string without adding it to the visualizer.

        Returns the extent that :meth:`addTextboxByCenter` would occupy for the same
        string, font and font size. The width is the sum of the glyph advances, so it
        includes the side bearings; the height is that of the tallest glyph in the
        string, so it depends on which characters the string contains. The ``_`` and
        ``^`` subscript and superscript markers are handled as
        :meth:`addTextboxByCenter` handles them: they occupy no width themselves and
        halve the size of the character that follows.

        Args:
            textstring: Text to be measured
            fontsize: Size of the text font in points
            fontname: Name of a font in the visualizer fonts directory, e.g.
                "OpenSans-Regular"

        Returns:
            Width and height of the text in window-normalized units.

        Raises:
            ValueError: If an argument is invalid
            VisualizerError: If the operation fails

        Note:
            The result depends on the current framebuffer dimensions and DPI scale, and
            therefore changes when the window is resized.

        Example:
            >>> size = vis.getTextboxSize("Leaf area", 14, "OpenSans-Regular")
            >>> print(f"{size.x:.3f} x {size.y:.3f}")
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        if not isinstance(textstring, str):
            raise ValueError(
                f"Text string must be a string, got {type(textstring).__name__}")
        if not isinstance(fontsize, _INT_TYPE) or fontsize <= 0:
            raise ValueError(f"Font size must be a positive integer, got {fontsize}")
        if not isinstance(fontname, str) or not fontname.strip():
            raise ValueError("Font name must be a non-empty string")

        try:
            # The font is read from the visualizer asset directory, which the native
            # code resolves through HELIOS_BUILD.
            width, height = visualizer_wrapper.get_textbox_size(
                self.visualizer, textstring, int(fontsize), fontname)
            return vec2(width, height)
        except Exception as e:
            raise VisualizerError(f"Failed to measure text size: {e}")

    # Window Data Access Methods

    def getWindowPixelsRGB(self, buffer: Optional[List[int]] = None):
        """
        Get RGB pixel data from the current window.

        Data is stored as r-g-b * column * row, with row 0 at the TOP of the image, so indices
        (0,1,2) are the RGB values for row 0 column 0 (the top-left pixel), indices (3,4,5) are row 0
        column 1, and so on. This is the orientation of an image saved by :meth:`printWindow` and of
        :meth:`getPixelUUIDs` and :meth:`getDepthImage`, so the same index is the same pixel in all
        of them. Before helios-core v1.3.101 the rows were returned bottom-up (row 0 at the bottom
        of the image); code that flipped them to compensate must stop doing so.

        This reads back the frame last rendered and renders nothing itself, so call
        :meth:`plotUpdate` (or :meth:`plotOnce`) first. As of helios-core v1.3.97 a
        ``VisualizerError`` is raised if no frame has been rendered, or if anything the Visualizer
        draws (its geometry, camera, colours, lighting, background, colorbar and so on) has changed
        since the last render; earlier versions silently returned an empty or out-of-date image.
        A change to the Context reaches the Visualizer only when it renders, so the pixels show the
        Context as it was then. The frame left by :meth:`printWindow` can also be read back.

        Call without arguments to have the buffer allocated for you at the correct size -- this is
        the recommended form and cannot be undersized::

            pixels, width, height = visualizer.getWindowPixelsRGB()

        Args:
            buffer: Optional pre-allocated list to fill in place. It must hold exactly
                ``3 * width * height`` elements, where width and height come from
                :meth:`getFramebufferSize` -- **not** :meth:`getWindowSize` and not the dimensions
                passed to the constructor. On a high-DPI (Retina) display the framebuffer is larger
                than the window, typically by a factor of two per axis, so a buffer sized from the
                window dimensions is four times too small.

        Returns:
            If ``buffer`` is None, a tuple of ``(pixel_data, width, height)``. Otherwise ``None``;
            ``buffer`` is filled in place.

        Raises:
            ValueError: If ``buffer`` is not a list, or is not sized for the current framebuffer
            VisualizerError: If no current frame has been rendered (see above), or the operation fails
        """
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        if buffer is None:
            try:
                width = ctypes.c_uint()
                height = ctypes.c_uint()
                size = ctypes.c_uint()
                ptr = helios_lib.getWindowPixelsRGB_sized(
                    self.visualizer, ctypes.byref(width), ctypes.byref(height), ctypes.byref(size)
                )
                visualizer_wrapper._check_for_helios_error()
                if not ptr or size.value == 0:
                    raise VisualizerError(
                        "getWindowPixelsRGB() returned no pixel data; the framebuffer reported "
                        f"{width.value}x{height.value}"
                    )
                arr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_uint * size.value)).contents
                return ([int(v) for v in arr], width.value, height.value)
            except VisualizerError:
                raise
            except Exception as e:
                raise VisualizerError(f"Failed to get window pixels: {e}")

        if not isinstance(buffer, list):
            raise ValueError("Buffer must be a list")

        # Reject an undersized buffer here rather than letting the native call write past its end.
        fb_width, fb_height = self.getFramebufferSize()
        required = 3 * fb_width * fb_height
        if len(buffer) != required:
            raise ValueError(
                f"Buffer must hold exactly {required} elements for the current framebuffer of "
                f"{fb_width}x{fb_height} (3*width*height), got {len(buffer)}. Note the framebuffer "
                f"may be larger than the window on a high-DPI display; use getFramebufferSize(), "
                f"not getWindowSize(). Call getWindowPixelsRGB() with no argument to have the "
                f"buffer allocated for you."
            )

        try:
            # Convert buffer to ctypes array
            buffer_array = (ctypes.c_uint * len(buffer))(*buffer)
            helios_lib.getWindowPixelsRGB(self.visualizer, buffer_array)
            visualizer_wrapper._check_for_helios_error()

            # Copy results back to Python list
            for i in range(len(buffer)):
                buffer[i] = buffer_array[i]
        except VisualizerError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to get window pixels: {e}")

    def getDepthMap(self) -> Tuple[List[float], int, int]:
        """
        Get the normalized depth map of the current view.

        The values are the non-linear depth buffer values of the current frame, rescaled
        between the nearest and farthest of them and inverted, so that 255 is the nearest
        surface in view and 0 the farthest (including background). This is the image shown
        by :meth:`plotDepthMap`. It is **not** a distance: use :meth:`getDepthImage` for
        depth in world units.

        Returns:
            Tuple of ``(depth_pixels, width, height)``. ``depth_pixels`` is row-major with
            row 0 at the TOP of the image, the orientation of :meth:`getDepthImage`,
            :meth:`getPixelUUIDs` and :meth:`getWindowPixelsRGB` (before helios-core v1.3.101,
            row 0 was at the bottom). ``width`` and ``height`` are the framebuffer
            dimensions (see :meth:`getFramebufferSize`), which are larger than the window
            on a high-DPI display.

        Raises:
            VisualizerError: If operation fails
        """
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            depth_ptr = ctypes.POINTER(ctypes.c_float)()
            width = ctypes.c_uint()
            height = ctypes.c_uint()
            buffer_size = ctypes.c_uint()
            
            helios_lib.getDepthMap(self.visualizer, ctypes.byref(depth_ptr),
                                   ctypes.byref(width), ctypes.byref(height),
                                   ctypes.byref(buffer_size))
            visualizer_wrapper._check_for_helios_error()

            # Convert to Python list
            if depth_ptr and buffer_size.value > 0:
                depth_data = [depth_ptr[i] for i in range(buffer_size.value)]
                return (depth_data, width.value, height.value)
            else:
                return ([], 0, 0)
        except Exception as e:
            raise VisualizerError(f"Failed to get depth map: {e}")

    def plotDepthMap(self) -> None:
        """
        Plot depth map visualization.
        
        Raises:
            VisualizerError: If operation fails
        """
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.plotDepthMap(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to plot depth map: {e}")

    # Annotation and Depth Image Methods (helios-core 1.3.91)

    @staticmethod
    def _validate_pixel_region(region) -> Tuple[int, int, int, int]:
        """Validate a ``region=(x0, y0, width, height)`` argument of the annotation read-back methods.

        The coordinates are pixels from the top-left corner of the image. Whether the rectangle lies
        within the framebuffer is checked by the native call, which knows the framebuffer size.

        Returns:
            The region as a tuple of four Python ints
        """
        if not isinstance(region, (tuple, list)) or len(region) != 4:
            raise TypeError(
                f"region must be a tuple (x0, y0, width, height) of four integers, got {region!r}"
            )
        names = ("x0", "y0", "width", "height")
        values = []
        for name, value in zip(names, region):
            if isinstance(value, bool) or not isinstance(value, (numbers.Integral, np.integer)):
                raise TypeError(f"region {name} must be an integer, got {type(value).__name__}")
            values.append(int(value))
        x0, y0, width, height = values
        if x0 < 0 or y0 < 0:
            raise ValueError(f"region x0 and y0 must be non-negative, got x0={x0}, y0={y0}")
        if width < 1 or height < 1:
            raise ValueError(f"region width and height must be at least 1, got {width}x{height}")
        limit = 2**31 - 1
        if max(values) > limit:
            raise ValueError(
                f"region {tuple(values)} is far larger than any framebuffer; see getFramebufferSize()"
            )
        return x0, y0, width, height

    def getDepthImage(self, region: Optional[Tuple[int, int, int, int]] = None) -> Tuple[np.ndarray, int, int]:
        """
        Get the distance from the camera to the nearest surface in each pixel of the current view.

        The depth is the distance in world units from the camera to the visible surface,
        measured along the camera viewing direction, so geometry lying in a plane
        perpendicular to the viewing direction has one depth across the whole image. This is
        the same definition as the camera depth images of the radiation plug-in
        (:meth:`pyhelios.RadiationModel.writeDepthImageData`).

        The call renders its own pass from the current Context geometry and camera (including the
        default camera fitted to the scene when none was set), so it describes the same view as an
        image saved by :meth:`printWindow`. It does not render the colour image.

        Args:
            region: Optional rectangle ``(x0, y0, width, height)`` in pixels, where ``x0`` is the
                column of its left edge counted from the left of the image and ``y0`` the row of its
                top edge counted from the top. Only the rectangle is rendered and read back, which
                is faster when it is a small part of the image, and the result is identical, pixel
                for pixel, to the same rectangle of the whole-image result (helios-core v1.3.97+).
                The rectangle must be non-empty and lie within the framebuffer
                (:meth:`getFramebufferSize`).

        Returns:
            Tuple of ``(depth_pixels, width, height)``. ``depth_pixels`` is a flat NumPy array of
            ``width * height`` float32 values, row-major with row 0 at the TOP of the image (the
            orientation of an image saved by :meth:`printWindow`); ``depth_pixels.reshape(height,
            width)`` gives it as an image. Pixels in which no geometry is visible hold -1. ``width``
            and ``height`` are the framebuffer dimensions (see :meth:`getFramebufferSize`), or the
            rectangle's when ``region`` is given.

        Raises:
            TypeError: If ``region`` is not four integers
            ValueError: If ``region`` has a negative corner or an empty size
            NotImplementedError: If ``region`` is given and the library predates helios-core v1.3.97
            VisualizerError: If the operation fails, including a rectangle outside the framebuffer

        Note:
            - Geometry nearer than the near clipping plane (5% of the camera-to-look-at distance,
              and no nearer than 0.1) is not visible and is absent here.
            - Semi-transparent primitives (color alpha < 1) are treated as opaque.
            - Lines, points, the sky dome and 2D overlays (colorbar, watermark, text) have no
              depth; a pixel showing only these holds -1.

        Example:
            >>> depth, width, height = visualizer.getDepthImage()
            >>> center = depth.reshape(height, width)[height // 2, width // 2]
            >>> box, w, h = visualizer.getDepthImage(region=(400, 250, 128, 96))
        """
        rect = None if region is None else self._validate_pixel_region(region)
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            if rect is None:
                return visualizer_wrapper.get_depth_image(self.visualizer)
            return (visualizer_wrapper.get_depth_image_region(self.visualizer, *rect), rect[2], rect[3])
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to get depth image: {e}")

    def getPixelUUIDs(self, region: Optional[Tuple[int, int, int, int]] = None) -> Tuple[np.ndarray, int, int]:
        """
        Get the Context primitive visible in each pixel of the current view.

        This is the pixel-to-primitive map from which bounding boxes and segmentation masks are
        computed. It is exact: it does not depend on primitive colors, lighting, or the
        anti-aliasing the Visualizer was created with, and producing it does not modify the
        Context. The call renders its own pass from the current Context geometry and camera, so it
        describes the same view as an image saved by :meth:`printWindow`; it does not render the
        colour image.

        Args:
            region: Optional rectangle ``(x0, y0, width, height)`` in pixels, where ``x0`` is the
                column of its left edge counted from the left of the image and ``y0`` the row of its
                top edge counted from the top. Only the rectangle is rendered and read back, which
                is faster when it is a small part of the image (for example the screen box of one
                plant), and the result is identical, pixel for pixel, to the same rectangle of the
                whole-image map (helios-core v1.3.97+). The rectangle must be non-empty and lie
                within the framebuffer (:meth:`getFramebufferSize`).

        Returns:
            Tuple of ``(pixel_UUIDs, width, height)``. ``pixel_UUIDs`` is a flat NumPy array of
            ``width * height`` uint32 values, each the **UUID of the visible primitive plus one**;
            0 means no Context primitive is visible (background, or geometry added directly to the
            Visualizer). Subtract 1 from a non-zero value to get the UUID. The map is row-major
            with row 0 at the TOP of the image (``pixel_UUIDs.reshape(height, width)`` gives it as
            an image), and is in the form the :mod:`pyhelios.annotation` functions accept.
            ``width`` and ``height`` are the framebuffer dimensions, or the rectangle's when
            ``region`` is given.

        Raises:
            TypeError: If ``region`` is not four integers
            ValueError: If ``region`` has a negative corner or an empty size
            NotImplementedError: If ``region`` is given and the library predates helios-core v1.3.97
            VisualizerError: If the operation fails, including a rectangle outside the framebuffer

        Note:
            - A primitive whose texture has a transparency channel is visible only where its
              texture is opaque.
            - Semi-transparent primitives (color alpha < 1) are treated as opaque.
            - Lines, points, the sky dome and 2D overlays are not part of the map and do not
              hide primitives behind them.

        Example:
            >>> pixels, width, height = visualizer.getPixelUUIDs()
            >>> visible = np.unique(pixels[pixels != 0]) - 1
            >>> box, w, h = visualizer.getPixelUUIDs(region=(400, 250, 128, 96))
        """
        rect = None if region is None else self._validate_pixel_region(region)
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            if rect is None:
                return visualizer_wrapper.get_pixel_uuids(self.visualizer)
            return (visualizer_wrapper.get_pixel_uuids_region(self.visualizer, *rect), rect[2], rect[3])
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to get pixel UUIDs: {e}")

    def getPixelUUIDsAndDepth(self, region: Optional[Tuple[int, int, int, int]] = None) -> Tuple[np.ndarray, np.ndarray, int, int]:
        """
        Get both the pixel-to-primitive map and the depth image of the current view from one render.

        :meth:`getPixelUUIDs` and :meth:`getDepthImage` render the same annotation pass, so asking
        for both through this call costs one render instead of two. The results are the same as
        those of the two separate calls (helios-core v1.3.97+).

        Args:
            region: Optional rectangle ``(x0, y0, width, height)`` in pixels from the top-left corner
                of the image, as for :meth:`getPixelUUIDs`. Only the rectangle is rendered and read
                back, identical pixel for pixel to the same rectangle of the whole-image maps.

        Returns:
            Tuple of ``(pixel_UUIDs, depth_pixels, width, height)``. ``pixel_UUIDs`` is a flat
            uint32 array of UUID plus one per pixel (0 where no Context primitive is visible) and
            ``depth_pixels`` a flat float32 array of depths in world units (-1 where nothing is
            visible), both ``width * height`` long, row-major with row 0 at the top. ``width`` and
            ``height`` are the framebuffer dimensions, or the rectangle's when ``region`` is given.

        Raises:
            TypeError: If ``region`` is not four integers
            ValueError: If ``region`` has a negative corner or an empty size
            NotImplementedError: If the library predates helios-core v1.3.97
            VisualizerError: If the operation fails, including a rectangle outside the framebuffer

        Example:
            >>> pixels, depth, width, height = visualizer.getPixelUUIDsAndDepth()
            >>> pixels, depth, w, h = visualizer.getPixelUUIDsAndDepth(region=(400, 250, 128, 96))
            >>> pixels.reshape(h, w)[row, column]  # row 0..95, column 0..127
        """
        rect = None if region is None else self._validate_pixel_region(region)
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        try:
            if rect is None:
                return visualizer_wrapper.get_pixel_uuids_and_depth(self.visualizer)
            pixels, depth = visualizer_wrapper.get_pixel_uuids_and_depth_region(self.visualizer, *rect)
            return (pixels, depth, rect[2], rect[3])
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to get pixel UUIDs and depth: {e}")

    @staticmethod
    def _normalize_annotation_labels(primitive_data_labels, object_data_labels, object_class_ids):
        """Validate the label arguments shared by the annotation writers.

        Returns:
            Tuple of (labels list, class ID list, use_object_data flag)
        """
        if primitive_data_labels is not None and object_data_labels is not None:
            raise ValueError("Cannot specify both primitive_data_labels and object_data_labels")
        if primitive_data_labels is None and object_data_labels is None:
            raise ValueError("Must specify either primitive_data_labels or object_data_labels")

        use_object_data = object_data_labels is not None
        labels = object_data_labels if use_object_data else primitive_data_labels
        name = "object_data_labels" if use_object_data else "primitive_data_labels"

        if isinstance(labels, str):
            if isinstance(object_class_ids, bool) or not isinstance(object_class_ids, _INT_TYPE):
                raise TypeError(f"For a single data label, object_class_ids must be an integer, "
                                f"got {type(object_class_ids).__name__}")
            labels = [labels]
            class_ids = [object_class_ids]
        elif isinstance(labels, list):
            if not isinstance(object_class_ids, list):
                raise TypeError(f"For multiple data labels, object_class_ids must be a list, "
                                f"got {type(object_class_ids).__name__}")
            if len(labels) != len(object_class_ids):
                raise ValueError(f"{name} and object_class_ids must have the same length")
            if not labels:
                raise ValueError(f"{name} cannot be empty")
            class_ids = object_class_ids
        else:
            raise TypeError(f"{name} must be a string or list of strings, got {type(labels).__name__}")

        if not all(isinstance(label, str) and label.strip() for label in labels):
            raise TypeError("All data labels must be non-empty strings")
        if not all(isinstance(cid, _INT_TYPE) and not isinstance(cid, bool) for cid in class_ids):
            raise TypeError("All object class IDs must be integers")
        if any(cid < 0 for cid in class_ids):
            raise ValueError("Object class IDs must be non-negative")

        return list(labels), [int(cid) for cid in class_ids], use_object_data

    def writeImageBoundingBoxes(self, primitive_data_labels=None, object_data_labels=None,
                                object_class_ids=None, image_file: str = "",
                                classes_txt_file: str = "classes.txt",
                                image_path: str = "./") -> None:
        """
        Write bounding boxes for the current view in Ultralytics YOLO format.

        Objects are identified by a primitive data label (or, with ``object_data_labels``, an
        object data label of each primitive's parent object) of type ``uint`` or ``int``: all
        visible primitives carrying the same value of the label form one object, and one box is
        written per distinct value. Primitives without the label are not annotated. This is the
        labeling convention of :meth:`pyhelios.RadiationModel.writeImageBoundingBoxes`, and the
        boxes are computed by the same native routine.

        A box encloses whole every pixel in which the object is visible, so even an object
        visible in a single pixel has a box. The boxes are written to a text file named after
        the image with its extension replaced by ".txt", in ``image_path``, and describe the view
        at the time of the call. Save the image itself with :meth:`printWindow`, and check the
        output with :meth:`displayImageWithBoundingBoxes`.

        Supply exactly one of ``primitive_data_labels`` or ``object_data_labels``.

        Args:
            primitive_data_labels: Primitive data label (str) or list of labels
            object_data_labels: Object data label (str) or list of labels
            object_class_ids: Class ID (int) for a single label, or a list of class IDs in the
                same order as the labels
            image_file: Name of the image these boxes annotate. Only its stem is used, to name
                the output file.
            classes_txt_file: Name of the class file to write within ``image_path``. Each line
                holds a class ID and the data label it was given for.
            image_path: Directory in which the output files are written (default: current
                working directory)

        Raises:
            ValueError: If both or neither label arguments are given, lengths differ, or a class
                ID is negative
            TypeError: If an argument has the wrong type
            VisualizerError: If writing fails (e.g. the output directory cannot be written)

        Note:
            Only ``uint`` and ``int`` label data is read. A primitive whose label has another
            type is treated as unlabeled and gets no box; this is not an error.

        Example:
            >>> context.setPrimitiveDataUInt(leaf_uuids, "leaf_id", 1)
            >>> visualizer.printWindow("scene.jpeg")
            >>> visualizer.writeImageBoundingBoxes(primitive_data_labels="leaf_id",
            ...                                    object_class_ids=0, image_file="scene.jpeg")
        """
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        labels, class_ids, use_object_data = self._normalize_annotation_labels(
            primitive_data_labels, object_data_labels, object_class_ids)
        if not isinstance(image_file, str) or not image_file.strip():
            raise TypeError("Image file must be a non-empty string")
        if not isinstance(classes_txt_file, str) or not classes_txt_file.strip():
            raise TypeError("Classes txt file must be a non-empty string")
        if not isinstance(image_path, str) or not image_path.strip():
            raise TypeError("Image path must be a non-empty string")

        resolved_path = _resolve_user_path(image_path)
        try:
            visualizer_wrapper.write_image_bounding_boxes(
                self.visualizer, labels, class_ids, image_file, classes_txt_file,
                resolved_path, use_object_data)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to write image bounding boxes: {e}")

    def writeImageSegmentationMasks(self, primitive_data_labels=None, object_data_labels=None,
                                    object_class_ids=None, json_filename: str = "",
                                    image_file: str = "",
                                    data_attribute_labels: Optional[List[str]] = None,
                                    append_file: bool = False) -> None:
        """
        Write segmentation masks for the current view in COCO JSON format.

        Objects are identified by a primitive data label (or, with ``object_data_labels``, an
        object data label) of type ``uint`` or ``int``, as for :meth:`writeImageBoundingBoxes`.
        Each connected region of pixels sharing one value of the label becomes one annotation
        holding the outline of that region, so an object split in two by something in front of
        it yields two annotations. Parts hidden behind other geometry are not included. A region
        of only one or two pixels is too small to outline and is not written. This is the
        convention of :meth:`pyhelios.RadiationModel.writeImageSegmentationMasks`.

        Supply exactly one of ``primitive_data_labels`` or ``object_data_labels``. The output
        can be checked with :meth:`displayImageWithSegmentationMasks`.

        Args:
            primitive_data_labels: Primitive data label (str) or list of labels
            object_data_labels: Object data label (str) or list of labels
            object_class_ids: Class ID (COCO category ID) for a single label, or a list in the
                same order as the labels
            json_filename: Output JSON file, which may include a path. ".json" is appended if
                it has no such extension.
            image_file: Image file these masks annotate, which must already exist (see
                :meth:`printWindow`)
            data_attribute_labels: Optional primitive or object data labels of type int, uint,
                float or double whose mean over the pixels of each mask is written to that
                annotation's "attributes". A label that exists as both is read from primitive
                data. Labels that do not exist are ignored.
            append_file: If True, annotations are added to an existing JSON file so one file can
                describe many images. If False, a new file is written.

        Raises:
            ValueError: If both or neither label arguments are given, lengths differ, or a class
                ID is negative
            TypeError: If an argument has the wrong type
            VisualizerError: If writing fails (e.g. the image file does not exist)

        Example:
            >>> visualizer.printWindow("scene.jpeg")
            >>> visualizer.writeImageSegmentationMasks(primitive_data_labels="leaf_id",
            ...                                        object_class_ids=0,
            ...                                        json_filename="annotations.json",
            ...                                        image_file="scene.jpeg")
        """
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        labels, class_ids, use_object_data = self._normalize_annotation_labels(
            primitive_data_labels, object_data_labels, object_class_ids)
        if not isinstance(json_filename, str) or not json_filename.strip():
            raise TypeError("JSON filename must be a non-empty string")
        if not isinstance(image_file, str) or not image_file.strip():
            raise TypeError("Image file must be a non-empty string")
        if data_attribute_labels is None:
            data_attribute_labels = []
        if not isinstance(data_attribute_labels, list) or not all(
                isinstance(label, str) and label.strip() for label in data_attribute_labels):
            raise TypeError("data_attribute_labels must be a list of non-empty strings")
        if not isinstance(append_file, bool):
            raise TypeError(f"append_file must be a bool, got {type(append_file).__name__}")

        resolved_json = _resolve_user_path(json_filename)
        resolved_image = _resolve_user_path(image_file)
        try:
            visualizer_wrapper.write_image_segmentation_masks(
                self.visualizer, labels, class_ids, resolved_json, resolved_image,
                data_attribute_labels, append_file, use_object_data)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to write image segmentation masks: {e}")

    def _write_depth_output(self, writer, filename: str, description: str, *args) -> None:
        """Validate a depth-output filename and call the given wrapper writer."""
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Filename must be a non-empty string")
        resolved = _resolve_user_path(filename)
        try:
            writer(self.visualizer, resolved, *args)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to write {description}: {e}")

    def writeDepthImageData(self, filename: str) -> None:
        """
        Write the depth image of the current view to a text file.

        The file holds one line per image row, starting from the top of the image, with the
        depth of each pixel in that row separated by spaces. See :meth:`getDepthImage` for the
        definition of depth. Pixels in which no geometry is visible are written as -1.

        Args:
            filename: Text file to write, which may include a path

        Raises:
            ValueError: If filename is empty
            VisualizerError: If writing fails
        """
        self._write_depth_output(visualizer_wrapper.write_depth_image_data, filename, "depth image data")

    def writeDepthImageDataEXR(self, filename: str) -> None:
        """
        Write the depth image of the current view to an EXR file with lossless float compression.

        See :meth:`getDepthImage` for the definition of depth. Pixels in which no geometry is
        visible are written as -1.

        Args:
            filename: EXR file to write, which may include a path

        Raises:
            ValueError: If filename is empty
            VisualizerError: If writing fails
        """
        self._write_depth_output(visualizer_wrapper.write_depth_image_data_exr, filename, "EXR depth image")

    def writeNormDepthImage(self, filename: str, max_depth: float) -> None:
        """
        Write the depth image of the current view as a grayscale JPEG, normalized between the
        nearest depth and a maximum depth.

        The nearest visible surface is white and anything at or beyond ``max_depth`` is black.
        Pixels in which no geometry is visible are treated as lying at ``max_depth``.

        Args:
            filename: JPEG file to write, which may include a path
            max_depth: Depth that maps to black, in world units (e.g. the far side of the scene).
                Must be greater than zero.

        Raises:
            ValueError: If filename is empty or max_depth is not positive
            VisualizerError: If writing fails
        """
        if isinstance(max_depth, bool) or not isinstance(max_depth, _NUMERIC_TYPES):
            raise ValueError(f"max_depth must be a number, got {type(max_depth).__name__}")
        if not max_depth > 0:
            raise ValueError(f"max_depth must be greater than zero, got {max_depth}")
        self._write_depth_output(visualizer_wrapper.write_norm_depth_image, filename,
                                 "normalized depth image", float(max_depth))

    # Geometry Management Methods

    def clearGeometry(self) -> None:
        """
        Clear all geometry from visualizer.

        Warning:
            Do NOT use this to refresh a scene between animation frames. The
            visualizer syncs from the Context incrementally using the Context's
            dirty flags. Clearing discards the visualizer's geometry while the
            Context primitives remain marked clean, so the next rebuild pulls in
            nothing and subsequent frames render empty -- printWindow() then
            silently writes no file.

            To animate a changing Context, just call buildContextGeometry()
            and plotUpdate() each frame without clearing; additions, deletions
            and modifications are all picked up automatically.

        Note:
            Light sources (:meth:`addSphereLightSource` and the like) are not geometry
            and are left in place; remove them with :meth:`deleteLightSource`.

        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.clearGeometry(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to clear geometry: {e}")

    def clearContextGeometry(self) -> None:
        """
        Clear context geometry from visualizer.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.clearContextGeometry(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to clear context geometry: {e}")

    def deleteGeometry(self, geometry_id: int) -> None:
        """
        Delete specific geometry by ID.
        
        Args:
            geometry_id: ID of geometry to delete
            
        Raises:
            ValueError: If geometry ID is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(geometry_id, _INT_TYPE) or geometry_id < 0:
            raise ValueError("Geometry ID must be a non-negative integer")
        
        try:
            helios_lib.deleteGeometry(self.visualizer, geometry_id)
        except Exception as e:
            raise VisualizerError(f"Failed to delete geometry {geometry_id}: {e}")

    def updateContextPrimitiveColors(self) -> None:
        """
        Update context primitive colors.

        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        try:
            helios_lib.updateContextPrimitiveColors(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to update context primitive colors: {e}")

    # Geometry Vertex Manipulation Methods (v1.3.53+)

    def getGeometryVertices(self, geometry_id: int) -> List[vec3]:
        """
        Get vertices of a geometry primitive.

        Args:
            geometry_id: Unique identifier of the geometry primitive

        Returns:
            List of vertices as vec3 objects

        Raises:
            ValueError: If geometry ID is invalid
            VisualizerError: If operation fails

        Example:
            >>> # Get vertices of a specific geometry
            >>> vertices = visualizer.getGeometryVertices(geometry_id)
            >>> for vertex in vertices:
            ...     print(f"Vertex: ({vertex.x}, {vertex.y}, {vertex.z})")
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        if not isinstance(geometry_id, _INT_TYPE) or geometry_id < 0:
            raise ValueError("Geometry ID must be a non-negative integer")

        try:
            vertices_list = visualizer_wrapper.get_geometry_vertices(self.visualizer, geometry_id)
            # Convert [[x,y,z], ...] to [vec3(), ...]
            return [vec3(v[0], v[1], v[2]) for v in vertices_list]
        except Exception as e:
            raise VisualizerError(f"Failed to get geometry vertices: {e}")

    def setGeometryVertices(self, geometry_id: int, vertices: List[vec3]) -> None:
        """
        Set vertices of a geometry primitive.

        This allows dynamic modification of geometry shapes during visualization.
        Useful for animating geometry or adjusting shapes based on simulation results.

        Args:
            geometry_id: Unique identifier of the geometry primitive
            vertices: List of new vertices as vec3 objects

        Raises:
            ValueError: If parameters are invalid
            VisualizerError: If operation fails

        Example:
            >>> # Modify vertices of an existing geometry
            >>> vertices = visualizer.getGeometryVertices(geometry_id)
            >>> # Scale all vertices by 2x
            >>> scaled_vertices = [vec3(v.x*2, v.y*2, v.z*2) for v in vertices]
            >>> visualizer.setGeometryVertices(geometry_id, scaled_vertices)
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        if not isinstance(geometry_id, _INT_TYPE) or geometry_id < 0:
            raise ValueError("Geometry ID must be a non-negative integer")

        if not vertices or not isinstance(vertices, (list, tuple)):
            raise ValueError("Vertices must be a non-empty list")

        if not all(isinstance(v, vec3) for v in vertices):
            raise ValueError("All vertices must be vec3 objects")

        try:
            visualizer_wrapper.set_geometry_vertices(self.visualizer, geometry_id, vertices)
            logger.debug(f"Set {len(vertices)} vertices for geometry {geometry_id}")
        except Exception as e:
            raise VisualizerError(f"Failed to set geometry vertices: {e}")

    # Coordinate Axes and Grid Methods

    def addCoordinateAxes(self) -> None:
        """
        Add coordinate axes at origin with unit length.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.addCoordinateAxes(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to add coordinate axes: {e}")

    def addCoordinateAxesCustom(self, origin: vec3, length: vec3, sign: str = "both") -> None:
        """
        Add coordinate axes with custom properties.
        
        Args:
            origin: Axes origin position
            length: Axes length in each direction
            sign: Axis direction ("both" or "positive")
            
        Raises:
            ValueError: If parameters are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(origin, vec3):
            raise ValueError("Origin must be a vec3")
        if not isinstance(length, vec3):
            raise ValueError("Length must be a vec3")
        if not isinstance(sign, str) or sign not in ["both", "positive"]:
            raise ValueError("Sign must be 'both' or 'positive'")
        
        try:
            origin_array = (ctypes.c_float * 3)(origin.x, origin.y, origin.z)
            length_array = (ctypes.c_float * 3)(length.x, length.y, length.z)
            helios_lib.addCoordinateAxesCustom(self.visualizer, origin_array, length_array, sign.encode('utf-8'))
        except Exception as e:
            raise VisualizerError(f"Failed to add custom coordinate axes: {e}")

    def disableCoordinateAxes(self) -> None:
        """
        Remove coordinate axes.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.disableCoordinateAxes(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to disable coordinate axes: {e}")

    def addGridWireFrame(self, center: vec3, size: vec3, subdivisions: List[int]) -> None:
        """
        Add grid wireframe.
        
        Args:
            center: Grid center position
            size: Grid size in each direction
            subdivisions: Grid subdivisions [x, y, z]
            
        Raises:
            ValueError: If parameters are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(center, vec3):
            raise ValueError("Center must be a vec3")
        if not isinstance(size, vec3):
            raise ValueError("Size must be a vec3")
        if not isinstance(subdivisions, (list, tuple)) or len(subdivisions) != 3:
            raise ValueError("Subdivisions must be a list of 3 integers")
        if not all(isinstance(s, _INT_TYPE) and s > 0 for s in subdivisions):
            raise ValueError("All subdivisions must be positive integers")
        
        try:
            center_array = (ctypes.c_float * 3)(center.x, center.y, center.z)
            size_array = (ctypes.c_float * 3)(size.x, size.y, size.z)
            subdiv_array = (ctypes.c_int * 3)(*subdivisions)
            helios_lib.addGridWireFrame(self.visualizer, center_array, size_array, subdiv_array)
        except Exception as e:
            raise VisualizerError(f"Failed to add grid wireframe: {e}")

    # Colorbar Control Methods

    def enableColorbar(self) -> None:
        """
        Enable colorbar.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.enableColorbar(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to enable colorbar: {e}")

    def disableColorbar(self) -> None:
        """
        Disable colorbar.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.disableColorbar(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to disable colorbar: {e}")

    def setColorbarPosition(self, position: vec3) -> None:
        """
        Set colorbar position.
        
        Args:
            position: Colorbar position
            
        Raises:
            ValueError: If position is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(position, vec3):
            raise ValueError("Position must be a vec3")
        
        try:
            pos_array = (ctypes.c_float * 3)(position.x, position.y, position.z)
            helios_lib.setColorbarPosition(self.visualizer, pos_array)
        except Exception as e:
            raise VisualizerError(f"Failed to set colorbar position: {e}")

    def setColorbarSize(self, width: float, height: float) -> None:
        """
        Set colorbar size.
        
        Args:
            width: Colorbar width
            height: Colorbar height
            
        Raises:
            ValueError: If size is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(width, _NUMERIC_TYPES) or width <= 0:
            raise ValueError("Width must be a positive number")
        if not isinstance(height, _NUMERIC_TYPES) or height <= 0:
            raise ValueError("Height must be a positive number")
        
        try:
            size_array = (ctypes.c_float * 2)(float(width), float(height))
            helios_lib.setColorbarSize(self.visualizer, size_array)
        except Exception as e:
            raise VisualizerError(f"Failed to set colorbar size: {e}")

    def setColorbarRange(self, min_val: float, max_val: float) -> None:
        """
        Set colorbar range.

        Setting a range explicitly stops the colorbar from auto-ranging over the data, including
        for the degenerate range ``setColorbarRange(0, 0)``.

        Args:
            min_val: Minimum value
            max_val: Maximum value. Must be greater than or equal to ``min_val``; helios ignores an
                inverted range.

        Raises:
            ValueError: If range is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        if not isinstance(min_val, _NUMERIC_TYPES):
            raise ValueError("Minimum value must be numeric")
        if not isinstance(max_val, _NUMERIC_TYPES):
            raise ValueError("Maximum value must be numeric")
        if min_val > max_val:
            raise ValueError("Minimum value must not be greater than maximum value")

        try:
            helios_lib.setColorbarRange(self.visualizer, float(min_val), float(max_val))
        except Exception as e:
            raise VisualizerError(f"Failed to set colorbar range: {e}")

    def setColorbarTicks(self, ticks: List[float]) -> None:
        """
        Set colorbar tick marks.

        Args:
            ticks: List of tick values

        Note:
            If a tick value falls outside the colorbar range, the range is automatically expanded
            to fit it. Because the colormap limits follow the colorbar range, this changes the
            colors shown as well as the labels. To keep an explicit range authoritative, call
            :meth:`setColorbarRange` after :meth:`setColorbarTicks`.

        Raises:
            ValueError: If ticks are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(ticks, (list, tuple)):
            raise ValueError("Ticks must be a list or tuple")
        if not all(isinstance(t, _NUMERIC_TYPES) for t in ticks):
            raise ValueError("All tick values must be numeric")
        
        try:
            if ticks:
                ticks_array = (ctypes.c_float * len(ticks))(*ticks)
                helios_lib.setColorbarTicks(self.visualizer, ticks_array, len(ticks))
            else:
                helios_lib.setColorbarTicks(self.visualizer, None, 0)
        except Exception as e:
            raise VisualizerError(f"Failed to set colorbar ticks: {e}")

    def setColorbarTitle(self, title: str) -> None:
        """
        Set colorbar title.
        
        Args:
            title: Colorbar title
            
        Raises:
            ValueError: If title is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(title, str):
            raise ValueError("Title must be a string")
        
        try:
            helios_lib.setColorbarTitle(self.visualizer, title.encode('utf-8'))
        except Exception as e:
            raise VisualizerError(f"Failed to set colorbar title: {e}")

    def setColorbarFontColor(self, color: RGBcolor) -> None:
        """
        Set colorbar font color.
        
        Args:
            color: Font color
            
        Raises:
            ValueError: If color is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(color, RGBcolor):
            raise ValueError("Color must be an RGBcolor")
        
        try:
            color_array = (ctypes.c_float * 3)(color.r, color.g, color.b)
            helios_lib.setColorbarFontColor(self.visualizer, color_array)
        except Exception as e:
            raise VisualizerError(f"Failed to set colorbar font color: {e}")

    def setColorbarFontSize(self, font_size: int) -> None:
        """
        Set colorbar font size.
        
        Args:
            font_size: Font size
            
        Raises:
            ValueError: If font size is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(font_size, _INT_TYPE) or font_size <= 0:
            raise ValueError("Font size must be a positive integer")
        
        try:
            helios_lib.setColorbarFontSize(self.visualizer, font_size)
        except Exception as e:
            raise VisualizerError(f"Failed to set colorbar font size: {e}")

    # Colormap Methods

    def setColormap(self, colormap: Union[int, str]) -> None:
        """
        Set predefined colormap.
        
        Args:
            colormap: Colormap ID (one of the ``COLORMAP_*`` class constants: 0-5 or 7-9) or
                name ("HOT", "COOL", "RAINBOW", "LAVA", "PARULA", "GRAY", "LINES", "ALGAE",
                "GREEN"). ID 6 is the custom colormap, which is set with
                :meth:`setCustomColormap`. Each predefined colormap is identical to the
                Context colormap of the same name (see
                :meth:`pyhelios.Context.Context.getColormapControlPoints`).
            
        Raises:
            ValueError: If colormap is invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        colormap_map = {
            "HOT": self.COLORMAP_HOT, "COOL": self.COLORMAP_COOL, "RAINBOW": self.COLORMAP_RAINBOW,
            "LAVA": self.COLORMAP_LAVA, "PARULA": self.COLORMAP_PARULA, "GRAY": self.COLORMAP_GRAY,
            "LINES": self.COLORMAP_LINES, "ALGAE": self.COLORMAP_ALGAE, "GREEN": self.COLORMAP_GREEN,
        }
        
        if isinstance(colormap, str):
            if colormap.upper() not in colormap_map:
                raise ValueError(f"Unknown colormap name: {colormap}. Valid names: {', '.join(colormap_map)}")
            colormap_id = colormap_map[colormap.upper()]
        elif isinstance(colormap, _INT_TYPE):
            if colormap not in colormap_map.values():
                raise ValueError(f"Colormap ID must be one of {sorted(colormap_map.values())} "
                                 "(6 is the custom colormap; use setCustomColormap)")
            colormap_id = colormap
        else:
            raise ValueError("Colormap must be integer ID or string name")
        
        try:
            helios_lib.setColormap(self.visualizer, colormap_id)
        except Exception as e:
            raise VisualizerError(f"Failed to set colormap: {e}")

    def setCustomColormap(self, colors: List[RGBcolor], divisions: List[float]) -> None:
        """
        Set custom colormap.
        
        Args:
            colors: List of RGB colors
            divisions: List of division points (same length as colors)
            
        Raises:
            ValueError: If parameters are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(colors, (list, tuple)) or not colors:
            raise ValueError("Colors must be a non-empty list")
        if not isinstance(divisions, (list, tuple)) or not divisions:
            raise ValueError("Divisions must be a non-empty list")
        if len(colors) != len(divisions):
            raise ValueError("Colors and divisions must have the same length")
        
        if not all(isinstance(c, RGBcolor) for c in colors):
            raise ValueError("All colors must be RGBcolor objects")
        if not all(isinstance(d, _NUMERIC_TYPES) for d in divisions):
            raise ValueError("All divisions must be numeric")
        
        try:
            # Flatten colors to RGB array
            color_array = (ctypes.c_float * (len(colors) * 3))()
            for i, color in enumerate(colors):
                color_array[i*3] = color.r
                color_array[i*3+1] = color.g
                color_array[i*3+2] = color.b
            
            divisions_array = (ctypes.c_float * len(divisions))(*divisions)
            
            helios_lib.setCustomColormap(self.visualizer, color_array, divisions_array, len(colors))
        except Exception as e:
            raise VisualizerError(f"Failed to set custom colormap: {e}")

    # Advanced Coloring Methods

    def colorContextPrimitivesByObjectData(self, data_name: str, obj_ids: Optional[List[int]] = None) -> None:
        """
        Color context primitives by object data.
        
        Args:
            data_name: Name of object data to use for coloring
            obj_ids: Optional list of object IDs to color (None for all)
            
        Raises:
            ValueError: If parameters are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        if not isinstance(data_name, str) or not data_name.strip():
            raise ValueError("Data name must be a non-empty string")
        
        try:
            if obj_ids is None:
                helios_lib.colorContextPrimitivesByObjectData(self.visualizer, data_name.encode('utf-8'))
            else:
                if not isinstance(obj_ids, (list, tuple)):
                    raise ValueError("Object IDs must be a list or tuple")
                if not all(isinstance(oid, _INT_TYPE) and oid >= 0 for oid in obj_ids):
                    raise ValueError("All object IDs must be non-negative integers")
                
                if obj_ids:
                    obj_ids_array = (ctypes.c_uint * len(obj_ids))(*obj_ids)
                    helios_lib.colorContextPrimitivesByObjectDataIDs(self.visualizer, data_name.encode('utf-8'), obj_ids_array, len(obj_ids))
                else:
                    helios_lib.colorContextPrimitivesByObjectDataIDs(self.visualizer, data_name.encode('utf-8'), None, 0)
        except Exception as e:
            raise VisualizerError(f"Failed to color primitives by object data '{data_name}': {e}")

    def colorContextPrimitivesRandomly(self, uuids: Optional[List[int]] = None) -> None:
        """
        Color context primitives randomly.
        
        Args:
            uuids: Optional list of primitive UUIDs to color (None for all)
            
        Raises:
            ValueError: If UUIDs are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            if uuids is None:
                helios_lib.colorContextPrimitivesRandomly(self.visualizer, None, 0)
            else:
                if not isinstance(uuids, (list, tuple)):
                    raise ValueError("UUIDs must be a list or tuple")
                if not all(isinstance(uuid, _INT_TYPE) and uuid >= 0 for uuid in uuids):
                    raise ValueError("All UUIDs must be non-negative integers")
                
                if uuids:
                    uuid_array = (ctypes.c_uint * len(uuids))(*uuids)
                    helios_lib.colorContextPrimitivesRandomly(self.visualizer, uuid_array, len(uuids))
                else:
                    helios_lib.colorContextPrimitivesRandomly(self.visualizer, None, 0)
        except Exception as e:
            raise VisualizerError(f"Failed to color primitives randomly: {e}")

    def colorContextObjectsRandomly(self, obj_ids: Optional[List[int]] = None) -> None:
        """
        Color context objects randomly.
        
        Args:
            obj_ids: Optional list of object IDs to color (None for all)
            
        Raises:
            ValueError: If object IDs are invalid
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            if obj_ids is None:
                helios_lib.colorContextObjectsRandomly(self.visualizer, None, 0)
            else:
                if not isinstance(obj_ids, (list, tuple)):
                    raise ValueError("Object IDs must be a list or tuple")
                if not all(isinstance(oid, _INT_TYPE) and oid >= 0 for oid in obj_ids):
                    raise ValueError("All object IDs must be non-negative integers")
                
                if obj_ids:
                    obj_ids_array = (ctypes.c_uint * len(obj_ids))(*obj_ids)
                    helios_lib.colorContextObjectsRandomly(self.visualizer, obj_ids_array, len(obj_ids))
                else:
                    helios_lib.colorContextObjectsRandomly(self.visualizer, None, 0)
        except Exception as e:
            raise VisualizerError(f"Failed to color objects randomly: {e}")

    def clearColor(self) -> None:
        """
        Clear primitive colors from previous coloring operations.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.clearColor(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to clear colors: {e}")

    # Watermark Control Methods

    def hideWatermark(self) -> None:
        """
        Hide Helios logo watermark.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.hideWatermark(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to hide watermark: {e}")

    def showWatermark(self) -> None:
        """
        Show Helios logo watermark.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.showWatermark(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to show watermark: {e}")

    def updateWatermark(self) -> None:
        """
        Update watermark geometry to match current window size.

        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        try:
            helios_lib.updateWatermark(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to update watermark: {e}")

    # Navigation Gizmo Methods (v1.3.53+)

    def hideNavigationGizmo(self) -> None:
        """
        Hide navigation gizmo (coordinate axes indicator in corner).

        The navigation gizmo shows XYZ axes orientation and can be clicked
        to snap the camera to standard views (top, front, side, etc.).

        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        try:
            visualizer_wrapper.hide_navigation_gizmo(self.visualizer)
            logger.debug("Navigation gizmo hidden")
        except Exception as e:
            raise VisualizerError(f"Failed to hide navigation gizmo: {e}")

    def showNavigationGizmo(self) -> None:
        """
        Show navigation gizmo (coordinate axes indicator in corner).

        The navigation gizmo shows XYZ axes orientation and can be clicked
        to snap the camera to standard views (top, front, side, etc.).

        Note: Navigation gizmo is shown by default in v1.3.53+.

        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        try:
            visualizer_wrapper.show_navigation_gizmo(self.visualizer)
            logger.debug("Navigation gizmo shown")
        except Exception as e:
            raise VisualizerError(f"Failed to show navigation gizmo: {e}")

    # Performance and Utility Methods

    def enableMessages(self) -> None:
        """
        Enable standard output from visualizer plugin.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.enableMessages(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to enable messages: {e}")

    def disableMessages(self) -> None:
        """
        Disable standard output from visualizer plugin.
        
        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.disableMessages(self.visualizer)
        except Exception as e:
            raise VisualizerError(f"Failed to disable messages: {e}")

    def plotOnce(self, get_keystrokes: bool = True) -> None:
        """
        Run one rendering loop.

        Any geometry pending upload is transferred to the GPU before rendering, but unlike
        :meth:`plotUpdate` the Context geometry is not rebuilt. Call :meth:`buildContextGeometry`
        or :meth:`plotUpdate` if primitives have been added to or changed in the Context since the
        last render. The frame it renders can be read back with :meth:`getWindowPixelsRGB`.

        Args:
            get_keystrokes: Whether to process keystrokes

        Raises:
            VisualizerError: If operation fails
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        
        try:
            helios_lib.plotOnce(self.visualizer, get_keystrokes)
        except Exception as e:
            raise VisualizerError(f"Failed to run plot once: {e}")

    def plotUpdateWithVisibility(self, hide_window: bool = False) -> None:
        """
        Update visualization with window visibility control.

        Args:
            hide_window: Whether to hide the window during update

        Raises:
            VisualizerError: If operation fails
        """
        self._check_context_alive()
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        try:
            helios_lib.plotUpdateWithVisibility(self.visualizer, hide_window)
        except Exception as e:
            raise VisualizerError(f"Failed to update plot with visibility control: {e}")

    # Point Culling and LOD Methods (v1.3.54+)

    def setPointCullingEnabled(self, enabled: bool) -> None:
        """
        Enable or disable point cloud culling optimization.

        Point culling improves rendering performance for large point clouds by
        selectively rendering only points that are visible based on distance
        and density criteria.

        Args:
            enabled: True to enable culling, False to disable (default: True)

        Raises:
            ValueError: If enabled is not a boolean
            VisualizerError: If operation fails

        Example:
            >>> with Visualizer(800, 600) as vis:
            ...     vis.setPointCullingEnabled(False)  # Disable for highest quality
            ...     vis.setPointCullingEnabled(True)   # Enable for better performance
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(enabled, bool):
            raise ValueError(f"Enabled must be a boolean, got {type(enabled).__name__}")

        try:
            visualizer_wrapper.set_point_culling_enabled(self.visualizer, enabled)
            logger.debug(f"Point culling {'enabled' if enabled else 'disabled'}")
        except Exception as e:
            raise VisualizerError(f"Failed to set point culling enabled: {e}")

    def setPointCullingThreshold(self, threshold: int) -> None:
        """
        Set the minimum number of points required to trigger culling.

        Culling is only activated when the total point count exceeds this threshold.
        This prevents unnecessary culling overhead for small point clouds.

        Args:
            threshold: Point count threshold (default: 10000). Set to 0 to always enable.

        Raises:
            ValueError: If threshold is not a non-negative integer
            VisualizerError: If operation fails

        Example:
            >>> vis.setPointCullingThreshold(50000)  # Only cull for >50k points
            >>> vis.setPointCullingThreshold(0)      # Always enable culling
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(threshold, int):
            raise ValueError(f"Threshold must be an integer, got {type(threshold).__name__}")
        if threshold < 0:
            raise ValueError("Point culling threshold must be non-negative")

        try:
            visualizer_wrapper.set_point_culling_threshold(self.visualizer, threshold)
            logger.debug(f"Point culling threshold set to {threshold}")
        except Exception as e:
            raise VisualizerError(f"Failed to set point culling threshold: {e}")

    def setPointMaxRenderDistance(self, distance: float) -> None:
        """
        Set the maximum rendering distance for points.

        Points beyond this distance from the camera are not rendered, improving
        performance for large scenes. The distance is measured in world units.

        Args:
            distance: Maximum distance in world units. Use 0 for auto mode (scene_size * 5.0)

        Raises:
            ValueError: If distance is negative
            VisualizerError: If operation fails

        Example:
            >>> vis.setPointMaxRenderDistance(0.0)    # Auto mode
            >>> vis.setPointMaxRenderDistance(100.0)  # Fixed distance

        Note:
            Setting distance to 0 enables automatic mode, which calculates the
            render distance based on the scene bounding box dimensions.
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(distance, (int, float)):
            raise ValueError(f"Distance must be numeric, got {type(distance).__name__}")
        if distance < 0.0:
            raise ValueError("Point max render distance cannot be negative")

        try:
            visualizer_wrapper.set_point_max_render_distance(self.visualizer, float(distance))
            if distance == 0.0:
                logger.debug("Point max render distance set to auto mode")
            else:
                logger.debug(f"Point max render distance set to {distance}")
        except Exception as e:
            raise VisualizerError(f"Failed to set point max render distance: {e}")

    def setPointLODFactor(self, factor: float) -> None:
        """
        Set the level-of-detail factor for distance-based culling.

        Controls how aggressively points are culled based on distance from camera.
        Higher values result in more aggressive culling (better performance, lower quality).
        Lower values preserve more points (higher quality, lower performance).

        Args:
            factor: LOD factor (default: 10.0, typical range: 1.0-50.0). Must be positive.

        Raises:
            ValueError: If factor is not positive
            VisualizerError: If operation fails

        Example:
            >>> vis.setPointLODFactor(5.0)   # Conservative culling
            >>> vis.setPointLODFactor(10.0)  # Default culling
            >>> vis.setPointLODFactor(25.0)  # Aggressive culling

        Note:
            The LOD factor determines the rate at which point density decreases
            with distance. Higher factors mean points are culled more quickly
            as distance increases.
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")
        if not isinstance(factor, (int, float)):
            raise ValueError(f"LOD factor must be numeric, got {type(factor).__name__}")
        if factor <= 0.0:
            raise ValueError("Point LOD factor must be positive")

        # Warn about extreme values
        if factor < 1.0:
            logger.warning(f"Point LOD factor {factor} is very low (< 1.0), may cause performance issues")
        elif factor > 100.0:
            logger.warning(f"Point LOD factor {factor} is very high (> 100.0), may over-cull points")

        try:
            visualizer_wrapper.set_point_lod_factor(self.visualizer, float(factor))
            logger.debug(f"Point LOD factor set to {factor}")
        except Exception as e:
            raise VisualizerError(f"Failed to set point LOD factor: {e}")

    def getPointRenderingMetrics(self) -> dict:
        """
        Get point cloud rendering performance metrics.

        Provides detailed statistics about point cloud culling and rendering
        performance, useful for optimizing visualization settings.

        Returns:
            Dictionary with keys:
                - 'total_points' (int): Total number of points in the scene
                - 'rendered_points' (int): Number of points actually rendered after culling
                - 'culling_time_ms' (float): Time spent on culling in milliseconds

        Raises:
            VisualizerError: If operation fails

        Example:
            >>> metrics = vis.getPointRenderingMetrics()
            >>> print(f"Total: {metrics['total_points']}")
            >>> print(f"Rendered: {metrics['rendered_points']}")
            >>> cull_rate = (1 - metrics['rendered_points']/metrics['total_points']) * 100
            >>> print(f"Culling rate: {cull_rate:.1f}%")

        Note:
            Metrics are only meaningful after calling plotUpdate() or plotInteractive().
            The culling_time_ms represents CPU time spent on culling calculations,
            not total frame time.
        """
        if not self.visualizer:
            raise VisualizerError("Visualizer not initialized")

        try:
            metrics = visualizer_wrapper.get_point_rendering_metrics(self.visualizer)
            logger.debug(
                f"Point rendering metrics: {metrics['total_points']} total, "
                f"{metrics['rendered_points']} rendered, "
                f"{metrics['culling_time_ms']:.2f} ms culling time"
            )
            return metrics
        except Exception as e:
            raise VisualizerError(f"Failed to get point rendering metrics: {e}")

    # ------------------------------------------------------------------
    # helios-core v1.3.101: light color, light sources, depth pre-pass,
    # geometry preparation and path-traced rendering
    # ------------------------------------------------------------------

    #: Shape of a sphere light source (see :class:`LightSourceType`)
    LIGHT_SOURCE_SPHERE = LightSourceType.SPHERE
    #: Shape of a rectangle light source
    LIGHT_SOURCE_RECTANGLE = LightSourceType.RECTANGLE
    #: Shape of a disk light source
    LIGHT_SOURCE_DISK = LightSourceType.DISK

    def _call_native(self, action: str, function, *args):
        """Call a native wrapper function on this visualizer, raising VisualizerError on failure.

        NotImplementedError (a library that predates the function) is passed through unchanged.
        """
        if self.visualizer is None:
            raise VisualizerError("Visualizer has been destroyed")
        try:
            return function(self.visualizer, *args)
        except NotImplementedError:
            raise
        except Exception as e:
            raise VisualizerError(f"Failed to {action}: {e}") from e

    @staticmethod
    def _check_type(value, expected, name: str) -> None:
        if not isinstance(value, expected):
            raise ValueError(f"{name} must be a {expected.__name__}, got {type(value).__name__}")

    @staticmethod
    def _check_light_id(light_id) -> None:
        _check_uint(light_id, "light_id")

    def getLightDirection(self) -> vec3:
        """
        Get the direction of the directional light.

        Returns:
            Unit vector pointing from the scene toward the light source (the direction given to
            :meth:`setLightDirection`, normalized).

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails

        Example:
            >>> vis.setLightDirection(vec3(0, 0, 2))
            >>> vis.getLightDirection()  # vec3(0, 0, 1)
        """
        return vec3(*self._call_native("get light direction", visualizer_wrapper.get_light_direction))

    def setLightColor(self, color: RGBcolor) -> None:
        """
        Set the color of the directional light.

        The color tints the light that arrives directly from the directional light (the diffuse and
        specular shading). The ambient light is not affected: its colors are set with
        :meth:`setAmbientColors`. Setting the color to black therefore turns the directional light off
        and leaves the ambient light, which together with :meth:`addSphereLightSource`,
        :meth:`addRectangleLightSource` or :meth:`addDiskLightSource` gives a scene lit only by lamps.
        Has no effect with ``LIGHTING_NONE``.

        Args:
            color: Color of the directional light. The default is a warm white, RGBcolor(1.0, 0.9, 0.8).

        Raises:
            ValueError: If color is not an RGBcolor
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails

        Example:
            >>> vis.setLightColor(RGBcolor(0, 0, 0))  # light the scene with light sources only
        """
        self._check_type(color, RGBcolor, "Light color")
        self._call_native("set light color", visualizer_wrapper.set_light_color, (color.r, color.g, color.b))

    def getLightColor(self) -> RGBcolor:
        """
        Get the color of the directional light.

        Returns:
            Color of the directional light (default RGBcolor(1.0, 0.9, 0.8))

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        return RGBcolor(*self._call_native("get light color", visualizer_wrapper.get_light_color))

    def addSphereLightSource(self, position: vec3, radius: float) -> int:
        """
        Add a sphere light source, which emits uniformly from its surface in all directions.

        Light sources illuminate the scene but are not themselves drawn, and they have an effect only
        with ``LIGHTING_PHONG`` or ``LIGHTING_PHONG_SHADOWED`` (with the latter they cast shadows). The
        light a surface receives falls off with distance and with the angle of the surface to the source.

        The default intensity is 1, which is the brightness of the source's **surface**, not of the light
        it casts: a sphere of radius R at a distance d lights a surface facing it as the directional light
        does only when its intensity is (d/R)**2. A small source that is to light a scene from a distance
        therefore needs a large intensity; set it with :meth:`setLightSourceIntensity`.

        At most 25 sources that are on can light the OpenGL view; :meth:`renderPathTraced` takes any number.

        Args:
            position: Center of the sphere
            radius: Radius of the sphere, in scene units. Must be positive.

        Returns:
            Identifier of the light source. It stays valid until the source is deleted, and is not reused
            or changed when other sources are deleted.

        Raises:
            ValueError: If position is not a vec3 or radius is not a number
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the native call fails (for example a non-positive radius or a 26th source)

        Example:
            >>> vis.setLightingModel("phong")
            >>> lamp = vis.addSphereLightSource(vec3(0, 0, 2), 0.1)
            >>> vis.setLightSourceIntensity(lamp, (2 / 0.1) ** 2)  # as bright as the sun at 2 m
        """
        self._check_type(position, vec3, "Position")
        _check_real(radius, "Radius")
        return self._call_native("add sphere light source", visualizer_wrapper.add_sphere_light_source,
                                 position.to_list(), radius)

    def addRectangleLightSource(self, position: vec3, size: vec2, rotation: vec3) -> int:
        """
        Add a rectangular light source, which emits from one face only, like a diffuse panel.

        Before rotation the rectangle lies in the x-y plane and emits **upward, toward +z**; nothing is lit
        from behind the emitting face. To hang a panel above a scene and point it down, pass
        ``rotation=vec3(math.pi, 0, 0)``. The conventions are those of the radiation model's
        ``addRectangleRadiationSource()``.

        The intensity (default 1, set with :meth:`setLightSourceIntensity`) is the brightness of the
        panel's surface; see :meth:`addSphereLightSource` for what that means for a small or distant source.
        At most 25 sources that are on can light the OpenGL view; :meth:`renderPathTraced` takes any number.

        Args:
            position: Center of the rectangle
            size: Length of the rectangle along its x-axis (``.x``) and y-axis (``.y``) before rotation.
                Both must be positive.
            rotation: Rotation in **radians** about the x-, then y-, then z-axis, each following the
                right-hand rule. This is a vec3 of three angles, not a SphericalCoord.

        Returns:
            Identifier of the light source (stable until it is deleted)

        Raises:
            ValueError: If position or rotation is not a vec3, or size is not a vec2
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the native call fails (for example a non-positive size)

        Example:
            >>> import math
            >>> panel = vis.addRectangleLightSource(vec3(0, 0, 2), vec2(1, 0.5), vec3(math.pi, 0, 0))
        """
        self._check_type(position, vec3, "Position")
        self._check_type(size, vec2, "Size")
        self._check_type(rotation, vec3, "Rotation")
        return self._call_native("add rectangle light source", visualizer_wrapper.add_rectangle_light_source,
                                 position.to_list(), size.to_list(), rotation.to_list())

    def addDiskLightSource(self, position: vec3, radius: float, rotation: vec3) -> int:
        """
        Add a disk light source, which emits from one face only.

        Before rotation the disk lies in the x-y plane and emits **upward, toward +z**; nothing is lit from
        behind the emitting face. To point it down, pass ``rotation=vec3(math.pi, 0, 0)``. The conventions
        are those of the radiation model's ``addDiskRadiationSource()``.

        The intensity (default 1, set with :meth:`setLightSourceIntensity`) is the brightness of the disk's
        surface; see :meth:`addSphereLightSource`. At most 25 sources that are on can light the OpenGL view;
        :meth:`renderPathTraced` takes any number.

        Args:
            position: Center of the disk
            radius: Radius of the disk, in scene units. Must be positive.
            rotation: Rotation in **radians** about the x-, then y-, then z-axis (a vec3 of three angles,
                not a SphericalCoord)

        Returns:
            Identifier of the light source (stable until it is deleted)

        Raises:
            ValueError: If position or rotation is not a vec3, or radius is not a number
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the native call fails

        Example:
            >>> import math
            >>> spot = vis.addDiskLightSource(vec3(0, 0, 1.5), 0.2, vec3(math.pi, 0, 0))
        """
        self._check_type(position, vec3, "Position")
        _check_real(radius, "Radius")
        self._check_type(rotation, vec3, "Rotation")
        return self._call_native("add disk light source", visualizer_wrapper.add_disk_light_source,
                                 position.to_list(), radius, rotation.to_list())

    def deleteLightSource(self, light_id: int) -> None:
        """
        Delete a light source. The identifiers of the other light sources do not change.

        Args:
            light_id: Identifier of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        self._call_native("delete light source", visualizer_wrapper.delete_light_source, light_id)

    def doesLightSourceExist(self, light_id: int) -> bool:
        """
        Check whether a light source exists.

        Args:
            light_id: Identifier of the light source

        Returns:
            True if a light source with this identifier exists

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        self._check_light_id(light_id)
        return self._call_native("query light source", visualizer_wrapper.does_light_source_exist, light_id)

    def getAllLightSourceIDs(self) -> List[int]:
        """
        Get the identifiers of all sphere, rectangle and disk light sources that exist.

        Returns:
            Identifiers in increasing order

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        return self._call_native("get light source IDs", visualizer_wrapper.get_all_light_source_ids)

    def getLightSourceType(self, light_id: int) -> LightSourceType:
        """
        Get the shape of a light source.

        Args:
            light_id: Identifier of the light source

        Returns:
            LightSourceType.SPHERE, RECTANGLE or DISK (an IntEnum, equal to 0, 1 or 2)

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        return LightSourceType(self._call_native("get light source type", visualizer_wrapper.get_light_source_type, light_id))

    def setLightSourcePosition(self, light_id: int, position: vec3) -> None:
        """
        Set the position of the center of a light source.

        Args:
            light_id: Identifier of the light source
            position: New center of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer or position is not a vec3
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        self._check_type(position, vec3, "Position")
        self._call_native("set light source position", visualizer_wrapper.set_light_source_vector,
                          light_id, "Position", position.to_list())

    def getLightSourcePosition(self, light_id: int) -> vec3:
        """
        Get the position of the center of a light source.

        Args:
            light_id: Identifier of the light source

        Returns:
            Center of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        return vec3(*self._call_native("get light source position", visualizer_wrapper.get_light_source_vector,
                                       light_id, "Position", 3))

    def setLightSourceRotation(self, light_id: int, rotation: vec3) -> None:
        """
        Set the rotation of a rectangle or disk light source, replacing the rotation it had.

        Args:
            light_id: Identifier of a rectangle or disk light source. A sphere has no orientation, and
                giving one raises an error.
            rotation: Rotation in **radians** about the x-, then y-, then z-axis, applied to the source
                lying in the x-y plane and emitting toward +z. ``vec3(math.pi, 0, 0)`` points it down.

        Raises:
            ValueError: If light_id is not a non-negative integer or rotation is not a vec3
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier, or it is a sphere
        """
        self._check_light_id(light_id)
        self._check_type(rotation, vec3, "Rotation")
        self._call_native("set light source rotation", visualizer_wrapper.set_light_source_vector,
                          light_id, "Rotation", rotation.to_list())

    def getLightSourceRotation(self, light_id: int) -> vec3:
        """
        Get the rotation of a rectangle or disk light source.

        Args:
            light_id: Identifier of a rectangle or disk light source

        Returns:
            Rotation in **radians** about the x-, then y-, then z-axis

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier, or it is a sphere
        """
        self._check_light_id(light_id)
        return vec3(*self._call_native("get light source rotation", visualizer_wrapper.get_light_source_vector,
                                       light_id, "Rotation", 3))

    def setLightSourceRadius(self, light_id: int, radius: float) -> None:
        """
        Set the radius of a sphere or disk light source. The size of a rectangle is set with
        :meth:`setLightSourceSize`.

        Args:
            light_id: Identifier of a sphere or disk light source
            radius: Radius in scene units. Must be positive.

        Raises:
            ValueError: If light_id is not a non-negative integer or radius is not a number
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the native call fails (unknown identifier, a rectangle, or a non-positive radius)
        """
        self._check_light_id(light_id)
        _check_real(radius, "Radius")
        self._call_native("set light source radius", visualizer_wrapper.set_light_source_scalar,
                          light_id, "Radius", radius)

    def getLightSourceRadius(self, light_id: int) -> float:
        """
        Get the radius of a sphere or disk light source.

        Args:
            light_id: Identifier of a sphere or disk light source

        Returns:
            Radius in scene units

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier, or it is a rectangle
        """
        self._check_light_id(light_id)
        return self._call_native("get light source radius", visualizer_wrapper.get_light_source_scalar,
                                 light_id, "Radius")

    def setLightSourceSize(self, light_id: int, size: vec2) -> None:
        """
        Set the size of a rectangular light source. The size of a sphere or disk is set with
        :meth:`setLightSourceRadius`.

        Args:
            light_id: Identifier of a rectangular light source
            size: Length along its x-axis (``.x``) and y-axis (``.y``) before rotation. Both must be positive.

        Raises:
            ValueError: If light_id is not a non-negative integer or size is not a vec2
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the native call fails (unknown identifier, not a rectangle, or a non-positive size)
        """
        self._check_light_id(light_id)
        self._check_type(size, vec2, "Size")
        self._call_native("set light source size", visualizer_wrapper.set_light_source_vector,
                          light_id, "Size", size.to_list())

    def getLightSourceSize(self, light_id: int) -> vec2:
        """
        Get the size of a rectangular light source.

        Args:
            light_id: Identifier of a rectangular light source

        Returns:
            Length along its x-axis (``.x``) and y-axis (``.y``) before rotation

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier, or it is not a rectangle
        """
        self._check_light_id(light_id)
        return vec2(*self._call_native("get light source size", visualizer_wrapper.get_light_source_vector,
                                       light_id, "Size", 2))

    def setLightSourceColor(self, light_id: int, color: RGBcolor) -> None:
        """
        Set the color of the light a light source emits (default white).

        Args:
            light_id: Identifier of the light source
            color: Color of the emitted light

        Raises:
            ValueError: If light_id is not a non-negative integer or color is not an RGBcolor
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        self._check_type(color, RGBcolor, "Color")
        self._call_native("set light source color", visualizer_wrapper.set_light_source_vector,
                          light_id, "Color", (color.r, color.g, color.b))

    def getLightSourceColor(self, light_id: int) -> RGBcolor:
        """
        Get the color of the light a light source emits.

        Args:
            light_id: Identifier of the light source

        Returns:
            Color of the emitted light

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        return RGBcolor(*self._call_native("get light source color", visualizer_wrapper.get_light_source_vector,
                                           light_id, "Color", 3))

    def setLightSourceIntensity(self, light_id: int, intensity: float) -> None:
        """
        Set the intensity of a light source.

        The intensity is the brightness of the **surface** of the source, as the flux of a radiation model
        source is the flux leaving its surface. A surface whose whole view is filled by a source of
        intensity 1 is lit as it is by the directional light shining straight onto it, and a source that
        fills a fraction of that view lights it by that fraction. Making a source larger at the same
        intensity therefore makes the scene brighter, and a small source that is to light a scene from a
        distance needs a large intensity: a sphere of radius R at a distance d lights a surface facing it
        as the directional light does when its intensity is (d/R)**2.

        :meth:`setLightIntensityFactor` does not scale the light sources; :meth:`setExposure` brightens or
        darkens the whole image.

        In a path-traced render (:meth:`renderPathTraced`) the intensity is in the units of the irradiance of
        :meth:`setPathTraceSun`: a surface whose whole view is filled by a source of intensity 800 receives as
        much light as a sun of 800 W/m^2 gives it from straight above.

        Args:
            light_id: Identifier of the light source
            intensity: Surface brightness of the source (default 1). Must not be negative.

        Raises:
            ValueError: If light_id is not a non-negative integer or intensity is not a number
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier, or the intensity is negative

        Example:
            >>> lamp = vis.addSphereLightSource(vec3(0, 0, 1), 0.05)
            >>> vis.setLightSourceIntensity(lamp, (1.0 / 0.05) ** 2)  # 400
        """
        self._check_light_id(light_id)
        _check_real(intensity, "Intensity")
        self._call_native("set light source intensity", visualizer_wrapper.set_light_source_scalar,
                          light_id, "Intensity", intensity)

    def getLightSourceIntensity(self, light_id: int) -> float:
        """
        Get the intensity (surface brightness) of a light source.

        Args:
            light_id: Identifier of the light source

        Returns:
            Intensity of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        return self._call_native("get light source intensity", visualizer_wrapper.get_light_source_scalar,
                                 light_id, "Intensity")

    def enableLightSource(self, light_id: int) -> None:
        """
        Turn a light source on. A source is on when it is added; turning it off with
        :meth:`disableLightSource` and on again keeps everything set for it, and its identifier.

        Args:
            light_id: Identifier of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        self._call_native("enable light source", visualizer_wrapper.light_source_switch, "EnableLightSource", light_id)

    def disableLightSource(self, light_id: int) -> None:
        """
        Turn a light source off without deleting it.

        A source that is off gives no light, costs nothing to draw and does not count toward the 25 that can
        light the OpenGL view. Its position, size, color, intensity and identifier are kept.

        Args:
            light_id: Identifier of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        self._call_native("disable light source", visualizer_wrapper.light_source_switch, "DisableLightSource", light_id)

    def isLightSourceEnabled(self, light_id: int) -> bool:
        """
        Check whether a light source is on.

        Args:
            light_id: Identifier of the light source

        Returns:
            True if the light source is on

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        return bool(self._call_native("query light source", visualizer_wrapper.light_source_switch,
                                      "IsLightSourceEnabled", light_id))

    def enableLightSourceShadows(self, light_id: int) -> None:
        """
        Let a light source cast shadows (the default).

        A light source casts shadows only with ``LIGHTING_PHONG_SHADOWED``, as the directional light does,
        from a shadow map of the scene seen from its center that is redrawn only when the geometry or the
        source changes.

        Args:
            light_id: Identifier of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        self._call_native("enable light source shadows", visualizer_wrapper.light_source_switch,
                          "EnableLightSourceShadows", light_id)

    def disableLightSourceShadows(self, light_id: int) -> None:
        """
        Stop a light source from casting shadows. Its light then passes through the geometry, which
        saves the cost of its shadow map.

        Args:
            light_id: Identifier of the light source

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        self._call_native("disable light source shadows", visualizer_wrapper.light_source_switch,
                          "DisableLightSourceShadows", light_id)

    def isLightSourceShadowEnabled(self, light_id: int) -> bool:
        """
        Check whether a light source casts shadows.

        Args:
            light_id: Identifier of the light source

        Returns:
            True if the light source casts shadows when the lighting model is ``LIGHTING_PHONG_SHADOWED``

        Raises:
            ValueError: If light_id is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If no light source has this identifier
        """
        self._check_light_id(light_id)
        return bool(self._call_native("query light source shadows", visualizer_wrapper.light_source_switch,
                                      "IsLightSourceShadowEnabled", light_id))

    def setLightSourceShadowResolution(self, resolution: int) -> None:
        """
        Set the resolution of the shadow maps of all light sources.

        Each light source that casts shadows has a shadow map of six square faces. A higher resolution
        gives sharper shadows and takes more memory: about 4 bytes per texel per face, which is 24 MB per
        source at the default of 1024 and 600 MB for 25 sources.

        Args:
            resolution: Side length of each face in texels (default 1024). At least 16 and no more than the
                largest texture the graphics driver supports.

        Raises:
            ValueError: If resolution is not a non-negative integer
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the resolution is out of range
        """
        _check_uint(resolution, "Shadow resolution")
        self._call_native("set light source shadow resolution",
                          visualizer_wrapper.set_light_source_shadow_resolution, resolution)

    def getLightSourceShadowResolution(self) -> int:
        """
        Get the resolution of the shadow maps of the light sources.

        Returns:
            Side length of each face of a shadow map, in texels

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        return self._call_native("get light source shadow resolution",
                                 visualizer_wrapper.get_light_source_shadow_resolution)

    def enableDepthPrepass(self) -> None:
        """
        Draw the depth of the opaque surfaces ahead of the colors when a lighting model is active
        (the default).

        With ``LIGHTING_PHONG`` or ``LIGHTING_PHONG_SHADOWED`` most of the cost of a frame is lighting
        fragments, and where surfaces overlap on screen (as the leaves of a canopy do) most of them are
        hidden. The pre-pass records the nearest opaque surface at each pixel first, so hidden fragments
        are rejected before they are lit: a scene of many overlapping surfaces draws several times faster,
        a scene with none slightly slower. The image is the same, except that a partly transparent fragment
        drawn before a surface behind it shows the background where it could otherwise show a surface
        farther away.

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        self._call_native("enable depth pre-pass", visualizer_wrapper.call_no_argument, "EnableDepthPrepass")

    def disableDepthPrepass(self) -> None:
        """
        Draw each frame in a single pass, lighting every fragment whether or not it ends up visible.

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        self._call_native("disable depth pre-pass", visualizer_wrapper.call_no_argument, "DisableDepthPrepass")

    def isDepthPrepassEnabled(self) -> bool:
        """
        Check whether the depth pre-pass is enabled.

        Returns:
            True if the depth pre-pass is enabled (the default)

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        return bool(self._call_native("query depth pre-pass", visualizer_wrapper.call_no_argument, "IsDepthPrepassEnabled"))

    def prepareContextGeometry(self) -> None:
        """
        Do the part of :meth:`plotUpdate` that brings the Context geometry into the visualizer, which
        needs no OpenGL.

        The next :meth:`plotUpdate` then skips this work, unless the Context geometry has changed in the
        meantime. This lets the work be done ahead of time, or on another thread, so that rendering several
        visualizers one after another is limited by the time to draw rather than by the time to update each
        one. Only :meth:`plotUpdate` needs the thread that owns the OpenGL contexts.

        This may be called at the same time for different visualizers only when each has a different
        Context, and nothing else may be done with the visualizer or its Context during the call. A change
        made after this call to material data, or to which primitives are colored by data, may not appear
        until the plotUpdate() after next, so call this just before :meth:`plotUpdate`.

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails

        Example:
            >>> vis.buildContextGeometry(context)
            >>> vis.prepareContextGeometry()
            >>> vis.plotUpdate()
        """
        self._check_context_alive()
        self._call_native("prepare Context geometry", visualizer_wrapper.call_no_argument, "PrepareContextGeometry")

    def makeContextCurrent(self) -> None:
        """
        Make this visualizer's OpenGL context the current one.

        Each visualizer has its own OpenGL context, so several can be alive together. Drawing, reading
        images and destruction do this themselves. Call it before any other method that touches the GPU,
        such as one that adds a texture, if another visualizer has been used since this one was.

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        self._call_native("make OpenGL context current", visualizer_wrapper.call_no_argument, "MakeContextCurrent")

    def setPathTraceSkyUniform(self, color: RGBcolor, strength: float = 1.0) -> None:
        """
        Light path-traced renders (:meth:`renderPathTraced`) with a sky of the same radiance in every
        direction.

        The sky lights the scene from every direction that geometry does not block, and the camera sees it
        where no geometry is in view. The default sky is white with strength 1. This replaces a physical
        sky set by :meth:`setPathTraceSkyNishita`.

        Args:
            color: Color of the sky, sRGB-encoded as other Helios colors are
            strength: Radiance of the sky for a white color, in W m^-2 sr^-1 (or any consistent unit,
                with the exposure adjusted to suit). Must not be negative.

        Raises:
            ValueError: If color is not an RGBcolor or strength is not a number
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the strength is negative or not finite

        Example:
            >>> vis.setPathTraceSkyUniform(RGBcolor(0.55, 0.7, 1.0), 30.0)  # blue sky
        """
        self._check_type(color, RGBcolor, "Sky color")
        _check_real(strength, "Sky strength")
        self._call_native("set uniform path-trace sky", visualizer_wrapper.set_path_trace_sky_uniform,
                          (color.r, color.g, color.b), strength)

    def setPathTraceSkyNishita(self, sky: Optional[PathTraceNishitaSky] = None) -> None:
        """
        Light path-traced renders with a physical sky computed for the sun's position.

        Sunlight is scattered by air molecules and aerosols and absorbed by ozone (after Nishita et al.,
        1993), giving a blue sky that whitens toward the horizon and a sun that dims and reddens as it sets.
        The sun lies in the direction set by :meth:`setLightDirection`. Below the horizon is a ground of
        ``sky.ground_color`` that lights surfaces from below. This replaces a uniform sky set by
        :meth:`setPathTraceSkyUniform`.

        Radiance is on the scale of Blender's Nishita sky: a white surface in noon sun is near 50, so an
        exposure of about -5 stops (:attr:`PathTraceSettings.exposure_stops`) suits a sunlit scene.

        The sky includes its own sun, so a render with this sky and a sun from :meth:`setPathTraceSun`
        raises an error; call :meth:`disablePathTraceSun` first.

        Args:
            sky: Densities, sun settings and ground color. None (the default) uses the physical sky of a
                clear day at sea level, the same as ``PathTraceNishitaSky()``.

        Raises:
            ValueError: If sky is not a PathTraceNishitaSky, or one of its fields has the wrong type
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If a sky setting is out of range (checked by the native library)

        Example:
            >>> vis.setLightDirection(vec3(0.4, -0.3, 0.3))
            >>> vis.setPathTraceSkyNishita(PathTraceNishitaSky(dust_density=2.0))
        """
        if sky is None:
            self._call_native("set physical path-trace sky", visualizer_wrapper.set_path_trace_sky_nishita_default)
            return
        self._check_type(sky, PathTraceNishitaSky, "Sky")
        sky.validate()
        c = sky.ground_color
        self._call_native("set physical path-trace sky", visualizer_wrapper.set_path_trace_sky_nishita,
                          sky.strength, sky.sun_intensity, sky.sun_disc, sky.sun_angular_diameter_degrees,
                          sky.altitude, sky.air_density, sky.dust_density, sky.ozone_density,
                          (c.r, c.g, c.b), sky.fade_ground_in_view)

    def setPathTraceSun(self, color: RGBcolor, irradiance: float, angular_diameter_degrees: float = 0.545) -> None:
        """
        Light path-traced renders with the sun, a disc in the direction set by :meth:`setLightDirection`.

        The sun disc lights the scene but is not drawn where the camera sees the sky. Use it with a uniform
        sky (:meth:`setPathTraceSkyUniform`); a physical sky (:meth:`setPathTraceSkyNishita`) has its own sun,
        and rendering with both raises an error.

        Args:
            color: Color of the sunlight, sRGB-encoded as other Helios colors are
            irradiance: Irradiance of the sun for a white color on a surface facing it, in W m^-2 (or any
                consistent unit). Must not be negative.
            angular_diameter_degrees: Angular diameter of the sun disc in **degrees** (default 0.545, about
                the real sun's), which sets how soft shadow edges are. Must lie strictly between 0 and 180.

        Raises:
            ValueError: If color is not an RGBcolor, or irradiance or angular_diameter_degrees is not a number
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If irradiance or the angular diameter is out of range

        Example:
            >>> vis.setPathTraceSkyUniform(RGBcolor(0.55, 0.7, 1.0), 30.0)
            >>> vis.setPathTraceSun(RGBcolor(1, 1, 1), 800.0)
        """
        self._check_type(color, RGBcolor, "Sun color")
        _check_real(irradiance, "Sun irradiance")
        _check_real(angular_diameter_degrees, "Sun angular diameter")
        self._call_native("set path-trace sun", visualizer_wrapper.set_path_trace_sun,
                          (color.r, color.g, color.b), irradiance, angular_diameter_degrees)

    def disablePathTraceSun(self) -> None:
        """
        Stop lighting path-traced renders with the sun of :meth:`setPathTraceSun` (the default).

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        self._call_native("disable path-trace sun", visualizer_wrapper.disable_path_trace_sun)

    def renderPathTraced(self, output_file: str, settings: Optional[PathTraceSettings] = None) -> None:
        """
        Render the current view by path tracing and write it to an image file.

        The scene is traced as the Visualizer shows it: the same camera, the same Context primitives with
        the same colors (colormap colors included) and textures, and texture transparency. Call
        :meth:`buildContextGeometry` first; :meth:`plotUpdate` is not needed. Surfaces are thin two-sided
        sheets with their color as albedo: a glossy dielectric coat over a diffuse layer that reflects and,
        optionally, transmits light. They are lit by the sky (:meth:`setPathTraceSkyUniform`, white with
        strength 1 by default, or :meth:`setPathTraceSkyNishita`), the sun (:meth:`setPathTraceSun`, or
        the sun of the physical sky) and the light sources that are on (:meth:`addSphereLightSource` and the
        like), including light reflected and transmitted between surfaces. A light source is also seen, as a
        shape of its brightness. For a scene lit by light sources alone, give the sky a strength of 0.
        :meth:`enableSmoothShading` / :meth:`disableSmoothShading` and :meth:`disableNormalMaps` apply here
        as in the OpenGL view. The OpenGL lighting settings (:meth:`setLightColor`,
        :meth:`setLightIntensityFactor`, :meth:`setExposure`, ambient colors) do not affect path-traced
        renders; the light direction and the light sources are shared.

        The coat and transmission are set per material with Context material data, via
        ``Context.setMaterialData(material_label, label, value)``; every label is optional:

        - ``render_roughness`` (float, 0 to 1, default 0.5): roughness of the coat, mirror-like (0) to
          fully rough (1).
        - ``render_specular`` (float, 0 to 1, default 0.5): strength of the coat (reflectance at normal
          incidence 0.08 times this); 0 gives a matte surface.
        - ``render_transmission`` (float, 0 to 1, default 0): fraction of the light reaching the diffuse
          layer that is transmitted to the other side.
        - ``render_transmission_color`` (vec3, sRGB-encoded, default the surface's color): color of
          transmitted light.

        Pass the float labels as Python floats (``0.0``, not ``0``): ``setMaterialData`` stores a Python
        int as int data, and a label of the wrong type stops the render with an error naming the material.
        ``Context.getPrimitiveMaterialLabel(uuid)`` gives the material of a primitive.

        The image format follows the extension: ``.png`` and ``.jpg``/``.jpeg`` hold the radiance times
        2**exposure_stops passed through the view transform, with the Visualizer's overlays; ``.exr`` holds
        linear radiance (and with ``write_aovs`` albedo, normal, depth and primitive channels). The image has
        the resolution of the framebuffer (:meth:`getFramebufferSize`).

        Only Context primitives are traced; geometry added directly to the Visualizer (coordinate axes,
        grid wireframes) does not appear, and a warning gives its count. Colors are used as reflectances,
        so the image does not match the OpenGL view pixel for pixel.

        Args:
            output_file: Path of the image file (.png, .jpg, .jpeg or .exr), absolute or relative to the
                current working directory
            settings: Samples, bounces, exposure, seed, device, view transform, pixel filter, lens and output
                options. None (the default) uses ``PathTraceSettings()``, which renders on a GPU where one is
                usable (``device=PathTraceDevice.AUTO``).

        Raises:
            ValueError: If output_file is not a non-empty string, settings is not a PathTraceSettings, or a
                setting has the wrong type
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the render fails, including errors the native library reports for the
                settings, the file extension, material data, or a physical sky combined with
                setPathTraceSun()

        Example:
            >>> vis.buildContextGeometry(context)
            >>> vis.setPathTraceSkyNishita()
            >>> vis.renderPathTraced("canopy.png", PathTraceSettings(samples_per_pixel=64, exposure_stops=-5.0))
            >>> vis.getLastPathTraceDevice()
            'vulkan'
        """
        if not isinstance(output_file, str) or not output_file:
            raise ValueError("output_file must be a non-empty string")
        if settings is None:
            settings = PathTraceSettings()
        self._check_type(settings, PathTraceSettings, "Settings")
        settings.validate()
        self._check_context_alive()
        resolved = _resolve_user_path(output_file)
        self._call_native("render path-traced image", visualizer_wrapper.render_path_traced, resolved,
                          settings.samples_per_pixel, settings.max_bounces, settings.exposure_stops, settings.seed,
                          int(settings.device), settings.hardware_ray_tracing, int(settings.view_transform),
                          int(settings.pixel_filter), settings.filter_width, settings.aperture_diameter,
                          settings.focus_distance, settings.write_aovs, settings.denoise, settings.draw_overlays)

    def getLastPathTraceDevice(self) -> str:
        """
        Get the name of the device the last path-traced render ran on.

        Returns:
            ``"cpu"``, ``"vulkan"`` (a GPU, rays traced in software) or ``"vulkan (hardware ray tracing)"``;
            an empty string before the first render

        Raises:
            NotImplementedError: If the library predates helios-core v1.3.101
            VisualizerError: If the operation fails
        """
        return self._call_native("get last path-trace device", visualizer_wrapper.get_last_path_trace_device)

    def __del__(self):
        """Destructor to ensure proper cleanup."""
        if hasattr(self, 'visualizer') and self.visualizer is not None:
            try:
                visualizer_wrapper.destroy_visualizer(self.visualizer)
            except Exception:
                pass  # Ignore errors during destruction