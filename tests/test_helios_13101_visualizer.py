"""
Tests for the Visualizer API added in helios-core v1.3.101: the directional light's color and
direction, sphere/rectangle/disk light sources, the depth pre-pass, prepareContextGeometry() and
makeContextCurrent(), and path-traced rendering. Also pins the 1.3.101 change that made
getWindowPixelsRGB() and getDepthMap() return their rows top-down, like getPixelUUIDs().

Every path-traced render here runs on the CPU (PathTraceDevice.CPU) at a tiny resolution. A
render with PathTraceDevice.AUTO or VULKAN would open a Vulkan device, and on macOS a GPU device in
a forked test child is not safe (see the Metal notes for the test suite).
"""

import math
import struct

import pytest

from pyhelios import Context, Global
from pyhelios.Visualizer import (
    Visualizer,
    VisualizerError,
    LightSourceType,
    PathTraceSettings,
    PathTraceNishitaSky,
    PathTraceDevice,
    PathTraceViewTransform,
    PathTracePixelFilter,
)
from pyhelios.wrappers import UVisualizerWrapper as visualizer_wrapper
from pyhelios.wrappers.DataTypes import vec2, vec3, RGBcolor, SphericalCoord
from tests.test_visualizer import is_headless_environment


def _cpu_settings(**overrides) -> PathTraceSettings:
    """Settings for a fast CPU render: never AUTO or VULKAN, which could open a GPU device."""
    values = dict(samples_per_pixel=4, max_bounces=1, device=PathTraceDevice.CPU, denoise=False)
    values.update(overrides)
    return PathTraceSettings(**values)


def _render_cpu(vis, path, **overrides) -> None:
    """Render on the CPU and check that the CPU was used and the file was written."""
    vis.renderPathTraced(str(path), _cpu_settings(**overrides))
    assert vis.getLastPathTraceDevice() == "cpu"
    assert path.stat().st_size > 0


def _detached_visualizer() -> Visualizer:
    """A Visualizer object with no native visualizer, so a method that passes validation raises VisualizerError."""
    vis = Visualizer.__new__(Visualizer)
    vis.visualizer = None
    return vis


def _png_size(path):
    """(width, height) from a PNG file's IHDR chunk."""
    with open(path, "rb") as handle:
        header = handle.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG file"
    return struct.unpack(">II", header[16:24])


# ---------------------------------------------------------------------------
# Pure Python: enums, dataclass defaults, validation before any native call
# ---------------------------------------------------------------------------

@pytest.mark.cross_platform
class TestVisualizer13101Types:

    def test_enum_values_match_cpp(self):
        assert (LightSourceType.SPHERE, LightSourceType.RECTANGLE, LightSourceType.DISK) == (0, 1, 2)
        assert (Visualizer.LIGHT_SOURCE_SPHERE, Visualizer.LIGHT_SOURCE_RECTANGLE, Visualizer.LIGHT_SOURCE_DISK) == (0, 1, 2)
        assert (PathTraceDevice.AUTO, PathTraceDevice.CPU, PathTraceDevice.VULKAN) == (0, 1, 2)
        assert (PathTraceViewTransform.STANDARD, PathTraceViewTransform.AGX) == (0, 1)
        assert (PathTracePixelFilter.BOX, PathTracePixelFilter.BLACKMAN_HARRIS) == (0, 1)

    def test_path_trace_settings_defaults_match_cpp(self):
        s = PathTraceSettings()
        assert s.samples_per_pixel == 64
        assert s.max_bounces == 8
        assert s.exposure_stops == 0.0
        assert s.seed == 0
        assert s.device is PathTraceDevice.AUTO
        assert s.hardware_ray_tracing is True
        assert s.view_transform is PathTraceViewTransform.AGX
        assert s.pixel_filter is PathTracePixelFilter.BLACKMAN_HARRIS
        assert s.filter_width == 1.5
        assert s.aperture_diameter == 0.0
        assert s.focus_distance == 0.0
        assert s.write_aovs is False
        assert s.denoise is True
        assert s.draw_overlays is True

    def test_nishita_sky_defaults_match_cpp(self):
        sky = PathTraceNishitaSky()
        assert sky.strength == 1.0
        assert sky.sun_intensity == 1.0
        assert sky.sun_disc is True
        assert sky.sun_angular_diameter_degrees == pytest.approx(0.545)
        assert sky.altitude == 0.0
        assert sky.air_density == 1.0
        assert sky.dust_density == 1.0
        assert sky.ozone_density == 1.0
        assert isinstance(sky.ground_color, RGBcolor)
        assert sky.ground_color.r == pytest.approx(0.55)
        assert sky.ground_color.g == pytest.approx(0.45)
        assert sky.ground_color.b == pytest.approx(0.35)
        assert sky.fade_ground_in_view is True

    def test_nishita_ground_color_is_not_shared_between_instances(self):
        a, b = PathTraceNishitaSky(), PathTraceNishitaSky()
        assert a.ground_color is not b.ground_color
        a.ground_color.r = 0.0
        assert b.ground_color.r == pytest.approx(0.55)

    def test_settings_accept_integer_enum_values(self):
        s = PathTraceSettings(device=1, view_transform=0, pixel_filter=0)
        assert s.device is PathTraceDevice.CPU
        assert s.view_transform is PathTraceViewTransform.STANDARD
        assert s.pixel_filter is PathTracePixelFilter.BOX

    @pytest.mark.parametrize("field, value", [
        ("samples_per_pixel", -1),
        ("samples_per_pixel", 2**32),
        ("samples_per_pixel", 1.5),
        ("samples_per_pixel", True),
        ("max_bounces", -2),
        ("seed", "0"),
        ("exposure_stops", "1"),
        ("exposure_stops", True),
        ("filter_width", None),
        ("device", 3),
        ("device", "cpu"),
        ("device", True),
        ("view_transform", 2),
        ("pixel_filter", -1),
        ("denoise", 1),
        ("write_aovs", "yes"),
    ])
    def test_settings_reject_wrong_types_and_values(self, field, value):
        with pytest.raises(ValueError, match=field):
            PathTraceSettings(**{field: value})

    def test_settings_mutated_after_construction_are_checked_again(self):
        s = PathTraceSettings()
        s.samples_per_pixel = -5
        with pytest.raises(ValueError, match="samples_per_pixel"):
            s.validate()

    @pytest.mark.parametrize("field, value", [
        ("strength", "1"),
        ("sun_disc", 1),
        ("altitude", None),
        ("ground_color", vec3(0.5, 0.5, 0.5)),
        ("fade_ground_in_view", "no"),
    ])
    def test_nishita_sky_rejects_wrong_types(self, field, value):
        with pytest.raises(ValueError, match=field):
            PathTraceNishitaSky(**{field: value})

    def test_new_names_are_exported(self):
        import pyhelios
        assert pyhelios.PathTraceSettings is PathTraceSettings
        assert pyhelios.PathTraceNishitaSky is PathTraceNishitaSky
        assert pyhelios.PathTraceDevice is PathTraceDevice
        assert pyhelios.PathTraceViewTransform is PathTraceViewTransform
        assert pyhelios.PathTracePixelFilter is PathTracePixelFilter
        assert pyhelios.LightSourceType is LightSourceType


@pytest.mark.cross_platform
class TestVisualizer13101ArgumentValidation:
    """Wrong Helios types raise ValueError before any native call, passed positionally or by keyword.

    The visualizer has no native object, so a call whose arguments pass validation reaches the
    "destroyed" check and raises VisualizerError instead: that distinguishes the two.
    """

    def test_correct_types_pass_validation(self):
        vis = _detached_visualizer()
        with pytest.raises(VisualizerError, match="destroyed"):
            vis.addSphereLightSource(vec3(0, 0, 1), 0.1)
        with pytest.raises(VisualizerError, match="destroyed"):
            vis.addRectangleLightSource(vec3(0, 0, 1), vec2(1, 1), vec3(math.pi, 0, 0))
        with pytest.raises(VisualizerError, match="destroyed"):
            vis.setPathTraceSun(RGBcolor(1, 1, 1), 800.0)
        with pytest.raises(VisualizerError, match="destroyed"):
            vis.renderPathTraced("out.png", _cpu_settings())

    @pytest.mark.parametrize("call", [
        # positional
        lambda v: v.setLightColor(vec3(1, 1, 1)),
        lambda v: v.addSphereLightSource(RGBcolor(1, 0, 0), 0.1),
        lambda v: v.addSphereLightSource(vec3(0, 0, 1), "0.1"),
        lambda v: v.addRectangleLightSource(vec3(0, 0, 1), vec3(1, 1, 0), vec3(0, 0, 0)),
        lambda v: v.addRectangleLightSource(vec3(0, 0, 1), vec2(1, 1), SphericalCoord(1, 0, 0)),
        lambda v: v.addRectangleLightSource(RGBcolor(0, 0, 1), vec2(1, 1), vec3(0, 0, 0)),
        lambda v: v.addDiskLightSource(vec3(0, 0, 1), 0.2, SphericalCoord(1, 0, 0)),
        lambda v: v.addDiskLightSource(vec2(0, 0), 0.2, vec3(0, 0, 0)),
        lambda v: v.setLightSourcePosition(0, RGBcolor(0, 0, 1)),
        lambda v: v.setLightSourceRotation(0, SphericalCoord(1, 0, 0)),
        lambda v: v.setLightSourceSize(0, vec3(1, 1, 1)),
        lambda v: v.setLightSourceColor(0, vec3(1, 1, 1)),
        lambda v: v.setLightSourceRadius(0, None),
        lambda v: v.setLightSourceIntensity(0, "10"),
        lambda v: v.setPathTraceSkyUniform(vec3(1, 1, 1)),
        lambda v: v.setPathTraceSun(vec3(1, 1, 1), 800.0),
        lambda v: v.setPathTraceSkyNishita({"strength": 1.0}),
        lambda v: v.renderPathTraced("out.png", {"samples_per_pixel": 4}),
        lambda v: v.renderPathTraced(""),
        # keyword
        lambda v: v.setLightColor(color=vec3(1, 1, 1)),
        lambda v: v.addSphereLightSource(position=RGBcolor(1, 0, 0), radius=0.1),
        lambda v: v.addRectangleLightSource(position=vec3(0, 0, 1), size=vec2(1, 1), rotation=SphericalCoord(1, 0, 0)),
        lambda v: v.addRectangleLightSource(position=vec3(0, 0, 1), size=vec3(1, 1, 0), rotation=vec3(0, 0, 0)),
        lambda v: v.addDiskLightSource(position=vec3(0, 0, 1), radius=0.2, rotation=SphericalCoord(1, 0, 0)),
        lambda v: v.setLightSourcePosition(light_id=0, position=RGBcolor(0, 0, 1)),
        lambda v: v.setLightSourceRotation(light_id=0, rotation=SphericalCoord(1, 0, 0)),
        lambda v: v.setLightSourceSize(light_id=0, size=vec3(1, 1, 1)),
        lambda v: v.setLightSourceColor(light_id=0, color=vec3(1, 1, 1)),
        lambda v: v.setPathTraceSkyUniform(color=vec3(1, 1, 1), strength=1.0),
        lambda v: v.setPathTraceSun(color=vec3(1, 1, 1), irradiance=800.0),
        lambda v: v.setPathTraceSkyNishita(sky=vec3(1, 1, 1)),
        lambda v: v.renderPathTraced(output_file="out.png", settings=PathTraceNishitaSky()),
    ])
    def test_wrong_types_raise_value_error(self, call):
        with pytest.raises(ValueError):
            call(_detached_visualizer())

    @pytest.mark.parametrize("light_id", [-1, 2**32, 1.0, True, "0", None])
    def test_invalid_light_ids_are_rejected(self, light_id):
        vis = _detached_visualizer()
        for method in (vis.deleteLightSource, vis.doesLightSourceExist, vis.getLightSourceType,
                       vis.getLightSourcePosition, vis.enableLightSource, vis.disableLightSourceShadows):
            with pytest.raises(ValueError, match="light_id"):
                method(light_id)
        with pytest.raises(ValueError, match="light_id"):
            vis.setLightSourceIntensity(light_id, 1.0)

    @pytest.mark.parametrize("resolution", [-16, 2**32, 1024.0, False])
    def test_invalid_shadow_resolution_is_rejected(self, resolution):
        with pytest.raises(ValueError, match="Shadow resolution"):
            _detached_visualizer().setLightSourceShadowResolution(resolution)


# ---------------------------------------------------------------------------
# Native: need the visualizer plug-in, the 1.3.101 entry points and an OpenGL context
# ---------------------------------------------------------------------------

_SKIP_NATIVE = pytest.mark.skipif(is_headless_environment(), reason="Skipping visualizer tests in headless environment")


@pytest.fixture
def require_13101():
    if not visualizer_wrapper._VISUALIZER_13101_FUNCTIONS_AVAILABLE:
        pytest.skip("helios-core 1.3.101 visualizer entry points are not in the native library; rebuild required")


def _patch_mask_from_rgb(pixels, width, height, background_threshold=60):
    """True where a pixel differs from a black background."""
    return [max(pixels[3 * i], pixels[3 * i + 1], pixels[3 * i + 2]) > background_threshold for i in range(width * height)]


def _centroid_fraction(mask, width, height):
    hits = [(i % width, i // width) for i, covered in enumerate(mask) if covered]
    assert hits, "the patch is not visible"
    column = sum(x for x, _ in hits) / len(hits)
    row = sum(y for _, y in hits) / len(hits)
    return column / width, row / height


@pytest.mark.native_only
@_SKIP_NATIVE
class TestVisualizer13101RowOrder:
    """helios-core 1.3.101 made getWindowPixelsRGB() and getDepthMap() top-down (row 0 at the top),
    matching getPixelUUIDs(). A patch in the upper-left of the view must appear at the same indices,
    in the upper-left, in all three."""

    def test_rgb_depth_map_and_pixel_uuids_agree_index_for_index(self):
        with Context() as context:
            # With the camera above looking down and +y up in the image, +x is to the right, so this
            # patch (x < 0, y > 0) fills part of the upper-left quadrant only.
            patch = context.addPatch(center=vec3(-0.55, 0.45, 0), size=vec2(0.7, 0.5), color=RGBcolor(1, 0, 0))
            with Visualizer(96, 72, antialiasing_samples=1, headless=True) as vis:
                vis.buildContextGeometry(context)
                vis.setLightingModel(Visualizer.LIGHTING_NONE)
                vis.setBackgroundColor(RGBcolor(0, 0, 0))
                vis.hideWatermark()
                vis.hideNavigationGizmo()
                vis.setCameraFieldOfView(45.0)
                vis.setCameraPosition(vec3(0, 0, 3), vec3(0, 0, 0))
                vis.setCameraUpDirection(vec3(0, 1, 0))

                vis.plotUpdate()
                rgb, rgb_w, rgb_h = vis.getWindowPixelsRGB()
                depth, depth_w, depth_h = vis.getDepthMap()
                uuids, uuid_w, uuid_h = vis.getPixelUUIDs()

                assert (rgb_w, rgb_h) == (depth_w, depth_h) == (uuid_w, uuid_h)
                width, height = uuid_w, uuid_h

                uuid_mask = [int(v) == patch + 1 for v in uuids]
                rgb_mask = _patch_mask_from_rgb(rgb, width, height)
                depth_mask = [d > 127.0 for d in depth]  # 255 is the nearest surface, 0 the background

                count = sum(uuid_mask)
                assert 0 < count < width * height // 4, f"expected a small off-centre patch, covered {count} pixels"

                col, row = _centroid_fraction(uuid_mask, width, height)
                assert col < 0.4 and row < 0.4, f"getPixelUUIDs() put the patch at ({col:.2f}, {row:.2f}), not upper-left"

                tolerance = max(4, count // 10)  # boundary pixels only
                for name, mask in (("getWindowPixelsRGB()", rgb_mask), ("getDepthMap()", depth_mask)):
                    mismatched = sum(a != b for a, b in zip(mask, uuid_mask))
                    col, row = _centroid_fraction(mask, width, height)
                    assert row < 0.4, f"{name} put the patch at row fraction {row:.2f}: rows are bottom-up"
                    assert col < 0.4, f"{name} put the patch at column fraction {col:.2f}"
                    assert mismatched <= tolerance, f"{name} disagrees with getPixelUUIDs() at {mismatched} of {count} patch pixels"


@pytest.mark.native_only
@_SKIP_NATIVE
@pytest.mark.usefixtures("require_13101")
class TestVisualizer13101Lighting:

    def test_light_direction_is_normalized(self):
        with Visualizer(64, 48, headless=True) as vis:
            vis.setLightDirection(vec3(0, 0, 2))
            d = vis.getLightDirection()
            assert (d.x, d.y, d.z) == pytest.approx((0.0, 0.0, 1.0), abs=1e-6)
            vis.setLightDirection(vec3(3, 0, 4))
            d = vis.getLightDirection()
            assert (d.x, d.y, d.z) == pytest.approx((0.6, 0.0, 0.8), abs=1e-6)

    def test_light_color_default_and_round_trip(self):
        with Visualizer(64, 48, headless=True) as vis:
            c = vis.getLightColor()
            assert (c.r, c.g, c.b) == pytest.approx((1.0, 0.9, 0.8), abs=1e-6)
            vis.setLightColor(RGBcolor(0.2, 0.4, 0.6))
            c = vis.getLightColor()
            assert (c.r, c.g, c.b) == pytest.approx((0.2, 0.4, 0.6), abs=1e-6)

    def test_depth_prepass_toggles(self):
        with Visualizer(64, 48, headless=True) as vis:
            assert vis.isDepthPrepassEnabled() is True
            vis.disableDepthPrepass()
            assert vis.isDepthPrepassEnabled() is False
            vis.enableDepthPrepass()
            assert vis.isDepthPrepassEnabled() is True

    def test_prepare_context_geometry_then_plot_update(self):
        with Context() as context:
            patch = context.addPatch(center=vec3(0, 0, 0), size=vec2(0.5, 0.5))
            with Visualizer(64, 48, antialiasing_samples=1, headless=True) as vis:
                vis.buildContextGeometry(context)
                vis.setCameraPosition(vec3(0, 0, 3), vec3(0, 0, 0))
                vis.prepareContextGeometry()
                vis.plotUpdate()
                uuids, _, _ = vis.getPixelUUIDs()
                assert patch + 1 in set(int(v) for v in uuids)

    def test_make_context_current_with_two_visualizers(self):
        with Visualizer(64, 48, headless=True) as first, Visualizer(64, 48, headless=True) as second:
            first.makeContextCurrent()
            second.makeContextCurrent()
            first.makeContextCurrent()


@pytest.mark.native_only
@_SKIP_NATIVE
@pytest.mark.usefixtures("require_13101")
class TestVisualizer13101LightSources:

    def test_add_and_read_back_each_shape(self):
        with Visualizer(64, 48, headless=True) as vis:
            assert vis.getAllLightSourceIDs() == []
            sphere = vis.addSphereLightSource(vec3(1, 2, 3), 0.25)
            rect = vis.addRectangleLightSource(vec3(0, 0, 2), vec2(1.0, 0.5), vec3(math.pi, 0, 0))
            disk = vis.addDiskLightSource(vec3(0, 1, 2), 0.3, vec3(0, 0.5, 0))

            assert vis.getAllLightSourceIDs() == sorted([sphere, rect, disk])
            assert vis.getLightSourceType(sphere) == LightSourceType.SPHERE
            assert vis.getLightSourceType(rect) is LightSourceType.RECTANGLE
            assert vis.getLightSourceType(disk) == Visualizer.LIGHT_SOURCE_DISK

            p = vis.getLightSourcePosition(sphere)
            assert (p.x, p.y, p.z) == pytest.approx((1, 2, 3))
            assert vis.getLightSourceRadius(sphere) == pytest.approx(0.25)
            s = vis.getLightSourceSize(rect)
            assert (s.x, s.y) == pytest.approx((1.0, 0.5))
            r = vis.getLightSourceRotation(rect)
            assert (r.x, r.y, r.z) == pytest.approx((math.pi, 0, 0), abs=1e-6)
            assert vis.getLightSourceRadius(disk) == pytest.approx(0.3)
            r = vis.getLightSourceRotation(disk)
            assert (r.x, r.y, r.z) == pytest.approx((0, 0.5, 0), abs=1e-6)
            assert vis.getLightSourceIntensity(sphere) == pytest.approx(1.0)
            c = vis.getLightSourceColor(sphere)
            assert (c.r, c.g, c.b) == pytest.approx((1, 1, 1))

    def test_setters_round_trip(self):
        with Visualizer(64, 48, headless=True) as vis:
            rect = vis.addRectangleLightSource(vec3(0, 0, 2), vec2(1, 1), vec3(0, 0, 0))
            vis.setLightSourcePosition(rect, vec3(0.5, -0.5, 2.5))
            vis.setLightSourceRotation(rect, vec3(math.pi, 0, 0.25))
            vis.setLightSourceSize(rect, vec2(2.0, 0.25))
            vis.setLightSourceColor(rect, RGBcolor(1.0, 0.85, 0.7))
            vis.setLightSourceIntensity(rect, 10.0)

            p = vis.getLightSourcePosition(rect)
            assert (p.x, p.y, p.z) == pytest.approx((0.5, -0.5, 2.5))
            r = vis.getLightSourceRotation(rect)
            assert (r.x, r.y, r.z) == pytest.approx((math.pi, 0, 0.25), abs=1e-6)
            s = vis.getLightSourceSize(rect)
            assert (s.x, s.y) == pytest.approx((2.0, 0.25))
            c = vis.getLightSourceColor(rect)
            assert (c.r, c.g, c.b) == pytest.approx((1.0, 0.85, 0.7))
            assert vis.getLightSourceIntensity(rect) == pytest.approx(10.0)

            sphere = vis.addSphereLightSource(vec3(0, 0, 1), 0.1)
            vis.setLightSourceRadius(sphere, 0.2)
            assert vis.getLightSourceRadius(sphere) == pytest.approx(0.2)

    def test_enable_disable_and_shadow_flags(self):
        with Visualizer(64, 48, headless=True) as vis:
            light = vis.addSphereLightSource(vec3(0, 0, 1), 0.1)
            assert vis.isLightSourceEnabled(light) is True
            vis.disableLightSource(light)
            assert vis.isLightSourceEnabled(light) is False
            assert vis.doesLightSourceExist(light) is True
            vis.enableLightSource(light)
            assert vis.isLightSourceEnabled(light) is True

            assert vis.isLightSourceShadowEnabled(light) is True
            vis.disableLightSourceShadows(light)
            assert vis.isLightSourceShadowEnabled(light) is False
            vis.enableLightSourceShadows(light)
            assert vis.isLightSourceShadowEnabled(light) is True

            assert vis.getLightSourceShadowResolution() == 1024
            vis.setLightSourceShadowResolution(256)
            assert vis.getLightSourceShadowResolution() == 256
            with pytest.raises(VisualizerError):
                vis.setLightSourceShadowResolution(8)  # below the minimum of 16

    def test_ids_are_stable_after_delete(self):
        with Visualizer(64, 48, headless=True) as vis:
            a = vis.addSphereLightSource(vec3(0, 0, 1), 0.1)
            b = vis.addSphereLightSource(vec3(1, 0, 1), 0.2)
            c = vis.addSphereLightSource(vec3(2, 0, 1), 0.3)
            vis.deleteLightSource(b)

            assert vis.doesLightSourceExist(b) is False
            assert vis.getAllLightSourceIDs() == sorted([a, c])
            assert vis.getLightSourceRadius(a) == pytest.approx(0.1)
            assert vis.getLightSourceRadius(c) == pytest.approx(0.3)
            p = vis.getLightSourcePosition(c)
            assert (p.x, p.y, p.z) == pytest.approx((2, 0, 1))

            d = vis.addSphereLightSource(vec3(3, 0, 1), 0.4)
            assert d not in (a, c)
            assert vis.getLightSourceRadius(c) == pytest.approx(0.3)

            with pytest.raises(VisualizerError):
                vis.getLightSourcePosition(b)
            with pytest.raises(VisualizerError):
                vis.deleteLightSource(b)

    def test_shape_specific_properties_are_errors_on_the_wrong_shape(self):
        with Visualizer(64, 48, headless=True) as vis:
            sphere = vis.addSphereLightSource(vec3(0, 0, 1), 0.1)
            rect = vis.addRectangleLightSource(vec3(0, 0, 2), vec2(1, 1), vec3(0, 0, 0))
            with pytest.raises(VisualizerError):
                vis.setLightSourceRotation(sphere, vec3(math.pi, 0, 0))
            with pytest.raises(VisualizerError):
                vis.getLightSourceRotation(sphere)
            with pytest.raises(VisualizerError):
                vis.setLightSourceSize(sphere, vec2(1, 1))
            with pytest.raises(VisualizerError):
                vis.setLightSourceRadius(rect, 0.5)

    def test_invalid_values_are_reported_by_the_native_library(self):
        with Visualizer(64, 48, headless=True) as vis:
            with pytest.raises(VisualizerError):
                vis.addSphereLightSource(vec3(0, 0, 1), -0.1)
            with pytest.raises(VisualizerError):
                vis.addRectangleLightSource(vec3(0, 0, 1), vec2(0, 1), vec3(0, 0, 0))
            light = vis.addSphereLightSource(vec3(0, 0, 1), 0.1)
            with pytest.raises(VisualizerError):
                vis.setLightSourceIntensity(light, -1.0)

    @staticmethod
    def _mean_brightness_of_centre(vis):
        pixels, width, height = vis.getWindowPixelsRGB()
        total, n = 0, 0
        for row in range(height // 3, 2 * height // 3):
            for column in range(width // 3, 2 * width // 3):
                i = 3 * (row * width + column)
                total += pixels[i] + pixels[i + 1] + pixels[i + 2]
                n += 3
        return total / n

    def test_sphere_light_brightens_the_surface_below_it(self):
        with Context() as context:
            context.addPatch(center=vec3(0, 0, 0), size=vec2(2, 2), color=RGBcolor(0.5, 0.5, 0.5))
            with Visualizer(64, 48, antialiasing_samples=1, headless=True) as vis:
                vis.buildContextGeometry(context)
                vis.setLightingModel(Visualizer.LIGHTING_PHONG)
                vis.setLightColor(RGBcolor(0, 0, 0))  # directional light off: ambient light only
                vis.hideWatermark()
                vis.hideNavigationGizmo()
                vis.setCameraPosition(vec3(0, 0, 3), vec3(0, 0, 0))

                vis.plotUpdate()
                unlit = self._mean_brightness_of_centre(vis)

                # Intensity (d/R)^2 lights the patch about as the directional light would.
                lamp = vis.addSphereLightSource(vec3(0, 0, 0.5), 0.05)
                vis.setLightSourceIntensity(lamp, (0.5 / 0.05) ** 2)
                vis.plotUpdate()
                lit = self._mean_brightness_of_centre(vis)
                assert lit > unlit + 10, f"the sphere light did not brighten the patch ({unlit:.1f} -> {lit:.1f})"

                vis.disableLightSource(lamp)
                vis.plotUpdate()
                off = self._mean_brightness_of_centre(vis)
                assert off == pytest.approx(unlit, abs=3)

    def test_light_sources_survive_clear_geometry(self):
        with Visualizer(64, 48, headless=True) as vis:
            light = vis.addSphereLightSource(vec3(0, 0, 1), 0.1)
            vis.clearGeometry()
            assert vis.getAllLightSourceIDs() == [light]


@pytest.mark.native_only
@_SKIP_NATIVE
@pytest.mark.usefixtures("require_13101")
class TestVisualizer13101PathTracing:
    """Every render here uses PathTraceDevice.CPU: AUTO or VULKAN could open a GPU device in a forked child."""

    @pytest.fixture
    def scene(self):
        with Context() as context:
            patch = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1), color=RGBcolor(0.3, 0.6, 0.2))
            with Visualizer(32, 24, antialiasing_samples=1, headless=True) as vis:
                vis.buildContextGeometry(context)
                vis.setCameraPosition(vec3(0, -2, 2), vec3(0, 0, 0))
                yield context, vis, patch

    def test_last_device_is_empty_before_the_first_render(self, scene):
        _, vis, _ = scene
        assert vis.getLastPathTraceDevice() == ""

    def test_cpu_render_writes_a_png_of_the_framebuffer_size(self, scene, tmp_path):
        _, vis, _ = scene
        vis.setPathTraceSkyUniform(RGBcolor(0.55, 0.7, 1.0), 1.0)
        output = tmp_path / "render.png"
        vis.renderPathTraced(str(output), _cpu_settings())
        assert vis.getLastPathTraceDevice() == "cpu"
        assert output.stat().st_size > 0
        assert _png_size(output) == vis.getFramebufferSize()

    def test_cpu_render_with_uniform_sky_and_sun(self, scene, tmp_path):
        _, vis, _ = scene
        vis.setLightDirection(vec3(0.4, -0.3, 0.8))
        vis.setPathTraceSkyUniform(RGBcolor(0.55, 0.7, 1.0), 30.0)
        vis.setPathTraceSun(RGBcolor(1, 1, 1), 800.0)
        output = tmp_path / "sun.png"
        _render_cpu(vis, output, exposure_stops=-6.0, view_transform=PathTraceViewTransform.STANDARD,
                    pixel_filter=PathTracePixelFilter.BOX)

    def test_light_sources_light_the_render(self, scene, tmp_path):
        """Without sky or sun the picture is black, until a light source over the scene is on."""
        _, vis, _ = scene
        vis.setPathTraceSkyUniform(RGBcolor(0, 0, 0), 0.0)

        def brightest() -> float:
            output = tmp_path / "render.exr"
            _render_cpu(vis, output)
            _, _, channels = Global.readEXR(output)
            return max(float(channel.max()) for channel in channels.values())

        assert brightest() == 0
        lamp = vis.addDiskLightSource(vec3(0, 0, 3), 0.5, vec3(math.pi, 0, 0))
        vis.setLightSourceIntensity(lamp, 100.0)
        assert brightest() > 0.1
        vis.disableLightSource(lamp)
        assert brightest() == 0

    def test_physical_sky_with_a_separate_sun_is_an_error(self, scene, tmp_path):
        _, vis, _ = scene
        vis.setLightDirection(vec3(0.4, -0.3, 0.5))
        vis.setPathTraceSkyNishita()
        vis.setPathTraceSun(RGBcolor(1, 1, 1), 800.0)
        with pytest.raises(VisualizerError, match="disablePathTraceSun"):
            vis.renderPathTraced(str(tmp_path / "two_suns.png"), _cpu_settings())
        vis.disablePathTraceSun()
        vis.setPathTraceSkyNishita(PathTraceNishitaSky(dust_density=2.0))
        _render_cpu(vis, tmp_path / "sky.png", exposure_stops=-5.0)

    def test_native_validation_errors_surface(self, scene, tmp_path):
        _, vis, _ = scene
        with pytest.raises(VisualizerError, match="png"):
            vis.renderPathTraced(str(tmp_path / "image.bmp"), _cpu_settings())
        with pytest.raises(VisualizerError, match="write_aovs"):
            vis.renderPathTraced(str(tmp_path / "image.png"), _cpu_settings(write_aovs=True))
        with pytest.raises(VisualizerError, match="filter width"):
            vis.renderPathTraced(str(tmp_path / "image.png"), _cpu_settings(filter_width=0.0))
        with pytest.raises(VisualizerError):
            vis.setPathTraceSun(RGBcolor(1, 1, 1), 800.0, 200.0)
        with pytest.raises(VisualizerError):
            vis.setPathTraceSun(RGBcolor(1, 1, 1), -1.0)
        with pytest.raises(VisualizerError):
            vis.setPathTraceSkyUniform(RGBcolor(1, 1, 1), -1.0)
        with pytest.raises(VisualizerError):
            vis.setPathTraceSkyNishita(PathTraceNishitaSky(sun_angular_diameter_degrees=200.0))
        assert not (tmp_path / "image.png").exists()

    def test_exr_with_aovs(self, scene, tmp_path):
        _, vis, _ = scene
        _render_cpu(vis, tmp_path / "render.exr", write_aovs=True)

    def test_integer_material_data_is_an_error(self, scene, tmp_path):
        context, vis, patch = scene
        material = context.getPrimitiveMaterialLabel(patch)
        context.setMaterialData(material, "render_transmission", 0)  # a Python int is stored as int data
        with pytest.raises(VisualizerError, match="render_transmission"):
            vis.renderPathTraced(str(tmp_path / "int.png"), _cpu_settings())

    def test_float_material_data_renders(self, scene, tmp_path):
        context, vis, patch = scene
        material = context.getPrimitiveMaterialLabel(patch)
        context.setMaterialData(material, "render_transmission", 0.4)
        context.setMaterialData(material, "render_roughness", 0.35)
        context.setMaterialData(material, "render_transmission_color", vec3(0.6, 0.8, 0.3))
        _render_cpu(vis, tmp_path / "float.png")
