"""
Tests for the helios-core 1.3.100 changes outside the LiDAR plug-in that reach the Python API:
EnergyBalanceModel.setCanopyAirspaceGroundHeight(), BoundaryLayerConductanceModel.getLeafEllipse()
and the "Graefe" model name, ShootParameters.terminal_inflorescence_follows_phenology, and the
specular surface layer that Context.loadOBJ()/writeOBJ() read from and write to .mtl files.
"""

import math
import os

import pytest

from pyhelios import Context
from pyhelios.types import vec2, vec3, int2, SphericalCoord
from pyhelios.plugins.registry import get_plugin_registry


def _require_plugin(name):
    if not get_plugin_registry().is_plugin_available(name):
        pytest.skip(f"{name} plugin not available")


# --------------------------------------------------------------------------- #
# Pure Python
# --------------------------------------------------------------------------- #
@pytest.mark.cross_platform
class TestHelios13100Validation:

    def test_ground_height_rejects_non_finite_and_non_numbers(self):
        from pyhelios.EnergyBalance import EnergyBalanceModel
        model = EnergyBalanceModel.__new__(EnergyBalanceModel)
        for bad in (float('nan'), float('inf'), -float('inf')):
            with pytest.raises(ValueError, match="finite"):
                EnergyBalanceModel.setCanopyAirspaceGroundHeight(model, bad)
        for bad in ("0", None, True):
            with pytest.raises(ValueError, match="number"):
                EnergyBalanceModel.setCanopyAirspaceGroundHeight(model, bad)

    def test_ground_height_requires_13100_library(self, monkeypatch):
        from pyhelios.wrappers import UEnergyBalanceWrapper as energy_wrapper
        monkeypatch.setattr(energy_wrapper, "_CANOPY_AIRSPACE_GROUND_HEIGHT_AVAILABLE", False)
        with pytest.raises(NotImplementedError, match="1.3.100"):
            energy_wrapper.setCanopyAirspaceGroundHeight(object(), 0.0)

    def test_leaf_ellipse_requires_13100_library(self, monkeypatch):
        from pyhelios.wrappers import UBoundaryLayerConductanceWrapper as bl_wrapper
        monkeypatch.setattr(bl_wrapper, "_LEAF_ELLIPSE_AVAILABLE", False)
        with pytest.raises(NotImplementedError, match="1.3.100"):
            bl_wrapper.getLeafEllipse(object(), [0])

    @pytest.mark.parametrize("bad", [[], 5, [1, -2], [1, 2.5], [True]])
    def test_leaf_ellipse_validates_uuids(self, bad):
        from pyhelios.BoundaryLayerConductance import BoundaryLayerConductanceModel
        model = BoundaryLayerConductanceModel.__new__(BoundaryLayerConductanceModel)
        with pytest.raises(ValueError):
            BoundaryLayerConductanceModel.getLeafEllipse(model, bad)

    def test_shoot_parameters_carry_terminal_inflorescence_flag(self):
        from pyhelios.plant_architecture_params import ShootParameters
        sp = ShootParameters()
        assert sp.terminal_inflorescence_follows_phenology is False
        sp.terminal_inflorescence_follows_phenology = True
        d = sp.to_dict()
        assert d["terminal_inflorescence_follows_phenology"] is True
        assert ShootParameters.from_dict(d).terminal_inflorescence_follows_phenology is True


# --------------------------------------------------------------------------- #
# Native
# --------------------------------------------------------------------------- #
@pytest.mark.native_only
class TestCanopyAirspaceGroundHeight:

    @staticmethod
    def _crown(context):
        """Leaves of an elevated crown (3 to 4 m) with nothing below them, carrying absorbed fluxes."""
        leaves = [context.addPatch(center=vec3(0.2 * i, 0.0, 3.0 + 0.25 * i), size=vec2(0.3, 0.3))
                  for i in range(5)]
        for uuid in leaves:
            context.setPrimitiveDataFloat(uuid, "radiation_flux_SW", 400.0)
            context.setPrimitiveDataFloat(uuid, "radiation_flux_LW", 2.0 * 5.67e-8 * 300.0 ** 4)
        return leaves

    @staticmethod
    def _add_bands(eb):
        eb.addRadiationBand("SW")
        eb.addRadiationBand("LW")

    def _lowest_leaf_wind(self, ground_height):
        from pyhelios import EnergyBalanceModel
        with Context() as context:
            leaves = self._crown(context)
            context.setGlobalDataFloat("wind_speed_reference", 3.0)
            with EnergyBalanceModel(context) as eb:
                self._add_bands(eb)
                if ground_height is not None:
                    eb.setCanopyAirspaceGroundHeight(ground_height)
                eb.enableCanopyAirspaceModel(canopy_UUIDs=leaves, canopy_height_m=4.5,
                                             reference_height_m=6.0, leaf_area_index=2.0)
                eb.run()
                return context.getPrimitiveData(leaves[0], "wind_speed")

    def test_ground_height_raises_wind_at_elevated_leaves(self):
        """Without ground primitives the lowest leaf is taken as the ground, so a crown's lowest
        leaves get the wind of the canopy base; giving the real ground puts them 3 m up."""
        _require_plugin('energybalance')
        default_wind = self._lowest_leaf_wind(None)
        grounded_wind = self._lowest_leaf_wind(0.0)
        assert grounded_wind > default_wind * 1.05, (default_wind, grounded_wind)

    def test_represented_leaf_area_must_be_on_every_canopy_primitive(self):
        from pyhelios import EnergyBalanceModel
        _require_plugin('energybalance')
        with Context() as context:
            leaves = self._crown(context)
            context.setPrimitiveDataFloat(leaves[0], "represented_leaf_area", 2.0)
            with EnergyBalanceModel(context) as eb:
                self._add_bands(eb)
                eb.setCanopyAirspaceGroundHeight(0.0)
                eb.enableCanopyAirspaceModel(canopy_UUIDs=leaves, canopy_height_m=4.5,
                                             reference_height_m=6.0, leaf_area_index=2.0)
                with pytest.raises(Exception, match="represented_leaf_area"):
                    eb.run()


@pytest.mark.native_only
class TestLeafEllipse:

    def test_rectangle_leaf_ellipse(self):
        """A rectangle L x W has the area and second-moment aspect ratio of the ellipse 2L/sqrt(pi) x 2W/sqrt(pi)."""
        from pyhelios import BoundaryLayerConductanceModel, LeafEllipse
        _require_plugin('boundarylayerconductance')
        L, W = 0.1, 0.04
        with Context() as context:
            obj = context.addTileObject(center=vec3(0, 0, 1), size=vec2(L, W),
                                        rotation=SphericalCoord(1, 0, 0), subdiv=int2(4, 4))
            leaf = context.getObjectPrimitiveUUIDs(obj)
            with BoundaryLayerConductanceModel(context) as blc:
                ellipse = blc.getLeafEllipse(leaf)
        assert isinstance(ellipse, LeafEllipse)
        assert ellipse.length == pytest.approx(2 * L / math.sqrt(math.pi), rel=1e-3)
        assert ellipse.width == pytest.approx(2 * W / math.sqrt(math.pi), rel=1e-3)
        assert abs(ellipse.long_axis.x) == pytest.approx(1.0, abs=1e-4)
        assert abs(ellipse.long_axis.y) == pytest.approx(0.0, abs=1e-4)

    def test_missing_primitive_raises(self):
        from pyhelios import BoundaryLayerConductanceModel
        from pyhelios.BoundaryLayerConductance import BoundaryLayerConductanceModelError
        _require_plugin('boundarylayerconductance')
        with Context() as context:
            context.addPatch()
            with BoundaryLayerConductanceModel(context) as blc:
                with pytest.raises(BoundaryLayerConductanceModelError, match="does not exist"):
                    blc.getLeafEllipse([12345])

    def test_graefe_model_is_accepted_and_runs(self):
        """The "Graefe" model (helios-core 1.3.94) was rejected by the Python name check."""
        from pyhelios import BoundaryLayerConductanceModel
        _require_plugin('boundarylayerconductance')
        with Context() as context:
            obj = context.addTileObject(center=vec3(0, 0, 1), size=vec2(0.1, 0.04),
                                        rotation=SphericalCoord(1, 0.3, 0), subdiv=int2(3, 3))
            leaf = context.getObjectPrimitiveUUIDs(obj)
            with BoundaryLayerConductanceModel(context) as blc:
                blc.setBoundaryLayerModel("Graefe")
                blc.run()
            for label in ("boundarylayer_conductance", "boundarylayer_conductance_front",
                          "boundarylayer_conductance_back"):
                assert context.doesPrimitiveDataExist(leaf[0], label), label
                assert context.getPrimitiveData(leaf[0], label) > 0


@pytest.mark.native_only
class TestTerminalInflorescenceFollowsPhenology:

    def test_flag_round_trips_through_native_shoot_parameters(self):
        from pyhelios import PlantArchitecture
        _require_plugin('plantarchitecture')
        with Context() as context:
            with PlantArchitecture(context) as plantarch:
                plantarch.loadPlantModelFromLibrary("sorghum")
                label = plantarch.listShootTypeLabels()[0]
                params = plantarch.getCurrentShootParameters(label)
                assert params["terminal_inflorescence_follows_phenology"] is False
                params["terminal_inflorescence_follows_phenology"] = True
                plantarch.defineShootType("PhenologicalHeading", params)
                back = plantarch.getCurrentShootParameters("PhenologicalHeading")
                assert back["terminal_inflorescence_follows_phenology"] is True

                typed = plantarch.getCurrentShootParameters("PhenologicalHeading", return_typed=True)
                assert typed.terminal_inflorescence_follows_phenology is True


@pytest.mark.native_only
class TestOBJSpecularLayer:

    @staticmethod
    def _write_obj(directory, mtl_lines):
        obj = os.path.join(directory, "leaf.obj")
        with open(os.path.join(directory, "leaf.mtl"), "w") as f:
            f.write("newmtl shiny\nKd 0.2 0.6 0.2\n" + "".join(line + "\n" for line in mtl_lines))
        with open(obj, "w") as f:
            f.write("mtllib leaf.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nusemtl shiny\nf 1 2 3\n")
        return obj

    def test_ks_and_ns_set_the_specular_material_data(self, tmp_path):
        with Context() as context:
            uuids = context.loadOBJ(self._write_obj(str(tmp_path), ["Ks 0.5 0.5 0.5", "Ns 250", "illum 2"]),
                                    silent=True)
            material = context.getPrimitiveMaterialLabel(uuids[0])
            assert context.getMaterialDataFloat(material, "specular_n") == pytest.approx(1.5, rel=1e-3)
            assert context.getMaterialDataFloat(material, "specular_roughness") == pytest.approx(0.25, rel=1e-3)

    def test_illum_1_has_no_highlight(self, tmp_path):
        with Context() as context:
            uuids = context.loadOBJ(self._write_obj(str(tmp_path), ["Ks 0.5 0.5 0.5", "Ns 250", "illum 1"]),
                                    silent=True)
            material = context.getPrimitiveMaterialLabel(uuids[0])
            assert context.getMaterialDataFloat(material, "specular_n") == pytest.approx(1.0)
            assert not context.doesMaterialDataExist(material, "specular_roughness")

    def test_material_without_specular_lines_has_no_layer(self, tmp_path):
        with Context() as context:
            uuids = context.loadOBJ(self._write_obj(str(tmp_path), []), silent=True)
            material = context.getPrimitiveMaterialLabel(uuids[0])
            assert not context.doesMaterialDataExist(material, "specular_n")
            assert not context.doesMaterialDataExist(material, "specular_roughness")
