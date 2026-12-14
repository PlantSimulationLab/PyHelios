"""
Bindings added for helios-core v1.3.101 outside PlantArchitecture and the Visualizer: Context material IDs and material data,
Global.readEXR(), photosynthesis leaf nitrogen scaling, LeafOptics.runOnMaterial(), PhysicsEngine.getGeomLink(), and
VacuumCup/ParallelGripper.applyForces(). The native cases mirror the selfTests of helios-core.
"""

import math
import re

import numpy as np
import pytest

from pyhelios import Context, Global
from pyhelios.exceptions import HeliosError
from pyhelios.types import vec2, vec3, RGBcolor, SphericalCoord
from pyhelios.plugins.registry import get_plugin_registry


def requires_plugin(name):
    """Skip where the plugin is not compiled in: physicsengine and robotics are left out of PyPI wheels."""
    return pytest.mark.skipif(not get_plugin_registry().is_plugin_available(name),
                              reason=f"{name} plugin not available in this build")


# ---------------------------------------------------------------------------------------------------------------- validation


@pytest.mark.cross_platform
class TestContextMaterialValidation:
    """Argument checks of the new Context methods run before any native call."""

    @pytest.fixture
    def ctx(self):
        return Context.__new__(Context)

    @pytest.mark.parametrize("bad", [vec3(1, 0, 0), RGBcolor(1, 0, 0), "1", 1.0, -1, True, 2 ** 32, np.float32(1)])
    def test_isMaterialAutomatic_rejects_non_ids(self, ctx, bad):
        with pytest.raises(ValueError, match="material_id"):
            ctx.isMaterialAutomatic(bad)
        with pytest.raises(ValueError, match="material_id"):
            ctx.isMaterialAutomatic(material_id=bad)

    @pytest.mark.parametrize("bad", [5, "abc", vec3(0, 0, 0), [1.5], [-1], [True], [vec3(0, 0, 0)]])
    def test_getPrimitiveMaterialIDs_rejects_non_uuid_lists(self, ctx, bad):
        with pytest.raises(ValueError):
            ctx.getPrimitiveMaterialIDs(bad)
        with pytest.raises(ValueError):
            ctx.getPrimitiveMaterialIDs(uuids=bad)

    @pytest.mark.parametrize("bad", [5, None, "", vec3(0, 0, 0), RGBcolor(0, 0, 0)])
    def test_getPrimitiveDataLabelCount_rejects_non_labels(self, ctx, bad):
        with pytest.raises(ValueError, match="label"):
            ctx.getPrimitiveDataLabelCount(bad)
        with pytest.raises(ValueError, match="label"):
            ctx.getPrimitiveDataLabelCount(label=bad)

    @pytest.mark.parametrize("method, names", [
        ("copyMaterialData", ("source_label", "destination_label")),
        ("doMaterialsHaveSameData", ("material_label_1", "material_label_2")),
    ])
    @pytest.mark.parametrize("bad", [3, None, "", RGBcolor(1, 0, 0)])
    def test_two_label_methods_reject_non_labels(self, ctx, method, names, bad):
        fn = getattr(ctx, method)
        with pytest.raises(ValueError, match=names[0]):
            fn(bad, "b")
        with pytest.raises(ValueError, match=names[1]):
            fn("a", bad)
        with pytest.raises(ValueError, match=names[0]):
            fn(**{names[0]: bad, names[1]: "b"})
        with pytest.raises(ValueError, match=names[1]):
            fn(**{names[0]: "a", names[1]: bad})


@pytest.mark.cross_platform
class TestReadEXRValidation:

    @pytest.mark.parametrize("bad", [5, None, "", "   ", vec3(0, 0, 0)])
    def test_rejects_non_paths(self, bad):
        with pytest.raises(ValueError, match="filename"):
            Global.readEXR(bad)
        with pytest.raises(ValueError, match="filename"):
            Global.readEXR(filename=bad)

    def test_missing_file_is_reported_with_its_absolute_path(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        with pytest.raises(FileNotFoundError, match=r"missing\.exr"):
            Global.readEXR("missing.exr")


@pytest.mark.cross_platform
class TestLeafNitrogenScalingValidation:

    def test_defaults_and_construction(self):
        from pyhelios.PhotosynthesisModel import LeafNitrogenPhotosynthesisScaling
        scaling = LeafNitrogenPhotosynthesisScaling(2.0, 0.5)
        assert (scaling.N_reference_gN_m2, scaling.N_structural_gN_m2, scaling.Jmax_exponent) == (2.0, 0.5, 1.0)
        scaling = LeafNitrogenPhotosynthesisScaling(N_reference_gN_m2=2.0, N_structural_gN_m2=0.0, Jmax_exponent=0.89)
        assert scaling.Jmax_exponent == pytest.approx(0.89)

    def test_exported_from_package(self):
        import pyhelios
        from pyhelios.PhotosynthesisModel import LeafNitrogenPhotosynthesisScaling
        assert pyhelios.LeafNitrogenPhotosynthesisScaling is LeafNitrogenPhotosynthesisScaling

    @pytest.mark.parametrize("kwargs", [
        dict(N_reference_gN_m2=1.0, N_structural_gN_m2=1.0),          # reference not above structural
        dict(N_reference_gN_m2=0.5, N_structural_gN_m2=1.0),
        dict(N_reference_gN_m2=2.0, N_structural_gN_m2=-0.1),
        dict(N_reference_gN_m2=float("nan"), N_structural_gN_m2=0.5),
        dict(N_reference_gN_m2=float("inf"), N_structural_gN_m2=0.5),
        dict(N_reference_gN_m2=2.0, N_structural_gN_m2=float("nan")),
        dict(N_reference_gN_m2=2.0, N_structural_gN_m2=0.5, Jmax_exponent=0.0),
        dict(N_reference_gN_m2=2.0, N_structural_gN_m2=0.5, Jmax_exponent=-1.0),
        dict(N_reference_gN_m2=2.0, N_structural_gN_m2=0.5, Jmax_exponent=float("nan")),
        dict(N_reference_gN_m2=True, N_structural_gN_m2=0.5),
        dict(N_reference_gN_m2="2", N_structural_gN_m2=0.5),
        dict(N_reference_gN_m2=vec2(2, 0), N_structural_gN_m2=0.5),
    ])
    def test_invalid_parameters_raise(self, kwargs):
        from pyhelios.PhotosynthesisModel import LeafNitrogenPhotosynthesisScaling
        with pytest.raises(ValueError):
            LeafNitrogenPhotosynthesisScaling(**kwargs)

    @pytest.fixture
    def model(self):
        from pyhelios.PhotosynthesisModel import PhotosynthesisModel
        return PhotosynthesisModel.__new__(PhotosynthesisModel)

    @pytest.mark.parametrize("bad", [None, (2.0, 0.5), vec2(2.0, 0.5), [1, 2]])
    def test_enable_rejects_wrong_scaling_type(self, model, bad):
        with pytest.raises(ValueError, match="scaling"):
            model.enableLeafNitrogenScaling(bad, [0])
        with pytest.raises(ValueError, match="scaling"):
            model.enableLeafNitrogenScaling(scaling=bad, uuids=[0])

    def test_enable_rejects_swapped_arguments(self, model):
        from pyhelios.PhotosynthesisModel import LeafNitrogenPhotosynthesisScaling
        with pytest.raises(ValueError, match="scaling"):
            model.enableLeafNitrogenScaling([0], LeafNitrogenPhotosynthesisScaling(2.0, 0.5))

    def test_enable_revalidates_a_mutated_scaling(self, model):
        from pyhelios.PhotosynthesisModel import LeafNitrogenPhotosynthesisScaling
        scaling = LeafNitrogenPhotosynthesisScaling(2.0, 0.5)
        scaling.Jmax_exponent = 0.0
        with pytest.raises(ValueError, match="Jmax_exponent"):
            model.enableLeafNitrogenScaling(scaling, [0])

    @pytest.mark.parametrize("bad", [[], 3, "1", [1.0], [-1], [True], [2 ** 32], [vec3(0, 0, 0)]])
    def test_uuids_must_be_a_non_empty_list_of_ints(self, model, bad):
        from pyhelios.PhotosynthesisModel import LeafNitrogenPhotosynthesisScaling
        scaling = LeafNitrogenPhotosynthesisScaling(2.0, 0.5)
        with pytest.raises(ValueError, match="uuids|UUID"):
            model.enableLeafNitrogenScaling(scaling, bad)
        with pytest.raises(ValueError, match="uuids|UUID"):
            model.enableLeafNitrogenScaling(scaling=scaling, uuids=bad)
        with pytest.raises(ValueError, match="uuids|UUID"):
            model.disableLeafNitrogenScaling(bad)
        with pytest.raises(ValueError, match="uuids|UUID"):
            model.disableLeafNitrogenScaling(uuids=bad)


@pytest.mark.cross_platform
class TestRunOnMaterialValidation:

    @pytest.fixture
    def leafoptics(self):
        try:
            from pyhelios.LeafOptics import LeafOptics
        except ImportError:
            pytest.skip("pyhelios.LeafOptics not importable in this environment")
        lo = LeafOptics.__new__(LeafOptics)
        lo.context = None
        lo._leafoptics_ptr = None
        return lo

    def test_rejects_wrong_types_positionally_and_by_keyword(self, leafoptics):
        from pyhelios.LeafOptics import LeafOpticsProperties, LeafOpticsProperties_Nauto
        props = LeafOpticsProperties()
        cases = [
            (props, "leaf", "bean"),                       # properties and material label swapped
            ("leaf", "bean", props),                       # properties last
            ("leaf", LeafOpticsProperties_Nauto(), "bean"),  # nitrogen mode has no material form
            ("leaf", props.to_list(), "bean"),
            ("leaf", RGBcolor(0.2, 0.6, 0.1), "bean"),
            ("", props, "bean"),
            ("leaf", props, ""),
            (5, props, "bean"),
            ("leaf", props, None),
        ]
        for material_label, leafproperties, label in cases:
            with pytest.raises(ValueError):
                leafoptics.runOnMaterial(material_label, leafproperties, label)
            with pytest.raises(ValueError):
                leafoptics.runOnMaterial(material_label=material_label, leafproperties=leafproperties, label=label)

    def test_wrapper_without_native_symbol_raises_actionable_error(self, monkeypatch):
        from pyhelios.wrappers import ULeafOpticsWrapper as wrapper
        if not wrapper._LEAFOPTICS_FUNCTIONS_AVAILABLE:
            pytest.skip("LeafOptics wrapper in mock mode")
        monkeypatch.setattr(wrapper, "_LEAFOPTICS_MATERIAL_FUNCTIONS_AVAILABLE", False)
        with pytest.raises(NotImplementedError, match="build_helios"):
            wrapper.leafOpticsRunOnMaterial(object(), "leaf", [0.0] * 11, "bean")


@pytest.mark.cross_platform
class TestPhysicsRoboticsValidation:

    @pytest.mark.parametrize("bad", [-1, 1.0, True, "0", vec3(0, 0, 0), 2 ** 31])
    def test_getGeomLink_rejects_non_geom_ids(self, bad):
        from pyhelios.PhysicsEngine import PhysicsEngine
        engine = PhysicsEngine.__new__(PhysicsEngine)
        with pytest.raises(ValueError, match="geom_ID"):
            engine.getGeomLink(bad)
        with pytest.raises(ValueError, match="geom_ID"):
            engine.getGeomLink(geom_ID=bad)

    @pytest.mark.parametrize("cls_name", ["VacuumCup", "ParallelGripper"])
    @pytest.mark.parametrize("bad_dt", [0.0, -0.002, float("nan"), float("inf"), "0.002", True, vec3(0.002, 0, 0)])
    def test_applyForces_rejects_bad_time_steps(self, cls_name, bad_dt):
        import pyhelios.Robotics as robotics
        component = getattr(robotics, cls_name).__new__(getattr(robotics, cls_name))
        with pytest.raises(ValueError, match="dt"):
            component.applyForces(bad_dt)
        with pytest.raises(ValueError, match="dt"):
            component.applyForces(dt=bad_dt, instance=0)

    @pytest.mark.parametrize("cls_name", ["VacuumCup", "ParallelGripper"])
    @pytest.mark.parametrize("bad_instance", [-1, 1.0, True, vec3(0, 0, 0)])
    def test_applyForces_rejects_bad_instances(self, cls_name, bad_instance):
        import pyhelios.Robotics as robotics
        component = getattr(robotics, cls_name).__new__(getattr(robotics, cls_name))
        with pytest.raises(ValueError, match="instance"):
            component.applyForces(0.002, bad_instance)
        with pytest.raises(ValueError, match="instance"):
            component.applyForces(dt=0.002, instance=bad_instance)


# ---------------------------------------------------------------------------------------------------------------- Context


@pytest.mark.native_only
class TestContextMaterials13101:

    def test_material_ids_and_automatic_materials(self, check_native_library):
        with Context() as context:
            colored = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1), color=RGBcolor(0.2, 0.6, 0.1))
            plain = context.addPatch(center=vec3(2, 0, 0), size=vec2(1, 1))
            context.addMaterial("leaf")
            named = context.addPatch(center=vec3(4, 0, 0), size=vec2(1, 1))
            context.assignMaterialToPrimitive(named, "leaf")

            auto_id = context.getPrimitiveMaterialID(colored)
            leaf_id = context.getMaterialIDFromLabel("leaf")
            assert context.isMaterialAutomatic(auto_id)
            assert context.isMaterialAutomatic(context.getPrimitiveMaterialID(plain))
            assert not context.isMaterialAutomatic(leaf_id)
            assert context.getPrimitiveMaterialLabel(colored).startswith("__auto_")

            all_ids = context.getAllMaterialIDs()
            assert all_ids == sorted(all_ids)
            assert auto_id in all_ids and leaf_id in all_ids
            # listMaterials leaves out the automatic materials that getAllMaterialIDs includes
            assert "leaf" in context.listMaterials()
            assert context.getPrimitiveMaterialLabel(colored) not in context.listMaterials()

            uuids = [named, colored, plain, named]
            assert context.getPrimitiveMaterialIDs(uuids) == [context.getPrimitiveMaterialID(u) for u in uuids]
            assert context.getPrimitiveMaterialIDs([]) == []

            with pytest.raises(HeliosError):
                context.isMaterialAutomatic(max(all_ids) + 1000)
            with pytest.raises(HeliosError):
                context.getPrimitiveMaterialIDs([named, max(context.getAllUUIDs()) + 1000])

    def test_copy_material_data_and_compare(self, check_native_library):
        with Context() as context:
            context.addMaterial("a")
            context.addMaterial("b")
            assert context.doMaterialsHaveSameData("a", "b")  # neither has data
            context.setMaterialDataString("a", "reflectivity_spectrum", "leaf_reflectivity_bean")
            context.setMaterialDataFloat("a", "emissivity_LW", 0.96)
            context.setMaterialDataInt("b", "only_on_b", 3)
            assert not context.doMaterialsHaveSameData("a", "b")

            context.copyMaterialData("a", "b")
            assert context.doMaterialsHaveSameData("a", "b")
            assert not context.doesMaterialDataExist("b", "only_on_b")  # the destination's own data are replaced
            assert context.getMaterialDataString("b", "reflectivity_spectrum") == "leaf_reflectivity_bean"
            assert context.getMaterialDataFloat("b", "emissivity_LW") == pytest.approx(0.96)

            # Same labels and types but a different value are not the same data
            context.setMaterialDataFloat("b", "emissivity_LW", 0.9)
            assert not context.doMaterialsHaveSameData("a", "b")
            # Changing the copy does not change the source
            assert context.getMaterialDataFloat("a", "emissivity_LW") == pytest.approx(0.96)

            with pytest.raises(HeliosError):
                context.copyMaterialData("a", "no such material")
            with pytest.raises(HeliosError):
                context.doMaterialsHaveSameData("no such material", "a")

    def test_primitive_data_label_count(self, check_native_library):
        with Context() as context:
            uuids = [context.addPatch(center=vec3(i, 0, 0), size=vec2(1, 1)) for i in range(3)]
            assert context.getPrimitiveDataLabelCount("leaf_nitrogen_gN_m2") == 0
            context.setPrimitiveDataFloat(uuids[0], "leaf_nitrogen_gN_m2", 1.5)
            context.setPrimitiveDataFloat(uuids[2], "leaf_nitrogen_gN_m2", 1.2)
            assert context.getPrimitiveDataLabelCount("leaf_nitrogen_gN_m2") == 2
            context.clearPrimitiveData(uuids[0], "leaf_nitrogen_gN_m2")
            assert context.getPrimitiveDataLabelCount("leaf_nitrogen_gN_m2") == 1
            context.deletePrimitive(uuids[2])
            assert context.getPrimitiveDataLabelCount("leaf_nitrogen_gN_m2") == 0


# ---------------------------------------------------------------------------------------------------------------- readEXR


def _headless():
    from tests.test_visualizer import is_headless_environment
    return is_headless_environment()


@pytest.mark.native_only
@requires_plugin("visualizer")
class TestReadEXR:

    def test_reads_back_a_visualizer_depth_image(self, check_native_library, tmp_path, monkeypatch):
        if _headless():
            pytest.skip("Skipping visualizer tests in headless environment")
        from pyhelios import Visualizer
        exr_file = tmp_path / "depth.exr"
        with Context() as context:
            # A patch off center in x and y, so the image is symmetric under neither a vertical nor a horizontal flip
            context.addPatch(center=vec3(0.7, 0.6, 0), size=vec2(1, 0.6))
            with Visualizer(200, 150, headless=True) as visualizer:
                visualizer.buildContextGeometry(context)
                visualizer.setCameraPosition(vec3(0, 0, 5), vec3(0, 0, 0))
                expected, width, height = visualizer.getDepthImage()
                visualizer.writeDepthImageDataEXR(str(exr_file))

        # A relative path is read from the working directory
        monkeypatch.chdir(tmp_path)
        exr_width, exr_height, channels = Global.readEXR("depth.exr")
        assert (exr_width, exr_height) == (width, height)
        assert list(channels) == ["Y"]
        depth = channels["Y"]
        assert depth.dtype == np.float32 and depth.shape == (width * height,)
        # Same layout as getDepthImage() (row 0 at the top); the patch is off center, so a flipped image would differ
        np.testing.assert_array_equal(depth, np.asarray(expected, dtype=np.float32))
        image = depth.reshape(height, width)
        assert np.any(image > 0) and np.any(image < 0)  # the patch and the background are both in view
        assert not np.array_equal(image, image[::-1])
        assert not np.array_equal(image, image[:, ::-1])

    def test_a_file_that_is_not_an_exr_raises(self, check_native_library, tmp_path):
        not_exr = tmp_path / "not_an_image.exr"
        not_exr.write_bytes(b"this is not an EXR image")
        with pytest.raises(HeliosError, match="readEXR"):
            Global.readEXR(str(not_exr))


# ---------------------------------------------------------------------------------------------------------------- photosynthesis


def _nitrogen_test_coefficients():
    from pyhelios.types import FarquharModelCoefficients
    coefficients = FarquharModelCoefficients()
    coefficients.setVcmax(80.0, 65.33)
    coefficients.setJmax(160.0, 43.54)
    coefficients.setRd(2.0, 46.39)
    coefficients.setQuantumEfficiency_alpha(0.3)
    coefficients.setLightResponseCurvature_theta(0.7)
    return coefficients


def _nitrogen_test_leaf(context, x=0.0):
    uuid = context.addPatch(center=vec3(x, 0, 0), size=vec2(1, 1))
    context.setPrimitiveDataFloat(uuid, "radiation_flux_PAR", 300.0)
    context.setPrimitiveDataFloat(uuid, "temperature", 303.15)
    context.setPrimitiveDataFloat(uuid, "moisture_conductance", 0.25)
    return uuid


@pytest.mark.native_only
@requires_plugin("photosynthesis")
class TestLeafNitrogenPhotosynthesisScaling:
    """Mirrors the "leaf nitrogen scaling" cases of helios-core/plugins/photosynthesis/tests/selfTest.cpp."""

    @staticmethod
    def _model(context):
        from pyhelios import PhotosynthesisModel
        model = PhotosynthesisModel(context)
        model.disableMessages()
        model.setModelTypeFarquhar()
        model.setFarquharModelCoefficients(_nitrogen_test_coefficients())
        for label in ("Vcmax25", "Jmax25"):
            model.exportResults(label)
        return model

    def test_scaling_follows_leaf_nitrogen(self, check_native_library):
        from pyhelios import LeafNitrogenPhotosynthesisScaling
        with Context() as context:
            reference_leaf = _nitrogen_test_leaf(context, 0)
            half_leaf = _nitrogen_test_leaf(context, 2)
            rich_leaf = _nitrogen_test_leaf(context, 4)
            unscaled_leaf = _nitrogen_test_leaf(context, 6)
            context.setPrimitiveDataFloat(reference_leaf, "leaf_nitrogen_gN_m2", 2.0)  # f = 1
            context.setPrimitiveDataFloat(half_leaf, "leaf_nitrogen_gN_m2", 1.25)      # f = (1.25 - 0.5) / (2 - 0.5) = 0.5
            context.setPrimitiveDataFloat(rich_leaf, "leaf_nitrogen_gN_m2", 2.75)      # f = 1.5
            with self._model(context) as model:
                model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5), [reference_leaf, half_leaf, rich_leaf])
                model.run()

                base_Vcmax25 = context.getPrimitiveDataFloat(unscaled_leaf, "Vcmax25")
                assert base_Vcmax25 == pytest.approx(80.0, rel=1e-5)
                for uuid, f in ((reference_leaf, 1.0), (half_leaf, 0.5), (rich_leaf, 1.5)):
                    assert context.getPrimitiveDataFloat(uuid, "Vcmax25") == pytest.approx(f * base_Vcmax25, rel=1e-5)
                    assert context.getPrimitiveDataFloat(uuid, "Jmax25") == pytest.approx(f * 160.0, rel=1e-5)

                A = {uuid: context.getPrimitiveDataFloat(uuid, "net_photosynthesis") for uuid in (reference_leaf, half_leaf, rich_leaf, unscaled_leaf)}
                assert A[reference_leaf] == pytest.approx(A[unscaled_leaf], rel=1e-5)
                assert A[half_leaf] < A[unscaled_leaf] < A[rich_leaf]
                # The coefficient getter returns the coefficients before scaling
                assert model.getFarquharModelCoefficients(half_leaf) == pytest.approx(model.getFarquharModelCoefficients(unscaled_leaf))

    def test_Jmax_exponent(self, check_native_library):
        from pyhelios import LeafNitrogenPhotosynthesisScaling
        with Context() as context:
            leaf = _nitrogen_test_leaf(context)
            context.setPrimitiveDataFloat(leaf, "leaf_nitrogen_gN_m2", 1.25)
            with self._model(context) as model:
                model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5, Jmax_exponent=0.89), [leaf])
                model.run()
                assert context.getPrimitiveDataFloat(leaf, "Vcmax25") == pytest.approx(40.0, rel=1e-5)
                assert context.getPrimitiveDataFloat(leaf, "Jmax25") == pytest.approx(160.0 * 0.5 ** 0.89, rel=1e-5)

    def test_parent_object_nitrogen_is_used_and_primitive_data_wins(self, check_native_library):
        from pyhelios import LeafNitrogenPhotosynthesisScaling
        from pyhelios.types import int2
        with Context() as context:
            leaf_obj = context.addTileObject(center=vec3(0, 0, 0), size=vec2(1, 1), subdiv=int2(2, 2))
            context.setObjectDataFloat(leaf_obj, "leaf_nitrogen_gN_m2", 1.25)
            uuids = context.getObjectPrimitiveUUIDs(leaf_obj)
            for uuid in uuids:
                context.setPrimitiveDataFloat(uuid, "radiation_flux_PAR", 300.0)
                context.setPrimitiveDataFloat(uuid, "temperature", 303.15)
                context.setPrimitiveDataFloat(uuid, "moisture_conductance", 0.25)
            context.setPrimitiveDataFloat(uuids[0], "leaf_nitrogen_gN_m2", 2.0)
            with self._model(context) as model:
                model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5), uuids)
                model.runForPrimitives(uuids)
                assert context.getPrimitiveDataFloat(uuids[0], "Vcmax25") == pytest.approx(80.0, rel=1e-5)
                for uuid in uuids[1:]:
                    assert context.getPrimitiveDataFloat(uuid, "Vcmax25") == pytest.approx(40.0, rel=1e-5)

    def test_disable_restores_the_base_coefficients(self, check_native_library):
        from pyhelios import LeafNitrogenPhotosynthesisScaling
        with Context() as context:
            leaf = _nitrogen_test_leaf(context)
            context.setPrimitiveDataFloat(leaf, "leaf_nitrogen_gN_m2", 1.25)
            with self._model(context) as model:
                model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5), [leaf])
                model.run()
                scaled_A = context.getPrimitiveDataFloat(leaf, "net_photosynthesis")
                assert context.getPrimitiveDataFloat(leaf, "Vcmax25") == pytest.approx(40.0, rel=1e-5)
                model.disableLeafNitrogenScaling([leaf])
                model.run()
                assert context.getPrimitiveDataFloat(leaf, "Vcmax25") == pytest.approx(80.0, rel=1e-5)
                assert context.getPrimitiveDataFloat(leaf, "net_photosynthesis") > scaled_A

    def test_a_primitive_without_leaf_nitrogen_raises_at_run(self, check_native_library):
        from pyhelios import LeafNitrogenPhotosynthesisScaling
        with Context() as context:
            leaf = _nitrogen_test_leaf(context)
            with self._model(context) as model:
                model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5), [leaf])  # enabling does not check
                with pytest.raises(HeliosError, match="leaf_nitrogen_gN_m2"):
                    model.run()

    def test_leaf_nitrogen_must_be_float_data(self, check_native_library):
        from pyhelios import LeafNitrogenPhotosynthesisScaling
        with Context() as context:
            leaf = _nitrogen_test_leaf(context)
            context.setPrimitiveDataDouble(leaf, "leaf_nitrogen_gN_m2", 1.25)
            with self._model(context) as model:
                model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5), [leaf])
                with pytest.raises(HeliosError, match="float"):
                    model.run()

    def test_native_errors_reach_python(self, check_native_library):
        from pyhelios import LeafNitrogenPhotosynthesisScaling
        with Context() as context:
            leaf = _nitrogen_test_leaf(context)
            with self._model(context) as model:
                with pytest.raises(HeliosError, match="does not exist"):
                    model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5), [leaf + 100])
                context.setPrimitiveDataFloat(leaf, "leaf_nitrogen_gN_m2", 1.0)
                model.enableLeafNitrogenScaling(LeafNitrogenPhotosynthesisScaling(2.0, 0.5), [leaf])
                model.setModelTypeEmpirical()
                with pytest.raises(HeliosError, match="empirical"):
                    model.run()


# ---------------------------------------------------------------------------------------------------------------- LeafOptics


@pytest.mark.native_only
@requires_plugin("leafoptics")
class TestLeafOpticsRunOnMaterial:

    def test_sets_the_spectra_on_the_material(self, check_native_library):
        from pyhelios import LeafOptics, LeafOpticsProperties
        with Context() as context:
            leaves = [context.addPatch(center=vec3(i, 0, 1), size=vec2(0.1, 0.1)) for i in range(3)]
            context.addMaterial("bean_leaf")
            context.assignMaterialToPrimitive(leaves, "bean_leaf")
            with LeafOptics(context) as leafoptics:
                leafoptics.disableMessages()
                leafoptics.runOnMaterial("bean_leaf", LeafOpticsProperties(chlorophyllcontent=40.0), "bean")

                assert context.getMaterialDataString("bean_leaf", "reflectivity_spectrum") == "leaf_reflectivity_bean"
                assert context.getMaterialDataString("bean_leaf", "transmissivity_spectrum") == "leaf_transmissivity_bean"
                assert context.getMaterialDataString("bean_leaf", "fluspect_spectrum") == "fluspect_biochem_bean"
                assert context.doesGlobalDataExist("leaf_reflectivity_bean")
                assert context.doesGlobalDataExist("leaf_transmissivity_bean")
                # Nothing is stored per primitive
                assert context.getPrimitiveDataLabelCount("reflectivity_spectrum") == 0

                # getPropertiesFromSpectrum finds the spectrum on the material
                leafoptics.optionalOutputPrimitiveData("chlorophyll")
                leafoptics.getPropertiesFromSpectrum(leaves)
                for uuid in leaves:
                    assert context.getPrimitiveDataFloat(uuid, "chlorophyll") == pytest.approx(40.0)

    def test_refuses_automatic_and_missing_materials(self, check_native_library):
        from pyhelios import LeafOptics, LeafOpticsError, LeafOpticsProperties
        with Context() as context:
            leaf = context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1), color=RGBcolor(0.2, 0.6, 0.1))
            automatic = context.getPrimitiveMaterialLabel(leaf)
            assert context.isMaterialAutomatic(context.getPrimitiveMaterialID(leaf))
            with LeafOptics(context) as leafoptics:
                leafoptics.disableMessages()
                with pytest.raises(LeafOpticsError, match="automatic"):
                    leafoptics.runOnMaterial(automatic, LeafOpticsProperties(), "bean")
                assert not context.doesMaterialDataExist(automatic, "reflectivity_spectrum")
                with pytest.raises(LeafOpticsError, match="does not exist"):
                    leafoptics.runOnMaterial("no_such_material", LeafOpticsProperties(), "bean")


# ---------------------------------------------------------------------------------------------------------------- radiation


@pytest.mark.native_only
class TestRadiationMaterialProperties:
    """Radiative properties set on a material, read material first (helios-core 1.3.101)."""

    @staticmethod
    def _direct_band(radiation):
        radiation.disableMessages()
        radiation.addRadiationBand("SW")
        radiation.disableEmission("SW")
        radiation.setScatteringDepth("SW", 1)  # with no scattering, surface properties are ignored
        radiation.setDirectRayCount("SW", 100)
        source = radiation.addCollimatedRadiationSource(vec3(0, 0, 1))
        radiation.setSourceFlux(source, "SW", 1000.0)

    def test_material_value_takes_precedence_over_primitive_data(self, check_native_library):
        from tests.test_radiation_model import radiation_model_or_skip
        with Context() as context:
            on_material = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1))
            on_primitive = context.addPatch(center=vec3(3, 0, 0), size=vec2(1, 1))
            context.addMaterial("half_reflecting")
            context.setMaterialDataFloat("half_reflecting", "reflectivity_SW", 0.5)
            context.assignMaterialToPrimitive(on_material, "half_reflecting")
            context.setPrimitiveDataFloat(on_material, "reflectivity_SW", 0.0)  # hidden by the material's value
            context.setPrimitiveDataFloat(on_primitive, "reflectivity_SW", 0.2)
            with radiation_model_or_skip(context) as radiation:
                self._direct_band(radiation)
                radiation.runBand("SW")
                flux = radiation.getAbsorbedFlux("SW", [on_material, on_primitive])
        assert flux[0] == pytest.approx(500.0, rel=0.01)
        assert flux[1] == pytest.approx(800.0, rel=0.01)

    def test_data_on_an_automatic_material_is_refused(self, check_native_library):
        from tests.test_radiation_model import radiation_model_or_skip
        with Context() as context:
            leaf = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1), color=RGBcolor(0.2, 0.6, 0.1))
            automatic = context.getPrimitiveMaterialLabel(leaf)
            context.setMaterialDataFloat(automatic, "reflectivity_SW", 0.5)
            with radiation_model_or_skip(context) as radiation:
                self._direct_band(radiation)
                with pytest.raises(Exception, match=re.escape(automatic)):
                    radiation.runBand("SW")


# ---------------------------------------------------------------------------------------------------------------- physics


@pytest.mark.native_only
@requires_plugin("physicsengine")
class TestPhysicsEngineGeomLink:

    @staticmethod
    def _tree():
        from pyhelios import PhysicsArticulation, PhysicsLink, PhysicsCollisionShape, PhysicsJointType, PhysicsShapeType
        sphere = lambda r: [PhysicsCollisionShape(type=PhysicsShapeType.SPHERE, size=vec3(r, 0, 0))]
        root = PhysicsLink(name="root", position=vec3(0, 0, 0.5), mass=0.05, inertia_diagonal=vec3(1e-5, 1e-5, 1e-5), shapes=sphere(0.02))
        rod = PhysicsLink(name="rod", parent_index=0, position=vec3(0, 0, 0.75), mass=0.05, inertia_diagonal=vec3(1e-4, 1e-4, 1e-5),
                          joint_type=PhysicsJointType.BALL, anchor_in_parent=vec3(0, 0, 0), stiffness=5.0, damping=0.5,
                          shapes=[PhysicsCollisionShape(type=PhysicsShapeType.CAPSULE, size=vec3(0.01, 0.25, 0))])
        tip = PhysicsLink(name="tip", parent_index=1, position=vec3(0, 0, 1.0), mass=0.01, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6),
                          joint_type=PhysicsJointType.WELDED, shapes=sphere(0.015))
        return PhysicsArticulation(name="tree", links=[root, rod, tip])

    def test_each_link_shape_names_its_link(self, check_native_library):
        from pyhelios import PhysicsEngine, PhysicsEngineError
        with Context() as context:
            engine = PhysicsEngine(context)
            engine.disableMessages()
            tree = engine.addArticulation(self._tree())
            engine.addKinematicBox(vec3(2, 0, 0.5), vec3(0.2, 0.2, 0.2))
            with pytest.raises(PhysicsEngineError):
                engine.getGeomLink(0)  # not initialized
            engine.initialize()

            results = []
            for geom in range(1000):
                try:
                    results.append(engine.getGeomLink(geom))
                except PhysicsEngineError:
                    break
            else:
                pytest.fail("getGeomLink() never reported a geom out of range")
            links = sorted(r for r in results if r is not None)
            assert links == [(tree, 0), (tree, 1), (tree, 2)]  # one shape per link, the welded tip's included
            assert None in results  # the kinematic box belongs to no link
            with pytest.raises(PhysicsEngineError, match="does not exist"):
                engine.getGeomLink(len(results))


# ---------------------------------------------------------------------------------------------------------------- robotics


@pytest.mark.native_only
@pytest.mark.slow
@requires_plugin("physicsengine")
@requires_plugin("robotics")
class TestApplyForcesOutsideAControlLoop:
    """Mirrors the VacuumCup case of helios-core/plugins/robotics/tests/selfTest.cpp: a freed fruit is carried only when the grip is applied."""

    @staticmethod
    def _carry_freed_fruit(arm_file, apply_forces: bool):
        from pyhelios import PhysicsEngine, Robot, VacuumCup, VacuumCupParameters
        from tests.test_robotics_components import add_arm_servos, make_fruit, place_tool
        with Context() as context:
            engine = PhysicsEngine(context)
            engine.disableMessages()
            face = vec3(0.55, 0, 0)
            radius = 0.03
            parameters = VacuumCupParameters()
            reach = radius + parameters.lip_thickness
            seat = math.sqrt(reach ** 2 - parameters.lip_radius ** 2)
            seated_center = vec3(face.x + seat, 0, 0)
            fruit = engine.addArticulation(make_fruit(seated_center, radius))
            robot = Robot(engine, arm_file, "arm")
            add_arm_servos(robot)
            engine.initialize()
            robot.initialize()
            cup = VacuumCup(robot, "tool", vec3(0.1, 0, 0), vec3(1, 0, 0), parameters)
            cup.setTarget(fruit, 1)
            place_tool(robot, face)
            engine.step(50)
            assert cup.grip()
            engine.detachLink(fruit, 1)
            converged, joints, _, _ = robot.solveInverseKinematics(vec3(face.x, 0, 0.05), vec3(1, 0, 0), ["slide"])
            assert converged
            robot.setJointTargets(joints)
            dt = engine.getTimestep()
            for _ in range(1500):
                if apply_forces:
                    cup.applyForces(dt)
                engine.step()
            face_position, axis = cup.getFacePosition(), cup.getAxis()
            held = vec3(face_position.x + seat * axis.x, face_position.y + seat * axis.y, face_position.z + seat * axis.z)
            target = cup.getTargetPosition()
            offset = math.dist((target.x, target.y, target.z), (held.x, held.y, held.z))
            return offset, target.z - seated_center.z, cup.getForceOnTarget(), cup.isSealOverloaded()

    def test_vacuum_cup_holds_a_freed_fruit_only_with_applyForces(self, tmp_path, check_native_library):
        from tests.test_robotics_components import write_arm
        arm_file = write_arm(tmp_path)

        offset, rise, force, overloaded = self._carry_freed_fruit(arm_file, apply_forces=True)
        assert not overloaded
        assert offset < 0.002
        assert rise > 0.04
        assert force.z == pytest.approx(0.15 * 9.81, rel=0.05)

        offset, rise, force, _ = self._carry_freed_fruit(arm_file, apply_forces=False)
        assert offset > 0.01  # without the grip the fruit falls away from the cup
        assert rise < 0.0

    def test_parallel_gripper_applyForces_is_callable(self, tmp_path, check_native_library):
        from pyhelios import PhysicsEngine, Robot, ParallelGripper
        from tests.test_robotics_components import add_arm_servos, write_arm
        arm_file = write_arm(tmp_path)
        with Context() as context:
            engine = PhysicsEngine(context)
            engine.disableMessages()
            robot = Robot(engine, arm_file, "arm")
            add_arm_servos(robot)
            engine.initialize()
            robot.initialize()
            gripper = ParallelGripper(robot, "tool", vec3(0.1, 0, 0), vec3(1, 0, 0))
            for _ in range(5):
                gripper.applyForces(engine.getTimestep())
                engine.step()
            assert not gripper.isHolding()
            assert gripper.getGripLoad() == pytest.approx(0.0)
