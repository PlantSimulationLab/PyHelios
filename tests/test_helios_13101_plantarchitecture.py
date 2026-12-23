"""
Tests for the helios-core 1.3.101 PlantArchitecture changes that reach the Python API.

Pedicel joints (PlantJointType.PEDICEL, PlantJointID.flower_index) and the pedicel joint named by the flower and
fruit links of getPlantArticulation(); peduncle prescription (setPeduncleTipPosition, setPeduncleNodePositions,
setPeduncleFlowerGeometry, setPeduncleFlowerCount); leaf sweep (LeafPrototype.sweep_curvature,
LeafShapeValues.sweep_curvature, setPetioleLeafSweep); pruneSelfIntersectingShoots; and light-dependent leaf
nitrogen (the new NitrogenParameters fields and accumulateLeafPAR).
"""

import math

import numpy as np
import pytest

from pyhelios import Context
from pyhelios.plugins.registry import get_plugin_registry
from pyhelios.types import vec3


def _require_plantarchitecture():
    if not get_plugin_registry().is_plugin_available("plantarchitecture"):
        pytest.skip("plantarchitecture plugin not available")


def _vertices(ctx, uuids):
    return np.array([[c for v in ctx.getPrimitiveVertices(u) for c in (v.x, v.y, v.z)] for u in uuids], dtype=object)


def _object_vertices(ctx, obj_id):
    return np.concatenate([np.array([[v.x, v.y, v.z] for v in ctx.getPrimitiveVertices(u)]).ravel()
                           for u in ctx.getObjectPrimitiveUUIDs(obj_id)])


@pytest.fixture
def flowering_bean():
    """Library bean at 60 days: past flowering (40 d), so it has peduncles with several flowers each."""
    _require_plantarchitecture()
    from pyhelios import PlantArchitecture
    with Context() as ctx, PlantArchitecture(ctx) as pa:
        ctx.seedRandomGenerator(13)
        pa.disableMessages()
        pa.loadPlantModelFromLibrary("bean")
        plant_id = pa.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 60.0)
        assert pa.getPlantFlowerObjectIDs(plant_id) or pa.getPlantFruitObjectIDs(plant_id), \
            "bean at 60 d has no flowers or fruit; the floral joint assertions would be vacuous"
        yield ctx, pa, plant_id


@pytest.fixture
def bendable_bean():
    """Library bean at 60 days with three-segment peduncles: the library bean's single-segment peduncles cannot bend."""
    _require_plantarchitecture()
    from pyhelios import PlantArchitecture
    with Context() as ctx, PlantArchitecture(ctx) as pa:
        ctx.seedRandomGenerator(13)
        pa.disableMessages()
        pa.loadPlantModelFromLibrary("bean")
        for label in pa.listShootTypeLabels():
            params = pa.getCurrentShootParameters(label, return_typed=True)
            params.phytomer_parameters.peduncle.length_segments = 3
            pa.defineShootType(label, params)
        plant_id = pa.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 60.0)
        yield ctx, pa, plant_id


def _joints_of_type(pa, plant_id, joint_type):
    return [j for j in pa.getPlantJoints(plant_id) if j.type == joint_type]


# =========================================================================== #
# Pure-Python checks (mock mode safe)
# =========================================================================== #
@pytest.mark.cross_platform
class TestPurePython13101:

    def test_pedicel_joint_type_matches_native_enum(self):
        from pyhelios.PlantArchitecture import PlantJointType
        assert PlantJointType.PEDICEL == 5
        assert [t.value for t in PlantJointType] == [0, 1, 2, 3, 4, 5]

    def test_joint_id_carries_flower_index(self):
        from pyhelios.PlantArchitecture import PlantJointID, PlantJointType
        j = PlantJointID(PlantJointType.PEDICEL, 3, 4, 1, 2, 7)
        assert j._to_list() == [5, 3, 4, 1, 2, 7]
        assert PlantJointID._from_list([5, 3, 4, 1, 2, 7]) == j
        assert PlantJointID(PlantJointType.PEDUNCLE, 3, 4, 1, 2).flower_index == 0
        assert PlantJointID(PlantJointType.PEDICEL, 3, 4, 1, 2, 0) != j

    def test_joint_id_validation_checks_flower_index(self):
        from pyhelios import PlantArchitecture
        from pyhelios.PlantArchitecture import PlantJointID, PlantJointType
        with pytest.raises(ValueError, match="flower_index"):
            PlantArchitecture._validateJointID(PlantJointID(PlantJointType.PEDICEL, 1, 0, 0, 0, -1))

    def test_wrapper_marshals_six_uint_joint_ids(self):
        from pyhelios.wrappers import UPlantArchitectureWrapper as w
        assert w.JOINT_ID_SIZE == 6
        assert w.ARTICULATION_LINK_INTS == 11
        with pytest.raises(ValueError, match="6 values"):
            w._joint_array([4, 1, 2, 3, 4])

    @pytest.mark.parametrize("layout", [None, (5, 12), (6, 12)])
    def test_stale_library_layout_is_refused(self, monkeypatch, layout):
        """A library built with 5-uint joint IDs or 12-float leaf shapes would shift every joint or drop the sweep silently."""
        from pyhelios.wrappers import UPlantArchitectureWrapper as w
        monkeypatch.setattr(w, "_NATIVE_MARSHAL_LAYOUT", layout)
        monkeypatch.setattr(w, "_NATIVE_MARSHAL_LAYOUT_READ", True)
        monkeypatch.setattr(w, "_PLANTARCHITECTURE_FUNCTIONS_AVAILABLE", True)
        monkeypatch.setattr(w, "_PLANTARCHITECTURE_1396_AVAILABLE", True)
        monkeypatch.setattr(w, "_PLANTARCHITECTURE_1398_AVAILABLE", True)
        with pytest.raises(NotImplementedError, match="build_helios --clean"):
            w._joint_array([5, 1, 2, 3, 4, 6])
        with pytest.raises(NotImplementedError, match="build_helios --clean"):
            w.getPlantJoints(None, 0)
        with pytest.raises(NotImplementedError, match="build_helios --clean"):
            w.getLeafShape(None, 0, 0, 0, 0, 0)
        with pytest.raises(NotImplementedError, match="build_helios --clean"):
            w.reshapeLeaf(None, 0, 0, 0, 0, 0, [0.0] * 13, [1, 2])

    def test_leaf_shape_values_round_trip_sweep(self):
        from pyhelios.plant_architecture_params import LeafShapeValues
        shape = LeafShapeValues(sweep_curvature=0.4, roll_fraction=0.2, lattice_offset=(0.1, 0.2, 0.3))
        values, subdivisions = shape.to_flat()
        assert len(values) == 13
        assert values[12] == pytest.approx(0.4)
        assert values[9:12] == pytest.approx([0.1, 0.2, 0.3])
        back = LeafShapeValues.from_flat(values, subdivisions)
        assert back.sweep_curvature == pytest.approx(0.4)
        assert back.lattice_offset == pytest.approx((0.1, 0.2, 0.3))

    def test_leaf_prototype_round_trips_sweep_curvature(self):
        from pyhelios.plant_architecture_params import LeafPrototype, RandomParameterFloat
        proto = LeafPrototype(sweep_curvature=RandomParameterFloat.constant(0.3))
        d = proto.to_dict()
        assert "sweep_curvature" in d
        assert LeafPrototype.from_dict(d).sweep_curvature.to_dict() == proto.sweep_curvature.to_dict()

    def test_nitrogen_parameters_have_light_dependent_fields(self):
        from pyhelios.plant_architecture_params import NitrogenParameters
        n = NitrogenParameters()
        assert n.light_dependent_leaf_N is False
        assert n.leaf_N_light_half_saturation == pytest.approx(6.5)
        assert n.leaf_light_history_time_constant == pytest.approx(5.0)
        assert n.leaf_N_shade_export_rate == pytest.approx(0.1)
        d = NitrogenParameters(light_dependent_leaf_N=True).to_dict()
        assert d["light_dependent_leaf_N"] is True  # a bool, not 1.0: the native JSON reader needs a bool
        assert NitrogenParameters.from_dict(d).light_dependent_leaf_N is True

    def test_floral_placement_matches_native_enum(self):
        from pyhelios import FloralPlacement
        assert [p.value for p in FloralPlacement] == [0, 1, 2]
        assert FloralPlacement.PRESCRIBED == 2

    def test_floral_organ_functions_validate_arguments_before_native_call(self):
        from pyhelios import PlantArchitecture
        pa = PlantArchitecture.__new__(PlantArchitecture)
        good = (vec3(0, 0, 0), vec3(1, 0, 0), vec3(0, 0, 1))
        with pytest.raises(ValueError, match="Flower index"):
            pa.pedicelHasJoint(0, 0, 0, 0, 0, -1)
        with pytest.raises(ValueError, match="Bud index"):
            pa.getFloralBudState(0, 0, 0, 0, bud_index=1.5)
        with pytest.raises(ValueError, match="organ_base must be a vec3"):
            pa.moveFloralOrganToFrame(0, 0, 0, 0, 0, 0, (0, 0, 0), good[1], good[2])
        with pytest.raises(ValueError, match="organ_axis must be a finite, non-zero"):
            pa.moveFloralOrganToFrame(0, 0, 0, 0, 0, 0, good[0], vec3(0, 0, 0), good[2])
        with pytest.raises(ValueError, match="organ_normal must be a vec3"):
            pa.moveFloralOrganToFrame(0, 0, 0, 0, 0, 0, organ_base=good[0], organ_axis=good[1], organ_normal=(0, 0, 1))
        with pytest.raises(ValueError, match="scale_change must be positive"):
            pa.moveFloralOrganToFrame(0, 0, 0, 0, 0, 0, *good, scale_change=0.0)
        with pytest.raises(ValueError, match="at least two"):
            pa.replacePeduncleCenterline(0, 0, 0, 0, 0, [vec3(0, 0, 0)], [0.001])
        with pytest.raises(ValueError, match="angle must be finite"):
            pa.recordFloralOrganCollisionTurn(0, 0, 0, 0, 0, 0, vec3(0, 0, 1), float("inf"))
        with pytest.raises(ValueError, match="axis must be a vec3"):
            pa.recordFloralOrganCollisionTurn(0, 0, 0, 0, 0, 0, axis=[0, 0, 1], angle=0.1)

    def test_new_methods_validate_arguments_before_native_call(self):
        from pyhelios import PlantArchitecture
        from pyhelios.types import AxisRotation
        pa = PlantArchitecture.__new__(PlantArchitecture)
        with pytest.raises(ValueError, match="vec3"):
            pa.setPeduncleTipPosition(0, 0, 0, 0, 0, [0.0, 0.0, 1.0])
        with pytest.raises(ValueError, match="vec3"):
            pa.setPeduncleTipPosition(0, 0, 0, 0, 0, tip_position=(0.0, 0.0, 1.0))
        with pytest.raises(ValueError, match="at least two"):
            pa.setPeduncleNodePositions(0, 0, 0, 0, 0, [vec3(0, 0, 0)], [0.001])
        with pytest.raises(ValueError, match="AxisRotation"):
            pa.setPeduncleFlowerGeometry(0, 0, 0, 0, 0, [vec3(0, 0, 0)], [vec3(0, 0, 0)], [1.0])
        with pytest.raises(ValueError, match="same length"):
            pa.setPeduncleFlowerGeometry(0, 0, 0, 0, 0, [vec3(0, 0, 0)], [AxisRotation(0, 0, 0)] * 2, [1.0])
        with pytest.raises(ValueError, match="at least 1"):
            pa.setPeduncleFlowerCount(0, 0, 0, 0, 0, 0)
        with pytest.raises(ValueError, match="finite"):
            pa.setPetioleLeafSweep(0, 0, 0, 0, float("nan"))
        with pytest.raises(ValueError, match="clearance"):
            pa.pruneSelfIntersectingShoots(0, clearance=-0.1)
        with pytest.raises(ValueError, match="duration_hours"):
            pa.accumulateLeafPAR(0.0)


# =========================================================================== #
# Native: pedicel joints
# =========================================================================== #
@pytest.mark.native_only
class TestPedicelJoints:

    def test_flowering_plant_lists_pedicel_joints(self, flowering_bean):
        """Regression: getPlantJoints() raised 'ValueError: 5 is not a valid PlantJointType' on any plant with flowers."""
        from pyhelios.PlantArchitecture import PlantJointType
        _, pa, plant_id = flowering_bean
        joints = pa.getPlantJoints(plant_id)
        pedicels = [j for j in joints if j.type == PlantJointType.PEDICEL]
        assert pedicels
        assert len(set(joints)) == len(joints), "pedicel joints of one bud must differ by flower_index"
        n_organs = len(pa.getPlantFlowerObjectIDs(plant_id)) + len(pa.getPlantFruitObjectIDs(plant_id))
        assert len(pedicels) == n_organs
        peduncles = {(j.shootID, j.node_index, j.petiole_index, j.bud_index)
                     for j in joints if j.type == PlantJointType.PEDUNCLE}
        for j in pedicels:
            assert (j.shootID, j.node_index, j.petiole_index, j.bud_index) in peduncles
        assert any(j.flower_index > 0 for j in pedicels)

    def test_pedicel_pose_turns_one_flower(self, flowering_bean):
        from pyhelios.PlantArchitecture import PlantJointPose, PlantJointType
        ctx, pa, plant_id = flowering_bean
        organs = pa.getPlantFlowerObjectIDs(plant_id) + pa.getPlantFruitObjectIDs(plant_id)
        before = {o: _object_vertices(ctx, o) for o in organs}
        pedicel = [j for j in _joints_of_type(pa, plant_id, PlantJointType.PEDICEL) if j.flower_index > 0][0]
        pa.setPlantJointPose(plant_id, pedicel, PlantJointPose(pitch_degrees=40.0))
        assert pa.getPlantJointPose(plant_id, pedicel).pitch_degrees == pytest.approx(40.0)
        moved = [o for o in organs if not np.allclose(_object_vertices(ctx, o), before[o], atol=1e-6)]
        assert len(moved) == 1
        pa.resetPlantPose(plant_id)
        assert all(np.allclose(_object_vertices(ctx, o), before[o], atol=1e-5) for o in organs)

    def test_batch_poses_with_pedicel_joints(self, flowering_bean):
        from pyhelios.PlantArchitecture import PlantJointPose, PlantJointType
        _, pa, plant_id = flowering_bean
        pedicels = _joints_of_type(pa, plant_id, PlantJointType.PEDICEL)[:3]
        poses = [PlantJointPose(yaw_degrees=10.0 * (i + 1)) for i in range(len(pedicels))]
        pa.setPlantJointPoses(plant_id, dict(zip(pedicels, poses)))
        for j, p in zip(pedicels, poses):
            assert pa.getPlantJointPose(plant_id, j).yaw_degrees == pytest.approx(p.yaw_degrees)

    def test_peduncle_accepts_bend_and_length(self, bendable_bean):
        from pyhelios.PlantArchitecture import PlantJointPose, PlantJointType
        _, pa, plant_id = bendable_bean
        peduncle = _joints_of_type(pa, plant_id, PlantJointType.PEDUNCLE)[0]
        pa.setPlantJointPose(plant_id, peduncle, PlantJointPose(length_scale=1.2, bend_degrees=15.0))
        pose = pa.getPlantJointPose(plant_id, peduncle)
        assert pose.length_scale == pytest.approx(1.2) and pose.bend_degrees == pytest.approx(15.0)
        frame = pa.getPlantJointFrame(plant_id, peduncle)
        pa.setPlantJointLength(plant_id, peduncle, 0.5 * frame.length)
        assert pa.getPlantJointFrame(plant_id, peduncle).length == pytest.approx(0.5 * frame.length, rel=1e-3)

    def test_articulation_flower_links_name_pedicel_joints(self, flowering_bean):
        """Regression: getPlantArticulation() raised on any plant with flowers or fruit."""
        from pyhelios.PlantArchitecture import PlantArticulationLinkType, PlantJointType
        _, pa, plant_id = flowering_bean
        art = pa.getPlantArticulation(plant_id)
        joints = set(pa.getPlantJoints(plant_id))
        assert all(link.joint in joints for link in art.links)
        floral = [l for l in art.links if l.type in (PlantArticulationLinkType.FLOWER, PlantArticulationLinkType.FRUIT)]
        assert floral
        assert all(l.joint.type == PlantJointType.PEDICEL for l in floral)


# =========================================================================== #
# Native: peduncle prescription
# =========================================================================== #
def _bud_args(joint):
    return joint.shootID, joint.node_index, joint.petiole_index, joint.bud_index


@pytest.mark.native_only
class TestPeduncleGeometry:

    def test_set_peduncle_tip_position(self, bendable_bean):
        from pyhelios.PlantArchitecture import PlantJointType
        _, pa, plant_id = bendable_bean
        peduncle = _joints_of_type(pa, plant_id, PlantJointType.PEDUNCLE)[0]
        f = pa.getPlantJointFrame(plant_id, peduncle)
        tip = vec3(f.pivot.x + 0.8 * f.length * f.organ_axis.x, f.pivot.y + 0.8 * f.length * f.organ_axis.y,
                   f.pivot.z + 0.8 * f.length * f.organ_axis.z)
        pa.setPeduncleTipPosition(plant_id, *_bud_args(peduncle), tip)
        assert pa.getPlantJointPose(plant_id, peduncle).length_scale == pytest.approx(0.8, rel=0.05)

    def test_set_peduncle_tip_out_of_reach_raises(self, bendable_bean):
        from pyhelios import PlantArchitectureError
        from pyhelios.PlantArchitecture import PlantJointType
        _, pa, plant_id = bendable_bean
        peduncle = _joints_of_type(pa, plant_id, PlantJointType.PEDUNCLE)[0]
        with pytest.raises(PlantArchitectureError, match="more than the 180 allowed|out of reach|length"):
            pa.setPeduncleTipPosition(plant_id, *_bud_args(peduncle), vec3(100, 100, 100))

    def test_set_peduncle_flower_count(self, flowering_bean):
        from pyhelios.PlantArchitecture import PlantJointType
        _, pa, plant_id = flowering_bean
        joints = pa.getPlantJoints(plant_id)
        peduncle = [j for j in joints if j.type == PlantJointType.PEDUNCLE][0]
        pa.setPeduncleFlowerCount(plant_id, *_bud_args(peduncle), 1)
        on_bud = [j for j in pa.getPlantJoints(plant_id) if j.type == PlantJointType.PEDICEL
                  and _bud_args(j) == _bud_args(peduncle)]
        assert len(on_bud) == 1

    def test_prescribe_peduncle_centerline_and_flowers(self, flowering_bean):
        from pyhelios.PlantArchitecture import PlantJointType
        from pyhelios.types import AxisRotation
        _, pa, plant_id = flowering_bean
        peduncle = _joints_of_type(pa, plant_id, PlantJointType.PEDUNCLE)[0]
        f = pa.getPlantJointFrame(plant_id, peduncle)
        a = f.organ_axis
        nodes = [vec3(f.pivot.x + s * a.x, f.pivot.y + s * a.y, f.pivot.z + s * a.z) for s in (0.0, 0.01, 0.02)]
        pa.setPeduncleNodePositions(plant_id, *_bud_args(peduncle), nodes, [0.001, 0.001, 0.001])
        pa.setPeduncleFlowerCount(plant_id, *_bud_args(peduncle), 2)
        pedicels = [j for j in pa.getPlantJoints(plant_id) if j.type == PlantJointType.PEDICEL
                    and _bud_args(j) == _bud_args(peduncle)]
        assert len(pedicels) == 2
        pa.setPeduncleFlowerGeometry(plant_id, *_bud_args(peduncle), [nodes[1], nodes[2]],
                                     [AxisRotation(0, 0, 0), AxisRotation(-math.pi / 2, 0, 0)], [1.0, 0.5])
        after = [pa.getPlantJointFrame(plant_id, j).pivot for j in pedicels]
        for placed, target in zip(after, (nodes[1], nodes[2])):
            assert math.dist((placed.x, placed.y, placed.z), (target.x, target.y, target.z)) < 2e-3


    def test_flower_geometry_count_mismatch_raises(self, flowering_bean):
        from pyhelios import PlantArchitectureError
        from pyhelios.PlantArchitecture import PlantJointType
        from pyhelios.types import AxisRotation
        _, pa, plant_id = flowering_bean
        peduncle = _joints_of_type(pa, plant_id, PlantJointType.PEDUNCLE)[0]
        n = len([j for j in pa.getPlantJoints(plant_id) if j.type == PlantJointType.PEDICEL
                 and _bud_args(j) == _bud_args(peduncle)])
        f = pa.getPlantJointFrame(plant_id, peduncle)
        with pytest.raises(PlantArchitectureError):
            pa.setPeduncleFlowerGeometry(plant_id, *_bud_args(peduncle), [f.pivot] * (n + 1),
                                         [AxisRotation(0, 0, 0)] * (n + 1), [1.0] * (n + 1))


# =========================================================================== #
# Native: Phytomer-level floral organ state and placement
# =========================================================================== #
def _unit(v):
    return np.array([v.x, v.y, v.z]) / np.linalg.norm([v.x, v.y, v.z])


@pytest.mark.native_only
class TestFloralOrganState:

    @staticmethod
    def _bud(pa, plant_id):
        from pyhelios.PlantArchitecture import PlantJointType
        return _joints_of_type(pa, plant_id, PlantJointType.PEDUNCLE)[0]

    def test_grown_bud_state(self, flowering_bean):
        from pyhelios import FloralPlacement
        _, pa, plant_id = flowering_bean
        p = self._bud(pa, plant_id)
        state = pa.getFloralBudState(plant_id, *_bud_args(p))
        assert state.peduncle_placement == FloralPlacement.GROWN
        assert state.prescribed_flower_count == 0 and state.flower_sizes_prescribed is False
        assert state.organs
        for organ in state.organs:
            assert organ.placement == FloralPlacement.GROWN and organ.collision_turn_angle == 0.0
            assert np.linalg.norm([organ.organ_axis.x, organ.organ_axis.y, organ.organ_axis.z]) == pytest.approx(1.0, abs=1e-4)
            assert float(np.dot(_unit(organ.organ_axis), _unit(organ.organ_normal))) == pytest.approx(0.0, abs=1e-3)

    def test_pedicel_has_joint_agrees_with_joint_list(self, flowering_bean):
        from pyhelios.PlantArchitecture import PlantJointType
        _, pa, plant_id = flowering_bean
        p = self._bud(pa, plant_id)
        listed = {j.flower_index for j in _joints_of_type(pa, plant_id, PlantJointType.PEDICEL)
                  if _bud_args(j) == _bud_args(p)}
        for i in range(max(listed) + 1):
            assert pa.pedicelHasJoint(plant_id, *_bud_args(p), i) is (i in listed)
        assert pa.pedicelHasJoint(plant_id, *_bud_args(p), 1000) is False

    def test_prescription_marks_bud(self, flowering_bean):
        from pyhelios import FloralPlacement
        from pyhelios.types import AxisRotation
        _, pa, plant_id = flowering_bean
        p = self._bud(pa, plant_id)
        f = pa.getPlantJointFrame(plant_id, p)
        nodes = [vec3(f.pivot.x + s * f.organ_axis.x, f.pivot.y + s * f.organ_axis.y, f.pivot.z + s * f.organ_axis.z)
                 for s in (0.0, 0.01, 0.02)]
        pa.setPeduncleNodePositions(plant_id, *_bud_args(p), nodes, [0.001] * 3)
        pa.setPeduncleFlowerCount(plant_id, *_bud_args(p), 1)
        pa.setPeduncleFlowerGeometry(plant_id, *_bud_args(p), [nodes[1]], [AxisRotation(0, 0, 0)], [1.0])
        state = pa.getFloralBudState(plant_id, *_bud_args(p))
        assert state.peduncle_placement == FloralPlacement.PRESCRIBED
        assert state.prescribed_flower_count == 1 and state.flower_sizes_prescribed is True
        assert [o.placement for o in state.organs] == [FloralPlacement.PRESCRIBED]

    def test_move_floral_organ_to_frame(self, flowering_bean):
        ctx, pa, plant_id = flowering_bean
        p = self._bud(pa, plant_id)
        f = pa.getPlantJointFrame(plant_id, p)
        base = vec3(f.pivot.x + 0.01, f.pivot.y, f.pivot.z)
        axis, normal = vec3(0, 1, 0), vec3(0, 0, 1)
        pa.moveFloralOrganToFrame(plant_id, *_bud_args(p), 0, base, axis, normal)
        organ = pa.getFloralBudState(plant_id, *_bud_args(p)).organs[0]
        assert np.allclose(_unit(organ.organ_axis), [0, 1, 0], atol=1e-4)
        assert np.allclose(_unit(organ.organ_normal), [0, 0, 1], atol=1e-4)

    def test_move_floral_organ_rejects_parallel_normal_and_bad_index(self, flowering_bean):
        from pyhelios import PlantArchitectureError
        _, pa, plant_id = flowering_bean
        p = self._bud(pa, plant_id)
        with pytest.raises(PlantArchitectureError, match="parallel"):
            pa.moveFloralOrganToFrame(plant_id, *_bud_args(p), 0, vec3(0, 0, 0), vec3(0, 0, 1), vec3(0, 0, 2))
        with pytest.raises(PlantArchitectureError, match="out of range"):
            pa.moveFloralOrganToFrame(plant_id, *_bud_args(p), 1000, vec3(0, 0, 0), vec3(0, 0, 1), vec3(1, 0, 0))

    def test_replace_peduncle_centerline(self, flowering_bean):
        _, pa, plant_id = flowering_bean
        p = self._bud(pa, plant_id)
        f = pa.getPlantJointFrame(plant_id, p)
        nodes = [f.pivot, vec3(f.pivot.x + 0.02, f.pivot.y, f.pivot.z), vec3(f.pivot.x + 0.04, f.pivot.y, f.pivot.z)]
        pa.replacePeduncleCenterline(plant_id, *_bud_args(p), nodes, [0.001] * 3)
        assert pa.getPlantJointFrame(plant_id, p).length == pytest.approx(0.04, rel=0.02)

    def test_record_collision_turn(self, flowering_bean):
        _, pa, plant_id = flowering_bean
        p = self._bud(pa, plant_id)
        pa.recordFloralOrganCollisionTurn(plant_id, *_bud_args(p), 0, vec3(0, 0, 2), 0.3)
        organ = pa.getFloralBudState(plant_id, *_bud_args(p)).organs[0]
        assert organ.collision_turn_angle == pytest.approx(0.3, abs=1e-4)
        assert np.allclose(_unit(organ.collision_turn_axis), [0, 0, 1], atol=1e-4)


# =========================================================================== #
# Native: leaf sweep, pruning and light-dependent nitrogen
# =========================================================================== #
@pytest.mark.native_only
class TestLeafSweepAndPruning:

    @staticmethod
    def _first_leaf(pa, plant_id):
        from pyhelios.PlantArchitecture import PlantJointType
        return _joints_of_type(pa, plant_id, PlantJointType.PETIOLE)[0]

    def test_set_petiole_leaf_sweep_reshapes_in_place(self, flowering_bean):
        ctx, pa, plant_id = flowering_bean
        petiole = self._first_leaf(pa, plant_id)
        leaves = pa.getPlantLeafObjectIDs(plant_id)
        before = {o: _object_vertices(ctx, o) for o in leaves}
        pa.setPetioleLeafSweep(plant_id, petiole.shootID, petiole.node_index, petiole.petiole_index, 0.5)
        assert sorted(pa.getPlantLeafObjectIDs(plant_id)) == sorted(leaves), "leaves are reshaped, not rebuilt"
        assert any(not np.allclose(_object_vertices(ctx, o), before[o], atol=1e-6) for o in leaves)
        shape = pa.getLeafShape(plant_id, petiole.shootID, petiole.node_index, petiole.petiole_index, 0)
        assert shape.sweep_curvature == pytest.approx(0.5)

    def test_reshape_leaf_keeps_sweep(self, flowering_bean):
        """Regression: LeafShapeValues crossed as 12 floats, so reshapeLeaf() silently unswept a swept leaf."""
        _, pa, plant_id = flowering_bean
        p = self._first_leaf(pa, plant_id)
        args = (plant_id, p.shootID, p.node_index, p.petiole_index, 0)
        pa.setPetioleLeafSweep(*args[:4], 0.5)
        shape = pa.getLeafShape(*args)
        pa.reshapeLeaf(*args, shape)
        assert pa.getLeafShape(*args).sweep_curvature == pytest.approx(0.5)

    def test_leaf_prototype_sweep_reaches_native(self):
        _require_plantarchitecture()
        from pyhelios import PlantArchitecture
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            pa.disableMessages()
            pa.loadPlantModelFromLibrary("bean")
            from pyhelios.plant_architecture_params import RandomParameterFloat
            label = pa.listShootTypeLabels()[0]
            params = pa.getCurrentShootParameters(label, return_typed=True)
            params.phytomer_parameters.leaf.prototype.sweep_curvature = RandomParameterFloat.constant(0.3)
            pa.defineShootType(label, params)
            back = pa.getCurrentShootParameters(label, return_typed=True)
            assert back.phytomer_parameters.leaf.prototype.sweep_curvature.parameters[0] == pytest.approx(0.3)

    def test_prune_self_intersecting_shoots_returns_cut_count(self, flowering_bean):
        _, pa, plant_id = flowering_bean
        cuts = pa.pruneSelfIntersectingShoots(plant_id)
        assert isinstance(cuts, int) and cuts >= 0
        assert pa.pruneSelfIntersectingShoots(plant_id, clearance=0.0) >= 0

    def test_prune_unknown_plant_raises(self, flowering_bean):
        from pyhelios import PlantArchitectureError
        _, pa, _ = flowering_bean
        with pytest.raises(PlantArchitectureError):
            pa.pruneSelfIntersectingShoots(9999)


@pytest.mark.native_only
class TestLightDependentLeafNitrogen:

    def test_parameters_reach_native(self):
        _require_plantarchitecture()
        from pyhelios import PlantArchitecture
        from pyhelios.plant_architecture_params import NitrogenParameters
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            defaults = NitrogenParameters.from_dict(pa.getDefaultNitrogenParameters())
            assert defaults.light_dependent_leaf_N is False
            assert defaults.leaf_N_light_half_saturation == pytest.approx(6.5)
            assert defaults.leaf_light_history_time_constant == pytest.approx(5.0)
            assert defaults.leaf_N_shade_export_rate == pytest.approx(0.1)

    def test_accumulate_leaf_par_drives_leaf_light_history(self):
        _require_plantarchitecture()
        from pyhelios import PlantArchitecture
        from pyhelios.plant_architecture_params import NitrogenParameters
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            ctx.seedRandomGenerator(5)
            pa.disableMessages()
            pa.enableNitrogenModel()
            pa.loadPlantModelFromLibrary("bean")
            plant_id = pa.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 20.0)
            pa.setPlantNitrogenParameters(plant_id, NitrogenParameters(light_dependent_leaf_N=True))
            pa.initializePlantNitrogenPools(plant_id, 1.5)
            leaf_uuids = pa.getAllLeafUUIDs()
            for u in leaf_uuids:
                ctx.setPrimitiveDataFloat(u, "radiation_flux_PAR", 200.0)
            for _ in range(12):
                pa.accumulateLeafPAR(1.0)
            pa.advanceTime(1.0)
            leaf = pa.getPlantLeafObjectIDs(plant_id)[0]
            assert ctx.doesObjectDataExist(leaf, "leaf_mean_daily_PAR_mol_m2_d")
            assert ctx.doesObjectDataExist(leaf, "leaf_nitrogen_target_gN_m2")

    def test_accumulate_leaf_par_without_flux_raises(self):
        _require_plantarchitecture()
        from pyhelios import PlantArchitecture, PlantArchitectureError
        from pyhelios.plant_architecture_params import NitrogenParameters
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            pa.disableMessages()
            pa.enableNitrogenModel()
            pa.loadPlantModelFromLibrary("bean")
            plant_id = pa.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 20.0)
            pa.setPlantNitrogenParameters(plant_id, NitrogenParameters(light_dependent_leaf_N=True))
            with pytest.raises(PlantArchitectureError, match="radiation_flux_PAR"):
                pa.accumulateLeafPAR(1.0)
