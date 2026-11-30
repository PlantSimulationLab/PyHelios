"""
Tests for the two-arm gantry harvester task (pyhelios.robotlearning.tasks.two_arm_harvest).

The native tests grow a mature apple fruiting wall (about a minute and 0.7 GB each), so they are marked slow.
(The file name contains "robotics" so that the conftest skips its native tests when the robotics plug-in is not built.)
"""

import xml.etree.ElementTree as ET

import numpy as np
import pytest

from pyhelios import VacuumCupParameters, PlantArticulationLinkType
from pyhelios.robotlearning.tasks.two_arm_harvest import (ARMS, ARM_INDEX, ARM_OBSERVATION_SIZE, TwoArmAppleHarvest, TwoArmGantry, candidate_fruit, flexible_wood,
                                                          gantry_urdf, scripted_actions, series_stiffness_scales, draw_detach_forces,
                                                          bend_detach_factor, stem_bend_angle, stem_stiffness_scales)


# ----------------------------------------------------------------------------------------------
# Tests that need no native library
# ----------------------------------------------------------------------------------------------

@pytest.mark.cross_platform
class TestGantryModel:

    def test_six_sliding_joints_and_no_angular_ones(self):
        robot = ET.fromstring(gantry_urdf(TwoArmGantry(), VacuumCupParameters()))
        joints = {j.get("name"): j for j in robot.iter("joint")}
        assert sorted(joints) == sorted(f"{arm}_{axis}" for arm in ARMS for axis in "yzx")
        assert all(j.get("type") == "prismatic" for j in joints.values())
        axes = {name: tuple(float(v) for v in j.find("axis").get("xyz").split()) for name, j in joints.items()}
        for arm in ARMS:
            assert axes[f"{arm}_y"] == (0, 1, 0) and axes[f"{arm}_z"] == (0, 0, 1) and axes[f"{arm}_x"] == (1, 0, 0)

    @pytest.mark.parametrize("gantry", [TwoArmGantry(), TwoArmGantry(half_width=0.8, split_clearance=0.05, reach=0.9)])
    def test_each_arm_stays_in_its_slice(self, gantry):
        """The along-row travel of each arm, plus the cup's lip, never reaches the split at y = 0"""
        cup = VacuumCupParameters()
        robot = ET.fromstring(gantry_urdf(gantry, cup))
        joints = {j.get("name"): j for j in robot.iter("joint")}
        lip = cup.lip_radius + cup.lip_thickness
        reach = {}
        for arm in ARMS:
            j = joints[f"{arm}_y"]
            origin_y = float(j.find("origin").get("xyz").split()[1])
            limit = j.find("limit")
            low, high = origin_y + float(limit.get("lower")), origin_y + float(limit.get("upper"))
            assert (low, high) == pytest.approx(gantry.slice(arm), abs=1e-4)
            assert float(limit.get("lower")) <= 0 <= float(limit.get("upper"))  # the home pose is within the limits
            reach[arm] = (low - lip, high + lip)
        assert reach["left"][1] < 0 < reach["right"][0]
        x_limit = joints["left_x"].find("limit")
        assert (float(x_limit.get("lower")), float(x_limit.get("upper"))) == pytest.approx((0, gantry.reach))

    def test_slices(self):
        gantry = TwoArmGantry()
        assert gantry.slice("left") == (-0.5, -0.03) and gantry.slice("right") == (0.03, 0.5)
        with pytest.raises(ValueError):
            gantry.slice("middle")

    def test_candidate_fruit(self):
        gantry = TwoArmGantry()
        fruit, wood = int(PlantArticulationLinkType.FRUIT), int(PlantArticulationLinkType.INTERNODE)
        positions = np.array([[-0.2, -0.2, 1.0],   # left, in reach
                              [-0.2, 0.2, 1.0],    # right, in reach
                              [-0.2, 0.0, 1.0],    # on the split: neither arm can center on it
                              [-0.2, -0.2, 0.3],   # below the arms' travel
                              [0.4, -0.2, 1.0],    # beyond the reach
                              [-0.2, -0.2, 1.2]])  # wood, not fruit
        types = np.array([fruit, fruit, fruit, fruit, fruit, wood])
        assert candidate_fruit(positions, types, gantry, "left") == [0]
        assert candidate_fruit(positions, types, gantry, "right") == [1]

    def test_flexible_wood_reaches_back_along_the_branch(self):
        """A fruit on a spur of 2.5 mm internodes: the flexible wood runs past the spur into the branch behind it, up to the length given"""

        class Articulation:
            # trunk 0-1 (0.2 m each), branch 2-6 (0.1 m each), spur 7-10 (0.0025 m each), peduncle 11, fruit 12
            parents = np.array([-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
            internode, peduncle, fruit = int(PlantArticulationLinkType.INTERNODE), int(PlantArticulationLinkType.PEDUNCLE), int(PlantArticulationLinkType.FRUIT)
            types = np.array([internode] * 11 + [peduncle, fruit])
            half = np.array([0.1, 0.1] + [0.05] * 5 + [0.00125] * 4 + [0.01, 0.04])

            def getLinkParents(self):
                return self.parents

            def getLinkTypes(self):
                return self.types

            def getLinkHalfLengths(self):
                return self.half

            def findBearingInternode(self, link):
                return 10

        flexible = flexible_wood(Articulation(), [12], 0.3)
        # The whole spur (1 cm) and the three branch internodes that bring the length past 0.3 m; the trunk stays rigid
        assert flexible == [4, 5, 6, 7, 8, 9, 10]
        assert flexible_wood(Articulation(), [12], 5.0) == list(range(1, 11))  # the root, welded to the ground, is never flexible
        # Every second internode by depth from the root, whichever fruit the walk starts from
        assert flexible_wood(Articulation(), [12], 5.0, spacing=2) == [2, 4, 6, 8, 10]
        with pytest.raises(ValueError):
            flexible_wood(Articulation(), [12], 0.3, spacing=0)

    def test_candidate_fruit_needs_a_clear_path_from_the_plane(self):
        """A fruit whose straight path from the arms' plane passes too close to the wood is not a candidate"""
        gantry = TwoArmGantry()
        fruit = int(PlantArticulationLinkType.FRUIT)
        positions = np.array([[-0.2, -0.2, 1.0], [-0.2, -0.3, 1.5]])
        types = np.array([fruit, fruit])

        class Wood:
            # A horizontal branch along y at x = -0.6, z = 1.0 (1 cm in radius): it crosses the path to the first fruit only
            def find(self, points):
                points = np.asarray(points, float).reshape(-1, 3)
                offset = np.stack([np.full(len(points), -0.6), points[:, 1], np.full(len(points), 1.0)], axis=1) - points
                distance = np.linalg.norm(offset, axis=1) - 0.01
                return np.zeros(len(points), int), offset, distance

        assert candidate_fruit(positions, types, gantry, "left", Wood()) == [1]
        assert candidate_fruit(positions, types, gantry, "left") == [0, 1]

    def test_flexible_wood_is_the_same_whichever_fruit_shares_a_branch(self):
        """Two spurs on one branch: the joints kept for both together are those kept for each alone, so shared wood is not doubled"""

        class Articulation:
            # branch 0-8 (5 cm each); spur A 9-10 on 8, spur B 11-13 on 5; peduncle and fruit on each spur's tip
            parents = np.array([-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 5, 11, 12, 10, 15, 13, 17])
            internode, peduncle, fruit = int(PlantArticulationLinkType.INTERNODE), int(PlantArticulationLinkType.PEDUNCLE), int(PlantArticulationLinkType.FRUIT)
            types = np.array([internode] * 14 + [peduncle, fruit, peduncle, fruit])
            half = np.array([0.025] * 9 + [0.002] * 5 + [0.01, 0.04, 0.01, 0.04])
            bearing = {15: 10, 17: 13}

            def getLinkParents(self):
                return self.parents

            def getLinkTypes(self):
                return self.types

            def getLinkHalfLengths(self):
                return self.half

            def findBearingInternode(self, link):
                return self.bearing[link]

        a = Articulation()
        for spacing in (1, 2, 3):
            both = flexible_wood(a, [15, 17], 0.25, spacing)
            assert both == sorted(set(flexible_wood(a, [15], 0.25, spacing)) | set(flexible_wood(a, [17], 0.25, spacing)))
            depth = lambda link: 0 if a.parents[link] < 0 else 1 + depth(a.parents[link])
            assert all(depth(link) % spacing == 0 for link in both)

    def test_series_stiffness_scales_keep_the_branch_as_compliant(self):
        """Each kept joint stands for itself and the welded internodes it carries toward the fruit, as equal springs in series"""

        class Articulation:
            # trunk 0, branch 1-6 (radius thinning toward the tip), spur 7-8, peduncle 9, fruit 10
            parents = np.array([-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
            internode, peduncle, fruit = int(PlantArticulationLinkType.INTERNODE), int(PlantArticulationLinkType.PEDUNCLE), int(PlantArticulationLinkType.FRUIT)
            types = np.array([internode] * 9 + [peduncle, fruit])
            half = np.array([0.1] + [0.025] * 6 + [0.002] * 2 + [0.01, 0.04])
            stiffness = np.array([0, 80, 60, 40, 30, 20, 10, 2, 1, 5, 10], float)  # joint of each link with its parent

            def getLinkParents(self):
                return self.parents

            def getLinkTypes(self):
                return self.types

            def getLinkHalfLengths(self):
                return self.half

            def findBearingInternode(self, link):
                return 8

            def getJoints(self):
                children = np.arange(1, 11)
                return self.parents[children], children, self.stiffness[children], 0.1 * self.stiffness[children]

        a = Articulation()
        flexible = flexible_wood(a, [10], 1.0, spacing=2)
        assert flexible == [2, 4, 6, 8]
        scales = series_stiffness_scales(a, [10], 1.0, flexible)
        # Joint 8 carries nothing welded; joints 6, 4 and 2 each carry one welded internode (7, 5 and 3). Link 1 is welded to the trunk.
        expected = {8: 1.0, 6: 0.5, 4: 0.5, 2: 0.5}
        assert scales.keys() == expected.keys()
        for link, value in expected.items():
            assert scales[link] == pytest.approx(value)
        # Every internode kept: nothing is welded between them, so nothing is scaled
        assert all(v == pytest.approx(1.0) for v in series_stiffness_scales(a, [10], 1.0, flexible_wood(a, [10], 1.0, spacing=1)).values())

    def test_detach_forces_follow_the_measured_distribution(self):
        rng = np.random.default_rng(0)
        forces = draw_detach_forces(rng, 20000, mean=18.0, sd=7.0, low=7.0, high=38.0)
        assert forces.shape == (20000,) and forces.min() >= 7.0 and forces.max() <= 38.0
        assert np.mean(forces) == pytest.approx(18.5, abs=0.4)  # truncation at 7 N lifts the mean a little
        assert np.std(forces) == pytest.approx(6.3, abs=0.4)
        assert np.all(draw_detach_forces(rng, 10, mean=20.0, sd=0.0, low=7.0, high=38.0) == 20.0)
        assert draw_detach_forces(rng, 0, mean=18.0, sd=7.0, low=7.0, high=38.0).shape == (0,)

    def test_bent_stems_detach_with_less_force(self):
        """Li et al. (2016): bend-and-pull detachment force falls from 26 N at 0 degrees to about 5 N at 30 degrees of stem bend"""
        angles = np.array([0.0, 10.0, 20.0, 30.0, 35.0, 60.0, 120.0])
        factors = bend_detach_factor(angles)
        assert factors[0] == pytest.approx(1.0)
        assert factors[1] == pytest.approx(16.04 / 26.09, rel=1e-3)
        assert factors[3] == pytest.approx(4.94 / 26.09, rel=1e-3)
        assert np.all(np.diff(factors) <= 1e-12) and factors[-1] == pytest.approx(factors[4]) and factors[-1] > 0.1
        assert bend_detach_factor(-5.0) == pytest.approx(1.0)

    def test_stem_bend_angle(self):
        base = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]])
        natural = np.array([[0.0, 0.0, 0.9], [0.0, 0.0, 0.9]])  # the fruit hangs straight down when the stem is unbent
        fruit = np.array([[0.0, 0.0, 0.9], [0.1, 0.0, 1.0]])    # unbent, and swung out 90 degrees
        assert stem_bend_angle(base, fruit, natural) == pytest.approx([0.0, 90.0], abs=1e-6)

    def test_stem_stiffness_scales_give_the_measured_joint_stiffness(self):
        """Each fruit stem's joints, in series, are scaled to the stem-spur joint stiffness Li et al. (2016) measured"""

        class Articulation:
            # internode 0-1; fruit 4 on a two-segment stem 2-3; fruit 6 on a one-segment stem 5
            parents = np.array([-1, 0, 1, 2, 3, 1, 5])
            internode, peduncle, fruit = int(PlantArticulationLinkType.INTERNODE), int(PlantArticulationLinkType.PEDUNCLE), int(PlantArticulationLinkType.FRUIT)
            types = np.array([internode, internode, peduncle, peduncle, fruit, peduncle, fruit])
            stiffness = np.array([0.0, 50.0, 0.2, 0.2, 10.0, 0.1, 10.0])

            def getLinkParents(self):
                return self.parents

            def getLinkTypes(self):
                return self.types

            def getJoints(self):
                children = np.arange(1, 7)
                return self.parents[children], children, self.stiffness[children], 0.1 * self.stiffness[children]

        scales = stem_stiffness_scales(Articulation(), 0.05)
        assert set(scales) == {2, 3, 5}
        # Two 0.2 N m/rad springs in series are 0.1; scaled by 0.5 they give 0.05. One 0.1 spring scaled by 0.5 gives 0.05.
        assert scales[2] == pytest.approx(0.5) and scales[3] == pytest.approx(0.5) and scales[5] == pytest.approx(0.5)

    def test_gantry_settings_are_checked(self):
        for bad in (dict(half_width=0.02), dict(z_min=3.0), dict(reach=-0.1), dict(z_min=0.25), dict(max_speed=0.0)):
            with pytest.raises(ValueError):
                TwoArmGantry(**bad)

    def test_task_settings_are_checked(self):
        with pytest.raises(ValueError):
            TwoArmAppleHarvest({"gantry": {"reach": 1.0}})
        with pytest.raises(ValueError):
            TwoArmAppleHarvest({"min_detach_force": 30.0, "max_detach_force": 20.0})
        task = TwoArmAppleHarvest({"episode_seconds": 12})
        assert task.max_steps == 300 and task.urdf.exists()
        assert (task.min_detach, task.max_detach, task.detach_mean, task.detach_sd) == (7.0, 38.0, 18.0, 7.0)
        assert task.modulus_of_rupture == 50e6
        assert task.physics.ground_friction > 0 and task.physics.ground_rolling_friction > 0
        with pytest.raises(ValueError):
            TwoArmAppleHarvest({"show_leaves": True})
        with pytest.raises(ValueError):
            TwoArmAppleHarvest({"max_slips_per_fruit": 0})
        for bad in ({"flexible_joint_spacing": 0}, {"episode_seconds": 0}, {"flexible_wood_length": -0.1}, {"deliver_extension": -0.01},
                    {"detach_force_sd": -1.0}, {"detach_force_mean": 50.0}, {"stem_stiffness": -0.01}, {"critical_bend_sd": -1.0},
                    {"modulus_of_rupture": -1.0}, {"snap_penalty": -1.0}):
            with pytest.raises(ValueError):
                TwoArmAppleHarvest(bad)


def arm_observations(to_target=(0.3, 0.0, 0.0), has_target=1.0, extension=0.0, gripped=0.0, carrying=0.0, contact_newtons=0.0, nearest_wood=(0.0, 0.0, 0.5),
                     stem=(0.0, 0.0, 0.03), bend_degrees=0.0):
    block = np.zeros(ARM_OBSERVATION_SIZE, np.float32)
    block[ARM_INDEX["to_target"]] = to_target
    block[ARM_INDEX["has_target"]] = has_target
    block[ARM_INDEX["joints"]] = (0.0, 0.0, extension)
    block[ARM_INDEX["gripped"]] = gripped
    block[ARM_INDEX["carrying"]] = carrying
    block[ARM_INDEX["contact"]] = contact_newtons / 10.0
    block[ARM_INDEX["nearest_wood"]] = nearest_wood
    block[ARM_INDEX["stem"]] = stem
    block[ARM_INDEX["stem_bend"]] = bend_degrees / 90.0
    return block


def observations(left, right):
    return np.concatenate([left, right, [0.0]])[None, :].astype(np.float32)


@pytest.mark.cross_platform
class TestScriptedController:

    def test_lined_up_arm_extends_until_seated(self):
        actions = scripted_actions(observations(arm_observations((0.3, 0, 0)), arm_observations((0.03, 0, 0))))
        assert actions.shape == (1, 8)
        assert actions[0, 2] > 0.9 and abs(actions[0, 6]) < 1e-6  # the left arm extends; the right is seated
        assert actions[0, 3] == 1.0 and actions[0, 7] == 1.0

    def test_off_line_arm_retracts_before_moving_across(self):
        deep = scripted_actions(observations(arm_observations((0.2, 0.1, 0.0), extension=0.6), arm_observations()))
        assert deep[0, 0] == 0.0 and deep[0, 2] == -1.0
        shallow = scripted_actions(observations(arm_observations((0.2, 0.1, 0.0), extension=0.1), arm_observations()))
        assert shallow[0, 0] > 0.0

    def test_pressed_pull_slows_and_gives_up_before_the_stop(self):
        """A held fruit whose branch presses on the arm: pull back at half speed, and let go of the fruit before the protective stop"""
        def held(contact, carrying=0.0):
            return scripted_actions(observations(arm_observations((0.03, 0, 0), gripped=1.0, carrying=carrying, extension=0.7, contact_newtons=contact),
                                                 arm_observations(has_target=0.0)))[0]
        free, pressed, hard = held(0.0), held(10.0), held(35.0)
        assert free[3] == 1.0 and free[2] < 0 and np.hypot(free[0], free[1]) > 0.1  # bend-and-pull while nothing presses on the arm
        assert tuple(pressed[:4]) == (0.0, 0.0, -0.5, 1.0)
        assert hard[3] < 0.0 and hard[2] == -1.0  # let go and back off
        # Once the fruit is off the tree, the arm carries it straight back and keeps holding it
        assert tuple(held(35.0, carrying=1.0)[:4]) == (0.0, 0.0, -1.0, 1.0)

    def test_held_fruit_is_bent_off_its_stem_then_pulled(self):
        """Bend-and-pull: the arm pulls at an angle to the stem until it is bent 40 degrees, then along the bent stem"""
        def held(stem, bend=0.0, carrying=0.0):
            return scripted_actions(observations(arm_observations((0.03, 0, 0), gripped=1.0, carrying=carrying, extension=0.7, stem=stem, bend_degrees=bend),
                                                 arm_observations(has_target=0.0)))[0]

        def direction(a):
            # the arm's velocity in world (x, y, z) from its (y, z, extension) action
            v = np.array([a[2], a[0], a[1]])
            return v / np.linalg.norm(v)

        # Stem pointing straight back into the tree (wood behind the fruit, along +x): pulling straight back would not bend it, so the
        # arm also moves the fruit down, 35 degrees off the pull along the stem
        into_tree = held((0.03, 0.0, 0.0))
        d = direction(into_tree)
        assert np.degrees(np.arccos(np.dot(d, [-1.0, 0.0, 0.0]))) == pytest.approx(35.0, abs=1.0) and d[2] < 0
        # Fruit hanging from wood above it: pulling back bends the stem already, and the pull is 35 degrees off straight down toward the plane
        hanging = direction(held((0.0, 0.0, 0.03)))
        assert np.degrees(np.arccos(np.dot(hanging, [0.0, 0.0, -1.0]))) == pytest.approx(35.0, abs=1.0) and hanging[0] < 0
        # Once the stem is bent 40 degrees, the pull is along the stem, away from the wood
        bent = direction(held((0.03, 0.0, 0.0), bend=45.0))
        assert np.allclose(bent, [-1.0, 0.0, 0.0], atol=1e-6)
        # A picked fruit is carried straight back
        assert tuple(held((0.03, 0.0, 0.0), carrying=1.0)[:3]) == (0.0, 0.0, -1.0)

    def test_holding_pulls_back_and_no_target_retracts(self):
        actions = scripted_actions(observations(arm_observations((0.03, 0, 0), gripped=1.0, carrying=1.0), arm_observations(has_target=0.0)))
        assert tuple(actions[0, :3]) == (0.0, 0.0, -1.0)
        assert tuple(actions[0, 4:7]) == (0.0, 0.0, -1.0)


# ----------------------------------------------------------------------------------------------
# Native tests
# ----------------------------------------------------------------------------------------------

@pytest.fixture
def env(check_native_library):
    pytest.importorskip("stable_baselines3")
    from pyhelios.robotlearning import make_vec_env
    env = make_vec_env("two_arm_apple_harvest", variants=[1], copies_per_variant=1, threads=1, seed=0, config={"episode_seconds": 12})
    yield env
    env.close()


@pytest.mark.native_only
@pytest.mark.slow
def test_arms_cannot_cross_into_each_others_slice(env):
    task = env.task
    assert env.observation_space.shape == (2 * ARM_OBSERVATION_SIZE + 1,) and env.action_space.shape == (8,)
    assert task.robot.joint_names == [f"{arm}_{axis}" for arm in ARMS for axis in "yzx"]
    env.reset()
    # Drive each arm toward the other at full speed, retracted, for 3 s
    push = np.zeros((1, 8), np.float32)
    push[0, 0], push[0, 4] = 1.0, -1.0
    push[0, 2], push[0, 6] = -1.0, -1.0
    lip = task.cup_parameters.lip_radius + task.cup_parameters.lip_thickness
    for _ in range(75):
        env.step(push)
        left, right = task.cups["left"].point()[0], task.cups["right"].point()[0]
        assert left[1] + lip < 0.005 and right[1] - lip > -0.005
    assert left[1] == pytest.approx(task.gantry.slice("left")[1], abs=0.01)
    assert right[1] == pytest.approx(task.gantry.slice("right")[0], abs=0.01)


@pytest.mark.native_only
@pytest.mark.slow
def test_an_untouched_fruit_on_a_settled_tree_reads_no_stem_bend(env):
    """Stem bend is measured from where each fruit hangs once the tree has settled, not from the tree as grown (which read 24 degrees at rest)"""
    task = env.task
    env.reset()
    bends = [task.stem_bend_now(0, link) for link in task.all_candidates[0]]
    assert max(bends) < 3.0, bends


@pytest.mark.native_only
@pytest.mark.slow
def test_candidate_paths_clear_the_settled_wood(env):
    """Every fruit an arm may target has a straight path from the plane that keeps path_clearance from the wood as it hangs once settled"""
    from pyhelios.PhysicsEngine import NearestPlantOrgan
    task = env.task
    engine, articulation_id = env.scenes[0].engine, task.plant.articulation_ids[0]
    wood = NearestPlantOrgan(task.plant.articulations[0], PlantArticulationLinkType.INTERNODE)
    g = task.gantry
    assert g.path_clearance >= task.cup_parameters.lip_radius + task.cup_parameters.lip_thickness + 0.01
    for arm in ARMS:
        for link in task.candidates[arm][0]:
            x, y, z = engine.getLinkPositions(articulation_id, [link], 0)[0]
            xs = np.arange(g.plane_x, x - 0.06, 0.02)
            if xs.size:
                _, _, distances = wood.find_live(np.stack([xs, np.full_like(xs, y), np.full_like(xs, z)], axis=1), engine, articulation_id, 0)
                assert distances.min() >= g.path_clearance - 1e-6, (arm, link, distances.min())


@pytest.mark.native_only
@pytest.mark.slow
def test_trees_are_pruned_of_shoots_that_grow_into_the_ground():
    """Hanging shoots of the fruiting wall grow down through the ground plane (trees 2 and 11), where the ground strikes them on the first
    step (tree 11 diverged); the trees are grown with ground clipping, which prunes such shoots as a grower would"""
    from pyhelios.robotlearning.tasks.two_arm_harvest import screen_tree
    for seed in (2, 11):
        report = screen_tree(seed)
        assert report["links_below_ground"] == [], seed
        assert report["usable"], seed


@pytest.mark.native_only
@pytest.mark.slow
def test_screening_finds_the_task_candidates(env):
    """screen_tree() grows the tree as the task does, so it finds the task's candidate fruit (the task then drops those whose path no
    longer clears the wood once the tree has settled) and a bin no plant link starts inside"""
    from pyhelios.robotlearning.tasks.two_arm_harvest import screen_tree
    report = screen_tree(1)
    for arm in ARMS:
        assert set(env.task.candidates[arm][0]) <= set(report["candidates"][arm])
    assert report["links_in_bin"] == [] and report["usable"]


@pytest.mark.native_only
@pytest.mark.slow
def test_scaled_branch_joints_are_as_compliant_as_the_internodes_they_carry(env):
    """Kept wood joints carry the series stiffness of the welded internodes beyond them; fruit stems get the measured stiffness"""
    task = env.task
    settings = task.plant_physics_parameters[0]
    scales = dict(zip(settings.stiffness_scaled_links, settings.stiffness_scales))
    wood = {link: s for link, s in scales.items() if link in set(settings.flexible_links)}
    assert wood and all(0 < s <= 1 for s in wood.values()) and min(wood.values()) < 0.5
    # Every fruit stem is scaled to the measured 0.05 N m/rad at its spur
    articulation = task.plant.articulations[0]
    types, parents = articulation.getLinkTypes(), articulation.getLinkParents()
    _, children, stiffness, _ = articulation.getJoints()
    K = dict(zip(children.tolist(), stiffness.tolist()))
    stems = [link for link in range(len(types)) if types[link] == PlantArticulationLinkType.PEDUNCLE]
    assert stems and set(stems) <= set(scales)
    for fruit in task.all_candidates[0]:
        stem = int(parents[fruit])
        assert types[stem] == PlantArticulationLinkType.PEDUNCLE and K[stem] * scales[stem] == pytest.approx(task.stem_stiffness, rel=1e-4)


@pytest.mark.native_only
@pytest.mark.slow
def test_plant_joints_have_armature(env, tmp_path):
    """Without joint armature the stiff, light plant links leave the constraint solver badly conditioned (many more iterations)"""
    assert all(p.apply_joint_armature for p in env.task.plant_physics_parameters)
    path = tmp_path / "scene.xml"
    env.scenes[0].engine.writeMJCF(str(path))
    balls = [j for j in ET.parse(path).iter("joint") if j.get("type") == "ball"]
    assert balls and all(float(j.get("armature", 0)) > 0 for j in balls)


@pytest.mark.native_only
@pytest.mark.slow
def test_scripted_controller_picks_fruit(env):
    from pyhelios.robotlearning import evaluate
    records = []
    rates, total = evaluate(env, scripted_actions, 1, records)
    info = records[0][1]
    assert total == 1 and info["outcome"] in ("timeout", "collision")
    assert set(info) >= {"picks", "picks_left", "picks_right", "detached", "dropped", "knocked_off", "slips", "let_go", "skipped", "candidates", "branch_drag_mm", "peak_pull_n", "branches_snapped"}
    assert info["branches_snapped"] >= 0
    assert info["branch_drag_mm"] >= 0 and info["peak_pull_n"] > 0
    # A fruit is skipped after max_slips_per_fruit slips, or when the arm lets go of it
    assert info["skipped"] <= info["slips"] // env.task.max_slips_per_fruit + info["let_go"]
    assert info["picks"] == info["picks_left"] + info["picks_right"]
    assert info["picks"] >= 2, info
    # Every fruit delivered was first taken off the tree by a cup; the rest were dropped or still being carried when the episode ended
    assert info["picks"] + info["dropped"] <= info["detached"] <= info["candidates"]


@pytest.mark.cross_platform
def test_residual_training_adds_the_correction_to_the_scripted_action(monkeypatch):
    """--mode residual steps the simulations with the scripted controller's action for the latest observation plus the scaled correction"""
    pytest.importorskip("stable_baselines3")
    import importlib.util
    import gymnasium
    from pathlib import Path
    from stable_baselines3.common.vec_env import VecEnv
    spec = importlib.util.spec_from_file_location("two_arm_harvest_example", Path(__file__).parent.parent / "docs" / "examples" / "two_arm_harvest.py")
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    monkeypatch.setattr(example, "scripted_actions", lambda observations: np.repeat(observations[:, :1], 2, axis=1))

    class Fake(VecEnv):
        def __init__(self):
            super().__init__(2, gymnasium.spaces.Box(-10, 10, (1,)), gymnasium.spaces.Box(-1, 1, (2,)))
            self.taken, self.counter = [], 0.0

        def reset(self):
            return np.array([[0.1], [0.2]], np.float32)

        def step_async(self, actions):
            self.taken.append(np.array(actions))

        def step_wait(self):
            self.counter += 0.5
            return np.full((2, 1), self.counter, np.float32), np.zeros(2), np.zeros(2, bool), [{}, {}]

        def close(self): pass
        def get_attr(self, name, indices=None): return [None, None]
        def set_attr(self, name, value, indices=None): pass
        def env_method(self, name, *args, indices=None, **kwargs): return [None, None]
        def env_is_wrapped(self, wrapper, indices=None): return [False, False]

    fake = Fake()
    env = example.residual_env(fake, 0.3)
    env.reset()
    env.step(np.array([[1.0, -1.0], [0.0, 0.0]]))
    np.testing.assert_allclose(fake.taken[0], [[0.4, -0.2], [0.2, 0.2]], atol=1e-6)
    env.step(np.array([[1.0, 1.0], [1.0, 1.0]]))  # the scripted action now follows the observation the last step returned
    np.testing.assert_allclose(fake.taken[1], [[0.8, 0.8], [0.8, 0.8]], atol=1e-6)
    env.step(np.array([[1.0, 1.0], [1.0, 1.0]]))
    np.testing.assert_allclose(fake.taken[2], [[1.0, 1.0], [1.0, 1.0]], atol=1e-6)  # clipped to the action range
