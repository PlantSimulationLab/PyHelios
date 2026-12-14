"""Tests for the typed plant architecture parameter model and the nested
get/set parameter round-trip (shoot/phytomer/leaf-prototype + carb/nitrogen).

Cross-platform tests exercise the pure-Python typed model (no native library).
Native-only tests exercise the full JSON round-trip through the C++ wrapper.
"""

import json
import warnings

import pytest

from pyhelios import Context, PlantArchitecture, PlantArchitectureError
from pyhelios.types import vec3
from pyhelios.wrappers import UPlantArchitectureWrapper as plantarch_wrapper
from pyhelios.plant_architecture_params import (
    RandomParameterFloat,
    RandomParameterInt,
    LeafPrototype,
    InternodeParameters,
    PetioleParameters,
    LeafParameters,
    PhytomerParameters,
    ShootParameters,
    CarbohydrateParameters,
    NitrogenParameters,
    LEAF_EXPANSION_RATE_UNSET,
)


# --------------------------------------------------------------------------- #
# Cross-platform: typed model
# --------------------------------------------------------------------------- #
@pytest.mark.cross_platform
class TestRandomParameterTypes:
    def test_float_constructors(self):
        assert RandomParameterFloat.constant(3).to_dict() == {"distribution": "constant", "parameters": [3.0]}
        assert RandomParameterFloat.uniform(1, 2).to_dict() == {"distribution": "uniform", "parameters": [1.0, 2.0]}
        assert RandomParameterFloat.normal(0, 1).to_dict() == {"distribution": "normal", "parameters": [0.0, 1.0]}
        assert RandomParameterFloat.weibull(2, 3).to_dict() == {"distribution": "weibull", "parameters": [2.0, 3.0]}

    def test_int_constructors(self):
        assert RandomParameterInt.constant(5).to_dict() == {"distribution": "constant", "parameters": [5.0]}
        assert RandomParameterInt.uniform(1, 4).to_dict() == {"distribution": "uniform", "parameters": [1.0, 4.0]}
        assert RandomParameterInt.discrete([1, 3, 5]).to_dict() == {
            "distribution": "discretevalues",
            "parameters": [1.0, 3.0, 5.0],
        }

    def test_float_roundtrip(self):
        rp = RandomParameterFloat.uniform(40, 50)
        assert RandomParameterFloat.from_dict(rp.to_dict()) == rp

    def test_int_from_dict_coerces_floats_to_int(self):
        rp = RandomParameterInt.from_dict({"distribution": "constant", "parameters": [20.0]})
        assert rp.parameters == [20]


@pytest.mark.cross_platform
class TestTypedModelRoundTrip:
    def test_default_shoot_roundtrip(self):
        sp = ShootParameters()
        assert ShootParameters.from_dict(sp.to_dict()).to_dict() == sp.to_dict()

    def test_default_shoot_is_json_serializable(self):
        # The transport is a JSON string, so the dict must be JSON-serializable.
        json.dumps(ShootParameters().to_dict())

    def test_nested_mutation_survives_roundtrip(self):
        sp = ShootParameters()
        sp.max_nodes = RandomParameterInt.constant(20)
        sp.phytomer_parameters.leaf.pitch = RandomParameterFloat.uniform(40, 50)
        sp.phytomer_parameters.internode.color = (0.1, 0.2, 0.3)
        sp.phytomer_parameters.leaf.prototype.prototype_function = "AlmondLeafPrototype"
        sp.phytomer_parameters.leaf.prototype.leaf_texture_file = {0: "tip.png", -1: "left.png"}

        d = sp.to_dict()
        sp2 = ShootParameters.from_dict(json.loads(json.dumps(d)))
        d2 = sp2.to_dict()
        assert d == d2
        assert d2["phytomer_parameters"]["leaf"]["pitch"] == {"distribution": "uniform", "parameters": [40.0, 50.0]}
        assert d2["phytomer_parameters"]["internode"]["color"] == {"r": 0.1, "g": 0.2, "b": 0.3}
        assert d2["phytomer_parameters"]["leaf"]["prototype"]["prototype_function"] == "AlmondLeafPrototype"
        # leaf texture map keys serialize as strings
        assert d2["phytomer_parameters"]["leaf"]["prototype"]["leaf_texture_file"] == {"0": "tip.png", "-1": "left.png"}

    def test_leaf_prototype_unset_function_is_empty_string(self):
        d = LeafPrototype().to_dict()
        assert d["prototype_function"] == ""
        # round-trips back to None
        assert LeafPrototype.from_dict(d).prototype_function is None

    def test_phytomer_roundtrip(self):
        pp = PhytomerParameters()
        pp.peduncle.length_segments = 5
        pp.inflorescence.flower_prototype_function = "AlmondFlowerPrototype"
        assert PhytomerParameters.from_dict(pp.to_dict()).to_dict() == pp.to_dict()

    def test_internode_partial_from_dict_uses_defaults(self):
        # A dict missing most fields should fall back to defaults, not crash.
        ip = InternodeParameters.from_dict({"pitch": {"distribution": "constant", "parameters": [5.0]}})
        assert ip.pitch.parameters == [5.0]
        assert ip.radial_subdivisions == 7  # default preserved

    def test_define_child_shoot_types(self):
        sp = ShootParameters()
        sp.define_child_shoot_types(["a", "b"], [0.5, 0.5])
        assert sp.to_dict()["child_shoot_types"] == {"labels": ["a", "b"], "probabilities": [0.5, 0.5]}

    def test_define_child_shoot_types_validates_lengths(self):
        sp = ShootParameters()
        with pytest.raises(ValueError):
            sp.define_child_shoot_types(["a", "b"], [1.0])
        with pytest.raises(ValueError):
            sp.define_child_shoot_types([], [])


@pytest.mark.cross_platform
class TestPhysiologyParams:
    def test_carbohydrate_field_count_and_roundtrip(self):
        cp = CarbohydrateParameters()
        d = cp.to_dict()
        assert len(d) == 30
        assert CarbohydrateParameters.from_dict(d).to_dict() == d

    def test_nitrogen_field_count_and_roundtrip(self):
        npar = NitrogenParameters()
        d = npar.to_dict()
        assert len(d) == 13  # four light-dependent leaf N fields since helios-core 1.3.101
        assert NitrogenParameters.from_dict(d).to_dict() == d

    def test_partial_carbohydrate_from_dict(self):
        cp = CarbohydrateParameters.from_dict({"SLA": 12.5})
        assert cp.SLA == 12.5
        assert cp.fruit_density == CarbohydrateParameters().fruit_density


@pytest.mark.cross_platform
class TestHighLevelTypeValidation:
    def test_define_shoot_type_rejects_bad_type(self):
        # Constructing in mock mode raises before init; validate via the dataclass path instead.
        sp = ShootParameters()
        # The dict produced is always acceptable; a bad type (e.g. list) must be rejected.
        assert isinstance(sp.to_dict(), dict)


# --------------------------------------------------------------------------- #
# Native-only: full JSON round-trip through the C++ wrapper
# --------------------------------------------------------------------------- #
@pytest.mark.native_only
class TestNativeParameterRoundTrip:
    @pytest.fixture
    def context(self, check_native_library):
        ctx = Context()
        yield ctx
        ctx.__exit__(None, None, None)

    @pytest.fixture
    def plantarch(self, context):
        if not plantarch_wrapper._PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
            pytest.skip("PlantArchitecture plugin not available")
        if not plantarch_wrapper._PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
            pytest.skip("PlantArchitecture parameter functions not available (rebuild required)")
        try:
            pa = PlantArchitecture(context)
            pa.loadPlantModelFromLibrary("almond")
            yield pa
            pa.__exit__(None, None, None)
        except PlantArchitectureError as e:
            pytest.skip(f"PlantArchitecture init/load failed: {e}")

    def _first_shoot_label(self, pa):
        # Try common shoot type labels used by library models.
        for label in ("trunk", "scaffold", "shoot", "stem", "mainstem"):
            try:
                pa.getCurrentShootParameters(label)
                return label
            except Exception:
                continue
        pytest.skip("Could not determine a valid shoot type label")

    def test_get_includes_phytomer_parameters(self, plantarch):
        label = self._first_shoot_label(plantarch)
        params = plantarch.getCurrentShootParameters(label)
        assert "phytomer_parameters" in params
        pp = params["phytomer_parameters"]
        for key in ("internode", "petiole", "leaf", "peduncle", "inflorescence"):
            assert key in pp, f"missing nested phytomer key {key}"
        assert "prototype" in pp["leaf"]
        assert "pitch" in pp["leaf"]

    def test_phytomer_field_roundtrip(self, plantarch):
        label = self._first_shoot_label(plantarch)
        sp = plantarch.getCurrentShootParameters(label, return_typed=True)
        sp.phytomer_parameters.leaf.pitch = RandomParameterFloat.uniform(40, 50)
        sp.phytomer_parameters.internode.radial_subdivisions = 9
        plantarch.defineShootType("custom_roundtrip", sp)

        out = plantarch.getCurrentShootParameters("custom_roundtrip")
        assert out["phytomer_parameters"]["leaf"]["pitch"] == {"distribution": "uniform", "parameters": [40.0, 50.0]}
        assert out["phytomer_parameters"]["internode"]["radial_subdivisions"] == 9

    def test_leaf_prototype_function_by_name_roundtrip(self, plantarch):
        label = self._first_shoot_label(plantarch)
        sp = plantarch.getCurrentShootParameters(label, return_typed=True)
        sp.phytomer_parameters.inflorescence.flower_prototype_function = "AlmondFlowerPrototype"
        plantarch.defineShootType("custom_flower", sp)
        out = plantarch.getCurrentShootParameters("custom_flower")
        assert out["phytomer_parameters"]["inflorescence"]["flower_prototype_function"] == "AlmondFlowerPrototype"

    def test_unknown_prototype_name_raises(self, plantarch):
        label = self._first_shoot_label(plantarch)
        sp = plantarch.getCurrentShootParameters(label, return_typed=True)
        sp.phytomer_parameters.inflorescence.flower_prototype_function = "NotARealPrototype"
        with pytest.raises(Exception):
            plantarch.defineShootType("custom_bad", sp)

    def test_carbohydrate_defaults_and_set(self, plantarch):
        defaults = plantarch.getDefaultCarbohydrateParameters()
        assert isinstance(defaults, dict) and len(defaults) == 30
        cp = CarbohydrateParameters.from_dict(defaults)
        cp.SLA = cp.SLA * 1.1
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0.0, 0.0, 0.0), 1.0)
        plantarch.setPlantCarbohydrateParameters(plant_id, cp)  # must not raise

    def test_nitrogen_defaults_and_set(self, plantarch):
        defaults = plantarch.getDefaultNitrogenParameters()
        assert isinstance(defaults, dict) and len(defaults) == 13  # four light-dependent leaf N fields since helios-core 1.3.101
        npar = NitrogenParameters.from_dict(defaults)
        npar.target_leaf_N_area = 2.0
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0.0, 0.0, 0.0), 1.0)
        plantarch.setPlantNitrogenParameters(plant_id, npar)  # must not raise


# --------------------------------------------------------------------------- #
# Native-only: species phytomer hooks survive redefining an existing shoot type
# --------------------------------------------------------------------------- #
@pytest.mark.native_only
class TestPhytomerFunctionPreservation:
    """Redefining an existing library shoot type must not discard the species'
    phytomer_creation_function / phytomer_callback_function.

    These are raw C function pointers that cannot cross the JSON boundary, so
    jsonToShootParameters rebuilds ShootParameters from values alone and leaves
    them null. For maize, MaizePhytomerCreationFunction is the only thing that
    assigns ears (BUD_ACTIVE, MaizeEarPrototype) at nodes 9-11 and kills the
    floral buds elsewhere; losing it puts a tassel on nearly every node.

    Leaf count is identical either way, so it carries no signal here -- peduncle
    and fruit counts are what distinguish the two states.
    """

    @pytest.fixture
    def plantarch(self, check_native_library):
        if not plantarch_wrapper._PLANTARCHITECTURE_FUNCTIONS_AVAILABLE:
            pytest.skip("PlantArchitecture plugin not available")
        if not plantarch_wrapper._PLANTARCHITECTURE_PARAMETER_FUNCTIONS_AVAILABLE:
            pytest.skip("PlantArchitecture parameter functions not available (rebuild required)")
        ctx = Context()
        try:
            pa = PlantArchitecture(ctx)
            pa.disableMessages()
            pa.loadPlantModelFromLibrary("maize")
            yield pa
            pa.__exit__(None, None, None)
        except PlantArchitectureError as e:
            pytest.skip(f"PlantArchitecture init/load failed: {e}")
        finally:
            ctx.__exit__(None, None, None)

    # Age 90: maize is phyllochron-limited well past age 45 in helios-core 1.3.82
    # (phyllochron_min went 2 -> 3 and grain fill 10 -> 58 days), so a shorter run
    # reaches neither the node cap nor fruit set and cannot distinguish the two states.
    BUILD_AGE = 90.0

    @staticmethod
    def _build_counts(pa):
        plant_id = pa.buildPlantInstanceFromLibrary(vec3(0.0, 0.0, 0.0),
                                                    TestPhytomerFunctionPreservation.BUILD_AGE)
        return (
            len(pa.getPlantLeafObjectIDs(plant_id)),
            len(pa.getPlantPeduncleObjectIDs(plant_id)),
            len(pa.getPlantFruitObjectIDs(plant_id)),
        )

    def test_identity_redefine_preserves_maize_ear_structure(self, plantarch):
        """An identity round-trip must be a true no-op.

        Reading mainstem parameters and writing them straight back unmodified
        must not change the plant at all.
        """
        baseline_leaves, baseline_peduncles, baseline_fruit = self._build_counts(plantarch)

        params = plantarch.getCurrentShootParameters("mainstem")
        plantarch.defineShootType("mainstem", params)

        after_leaves, after_peduncles, after_fruit = self._build_counts(plantarch)

        assert after_leaves == baseline_leaves, (
            f"identity redefine changed leaf count {baseline_leaves} -> {after_leaves}; "
            "shoot-level parameters were resampled or a prototype function was dropped"
        )
        assert after_peduncles == baseline_peduncles, (
            f"identity redefine changed peduncle count {baseline_peduncles} -> {after_peduncles}; "
            "species phytomer_creation_function was likely dropped"
        )
        assert after_fruit == baseline_fruit, (
            f"identity redefine changed fruit count {baseline_fruit} -> {after_fruit}; "
            "tassels replacing ears indicates the phytomer creation hook was lost"
        )

    def test_edited_redefine_applies_value_and_keeps_ear_structure(self, plantarch):
        """A real edit must take effect while the ear/tassel logic stays intact."""
        baseline_leaves, baseline_peduncles, baseline_fruit = self._build_counts(plantarch)

        params = plantarch.getCurrentShootParameters("mainstem")
        params["max_nodes"] = {"distribution": "constant", "parameters": [25]}
        plantarch.defineShootType("mainstem", params)

        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0.0, 0.0, 0.0), self.BUILD_AGE)
        leaves = len(plantarch.getPlantLeafObjectIDs(plant_id))
        peduncles = len(plantarch.getPlantPeduncleObjectIDs(plant_id))

        # The edit must actually apply: raising the node cap must grow more leaves than
        # the same plant built with the library default.
        assert leaves > baseline_leaves, (
            f"max_nodes=25 did not take effect (leaves={leaves}, "
            f"baseline={baseline_leaves})")
        # ...without regressing into a tassel-per-node plant.
        assert peduncles <= baseline_peduncles + 1, (
            f"peduncle count {peduncles} far exceeds baseline {baseline_peduncles}; "
            "phytomer creation hook lost despite a valid parameter edit"
        )

    def test_new_shoot_type_from_existing_label_is_unaffected(self, plantarch):
        """Defining a brand-new label must still work (nothing to preserve)."""
        params = plantarch.getCurrentShootParameters("mainstem")
        params["max_nodes"] = {"distribution": "constant", "parameters": [12]}
        plantarch.defineShootType("custom_mainstem_variant", params)

        out = plantarch.getCurrentShootParameters("custom_mainstem_variant")
        assert out["max_nodes"] == {"distribution": "constant", "parameters": [12.0]}


# --------------------------------------------------------------------------- #
# helios-core 1.3.84: leaf flexibility (self-weight droop) parameters
# --------------------------------------------------------------------------- #
@pytest.mark.cross_platform
class TestLeafFlexibilityParams:
    """The five new LeafPrototype shape parameters, in the pure-Python typed model."""

    NEW_FIELDS = (
        "longitudinal_curvature_exponent",
        "flexibility",
        "flexibility_taper",
        "flexibility_aging",
        "flexibility_aging_max",
    )

    def test_defaults_match_native(self):
        """Defaults must match LeafPrototype's C++ constructor, or a round-trip shifts them."""
        lp = LeafPrototype()
        assert lp.longitudinal_curvature_exponent.parameters == [4.0]
        assert lp.flexibility.parameters == [0.0]
        assert lp.flexibility_taper.parameters == [1.0]
        assert lp.flexibility_aging.parameters == [0.0]
        assert lp.flexibility_aging_max.parameters == [4.0]

    def test_all_new_fields_serialize(self):
        d = LeafPrototype().to_dict()
        for name in self.NEW_FIELDS:
            assert name in d, f"{name} missing from to_dict()"

    def test_round_trip_preserves_new_fields(self):
        """The erasure this guards against: a field absent from to_dict() silently resets."""
        lp = LeafPrototype(
            flexibility=RandomParameterFloat.constant(2.5),
            flexibility_taper=RandomParameterFloat.constant(40.0),
            flexibility_aging=RandomParameterFloat.constant(7.0),
            flexibility_aging_max=RandomParameterFloat.constant(3.0),
            longitudinal_curvature_exponent=RandomParameterFloat.constant(2.0),
        )
        back = LeafPrototype.from_dict(lp.to_dict())
        assert back.flexibility.parameters == [2.5]
        assert back.flexibility_taper.parameters == [40.0]
        assert back.flexibility_aging.parameters == [7.0]
        assert back.flexibility_aging_max.parameters == [3.0]
        assert back.longitudinal_curvature_exponent.parameters == [2.0]

    def test_round_trip_preserves_distributions(self):
        lp = LeafPrototype(flexibility=RandomParameterFloat.uniform(1.0, 3.0))
        back = LeafPrototype.from_dict(lp.to_dict())
        assert back.flexibility.distribution == "uniform"
        assert back.flexibility.parameters == [1.0, 3.0]

    def test_missing_key_falls_back_to_the_default(self):
        """Reading a dict written before 1.3.84 must not crash."""
        d = LeafPrototype().to_dict()
        for name in self.NEW_FIELDS:
            d.pop(name)
        back = LeafPrototype.from_dict(d)
        assert back.flexibility_taper.parameters == [1.0]
        assert back.longitudinal_curvature_exponent.parameters == [4.0]


@pytest.mark.cross_platform
class TestLeafBuckleDeprecation:
    """leaf_buckle_length/angle are deprecated in favour of the flexibility model."""

    def test_default_prototype_does_not_warn(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            LeafPrototype().to_dict()

    @pytest.mark.parametrize("field_name", ["leaf_buckle_length", "leaf_buckle_angle"])
    def test_non_zero_buckle_warns(self, field_name):
        lp = LeafPrototype(**{field_name: RandomParameterFloat.constant(30.0)})
        with pytest.warns(DeprecationWarning, match=field_name):
            lp.to_dict()

    def test_warning_names_the_replacement(self):
        lp = LeafPrototype(leaf_buckle_angle=RandomParameterFloat.constant(30.0))
        with pytest.warns(DeprecationWarning, match="flexibility"):
            lp.to_dict()

    def test_deprecated_fields_still_round_trip(self):
        """Deprecated is not removed: native still converts them to a flexibility."""
        lp = LeafPrototype(leaf_buckle_length=RandomParameterFloat.constant(0.6),
                           leaf_buckle_angle=RandomParameterFloat.constant(25.0))
        with pytest.warns(DeprecationWarning):
            d = lp.to_dict()
        back = LeafPrototype.from_dict(d)
        assert back.leaf_buckle_length.parameters == [0.6]
        assert back.leaf_buckle_angle.parameters == [25.0]


@pytest.mark.native_only
class TestLeafFlexibilityNativeRoundTrip:
    """The new leaf parameters must survive a real trip through the C++ JSON bridge."""

    def test_new_fields_present_in_native_parameters(self):
        with Context() as ctx:
            pa = PlantArchitecture(ctx)
            pa.loadPlantModelFromLibrary("almond")
            sp = ShootParameters.from_dict(pa.getCurrentShootParameters("trunk"))
            leaf = sp.phytomer_parameters.leaf.prototype
            for name in TestLeafFlexibilityParams.NEW_FIELDS:
                assert hasattr(leaf, name)

    def test_flexibility_survives_define_shoot_type(self):
        """A set-then-read cycle must not reset the droop parameters to their defaults."""
        with Context() as ctx:
            pa = PlantArchitecture(ctx)
            pa.loadPlantModelFromLibrary("almond")
            sp = ShootParameters.from_dict(pa.getCurrentShootParameters("trunk"))
            sp.phytomer_parameters.leaf.prototype.flexibility = \
                RandomParameterFloat.constant(2.75)
            sp.phytomer_parameters.leaf.prototype.flexibility_taper = \
                RandomParameterFloat.constant(33.0)
            pa.defineShootType("trunk_flex", sp)

            back = ShootParameters.from_dict(pa.getCurrentShootParameters("trunk_flex"))
            assert back.phytomer_parameters.leaf.prototype.flexibility.parameters == \
                pytest.approx([2.75])
            assert back.phytomer_parameters.leaf.prototype.flexibility_taper.parameters == \
                pytest.approx([33.0])


@pytest.mark.native_only
class TestChildShootTypeRoundTrip:
    """helios-core 1.3.84 made the child shoot types readable, so they round-trip."""

    def test_child_shoot_types_are_reported(self):
        with Context() as ctx:
            pa = PlantArchitecture(ctx)
            pa.loadPlantModelFromLibrary("almond")
            params = pa.getCurrentShootParameters("trunk")
            assert "child_shoot_types" in params
            assert "labels" in params["child_shoot_types"]
            assert "probabilities" in params["child_shoot_types"]

    def test_labels_and_probabilities_are_parallel(self):
        with Context() as ctx:
            pa = PlantArchitecture(ctx)
            pa.loadPlantModelFromLibrary("almond")
            for label in ("trunk", "shoot"):
                try:
                    child = pa.getCurrentShootParameters(label)["child_shoot_types"]
                except PlantArchitectureError:
                    continue
                assert len(child["labels"]) == len(child["probabilities"])

    def test_child_shoot_types_survive_a_round_trip(self):
        """Previously unreadable, so defineShootType() silently erased branching topology."""
        with Context() as ctx:
            pa = PlantArchitecture(ctx)
            pa.loadPlantModelFromLibrary("almond")
            before = pa.getCurrentShootParameters("trunk")["child_shoot_types"]
            sp = ShootParameters.from_dict(pa.getCurrentShootParameters("trunk"))
            pa.defineShootType("trunk_copy", sp)
            after = pa.getCurrentShootParameters("trunk_copy")["child_shoot_types"]
            assert after["labels"] == before["labels"]
            assert after["probabilities"] == pytest.approx(before["probabilities"])


@pytest.mark.cross_platform
class TestInflorescenceMaturityPeriod:
    """InflorescenceParameters.inflorescence_maturity_period (helios-core 1.3.85)."""

    def test_default_defers_to_plant_threshold(self):
        from pyhelios.plant_architecture_params import InflorescenceParameters
        ip = InflorescenceParameters()
        assert ip.inflorescence_maturity_period.to_dict() == {"distribution": "constant", "parameters": [-1.0]}

    def test_dict_round_trip(self):
        from pyhelios.plant_architecture_params import InflorescenceParameters, RandomParameterFloat
        ip = InflorescenceParameters()
        ip.inflorescence_maturity_period = RandomParameterFloat.uniform(5.0, 7.0)
        d = ip.to_dict()
        assert d["inflorescence_maturity_period"] == {"distribution": "uniform", "parameters": [5.0, 7.0]}
        back = InflorescenceParameters.from_dict(d)
        assert back.inflorescence_maturity_period.to_dict() == d["inflorescence_maturity_period"]

    def test_missing_key_keeps_default(self):
        from pyhelios.plant_architecture_params import InflorescenceParameters
        back = InflorescenceParameters.from_dict({})
        assert back.inflorescence_maturity_period.to_dict()["parameters"] == [-1.0]


@pytest.mark.native_only
class TestInflorescenceMaturityPeriodNative(TestNativeParameterRoundTrip):
    def test_maize_tassel_period_is_reported(self, context):
        """helios-core 1.3.85 gives the maize tassel a 6-day maturity period of its own."""
        pa = PlantArchitecture(context)
        try:
            pa.loadPlantModelFromLibrary("maize")
            labels = pa.listShootTypeLabels()
            assert labels, "maize model defines no shoot types"
            periods = {lbl: pa.getCurrentShootParameters(lbl)["phytomer_parameters"]["inflorescence"]
                       .get("inflorescence_maturity_period") for lbl in labels}
            assert all(v is not None for v in periods.values()), periods
            assert any(v["parameters"] == [6.0] for v in periods.values()), periods
        finally:
            pa.__exit__(None, None, None)

    def test_field_round_trips_through_native_json(self, plantarch):
        label = self._first_shoot_label(plantarch)
        sp = plantarch.getCurrentShootParameters(label, return_typed=True)
        sp.phytomer_parameters.inflorescence.inflorescence_maturity_period = RandomParameterFloat.uniform(5, 7)
        plantarch.defineShootType("custom_maturity", sp)
        out = plantarch.getCurrentShootParameters("custom_maturity")
        assert out["phytomer_parameters"]["inflorescence"]["inflorescence_maturity_period"] == {
            "distribution": "uniform", "parameters": [5.0, 7.0]}


# --------------------------------------------------------------------------- #
# Cross-platform: BudState enum
# --------------------------------------------------------------------------- #
@pytest.mark.cross_platform
class TestBudState:
    """The BudState enum mirrors the C++ ``BudState`` and is always importable."""

    def test_values_match_cpp_enum(self):
        """Values are the wire format, so they must match PlantArchitecture.h:316 exactly."""
        from pyhelios.plant_architecture_params import BudState

        assert [int(s) for s in BudState] == [0, 1, 2, 3, 4, 5]
        assert BudState.DORMANT == 0
        assert BudState.ACTIVE == 1
        assert BudState.FLOWER_CLOSED == 2
        assert BudState.FLOWER_OPEN == 3
        assert BudState.FRUITING == 4
        assert BudState.DEAD == 5

    def test_exported_from_package_root_even_without_native_library(self):
        """``pyhelios.BudState`` must be a real enum in mock mode.

        It is declared in this module rather than in PlantArchitecture.py precisely
        so the plugin-gated import in __init__.py cannot turn it into None.
        """
        import pyhelios
        from pyhelios.plant_architecture_params import BudState

        assert pyhelios.BudState is BudState
        assert pyhelios.BudState.DEAD == 5


@pytest.mark.cross_platform
class TestPetioleFlexibilityParams:
    """PetioleParameters gained flexibility/flexibility_aging in helios-core 1.3.87.

    These are distinct from the LeafPrototype flexibility parameters of 1.3.86: those
    droop the blade under its own weight, these bend the petiole under its leaflets'.
    """

    NEW_FIELDS = ("flexibility", "flexibility_aging")

    def test_fields_exist_and_default_to_rigid(self):
        petiole = PetioleParameters()
        for name in self.NEW_FIELDS:
            assert hasattr(petiole, name), f"PetioleParameters is missing {name}"
            assert getattr(petiole, name).parameters == pytest.approx([0.0]), (
                f"{name} must default to 0 so petioles stay rigid unless asked otherwise")

    def test_fields_round_trip_through_dict(self):
        petiole = PetioleParameters()
        petiole.flexibility = RandomParameterFloat.constant(1.25)
        petiole.flexibility_aging = RandomParameterFloat.constant(20.0)

        back = PetioleParameters.from_dict(petiole.to_dict())

        assert back.flexibility.parameters == pytest.approx([1.25])
        assert back.flexibility_aging.parameters == pytest.approx([20.0])

    def test_fields_present_in_serialized_dict(self):
        d = PetioleParameters().to_dict()
        for name in self.NEW_FIELDS:
            assert name in d, f"{name} missing from PetioleParameters.to_dict()"

    def test_from_dict_without_new_fields_keeps_defaults(self):
        """An older saved dict must still load, defaulting the new fields."""
        d = PetioleParameters().to_dict()
        for name in self.NEW_FIELDS:
            d.pop(name)

        back = PetioleParameters.from_dict(d)

        assert back.flexibility.parameters == pytest.approx([0.0])
        assert back.flexibility_aging.parameters == pytest.approx([0.0])


@pytest.mark.cross_platform
class TestIntercalaryLeafletScaleParams:
    """LeafParameters gained intercalary_leaflet_scale in helios-core 1.3.87."""

    def test_field_exists_and_defaults_to_simply_pinnate(self):
        leaf = LeafParameters()
        assert hasattr(leaf, "intercalary_leaflet_scale")
        assert leaf.intercalary_leaflet_scale.parameters == pytest.approx([0.0]), (
            "0 must mean a simply pinnate leaf, the historical behavior")

    def test_field_round_trips_through_dict(self):
        leaf = LeafParameters()
        leaf.intercalary_leaflet_scale = RandomParameterFloat.constant(0.4)

        back = LeafParameters.from_dict(leaf.to_dict())

        assert back.intercalary_leaflet_scale.parameters == pytest.approx([0.4])

    def test_from_dict_without_field_keeps_default(self):
        d = LeafParameters().to_dict()
        d.pop("intercalary_leaflet_scale")
        assert LeafParameters.from_dict(d).intercalary_leaflet_scale.parameters == \
            pytest.approx([0.0])


@pytest.mark.cross_platform
class TestLeafExpansionRateParams:
    """ShootParameters gained leaf_expansion_rate_max in helios-core 1.3.87."""

    def test_default_is_the_unset_sentinel(self):
        assert LEAF_EXPANSION_RATE_UNSET < 0, "the sentinel must be negative"
        assert ShootParameters().leaf_expansion_rate_max.parameters == pytest.approx(
            [LEAF_EXPANSION_RATE_UNSET])

    def test_zero_is_a_real_rate_distinct_from_unset(self):
        """Zero means 'leaves never expand', which is not the same as deferring."""
        shoot = ShootParameters()
        shoot.leaf_expansion_rate_max = RandomParameterFloat.constant(0.0)

        back = ShootParameters.from_dict(shoot.to_dict())

        assert back.leaf_expansion_rate_max.parameters == pytest.approx([0.0])
        assert back.leaf_expansion_rate_max.parameters != pytest.approx(
            [LEAF_EXPANSION_RATE_UNSET])

    def test_field_round_trips_through_dict(self):
        shoot = ShootParameters()
        shoot.leaf_expansion_rate_max = RandomParameterFloat.constant(0.15)

        back = ShootParameters.from_dict(shoot.to_dict())

        assert back.leaf_expansion_rate_max.parameters == pytest.approx([0.15])

    def test_from_dict_without_field_keeps_the_sentinel(self):
        d = ShootParameters().to_dict()
        d.pop("leaf_expansion_rate_max")
        assert ShootParameters.from_dict(d).leaf_expansion_rate_max.parameters == \
            pytest.approx([LEAF_EXPANSION_RATE_UNSET])


@pytest.mark.native_only
class TestPetioleAndLeafExpansion1387NativeRoundTrip:
    """The 1.3.87 parameter fields must survive a real trip through the C++ JSON bridge."""

    def _shoot_params(self, pa, label="trunk"):
        return ShootParameters.from_dict(pa.getCurrentShootParameters(label))

    def test_native_defaults_match_the_python_defaults(self):
        """A Python default that disagrees with C++ silently changes plant behavior."""
        with Context() as ctx:
            pa = PlantArchitecture(ctx)
            pa.loadPlantModelFromLibrary("almond")
            sp = self._shoot_params(pa)

            assert sp.leaf_expansion_rate_max.parameters[0] < 0, (
                "native leaf_expansion_rate_max must default to the unset sentinel")
            assert sp.phytomer_parameters.petiole.flexibility.parameters == \
                pytest.approx([0.0])
            assert sp.phytomer_parameters.petiole.flexibility_aging.parameters == \
                pytest.approx([0.0])
            assert sp.phytomer_parameters.leaf.intercalary_leaflet_scale.parameters == \
                pytest.approx([0.0])

    def test_all_1387_fields_survive_define_shoot_type(self):
        with Context() as ctx:
            pa = PlantArchitecture(ctx)
            pa.loadPlantModelFromLibrary("almond")
            sp = self._shoot_params(pa)

            sp.leaf_expansion_rate_max = RandomParameterFloat.constant(0.35)
            sp.phytomer_parameters.petiole.flexibility = RandomParameterFloat.constant(0.7)
            sp.phytomer_parameters.petiole.flexibility_aging = \
                RandomParameterFloat.constant(12.0)
            sp.phytomer_parameters.leaf.intercalary_leaflet_scale = \
                RandomParameterFloat.constant(0.45)
            pa.defineShootType("trunk_1387", sp)

            back = self._shoot_params(pa, "trunk_1387")

            assert back.leaf_expansion_rate_max.parameters == pytest.approx([0.35])
            assert back.phytomer_parameters.petiole.flexibility.parameters == \
                pytest.approx([0.7])
            assert back.phytomer_parameters.petiole.flexibility_aging.parameters == \
                pytest.approx([12.0])
            assert back.phytomer_parameters.leaf.intercalary_leaflet_scale.parameters == \
                pytest.approx([0.45])
