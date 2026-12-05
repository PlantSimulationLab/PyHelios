"""
Tests for the SimpleCanopyModel integration (simplecanopy plug-in, helios-core 1.3.100).
"""

import math

import pytest

from pyhelios import Context
from pyhelios.types import vec2, vec3
from pyhelios.plugins.registry import get_plugin_registry


def _require_simplecanopy():
    if not get_plugin_registry().is_plugin_available('simplecanopy'):
        pytest.skip("simplecanopy plugin not available")


SUN = vec3(0.3, 0.2, math.sqrt(1.0 - 0.13))


def _leaf_cube(context, center, half=0.25, n=6, size=0.06):
    """A cube of randomly oriented leaf patches; returns the patch UUIDs."""
    import random
    rng = random.Random(7)
    from pyhelios.types import SphericalCoord
    uuids = []
    for _ in range(n ** 3 // 2):
        c = vec3(center.x + rng.uniform(-half, half), center.y + rng.uniform(-half, half),
                 center.z + rng.uniform(-half, half))
        rot = SphericalCoord(1, rng.uniform(0, math.pi / 2), rng.uniform(0, 2 * math.pi))
        uuids.append(context.addPatch(center=c, size=vec2(size, size), rotation=rot))
    return uuids


# --------------------------------------------------------------------------- #
# Pure Python
# --------------------------------------------------------------------------- #
@pytest.mark.cross_platform
class TestSimpleCanopyMetadata:

    def test_plugin_registered_with_dependencies(self):
        from pyhelios.config.plugin_metadata import PLUGIN_METADATA
        meta = PLUGIN_METADATA["simplecanopy"]
        assert set(meta.plugin_dependencies) == {"plantarchitecture", "boundarylayerconductance"}
        assert meta.gpu_required is False
        assert "createSimpleCanopyModel" in meta.test_symbols

    def test_plugin_in_build_list(self):
        import pathlib
        build_script = pathlib.Path(__file__).parent.parent / "build_scripts" / "build_helios.py"
        if not build_script.exists():
            pytest.skip("build_scripts/build_helios.py not found (wheel testing environment)")
        assert '"simplecanopy"' in build_script.read_text()

    def test_enum_values_mirror_native_order(self):
        from pyhelios.SimpleCanopy import (EnvelopeShape, EnvelopeSizing, SamplingMode, LateralBC,
                                           LeafAngleDistribution)
        assert [int(EnvelopeShape.RECT_PRISM), int(EnvelopeShape.ELLIPSOID)] == [0, 1]
        assert [int(EnvelopeSizing.PERCENTILE_TRIM), int(EnvelopeSizing.MOMENT_MATCHED)] == [0, 1]
        assert [int(SamplingMode.PER_CROWN_SILHOUETTE), int(SamplingMode.CANOPY_WIDE)] == [0, 1]
        assert [int(LateralBC.DISCARD), int(LateralBC.PERIODIC)] == [0, 1]
        assert [m.name for m in LeafAngleDistribution] == [
            "FROM_LEAVES", "BETA", "SPHERICAL", "PLANOPHILE", "ERECTOPHILE", "PLAGIOPHILE",
            "EXTREMOPHILE", "UNIFORM", "TABULATED"]
        assert int(LeafAngleDistribution.TABULATED) == 8

    def test_wrapper_guard_raises_without_library(self, monkeypatch):
        from pyhelios.wrappers import USimpleCanopyWrapper as w
        monkeypatch.setattr(w, "_SIMPLECANOPY_FUNCTIONS_AVAILABLE", False)
        with pytest.raises(NotImplementedError, match="1.3.100"):
            w.setBand(object(), "PAR", 0, 0, 0)

    def test_crown_envelope_requires_vec3(self):
        from pyhelios.SimpleCanopy import CrownEnvelope
        with pytest.raises(ValueError, match="center"):
            CrownEnvelope(center=(0, 0, 0))
        with pytest.raises(ValueError):
            CrownEnvelope(shape=7)


@pytest.mark.cross_platform
class TestSimpleCanopyValidation:
    """Argument validation happens before any native call."""

    def _model(self):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        model = SimpleCanopyModel.__new__(SimpleCanopyModel)
        model._model = None
        return model

    def test_constructor_rejects_non_context(self):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        with pytest.raises(TypeError, match="Context"):
            SimpleCanopyModel("not a context", None)

    @pytest.mark.parametrize("bad", [(0.3, 0.2, 0.9), [0, 0, 1], vec2(0, 1)])
    def test_sun_direction_must_be_vec3_positionally_and_by_keyword(self, bad):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        with pytest.raises(ValueError, match="sun_direction must be a vec3"):
            SimpleCanopyModel.run(self._model(), "PAR", bad, 1000.0)
        with pytest.raises(ValueError, match="sun_direction must be a vec3"):
            SimpleCanopyModel.run(self._model(), "PAR", sun_direction=bad, Q0_direct=1000.0)
        with pytest.raises(ValueError, match="sun_direction must be a vec3"):
            SimpleCanopyModel.computePathLengthDistributions(self._model(), bad)

    def test_footprint_center_must_be_vec2(self):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        with pytest.raises(ValueError, match="center_xy must be a vec2"):
            SimpleCanopyModel.setCanopyFootprint(self._model(), 1.0, 1.0, vec3(0, 0, 0))

    @pytest.mark.parametrize("rho, tau, soil, match", [
        (-0.1, 0.0, 0.0, "rho_leaf"), (0.0, 1.2, 0.0, "tau_leaf"), (0.0, 0.0, 2.0, "rho_soil"),
        (0.6, 0.6, 0.0, "must not exceed 1")])
    def test_set_band_validates_optics(self, rho, tau, soil, match):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        with pytest.raises(ValueError, match=match):
            SimpleCanopyModel.setBand(self._model(), "PAR", rho, tau, soil)

    def test_enum_arguments_validated(self):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        with pytest.raises(ValueError, match="EnvelopeShape"):
            SimpleCanopyModel.fitCrownEnvelopes(self._model(), shape=5)
        with pytest.raises(ValueError, match="SamplingMode"):
            SimpleCanopyModel.setSamplingMode(self._model(), True)

    def test_uuid_lists_validated(self):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        with pytest.raises(ValueError, match="leaf_UUIDs"):
            SimpleCanopyModel.fitCrownEnvelopeFromUUIDs(self._model(), 0, [1, -2])
        with pytest.raises(ValueError, match="one entry per plant"):
            SimpleCanopyModel.fitGroupEnvelopeFromUUIDs(self._model(), [0, 1], [[1, 2]])
        with pytest.raises(ValueError, match="positions"):
            SimpleCanopyModel.addFruitProbes(self._model(), 0, vec3(0, 0, 0), 0.05)

    def test_fruit_distribution_type_checked(self):
        from pyhelios.SimpleCanopy import SimpleCanopyModel
        with pytest.raises(ValueError, match="FruitDistribution"):
            SimpleCanopyModel.addFruitProbesFromDistribution(self._model(), 0, {"N_height": 1}, 10, 0.05)


# --------------------------------------------------------------------------- #
# Native
# --------------------------------------------------------------------------- #
@pytest.mark.native_only
class TestSimpleCanopyEnvelopes:

    def test_fit_from_uuids_with_empty_plantarchitecture(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, EnvelopeShape
        _require_simplecanopy()
        with Context() as context:
            leaves = _leaf_cube(context, vec3(1.0, 2.0, 1.5))
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                canopy.disableMessages()
                env = canopy.fitCrownEnvelopeFromUUIDs(4, leaves, EnvelopeShape.ELLIPSOID)
                assert env.valid and env.plantID == 4 and env.shape == EnvelopeShape.ELLIPSOID
                assert env.center.x == pytest.approx(1.0, abs=0.1)
                assert env.center.y == pytest.approx(2.0, abs=0.1)
                assert env.center.z == pytest.approx(1.5, abs=0.1)
                assert env.leaf_area_total == pytest.approx(sum(context.getPrimitiveArea(u) for u in leaves), rel=1e-4)
                stored = canopy.getCrownEnvelope(4)
                assert stored.half_extents.z == pytest.approx(env.half_extents.z)
                assert [e.plantID for e in canopy.getAllCrownEnvelopes()] == [4]

    def test_envelope_sizing_changes_the_fit(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, EnvelopeShape, EnvelopeSizing
        _require_simplecanopy()
        with Context() as context:
            leaves = _leaf_cube(context, vec3(0, 0, 1))
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                canopy.disableMessages()
                assert canopy.getEnvelopeSizing() == EnvelopeSizing.PERCENTILE_TRIM
                trimmed = canopy.fitCrownEnvelopeFromUUIDs(0, leaves, EnvelopeShape.RECT_PRISM)
                canopy.setEnvelopeSizing(EnvelopeSizing.MOMENT_MATCHED)
                assert canopy.getEnvelopeSizing() == EnvelopeSizing.MOMENT_MATCHED
                matched = canopy.fitCrownEnvelopeFromUUIDs(0, leaves, EnvelopeShape.RECT_PRISM)
                assert matched.half_extents.x != pytest.approx(trimmed.half_extents.x, rel=1e-4)

    def test_injected_envelope_and_leaf_angle_distributions(self):
        from pyhelios import (PlantArchitecture, SimpleCanopyModel, CrownEnvelope, EnvelopeShape, LeafAngleDistribution,
                              leafAngleDistributionG, leafAngleBetaDistributionG)
        _require_simplecanopy()
        assert leafAngleDistributionG(LeafAngleDistribution.SPHERICAL, 0.3) == pytest.approx(0.5, abs=1e-5)
        # Planophile leaves project most onto the horizontal plane.
        assert leafAngleDistributionG(LeafAngleDistribution.PLANOPHILE, 1.0) > \
            leafAngleDistributionG(LeafAngleDistribution.PLANOPHILE, 0.0)
        assert 0.0 < leafAngleBetaDistributionG(2.770, 1.172, 0.5) < 1.0
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                canopy.disableMessages()
                beta = CrownEnvelope(plantID=7, center=vec3(0, 0, 1), half_extents=vec3(0.5, 0.4, 0.6),
                                     rotation_phi=0.3, shape=EnvelopeShape.ELLIPSOID, leaf_area_total=1.2,
                                     leaf_angle_distribution=LeafAngleDistribution.BETA,
                                     Beta_mu_inclination=2.770, Beta_nu_inclination=1.172)
                canopy.setCrownEnvelope(beta)
                back = canopy.getCrownEnvelope(7)
                assert back.valid
                assert back.leaf_angle_distribution == LeafAngleDistribution.BETA
                assert (back.Beta_mu_inclination, back.Beta_nu_inclination) == pytest.approx((2.770, 1.172))
                assert back.rotation_phi == pytest.approx(0.3)
                assert back.G_zenith == pytest.approx(leafAngleBetaDistributionG(2.770, 1.172, 1.0), rel=1e-4)
                assert canopy.getCrownG(7, vec3(0, 0, 2)) == pytest.approx(back.G_zenith, rel=1e-4)

                # A tabulated G independent of direction (constant 1/2) round-trips through the table.
                table = CrownEnvelope(plantID=8, center=vec3(3, 0, 1), half_extents=vec3(0.5, 0.5, 0.5),
                                      leaf_area_total=1.0, leaf_angle_distribution=LeafAngleDistribution.TABULATED,
                                      tabulated_G=[0.5] * 10, tabulated_G_N_azimuth=2)
                canopy.setCrownEnvelope(table)
                back = canopy.getCrownEnvelope(8)
                assert back.tabulated_G == pytest.approx([0.5] * 10)
                assert back.tabulated_G_N_azimuth == 2
                assert canopy.getCrownG(8, vec3(1, 0, 1)) == pytest.approx(0.5, abs=1e-4)

    def test_from_leaves_injection_without_fit_raises(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, CrownEnvelope
        from pyhelios.SimpleCanopy import SimpleCanopyModelError
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                with pytest.raises(SimpleCanopyModelError):
                    canopy.setCrownEnvelope(CrownEnvelope(plantID=3, center=vec3(0, 0, 1),
                                                          half_extents=vec3(0.5, 0.5, 0.5), leaf_area_total=1.0))
                with pytest.raises(SimpleCanopyModelError):
                    canopy.getCrownEnvelope(3)

    def test_group_envelope_from_uuids(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, EnvelopeShape
        _require_simplecanopy()
        with Context() as context:
            a = _leaf_cube(context, vec3(0, 0, 1))
            b = _leaf_cube(context, vec3(0.4, 0, 1))
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                canopy.disableMessages()
                env = canopy.fitGroupEnvelopeFromUUIDs([10, 11], [a, b], EnvelopeShape.RECT_PRISM)
                assert env.valid and env.plantID == 10
                assert canopy.getCrownEnvelope(11).plantID == 10
                expected = sum(context.getPrimitiveArea(u) for u in a + b)
                assert env.leaf_area_total == pytest.approx(expected, rel=1e-4)

    def test_invalidate_drops_envelopes(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel
        from pyhelios.SimpleCanopy import SimpleCanopyModelError
        _require_simplecanopy()
        with Context() as context:
            leaves = _leaf_cube(context, vec3(0, 0, 1))
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                canopy.disableMessages()
                canopy.fitCrownEnvelopeFromUUIDs(0, leaves)
                canopy.fitCrownEnvelopeFromUUIDs(1, leaves)
                canopy.invalidate(0)
                with pytest.raises(SimpleCanopyModelError):
                    canopy.getCrownEnvelope(0)
                canopy.getCrownEnvelope(1)
                canopy.invalidateAll()
                assert canopy.getAllCrownEnvelopes() == []


@pytest.mark.native_only
class TestSimpleCanopyRadiation:

    @staticmethod
    def _two_crowns(context, canopy):
        canopy.disableMessages()
        canopy.fitCrownEnvelopeFromUUIDs(0, _leaf_cube(context, vec3(0, 0, 1)))
        canopy.fitCrownEnvelopeFromUUIDs(1, _leaf_cube(context, vec3(1.5, 0, 1)))

    def test_per_crown_run(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, CrownResult
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._two_crowns(context, canopy)
                canopy.computePathLengthDistributions(SUN, N_rays=4000, N_bins=25)
                pdf = canopy.getPathLengthPDF(0)
                edges = canopy.getPathLengthBinEdges(0)
                assert len(pdf) == 25 and len(edges) == 26
                widths = [edges[i + 1] - edges[i] for i in range(25)]
                assert sum(p * w for p, w in zip(pdf, widths)) == pytest.approx(1.0, rel=1e-3)
                assert canopy.getSilhouetteArea(0) > 0

                canopy.setBand("PAR", 0.0, 0.0, 0.0)
                canopy.run("PAR", SUN, Q0_direct=1500.0, Q0_diffuse=300.0)
                assert sorted(canopy.getPlantIDsWithResults()) == [0, 1]
                r = canopy.getCrownResult(0)
                assert isinstance(r, CrownResult) and r.plantID == 0
                assert r.Q_abs_crown == pytest.approx(r.Q_abs_direct + r.Q_abs_diffuse + r.Q_abs_soil, rel=1e-5)
                assert r.Q_abs_direct > 0 and r.Q_abs_diffuse > 0 and r.Q_abs_soil == 0
                assert r.f_sun + r.f_shade == pytest.approx(1.0)
                assert 0 < r.P_l < 1
                assert r.Q_abs_sunlit > r.Q_abs_shaded
                assert r.silhouette_area == pytest.approx(canopy.getSilhouetteArea(0))
                assert 0 < canopy.getCrownSunlitFraction_alt(0) <= 1
                assert canopy.getCanopyAbsorbedPerGroundArea() > 0

    def test_scattering_requires_canopy_wide_mode(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel
        from pyhelios.SimpleCanopy import SimpleCanopyModelError
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._two_crowns(context, canopy)
                canopy.computePathLengthDistributions(SUN, N_rays=2000, N_bins=20)
                canopy.setBand("PAR", 0.1, 0.05, 0.0)
                with pytest.raises(SimpleCanopyModelError):
                    canopy.run("PAR", SUN, 1500.0)

    def test_canopy_wide_scattering_soil_and_settings(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, SamplingMode, LateralBC, SimpleCanopyBandProperties
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._two_crowns(context, canopy)
                canopy.setSamplingMode(SamplingMode.CANOPY_WIDE)
                assert canopy.getSamplingMode() == SamplingMode.CANOPY_WIDE
                canopy.setCanopyWideRays(20000)
                canopy.setCanopyWideDiffuseRays(4000)
                canopy.setDiffuseQuadrature(4, 4)
                canopy.setBand("PAR", SimpleCanopyBandProperties(rho_leaf=0.1, tau_leaf=0.05, rho_soil=0.2))
                canopy.setGroundArea(9.0)
                canopy.run("PAR", SUN, 1500.0, 300.0)
                r = canopy.getCrownResult(0)
                assert r.Q_abs_soil > 0
                assert 0 < r.recollision_probability < 1

                assert canopy.getLateralBC() == LateralBC.DISCARD
                canopy.setLateralBC(LateralBC.PERIODIC)
                assert canopy.getLateralBC() == LateralBC.PERIODIC
                canopy.setCanopyFootprint(3.0, 2.0, vec2(0.75, 0.0))
                Lx, Ly, center = canopy.getCanopyFootprint()
                assert (Lx, Ly, center.x, center.y) == pytest.approx((3.0, 2.0, 0.75, 0.0))
                canopy.run("PAR", SUN, 1500.0, 300.0)
                assert canopy.getCrownResult(1).Q_abs_crown > 0

    def test_periodic_without_footprint_raises(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, SamplingMode, LateralBC
        from pyhelios.SimpleCanopy import SimpleCanopyModelError
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._two_crowns(context, canopy)
                canopy.setSamplingMode(SamplingMode.CANOPY_WIDE)
                canopy.setCanopyWideRays(5000)
                canopy.setLateralBC(LateralBC.PERIODIC)
                canopy.setBand("PAR", 0, 0, 0)
                with pytest.raises(SimpleCanopyModelError):
                    canopy.run("PAR", SUN, 1500.0)

    def test_terrain_shades_and_can_be_removed(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, SamplingMode
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._two_crowns(context, canopy)
                canopy.setSamplingMode(SamplingMode.CANOPY_WIDE)
                canopy.setCanopyWideRays(20000)
                canopy.setBand("PAR", 0, 0, 0)
                canopy.run("PAR", SUN, 1500.0)
                open_sky = canopy.getCrownResult(1).Q_abs_direct
                # An 8 m wall in the plane x = 2.6, on the sun side of crown 1, shades it: the sun path
                # from the crown (direction SUN) crosses that plane about 4.4 m up.
                corners = [vec3(2.6, -2.0, 0.0), vec3(2.6, 3.0, 0.0), vec3(2.6, 3.0, 8.0), vec3(2.6, -2.0, 8.0)]
                wall = [context.addTriangle(corners[0], corners[1], corners[2]),
                        context.addTriangle(corners[0], corners[2], corners[3])]
                ground = [context.addPatch(center=vec3(0.75, 0, 0), size=vec2(8.0, 8.0))]
                canopy.setTerrain(ground + wall)
                canopy.run("PAR", SUN, 1500.0)
                assert canopy.getCrownResult(1).Q_abs_direct < open_sky
                canopy.setTerrain([])
                canopy.run("PAR", SUN, 1500.0)
                assert canopy.getCrownResult(1).Q_abs_direct == pytest.approx(open_sky, rel=0.05)


@pytest.mark.native_only
class TestSimpleCanopyProxiesAndFruit:

    @staticmethod
    def _canopy_wide(context, canopy):
        from pyhelios import SamplingMode
        canopy.disableMessages()
        canopy.fitCrownEnvelopeFromUUIDs(0, _leaf_cube(context, vec3(0, 0, 1)))
        canopy.setSamplingMode(SamplingMode.CANOPY_WIDE)
        canopy.setCanopyWideRays(20000)
        canopy.setCanopyWideDiffuseRays(4000)
        canopy.setBand("PAR", 0.0, 0.0, 0.0)

    def test_proxy_leaves_carry_fluxes_and_scale_exchange(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, ProxyLeaves, PlantLeafExchange
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._canopy_wide(context, canopy)
                canopy.createProxyLeaves()
                proxies = canopy.getProxyLeaves(0)
                assert isinstance(proxies, ProxyLeaves)
                assert sorted(canopy.getAllProxyLeafUUIDs()) == sorted([proxies.sunlit_UUID, proxies.shaded_UUID])
                canopy.run("PAR", SUN, 1500.0, 300.0)
                result = canopy.getCrownResult(0)
                assert context.getPrimitiveData(proxies.sunlit_UUID, "radiation_flux_PAR") == \
                    pytest.approx(result.Q_abs_sunlit, rel=1e-4)
                assert context.getPrimitiveData(proxies.shaded_UUID, "radiation_flux_PAR") == \
                    pytest.approx(result.Q_abs_shaded, rel=1e-4)

                canopy.runLongwave("LW", SUN, sky_irradiance=320.0, leaf_temperature=300.0,
                                   ground_temperature=305.0, leaf_emissivity=0.96, ground_emissivity=0.94)
                assert context.getPrimitiveData(proxies.sunlit_UUID, "radiation_flux_LW") > 0
                assert context.getPrimitiveData(proxies.sunlit_UUID, "emissivity_LW") == pytest.approx(0.96)

                # Exchange is the proxies' per-area fluxes weighted by the sunlit and shaded leaf areas.
                values = {"net_photosynthesis": (12.0, 4.0), "latent_flux": (200.0, 80.0),
                          "sensible_flux": (30.0, -10.0), "temperature": (304.0, 300.0)}
                for label, (sunlit, shaded) in values.items():
                    context.setPrimitiveDataFloat(proxies.sunlit_UUID, label, sunlit)
                    context.setPrimitiveDataFloat(proxies.shaded_UUID, label, shaded)
                exchange = canopy.getPlantLeafExchange(0)
                assert isinstance(exchange, PlantLeafExchange)
                la = canopy.getCrownEnvelope(0).leaf_area_total
                la_sun = exchange.sunlit_leaf_area
                assert exchange.leaf_area == pytest.approx(la, rel=1e-4)
                assert la_sun == pytest.approx(result.f_sun * la, rel=1e-3)
                assert exchange.net_photosynthesis == pytest.approx(12.0 * la_sun + 4.0 * (la - la_sun), rel=1e-4)
                assert exchange.latent_flux == pytest.approx(200.0 * la_sun + 80.0 * (la - la_sun), rel=1e-4)
                assert exchange.sensible_flux == pytest.approx(30.0 * la_sun - 10.0 * (la - la_sun), rel=1e-4)
                assert exchange.transpiration == pytest.approx(exchange.latent_flux / 44000.0, rel=1e-4)
                assert exchange.mean_leaf_temperature == pytest.approx((304.0 * la_sun + 300.0 * (la - la_sun)) / la,
                                                                       rel=1e-5)

    def test_plant_leaf_exchange_needs_proxy_data(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel
        from pyhelios.SimpleCanopy import SimpleCanopyModelError
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._canopy_wide(context, canopy)
                canopy.createProxyLeaves()
                canopy.run("PAR", SUN, 1500.0)
                with pytest.raises(SimpleCanopyModelError, match="net_photosynthesis|temperature|latent|sensible"):
                    canopy.getPlantLeafExchange(0)

    def test_fruit_probes_at_positions(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, FruitProbe, FruitProbeState, PlantFruitTemperature
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._canopy_wide(context, canopy)
                positions = [vec3(0.0, 0.0, 1.2), vec3(0.1, -0.1, 0.9), vec3(-0.1, 0.1, 1.0)]
                canopy.addFruitProbes(0, positions, diameter=0.05, fruit_transmittance=0.9)
                probes = canopy.getFruitProbes(0)
                assert len(probes) == 3 and all(isinstance(p, FruitProbe) for p in probes)
                assert probes[1].position.z == pytest.approx(0.9)
                assert probes[0].diameter == pytest.approx(0.05)
                assert probes[0].fruit_transmittance == pytest.approx(0.9)
                assert probes[0].source_UUIDs == []
                proxies = canopy.getAllFruitProxyUUIDs()
                assert sorted(proxies) == sorted([u for p in probes for u in (p.sunlit_UUID, p.shaded_UUID)])

                canopy.setFruitAbsorptivity("PAR", 0.6)
                canopy.setFruitShadingDistance(0.5)
                canopy.run("PAR", SUN, 1500.0, 300.0)
                for p in probes:
                    assert context.getPrimitiveData(p.sunlit_UUID, "radiation_flux_PAR") > \
                        context.getPrimitiveData(p.shaded_UUID, "radiation_flux_PAR")
                    context.setPrimitiveDataFloat(p.sunlit_UUID, "temperature", 310.0)
                    context.setPrimitiveDataFloat(p.shaded_UUID, "temperature", 300.0)

                states = canopy.getFruitProbeStates(0)
                assert len(states) == 3 and all(isinstance(s, FruitProbeState) for s in states)
                assert states[0].temperature_sunlit == pytest.approx(310.0)
                assert states[0].temperature_shaded == pytest.approx(300.0)
                assert 0.0 <= states[0].sunlit_probability <= 1.0
                summary = canopy.getPlantFruitTemperature(0)
                assert isinstance(summary, PlantFruitTemperature)
                assert summary.fruit_count == pytest.approx(3.0)
                assert summary.mean_temperature == pytest.approx(300.0 + 10.0 * summary.sunlit_fraction, rel=1e-5)
                assert canopy.getFruitFractionAbove(0, 305.0) == pytest.approx(summary.sunlit_fraction, rel=1e-5)
                assert canopy.getFruitFractionAbove(0, 290.0) == pytest.approx(1.0)

                canopy.clearFruitProbes()
                assert canopy.getFruitProbes(0) == []
                assert canopy.getAllFruitProxyUUIDs() == []

    def test_fruit_probes_from_distribution(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, FruitDistribution
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch, SimpleCanopyModel(context, plantarch) as canopy:
                self._canopy_wide(context, canopy)
                env = canopy.getCrownEnvelope(0)
                # All fruit in the top half of the envelope.
                canopy.addFruitProbesFromDistribution(0, FruitDistribution(N_height=2, N_depth=1, fraction=[0, 1]),
                                                      N_probes=12, diameter=0.04, seed=3)
                probes = canopy.getFruitProbes(0)
                assert len(probes) == 12
                assert all(p.position.z >= env.center.z - 1e-4 for p in probes)

    def test_fruit_probes_from_plant_geometry(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, EnvelopeShape
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch:
                plantarch.loadPlantModelFromLibrary("strawberry")
                plant = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 120)
                with SimpleCanopyModel(context, plantarch) as canopy:
                    canopy.disableMessages()
                    canopy.fitCrownEnvelopes(EnvelopeShape.ELLIPSOID)
                    assert canopy.getCrownEnvelope(plant).valid
                    canopy.addFruitProbesFromPlant(plant, max_probes=4, seed=1)
                    probes = canopy.getFruitProbes(plant)
                    # Growth is stochastic, so the plant's fruit count varies; at most max_probes are used,
                    # each standing for an equal share of the plant's fruit.
                    assert 1 <= len(probes) <= 4
                    assert all(p.source_UUIDs for p in probes)
                    assert all(p.weight >= 1.0 for p in probes)
                    assert len({p.weight for p in probes}) == 1
                    all_uuids = set(context.getAllUUIDs())
                    assert all(u in all_uuids for p in probes for u in p.source_UUIDs)

    def test_fruit_probes_from_plant_without_fruit_raises(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, EnvelopeShape
        from pyhelios.SimpleCanopy import SimpleCanopyModelError
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch:
                plantarch.loadPlantModelFromLibrary("bean")
                plant = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 20)
                with SimpleCanopyModel(context, plantarch) as canopy:
                    canopy.disableMessages()
                    canopy.fitCrownEnvelopes(EnvelopeShape.ELLIPSOID)
                    with pytest.raises(SimpleCanopyModelError, match="no fruit"):
                        canopy.addFruitProbesFromPlant(plant)


@pytest.mark.native_only
class TestSimpleCanopyPlantArchitecture:

    def test_fit_plants_and_groups(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel, EnvelopeShape
        _require_simplecanopy()
        with Context() as context:
            with PlantArchitecture(context) as plantarch:
                plantarch.loadPlantModelFromLibrary("bean")
                plants = [plantarch.buildPlantInstanceFromLibrary(vec3(0.3 * i, 0, 0), 30) for i in range(3)]
                with SimpleCanopyModel(context, plantarch) as canopy:
                    canopy.disableMessages()
                    canopy.fitCrownEnvelopes(EnvelopeShape.ELLIPSOID)
                    assert sorted(e.plantID for e in canopy.getAllCrownEnvelopes()) == sorted(plants)

                    canopy.invalidateAll()
                    canopy.fitCrownEnvelopes(EnvelopeShape.RECT_PRISM, plantIDs=[plants[2]])
                    assert [e.plantID for e in canopy.getAllCrownEnvelopes()] == [plants[2]]

                    canopy.fitGroupEnvelopes([plants[:2]], EnvelopeShape.RECT_PRISM)
                    assert canopy.getCrownEnvelope(plants[1]).plantID == plants[0]
                    canopy.computePathLengthDistributions(SUN, 3000, 20)
                    canopy.setBand("PAR", 0, 0, 0)
                    canopy.run("PAR", SUN, 1500.0)
                    assert sorted(canopy.getPlantIDsWithResults()) == sorted(plants)
                    # The group's sunlit fraction is shared by its plants.
                    assert canopy.getCrownResult(plants[0]).f_sun == pytest.approx(canopy.getCrownResult(plants[1]).f_sun)

    def test_destroyed_plantarchitecture_is_reported(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel
        from pyhelios.SimpleCanopy import SimpleCanopyModelError
        _require_simplecanopy()
        with Context() as context:
            plantarch = PlantArchitecture(context)
            canopy = SimpleCanopyModel(context, plantarch)
            plantarch.__exit__(None, None, None)
            with pytest.raises(SimpleCanopyModelError, match="destroyed"):
                canopy.fitCrownEnvelopes()
            canopy.__exit__(None, None, None)

    def test_constructor_rejects_wrong_plantarchitecture_type(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel
        _require_simplecanopy()
        with Context() as context:
            with pytest.raises(TypeError, match="PlantArchitecture"):
                SimpleCanopyModel(context, plantarchitecture=object())
            with pytest.raises(TypeError, match="PlantArchitecture"):
                SimpleCanopyModel(context, None)


@pytest.mark.native_only
@pytest.mark.slow
class TestSimpleCanopySelfTest:

    def test_native_self_test_passes(self):
        from pyhelios import PlantArchitecture, SimpleCanopyModel
        _require_simplecanopy()
        assert SimpleCanopyModel.selfTest() == 0
