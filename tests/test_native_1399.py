"""
Tests for the helios-core 1.3.99 additions that reach the Python API.

PlantArchitecture: setPlantPhenologicalSpread, setLeafDroop / doesLeafDroop, the prescribed
blade midrib (setLeafMidrib, getLeafMidrib, clearLeafMidrib, hasLeafMidrib),
setPetioleTipPosition, and the PlantJointPose bend fields (bend_degrees, bend_lateral_degrees).
"""

import math

import numpy as np
import pytest

from pyhelios import Context
from pyhelios.types import vec3


# =========================================================================== #
# Pure-Python checks (mock mode safe)
# =========================================================================== #
def _bare_plantarch():
    from pyhelios import PlantArchitecture
    pa = PlantArchitecture.__new__(PlantArchitecture)
    pa._plantarch_ptr = None
    pa.context = None
    return pa


@pytest.mark.cross_platform
class TestPurePython1399:

    def test_joint_pose_carries_bends(self):
        from pyhelios.PlantArchitecture import PlantJointPose
        pose = PlantJointPose(pitch_degrees=1, bend_degrees=7.5, bend_lateral_degrees=-3)
        assert pose._to_list() == [1.0, 0.0, 0.0, 1.0, 7.5, -3.0]
        assert PlantJointPose._from_list(pose._to_list()) == pose
        with pytest.raises(ValueError, match="bend_lateral_degrees"):
            PlantJointPose(bend_lateral_degrees=float("nan"))._to_list()

    def test_pose_wrapper_array_is_six_floats(self):
        from pyhelios.wrappers import UPlantArchitectureWrapper as pw
        assert pw.JOINT_POSE_SIZE == 6
        assert list(pw._pose_array([1, 2, 3, 1, 5, 6])) == [1.0, 2.0, 3.0, 1.0, 5.0, 6.0]

    def test_leaf_midrib_dataclass_exported(self):
        from pyhelios import LeafMidrib
        m = LeafMidrib(positions=[vec3(0, 0, 0)], normals=[vec3(0, 0, 1)], rolls=[0.0])
        assert m.rolls == [0.0]

    def test_phenological_spread_validates_before_native_call(self):
        from pyhelios import PlantArchitecture
        pa = _bare_plantarch()
        with pytest.raises(ValueError, match="flowering_duration must be non-negative"):
            PlantArchitecture.setPlantPhenologicalSpread(pa, 0, 0, -1, 0)
        with pytest.raises(ValueError, match="fruit_maturity_duration must be finite"):
            PlantArchitecture.setPlantPhenologicalSpread(pa, 0, 0, 0, float("nan"))
        with pytest.raises(ValueError, match="budbreak_duration must be a number"):
            PlantArchitecture.setPlantPhenologicalSpread(pa, 0, "5", 0, 0)

    def test_leaf_methods_validate_before_native_call(self):
        from pyhelios import PlantArchitecture
        pa = _bare_plantarch()
        with pytest.raises(ValueError, match="droops must be a bool"):
            PlantArchitecture.setLeafDroop(pa, 0, 0, 0, 0, 0, 1)
        with pytest.raises(ValueError, match="Leaf index"):
            PlantArchitecture.doesLeafDroop(pa, 0, 0, 0, 0, -1)
        two = [vec3(0, 0, 0), vec3(0, 0, 1)]
        with pytest.raises(ValueError, match=r"midrib\[1\] must be a vec3"):
            PlantArchitecture.setLeafMidrib(pa, 0, 0, 0, 0, 0, [vec3(0, 0, 0), (0, 0, 1)])
        with pytest.raises(ValueError, match="at least 2 points"):
            PlantArchitecture.setLeafMidrib(pa, 0, 0, 0, 0, 0, [vec3(0, 0, 0)])
        with pytest.raises(ValueError, match="at most one"):
            PlantArchitecture.setLeafMidrib(pa, 0, 0, 0, 0, 0, two, rolls=[0, 0], normals=two)
        with pytest.raises(ValueError, match="one entry per midrib point"):
            PlantArchitecture.setLeafMidrib(pa, 0, 0, 0, 0, 0, two, rolls=[0.0])
        with pytest.raises(ValueError, match="one entry per midrib point"):
            PlantArchitecture.setLeafMidrib(pa, 0, 0, 0, 0, 0, two, normals=[vec3(1, 0, 0)])
        with pytest.raises(ValueError, match=r"normals\[0\] must be a vec3"):
            PlantArchitecture.setLeafMidrib(pa, 0, 0, 0, 0, 0, two, normals=[(1, 0, 0), vec3(1, 0, 0)])
        with pytest.raises(ValueError, match=r"rolls\[1\] must be finite"):
            PlantArchitecture.setLeafMidrib(pa, 0, 0, 0, 0, 0, two, rolls=[0.0, float("inf")])

    def test_geometry_update_scheduling_validates_before_native_call(self):
        from pyhelios import PlantArchitecture
        pa = _bare_plantarch()
        with pytest.raises(ValueError, match="update_frequency must be an int >= 1"):
            PlantArchitecture.setGeometryUpdateScheduling(pa, 0)
        with pytest.raises(ValueError, match="update_frequency must be an int >= 1"):
            PlantArchitecture.setGeometryUpdateScheduling(pa, 2.0)
        with pytest.raises(ValueError, match="update_frequency must be an int >= 1"):
            PlantArchitecture.setGeometryUpdateScheduling(pa, True)
        with pytest.raises(ValueError, match="force_update_on_collision must be a bool"):
            PlantArchitecture.setGeometryUpdateScheduling(pa, 3, 1)

    def test_petiole_tip_position_validates_before_native_call(self):
        from pyhelios import PlantArchitecture
        from pyhelios.types import RGBcolor
        pa = _bare_plantarch()
        with pytest.raises(ValueError, match="tip_position must be a vec3"):
            PlantArchitecture.setPetioleTipPosition(pa, 0, 0, 0, 0, RGBcolor(1, 0, 0))
        with pytest.raises(ValueError, match="tip_position must be a vec3"):
            PlantArchitecture.setPetioleTipPosition(pa, 0, 0, 0, 0, tip_position=(0, 0, 1))
        with pytest.raises(ValueError, match="Petiole index"):
            PlantArchitecture.setPetioleTipPosition(pa, 0, 0, 0, -1, vec3(0, 0, 0))


# =========================================================================== #
# Native
# =========================================================================== #
def _require_1399():
    from pyhelios.plugins.registry import get_plugin_registry
    if not get_plugin_registry().is_plugin_available("plantarchitecture"):
        pytest.skip("plantarchitecture plugin not available")
    from pyhelios.wrappers import UPlantArchitectureWrapper as pw
    if not pw._PLANTARCHITECTURE_1399_AVAILABLE:
        pytest.skip("native library predates helios-core 1.3.99")


def _flat_vertices(ctx, uuids):
    return np.concatenate([np.array([[v.x, v.y, v.z] for v in ctx.getPrimitiveVertices(u)]).ravel()
                           for u in uuids])


@pytest.fixture
def bean_plant():
    _require_1399()
    from pyhelios import PlantArchitecture
    with Context() as ctx, PlantArchitecture(ctx) as pa:
        ctx.seedRandomGenerator(13)
        pa.disableMessages()
        pa.loadPlantModelFromLibrary("bean")
        plant_id = pa.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 25.0)
        yield ctx, pa, plant_id


@pytest.fixture
def sorghum_plant():
    _require_1399()
    from pyhelios import PlantArchitecture
    with Context() as ctx, PlantArchitecture(ctx) as pa:
        ctx.seedRandomGenerator(21)
        pa.disableMessages()
        pa.loadPlantModelFromLibrary("sorghum")
        plant_id = pa.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 40.0)
        yield ctx, pa, plant_id


def _bendable_petiole(pa, plant_id):
    """First petiole joint whose petiole can be bent (more than one centerline segment)."""
    from pyhelios import PlantArchitectureError
    from pyhelios.PlantArchitecture import PlantJointPose, PlantJointType
    for joint in pa.getPlantJoints(plant_id):
        if joint.type != PlantJointType.PETIOLE:
            continue
        try:
            pa.setPlantJointPose(plant_id, joint, PlantJointPose(bend_degrees=1.0))
        except PlantArchitectureError:
            continue
        pa.resetPlantPose(plant_id)
        return joint
    pytest.fail("bean at age 25 has no bendable petiole; assertions would be vacuous")


@pytest.mark.native_only
class TestPetioleBendAndTip:

    def test_bend_reaches_native_and_reads_back(self, bean_plant):
        from pyhelios.PlantArchitecture import PlantJointPose
        ctx, pa, plant_id = bean_plant
        uuids = pa.getAllPlantUUIDs(plant_id)
        before = _flat_vertices(ctx, uuids)
        joint = _bendable_petiole(pa, plant_id)
        pa.setPlantJointPose(plant_id, joint, PlantJointPose(bend_degrees=30.0, bend_lateral_degrees=-10.0))
        pose = pa.getPlantJointPose(plant_id, joint)
        assert (pose.bend_degrees, pose.bend_lateral_degrees) == pytest.approx((30.0, -10.0))
        assert np.max(np.abs(_flat_vertices(ctx, uuids) - before)) > 1e-3
        pa.resetPlantPose(plant_id)
        np.testing.assert_allclose(_flat_vertices(ctx, uuids), before, atol=1e-5)

    def test_batch_poses_carry_bends(self, bean_plant):
        from pyhelios.PlantArchitecture import PlantJointPose
        _, pa, plant_id = bean_plant
        joint = _bendable_petiole(pa, plant_id)
        pa.setPlantJointPoses(plant_id, {joint: PlantJointPose(yaw_degrees=4.0, bend_degrees=12.0)})
        pose = pa.getPlantJointPose(plant_id, joint)
        assert (pose.yaw_degrees, pose.bend_degrees, pose.bend_lateral_degrees) == pytest.approx((4.0, 12.0, 0.0))

    def test_bend_on_internode_is_rejected(self, bean_plant):
        from pyhelios import PlantArchitectureError
        from pyhelios.PlantArchitecture import PlantJointPose, PlantJointType
        _, pa, plant_id = bean_plant
        internode = next(j for j in pa.getPlantJoints(plant_id) if j.type == PlantJointType.INTERNODE)
        with pytest.raises(PlantArchitectureError):
            pa.setPlantJointPose(plant_id, internode, PlantJointPose(bend_degrees=10.0))

    def test_set_petiole_tip_position_keeps_angles_and_bends(self, bean_plant):
        from pyhelios.PlantArchitecture import PlantJointPose
        ctx, pa, plant_id = bean_plant
        uuids = pa.getAllPlantUUIDs(plant_id)
        joint = _bendable_petiole(pa, plant_id)
        pa.setPlantJointPose(plant_id, joint, PlantJointPose(pitch_degrees=8.0, yaw_degrees=-12.0))
        frame = pa.getPlantJointFrame(plant_id, joint)
        a = frame.organ_axis
        side = np.cross([a.x, a.y, a.z], [0.0, 0.0, 1.0])
        side /= np.linalg.norm(side)
        tip = np.array([frame.pivot.x, frame.pivot.y, frame.pivot.z]) + frame.length * np.array([a.x, a.y, a.z])
        target = tip + frame.length * (0.25 * np.array([0.0, 0.0, -1.0]) + 0.15 * side)
        before = _flat_vertices(ctx, uuids)

        pa.setPetioleTipPosition(plant_id, joint.shootID, joint.node_index, joint.petiole_index, vec3(*target))

        pose = pa.getPlantJointPose(plant_id, joint)
        assert (pose.pitch_degrees, pose.yaw_degrees) == pytest.approx((8.0, -12.0))
        assert abs(pose.bend_degrees) + abs(pose.bend_lateral_degrees) > 1.0
        assert pa.getAllPlantUUIDs(plant_id) == uuids
        assert np.max(np.abs(_flat_vertices(ctx, uuids) - before)) > 1e-4

    def test_unreachable_tip_raises_and_leaves_plant(self, bean_plant):
        from pyhelios import PlantArchitectureError
        ctx, pa, plant_id = bean_plant
        uuids = pa.getAllPlantUUIDs(plant_id)
        joint = _bendable_petiole(pa, plant_id)
        frame = pa.getPlantJointFrame(plant_id, joint)
        a, p = frame.organ_axis, frame.pivot
        far = vec3(p.x + 20 * frame.length * a.x, p.y + 20 * frame.length * a.y, p.z + 20 * frame.length * a.z)
        before = _flat_vertices(ctx, uuids)
        with pytest.raises(PlantArchitectureError, match="scale the length"):
            pa.setPetioleTipPosition(plant_id, joint.shootID, joint.node_index, joint.petiole_index, far)
        np.testing.assert_array_equal(_flat_vertices(ctx, uuids), before)

    def test_missing_petiole_raises(self, bean_plant):
        from pyhelios import PlantArchitectureError
        _, pa, plant_id = bean_plant
        with pytest.raises(PlantArchitectureError):
            pa.setPetioleTipPosition(plant_id, 0, 9999, 0, vec3(0, 0, 0))


def _drooping_leaf_node(ctx, pa, plant_id):
    """A node on shoot 0 whose leaf 0 visibly droops, found by turning droop off and back on."""
    uuids = pa.getAllPlantUUIDs(plant_id)
    grown = _flat_vertices(ctx, uuids)
    best, best_change = None, 0.0
    node = 0
    while True:
        try:
            droops = pa.doesLeafDroop(plant_id, 0, node, 0, 0)
        except Exception:
            if node > 60:
                break
            node += 1
            continue
        if droops:
            pa.setLeafDroop(plant_id, 0, node, 0, 0, False)
            change = np.max(np.abs(_flat_vertices(ctx, uuids) - grown))
            pa.setLeafDroop(plant_id, 0, node, 0, 0, True)
            if change > best_change:
                best, best_change = node, change
        node += 1
        if node > 60:
            break
    assert best is not None and best_change > 0.01, "sorghum at age 40 has no visibly drooping leaf"
    return best


@pytest.mark.native_only
class TestLeafDroop:

    def test_droop_off_and_on_restores_grown_shape(self, sorghum_plant):
        ctx, pa, plant_id = sorghum_plant
        node = _drooping_leaf_node(ctx, pa, plant_id)
        uuids = pa.getAllPlantUUIDs(plant_id)
        grown = _flat_vertices(ctx, uuids)

        pa.setLeafDroop(plant_id, 0, node, 0, 0, False)
        assert pa.doesLeafDroop(plant_id, 0, node, 0, 0) is False
        assert np.max(np.abs(_flat_vertices(ctx, uuids) - grown)) > 0.01
        assert pa.getAllPlantUUIDs(plant_id) == uuids

        pa.setLeafDroop(plant_id, 0, node, 0, 0, True)
        assert pa.doesLeafDroop(plant_id, 0, node, 0, 0) is True
        np.testing.assert_allclose(_flat_vertices(ctx, uuids), grown, atol=1e-5)

    def test_droop_on_rigid_species_raises(self, bean_plant):
        from pyhelios import PlantArchitectureError
        _, pa, plant_id = bean_plant
        node = next(n for n in range(40) if _has_leaf(pa, plant_id, n))
        assert pa.doesLeafDroop(plant_id, 0, node, 0, 0) is False
        with pytest.raises(PlantArchitectureError):
            pa.setLeafDroop(plant_id, 0, node, 0, 0, True)

    def test_missing_leaf_raises(self, sorghum_plant):
        from pyhelios import PlantArchitectureError
        _, pa, plant_id = sorghum_plant
        with pytest.raises(PlantArchitectureError):
            pa.setLeafDroop(plant_id, 0, 9999, 0, 0, True)


def _has_leaf(pa, plant_id, node):
    try:
        pa.doesLeafDroop(plant_id, 0, node, 0, 0)
        return True
    except Exception:
        return False


@pytest.mark.native_only
class TestLeafMidrib:

    def test_get_midrib_shape_and_round_trip(self, sorghum_plant):
        ctx, pa, plant_id = sorghum_plant
        node = _drooping_leaf_node(ctx, pa, plant_id)
        uuids = pa.getAllPlantUUIDs(plant_id)
        m = pa.getLeafMidrib(plant_id, 0, node, 0, 0)
        assert len(m.positions) >= 2
        assert len(m.positions) == len(m.normals) == len(m.rolls)
        for n in m.normals:
            assert math.sqrt(n.x ** 2 + n.y ** 2 + n.z ** 2) == pytest.approx(1.0, abs=1e-3)
        assert not pa.hasLeafMidrib(plant_id, 0, node, 0, 0)

        before = _flat_vertices(ctx, uuids)
        pa.setLeafMidrib(plant_id, 0, node, 0, 0, m.positions, rolls=m.rolls)
        assert pa.hasLeafMidrib(plant_id, 0, node, 0, 0)
        assert pa.doesLeafDroop(plant_id, 0, node, 0, 0) is False, "a prescribed midrib turns droop off"
        np.testing.assert_allclose(_flat_vertices(ctx, uuids), before, atol=2e-4)

    def test_arched_midrib_moves_blade_and_clear_restores(self, sorghum_plant):
        ctx, pa, plant_id = sorghum_plant
        node = _drooping_leaf_node(ctx, pa, plant_id)
        uuids = pa.getAllPlantUUIDs(plant_id)
        before = _flat_vertices(ctx, uuids)
        m = pa.getLeafMidrib(plant_id, 0, node, 0, 0)
        base = m.positions[0]
        # Straight midrib pointing up from the blade's base, the blade's own length
        length = sum(math.dist((a.x, a.y, a.z), (b.x, b.y, b.z)) for a, b in zip(m.positions, m.positions[1:]))
        n = len(m.positions)
        straight = [vec3(base.x, base.y, base.z + length * i / (n - 1)) for i in range(n)]
        pa.setLeafMidrib(plant_id, 0, node, 0, 0, straight)
        after = pa.getLeafMidrib(plant_id, 0, node, 0, 0)
        assert after.positions[-1].z == pytest.approx(base.z + length, abs=1e-3)
        assert after.positions[-1].x == pytest.approx(base.x, abs=1e-3)
        assert np.max(np.abs(_flat_vertices(ctx, uuids) - before)) > 0.01
        assert pa.getAllPlantUUIDs(plant_id) == uuids

        pa.clearLeafMidrib(plant_id, 0, node, 0, 0)
        assert not pa.hasLeafMidrib(plant_id, 0, node, 0, 0)
        assert pa.doesLeafDroop(plant_id, 0, node, 0, 0) is True
        np.testing.assert_allclose(_flat_vertices(ctx, uuids), before, atol=1e-4)

    def test_midrib_with_normals(self, sorghum_plant):
        ctx, pa, plant_id = sorghum_plant
        node = _drooping_leaf_node(ctx, pa, plant_id)
        m = pa.getLeafMidrib(plant_id, 0, node, 0, 0)
        pa.setLeafMidrib(plant_id, 0, node, 0, 0, m.positions, normals=m.normals)
        back = pa.getLeafMidrib(plant_id, 0, node, 0, 0)
        for a, b in zip(back.normals, m.normals):
            assert a.x * b.x + a.y * b.y + a.z * b.z == pytest.approx(1.0, abs=1e-3)

    def test_midrib_far_from_blade_base_raises(self, sorghum_plant):
        from pyhelios import PlantArchitectureError
        ctx, pa, plant_id = sorghum_plant
        node = _drooping_leaf_node(ctx, pa, plant_id)
        m = pa.getLeafMidrib(plant_id, 0, node, 0, 0)
        shifted = [vec3(p.x + 1.0, p.y, p.z) for p in m.positions]
        with pytest.raises(PlantArchitectureError):
            pa.setLeafMidrib(plant_id, 0, node, 0, 0, shifted)
        assert not pa.hasLeafMidrib(plant_id, 0, node, 0, 0)

    def test_clear_without_midrib_is_noop(self, sorghum_plant):
        ctx, pa, plant_id = sorghum_plant
        node = _drooping_leaf_node(ctx, pa, plant_id)
        uuids = pa.getAllPlantUUIDs(plant_id)
        before = _flat_vertices(ctx, uuids)
        pa.clearLeafMidrib(plant_id, 0, node, 0, 0)
        np.testing.assert_array_equal(_flat_vertices(ctx, uuids), before)


@pytest.mark.native_only
class TestPhenologicalSpread:

    def _plant(self, pa):
        plant_id = pa.addPlantInstance(vec3(0, 0, 0), 0.0)
        pa.setPlantPhenologicalThresholds(plant_id, 5, -1, -1, -1, -1, 10)
        return plant_id

    def test_spread_within_season_accepted_and_too_long_rejected(self):
        _require_1399()
        from pyhelios import PlantArchitecture, PlantArchitectureError
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            pa.disableMessages()
            pa.loadPlantModelFromLibrary("bean")
            plant_id = self._plant(pa)
            pa.setPlantPhenologicalSpread(plant_id, 5, 0, 0)
            pa.setPlantPhenologicalSpread(plant_id, 0, 0, 0)
            # Every shoot must break before the season ends (time_to_dormancy = 10)
            with pytest.raises(PlantArchitectureError):
                pa.setPlantPhenologicalSpread(plant_id, 10, 0, 0)

    def test_unknown_plant_raises(self):
        _require_1399()
        from pyhelios import PlantArchitecture, PlantArchitectureError
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            pa.disableMessages()
            pa.loadPlantModelFromLibrary("bean")
            plant_id = self._plant(pa)
            with pytest.raises(PlantArchitectureError):
                pa.setPlantPhenologicalSpread(plant_id + 1, 0, 0, 0)


def _plant_vertices(ctx, pa, plant_ids):
    uuids = [u for p in plant_ids for u in pa.getAllPlantUUIDs(p)]
    return _flat_vertices(ctx, uuids)


@pytest.mark.native_only
class TestGeometryUpdateScheduling:

    def _bean_after_growth(self, update_frequency, force_update_on_collision, collision=True):
        from pyhelios import PlantArchitecture
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            ctx.seedRandomGenerator(3)
            pa.disableMessages()
            pa.loadPlantModelFromLibrary("bean")
            plant_id = pa.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 15.0)
            if collision:
                pa.enableSoftCollisionAvoidance()
            pa.setGeometryUpdateScheduling(update_frequency, force_update_on_collision)
            pa.advanceTime(2.0, plant_id=plant_id)
            return _plant_vertices(ctx, pa, [plant_id])

    def _canopy_after_growth(self, force_update_on_collision):
        from pyhelios import PlantArchitecture
        from pyhelios.types import int2, vec2
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            ctx.seedRandomGenerator(3)
            pa.disableMessages()
            pa.loadPlantModelFromLibrary("bean")
            pa.enableSoftCollisionAvoidance()
            ids = pa.buildPlantCanopyFromLibrary(canopy_center=vec3(0, 0, 0), plant_spacing=vec2(0.08, 0.08),
                                                 plant_count=int2(3, 3), age=15.0)
            pa.setGeometryUpdateScheduling(1000, force_update_on_collision)
            pa.advanceTime(3.0)
            return _plant_vertices(ctx, pa, ids)

    def test_update_frequency_changes_growth_under_collision_detection(self):
        _require_1399()
        every_step = self._bean_after_growth(1, False)
        rarely = self._bean_after_growth(1000, False)
        assert every_step.shape == rarely.shape
        assert np.max(np.abs(every_step - rarely)) > 1e-3

    def test_update_frequency_has_no_effect_without_collision_detection(self):
        _require_1399()
        np.testing.assert_array_equal(self._bean_after_growth(1, False, collision=False),
                                      self._bean_after_growth(1000, False, collision=False))

    def test_force_update_on_collision_is_honored(self):
        # helios-core 1.3.99 fixed the flag being ignored (the Context was always updated)
        _require_1399()
        forced = self._canopy_after_growth(True)
        not_forced = self._canopy_after_growth(False)
        assert forced.shape == not_forced.shape
        assert np.max(np.abs(forced - not_forced)) > 1e-3

    def test_native_rejects_zero_frequency(self):
        _require_1399()
        from pyhelios import PlantArchitecture
        from pyhelios.wrappers import UPlantArchitectureWrapper as pw
        with Context() as ctx, PlantArchitecture(ctx) as pa:
            with pytest.raises(Exception, match="update_frequency must be at least 1"):
                pw.setGeometryUpdateScheduling(pa._plantarch_ptr, 0, True)
