"""TPU limitation and one-argument temperature responses in the Farquhar coefficients.

The C++ ``FarquharModelCoefficients`` limits photosynthesis by triose-phosphate utilization
through ``setTPU()``, and a one-argument rate setter means a constant there. The Python
coefficients could not carry a TPU value, so a library species read back and written again lost
its fitted TPU, and the one-argument Python setters attached an activation energy of 60 kJ/mol.
"""

import pytest

from pyhelios import Context, PhotosynthesisModel
from pyhelios.types import FarquharModelCoefficients, RGBcolor, vec2, vec3
from pyhelios.wrappers import UPhotosynthesisWrapper as photosynthesis_wrapper

# Slot where each rate's (value, dHa, Topt_C, dHd) block starts in the flat array.
RATE_BLOCKS = {
    "setVcmax": 22,
    "setJmax": 26,
    "setRd": 30,
    "setQuantumEfficiency_alpha": 34,
    "setLightResponseCurvature_theta": 38,
}
TPU_BLOCK = 42

# The library's cowpea entry: fmc.setTPU(14.28, 26.12, 38.16, 307.8).
COWPEA_TPU = (14.28, 26.12, 38.16, 307.8)


def _coefficients(**tpu):
    """A complete coefficient set with constant rates, and TPU if given."""
    c = FarquharModelCoefficients()
    c.setVcmax(100.0, 0.0)
    c.setJmax(200.0, 0.0)
    c.setRd(1.0, 0.0)
    c.setQuantumEfficiency_alpha(0.3, 0.0)
    c.setLightResponseCurvature_theta(0.7, 0.0)
    if tpu:
        c.setTPU(*tpu["args"])
    return c


def _leaf(context, co2, temperature_k=298.15):
    uuid = context.addPatch(center=vec3(0, 0, 0), size=vec2(1, 1), color=RGBcolor(0.3, 0.7, 0.2))
    context.setPrimitiveDataFloat(uuid, "radiation_flux_PAR", 400.0)  # W/m^2, ~1830 umol/m^2/s
    context.setPrimitiveDataFloat(uuid, "temperature", temperature_k)
    context.setPrimitiveDataFloat(uuid, "air_CO2", co2)
    context.setPrimitiveDataFloat(uuid, "moisture_conductance", 0.5)
    context.setPrimitiveDataFloat(uuid, "boundarylayer_conductance", 2.0)
    return uuid


def _net_photosynthesis(apply, co2, temperature_k=298.15):
    """Run one leaf with coefficients applied by ``apply(photo, uuid)``."""
    context = Context()
    uuid = _leaf(context, co2, temperature_k)
    with PhotosynthesisModel(context) as photo:
        photo.setModelTypeFarquhar()
        apply(photo, uuid)
        photo.run()
    return context.getPrimitiveDataFloat(uuid, "net_photosynthesis")


@pytest.mark.cross_platform
class TestCoefficientArray:
    """The Python side of the flat array, with no native library."""

    @pytest.mark.parametrize("setter", sorted(RATE_BLOCKS))
    def test_one_argument_setter_is_a_constant(self, setter):
        c = FarquharModelCoefficients()
        getattr(c, setter)(0.5)
        block = c.to_array()[RATE_BLOCKS[setter]:RATE_BLOCKS[setter] + 4]
        assert block[0] == pytest.approx(0.5)
        assert block[1] <= 0.0, f"{setter}(0.5) packed dHa = {block[1]}, but one argument means a constant"

    def test_one_argument_tpu_is_a_constant(self):
        c = FarquharModelCoefficients()
        c.setTPU(8.0)
        block = c.to_array()[TPU_BLOCK:TPU_BLOCK + 4]
        assert block[0] == pytest.approx(8.0)
        assert block[1] <= 0.0

    def test_two_argument_setter_defaults_dhd_to_ten_dha(self):
        # The C++ two-argument overload sets dHd = 10*dHa, and the peaked form it evaluates uses it.
        c = FarquharModelCoefficients()
        c.setVcmax(80.0, 70.0)
        c.setTPU(8.0, 70.0)
        assert c.getVcmaxTempResponse().dHd == pytest.approx(700.0)
        assert c.getTPUTempResponse().dHd == pytest.approx(700.0)

    def test_setTPU_turns_the_limit_on_and_packs_its_response(self):
        c = FarquharModelCoefficients()
        assert c.TPU_flag == 0
        c.setTPU(*COWPEA_TPU)
        assert c.TPU_flag == 1
        arr = c.to_array()
        assert len(arr) == 46
        assert arr[5] == 1.0
        assert arr[TPU_BLOCK:TPU_BLOCK + 4] == pytest.approx(list(COWPEA_TPU))

    def test_three_argument_setTPU_defaults_dhd_to_ten_dha(self):
        c = FarquharModelCoefficients()
        c.setTPU(8.0, 40.0, 35.0)
        response = c.getTPUTempResponse()
        assert response.dHd == pytest.approx(400.0)
        assert response.Topt == pytest.approx(273.15 + 35.0)

    def test_setTPU_refuses_an_optimum_in_kelvin(self):
        c = FarquharModelCoefficients()
        with pytest.raises(ValueError, match="Celsius"):
            c.setTPU(8.0, 40.0, 311.3)

    def test_from_array_restores_tpu(self):
        c = FarquharModelCoefficients()
        c.setTPU(*COWPEA_TPU)
        back = FarquharModelCoefficients.from_array(c.to_array())
        assert back.TPU_flag == 1
        response = back.getTPUTempResponse()
        assert (response.value_at_25C, response.dHa, response.Topt - 273.15, response.dHd) == pytest.approx(
            list(COWPEA_TPU))

    def test_from_array_leaves_tpu_off_when_the_flag_is_off(self):
        arr = FarquharModelCoefficients().to_array()
        arr[TPU_BLOCK:TPU_BLOCK + 4] = [9.0, 30.0, 35.0, 300.0]
        back = FarquharModelCoefficients.from_array(arr)
        assert back.TPU_flag == 0
        assert back.to_array()[TPU_BLOCK] != pytest.approx(9.0)

    def test_from_array_accepts_the_42_float_layout(self):
        c = _coefficients()
        back = FarquharModelCoefficients.from_array(c.to_array()[:42])
        assert back.getVcmaxTempResponse().value_at_25C == pytest.approx(100.0)
        assert back.TPU_flag == 0

    def test_one_argument_round_trip_stays_constant(self):
        c = FarquharModelCoefficients()
        c.setQuantumEfficiency_alpha(0.3)
        c.setLightResponseCurvature_theta(0.7)
        back = FarquharModelCoefficients.from_array(c.to_array())
        assert back.getQuantumEfficiencyTempResponse().dHa == 0.0
        assert back.getLightResponseCurvatureTempResponse().dHa == 0.0


@pytest.mark.native_only
class TestTPUThroughHelios:
    """TPU crosses the native interface in both directions and limits photosynthesis."""

    def test_library_species_reports_its_tpu(self):
        with PhotosynthesisModel(Context()) as photo:
            arr = photo.getSpeciesCoefficients("Cowpea")
        assert len(arr) == 46
        assert arr[5] == 1.0
        assert arr[TPU_BLOCK:TPU_BLOCK + 4] == pytest.approx(list(COWPEA_TPU), rel=1e-4)

    @pytest.mark.parametrize("species", ["Cowpea", "Almond", "CommonBean", "Apple"])
    def test_library_species_round_trip_gives_the_same_photosynthesis(self, species):
        def library(photo, uuid):
            photo.setFarquharCoefficientsFromLibrary(species, uuids=[uuid])

        def round_trip(photo, uuid):
            coefficients = FarquharModelCoefficients.from_array(photo.getSpeciesCoefficients(species))
            photo.setFarquharModelCoefficients(coefficients, uuids=[uuid])

        for co2, temperature_k in ((1500.0, 303.15), (400.0, 288.15)):
            expected = _net_photosynthesis(library, co2, temperature_k)
            got = _net_photosynthesis(round_trip, co2, temperature_k)
            assert got == pytest.approx(expected, rel=1e-5), \
                f"{species} at {co2} ppm, {temperature_k} K: library {expected}, round trip {got}"

    def test_setTPU_limits_photosynthesis_at_high_ci_only(self):
        def without(photo, uuid):
            photo.setFarquharModelCoefficients(_coefficients(), uuids=[uuid])

        def with_tpu(photo, uuid):
            photo.setFarquharModelCoefficients(_coefficients(args=(5.0,)), uuids=[uuid])

        high_free, high_limited = _net_photosynthesis(without, 1500.0), _net_photosynthesis(with_tpu, 1500.0)
        assert high_limited < 0.8 * high_free, f"TPU 5 left A at {high_limited} against {high_free}"
        low_free, low_limited = _net_photosynthesis(without, 100.0), _net_photosynthesis(with_tpu, 100.0)
        assert low_limited == pytest.approx(low_free, rel=1e-5)

    def test_a_42_float_array_still_loads(self):
        context = Context()
        uuid = _leaf(context, 400.0)
        with PhotosynthesisModel(context) as photo:
            photo.setModelTypeFarquhar()
            arr = _coefficients(args=(5.0,)).to_array()[:42]
            photosynthesis_wrapper.setFarquharModelCoefficientsForUUIDs(photo._native_ptr, arr, [uuid])
            back = photo.getFarquharModelCoefficients(uuid)
            photo.run()
        assert back[22] == pytest.approx(100.0)
        assert context.doesPrimitiveDataExist(uuid, "net_photosynthesis")

    def test_a_42_float_array_with_the_flag_on_keeps_the_default_tpu(self):
        # No TPU block: the flag is applied with the C++ struct's default TPU, as before the block
        # existed, so an older caller's results do not change.
        context = Context()
        uuid = _leaf(context, 400.0)
        with PhotosynthesisModel(context) as photo:
            photo.setModelTypeFarquhar()
            arr = _coefficients().to_array()[:42]
            arr[5] = 1.0
            photosynthesis_wrapper.setFarquharModelCoefficientsForUUIDs(photo._native_ptr, arr, [uuid])
            back = photo.getFarquharModelCoefficients(uuid)
        assert back[5] == 1.0
        assert back[TPU_BLOCK:TPU_BLOCK + 2] == pytest.approx([2.0, 0.0])


@pytest.mark.native_only
class TestOneArgumentSettersAreConstants:
    """A one-argument Python setter gives Helios what the C++ one-argument overload gives it."""

    NATIVE_SETTER = {
        "setVcmax": "setVcmax",
        "setJmax": "setJmax",
        "setRd": "setDarkRespiration",
        "setQuantumEfficiency_alpha": "setQuantumEfficiency",
        "setLightResponseCurvature_theta": "setLightResponseCurvature",
    }

    @pytest.mark.parametrize("setter", sorted(RATE_BLOCKS))
    def test_python_one_argument_setter_matches_the_cpp_overload(self, setter):
        value = 0.6 if "theta" in setter or "alpha" in setter else 50.0
        context = Context()
        through_python, through_cpp = _leaf(context, 400.0), _leaf(context, 400.0)
        with PhotosynthesisModel(context) as photo:
            photo.setModelTypeFarquhar()
            c = _coefficients()
            getattr(c, setter)(value)
            photo.setFarquharModelCoefficients(c, uuids=[through_python])
            photo.setFarquharModelCoefficients(_coefficients(), uuids=[through_cpp])
            getattr(photo, self.NATIVE_SETTER[setter])(value, [through_cpp])
            python_block = photo.getFarquharModelCoefficients(through_python)
            cpp_block = photo.getFarquharModelCoefficients(through_cpp)
        base = RATE_BLOCKS[setter]
        assert python_block[base:base + 4] == pytest.approx(cpp_block[base:base + 4]), \
            f"{setter}({value}): Python packed {python_block[base:base + 4]}, C++ {cpp_block[base:base + 4]}"

    def test_one_argument_alpha_and_theta_hold_away_from_25_c(self):
        def one_argument(photo, uuid):
            c = _coefficients()
            c.setQuantumEfficiency_alpha(0.3)
            c.setLightResponseCurvature_theta(0.7)
            photo.setFarquharModelCoefficients(c, uuids=[uuid])

        def explicit_constant(photo, uuid):
            photo.setFarquharModelCoefficients(_coefficients(), uuids=[uuid])

        for temperature_k in (283.15, 303.15, 313.15):
            expected = _net_photosynthesis(explicit_constant, 400.0, temperature_k)
            got = _net_photosynthesis(one_argument, 400.0, temperature_k)
            assert got == pytest.approx(expected, rel=1e-5), f"at {temperature_k} K"
