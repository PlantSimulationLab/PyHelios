"""
Tests for the three-level harvester task (pyhelios.robotlearning.tasks.three_level_harvest). The cross-platform tests need no native
library; the native ones build a row of trees and are slow.
"""

import xml.etree.ElementTree as ET

import numpy as np
import pytest

from pyhelios.FruitHarvestTask import VacuumCupParameters
from pyhelios.robotlearning.tasks import three_level_harvest as tl
from pyhelios.robotlearning.tasks.three_level_harvest import (ARMS, ThreeLevelHarvester, harvester_mjcf, servos, tree_seeds, tree_positions, row_candidates, hedge,
                                                              scripted_actions, ARM_BLOCK_SIZE, ARM_EXTRA_OBSERVATIONS, GLOBAL_OBSERVATIONS, TRAY_FRONT, TRAY_BACK)
from pyhelios.robotlearning.tasks.two_arm_harvest import ARM_INDEX, ARM_OBSERVATION_SIZE


@pytest.mark.cross_platform
class TestHarvester:

    def test_level_ranges_leave_room_for_the_other_levels(self):
        h = ThreeLevelHarvester()
        assert [h.level_range(i) for i in range(3)] == [pytest.approx((0.3, 2.6)), pytest.approx((0.55, 2.85)), pytest.approx((0.8, 3.1))]
        homes = h.home_heights()
        assert all(h.level_range(i)[0] <= homes[i] <= h.level_range(i)[1] for i in range(3))
        assert all(homes[i + 1] - homes[i] >= h.level_gap for i in range(2))
        with pytest.raises(ValueError):
            h.level_range(3)

    @pytest.mark.parametrize("changes", [dict(stroke=0.0), dict(retract=-0.1), dict(level_gap=0.0), dict(z_min=1.0, z_max=1.4), dict(side_travel=0.5, frame_width=0.8)])
    def test_bad_geometry_is_rejected(self, changes):
        with pytest.raises(ValueError):
            ThreeLevelHarvester(**changes)

    def test_every_arm_servo_reaches_the_arm_speed_within_its_lead(self):
        """
        A joint velocity action keeps a servo's target at most its lead ahead of the joint, so the servo's top speed, where its stiffness
        on that lead balances its damping, is stiffness * lead / damping: an extension servo damped too hard capped the arms' extension at
        0.25 m/s against their 0.4 m/s, adding about 1.5 s to every pick
        """
        for h in (ThreeLevelHarvester(), ThreeLevelHarvester(max_speed=0.6), ThreeLevelHarvester(max_speed=1.0)):
            for joint, stiffness, damping, force, armature in servos(h)[1:]:
                lead = h.max_extension_lead if joint.endswith("_x") else h.max_lead
                assert stiffness * lead / damping >= 1.25 * h.max_speed - 1e-9, (h.max_speed, joint)
        # The default arms keep the servos' own damping, which already reaches their speed
        assert [s[2] for s in servos(ThreeLevelHarvester())] == [tl.SERVOS["platform"][1]] + [tl.SERVOS[axis][1] for _ in ARMS for axis in "zyx"]

    def test_model_joints_ranges_tendons_and_trays(self):
        h = ThreeLevelHarvester()
        root = ET.fromstring(harvester_mjcf(h, VacuumCupParameters()))
        joints = {j.get("name"): j for j in root.iter("joint") if j.get("name")}
        assert list(joints)[0] == "platform_y"
        for i, arm in enumerate(ARMS):
            z = joints[f"{arm}_z"]
            low, high = (float(v) for v in z.get("range").split())
            assert (low, high) == pytest.approx(h.level_range(i))
            assert float(z.get("ref")) == pytest.approx(h.home_heights()[i])
            assert tuple(float(v) for v in joints[f"{arm}_y"].get("range").split()) == pytest.approx((-h.side_travel, h.side_travel))
            assert tuple(float(v) for v in joints[f"{arm}_x"].get("range").split()) == pytest.approx((-h.retract, h.stroke))
        # One tendon per pair of adjacent levels, holding the upper at least level_gap above the lower
        tendons = list(root.iter("fixed"))
        assert len(tendons) == len(ARMS) - 1
        for i, tendon in enumerate(tendons):
            assert float(tendon.get("range").split()[0]) == pytest.approx(h.level_gap)
            coefficients = {j.get("joint"): float(j.get("coef")) for j in tendon.iter("joint")}
            assert coefficients == {f"{ARMS[i + 1]}_z": 1.0, f"{ARMS[i]}_z": -1.0}
        # The trays stand behind the arms' plane, clear of the trees
        assert TRAY_FRONT < 0 and TRAY_BACK > 0
        assert [s[0] for s in servos(h)] == ["platform_y"] + [f"{arm}_{axis}" for arm in ARMS for axis in "zyx"]

    def test_starting_heights_keep_every_level_in_range_and_apart(self):
        from pyhelios.robotlearning.tasks.three_level_harvest import starting_heights
        h = ThreeLevelHarvester()
        class Draws:
            """Random numbers that put every level near the top of its range, the rare case where the gaps push the upper levels out of theirs"""
            def uniform(self, low, high, size):
                return np.array([0.999, 0.9995, 1.0])[:size]

        rngs = [Draws()] + [np.random.default_rng(seed) for seed in range(200)]
        for rng in rngs:
            z = starting_heights(rng, h)
            for k in range(len(ARMS)):
                low, high = h.level_range(k)
                assert low - 1e-9 <= z[k] <= high + 1e-9, (k, z)
            for k in range(1, len(ARMS)):
                assert z[k] - z[k - 1] >= h.level_gap - 1e-9, z

    def test_drawing_leaves_needs_the_harvester_shown(self):
        with pytest.raises(ValueError):
            tl.ThreeLevelAppleHarvest({"show_leaves": True})
        assert tl.ThreeLevelAppleHarvest({"show": True, "show_leaves": True}).show_leaves
        assert tl.ThreeLevelAppleHarvest({"start_at_row_start": True}).start_at_row_start and not tl.ThreeLevelAppleHarvest({}).start_at_row_start

    def test_tree_seeds_and_positions(self):
        assert tree_seeds(33, 3) == [99, 100, 101]
        assert tree_positions(3, 0.9) == pytest.approx([-0.9, 0.0, 0.9])
        assert tree_positions(1, 0.9) == pytest.approx([0.0])


@pytest.mark.cross_platform
class TestCandidates:

    def test_fruit_must_be_on_the_harvester_side_within_reach_and_height(self):
        from pyhelios.PhysicsEngine import PlantArticulationLinkType as T
        h = ThreeLevelHarvester()
        positions = np.array([[-0.3, 0.0, 1.0], [0.3, 0.0, 1.0], [-0.3, 0.0, 3.3], [-0.65, 0.0, 1.0], [-0.3, 0.2, 0.5], [-0.3, 0.0, 1.2]])
        types = np.array([T.FRUIT] * 5 + [T.INTERNODE], int)
        assert row_candidates(positions, types, h) == [0, 4]

    def test_wood_in_the_way_rules_a_fruit_out(self):
        from pyhelios.PhysicsEngine import PlantArticulationLinkType as T

        class Wood:
            """Wood at one point: distances from it"""
            def __init__(self, point):
                self.point = np.asarray(point)

            def find(self, points):
                d = np.linalg.norm(np.asarray(points) - self.point, axis=1)
                return None, None, d

        h = ThreeLevelHarvester()
        positions = np.array([[-0.2, 0.0, 1.0]])
        types = np.array([T.FRUIT], int)
        assert row_candidates(positions, types, h, [Wood([-0.5, 0.0, 1.0])]) == []  # on the path
        assert row_candidates(positions, types, h, [Wood([-0.5, 0.3, 1.0])]) == [0]  # well beside it


@pytest.mark.cross_platform
class TestHedge:

    class Plants:
        """A stand-in for PlantArchitecture: shoots are straight lines of nodes 0.1 m apart; pruning at a node keeps the nodes before it"""
        def __init__(self, shoots):
            self.shoots = {k: np.asarray(v, float) for k, v in shoots.items()}  # shoot -> vertices (nodes + 1)
            self.cuts = []

        def getShootHierarchyMap(self, plant):
            return {0: [k for k in self.shoots if k != 0]}

        def getShootInternodeVertices(self, plant, shoot):
            if shoot not in self.shoots:
                raise RuntimeError("no such shoot")
            return [tuple(v) for v in self.shoots[shoot]]

        def getShootNodeCount(self, plant, shoot):
            return len(self.shoots[shoot]) - 1

        def pruneBranch(self, plant, shoot, node):
            self.cuts.append((shoot, node))
            self.shoots[shoot] = self.shoots[shoot][:node + 1]

    def test_a_failing_plant_query_is_not_hidden(self):
        """A plant that cannot be read must raise, not come back unhedged as if nothing reached beyond the hedge line"""
        plants = self.Plants({0: [(0, 0, 0), (0, 0, 0.1)], 1: [(0, 0, 0.1), (0.9, 0, 0.1)]})
        def broken(plant, shoot):
            raise RuntimeError("PlantArchitecture has been destroyed")
        plants.getShootInternodeVertices = broken
        with pytest.raises(RuntimeError, match="destroyed"):
            hedge(plants, 0, 0.62)

    def test_shoots_are_cut_back_to_the_hedge_line_on_both_sides(self):
        line = lambda x0, x1: [[x, 0.0, 1.0] for x in np.linspace(x0, x1, int(round(abs(x1 - x0) / 0.1)) + 1)]
        plants = self.Plants({0: line(0.0, 0.3), 1: line(0.0, 0.9), 2: line(0.0, -0.8), 3: line(0.0, 0.5)})
        cuts = hedge(plants, 0, 0.62)
        assert cuts == 2
        for vertices in plants.shoots.values():
            assert np.abs(vertices[:, 0]).max() <= 0.62 + 1e-9
        assert len(plants.shoots[3]) == 6  # within the hedge: untouched


@pytest.mark.cross_platform
class TestScriptedActions:

    def blocks(self, n=2):
        return np.zeros((n, len(ARMS) * ARM_BLOCK_SIZE + sum(k for _, k in GLOBAL_OBSERVATIONS)), np.float32)

    def test_platform_speed_is_fed_forward_while_tracking(self):
        obs = self.blocks()
        obs[:, len(ARMS) * ARM_BLOCK_SIZE] = 0.5  # 0.05 m/s
        start = ARM_INDEX["has_target"].start
        obs[0, start] = 1.0  # bottom arm of copy 0 has a target lined up with it
        actions = scripted_actions(obs)
        assert actions.shape == (2, 12)
        assert actions[0, 0] == pytest.approx(-0.05 / 0.4, abs=1e-6)
        assert actions[1, 0] == pytest.approx(0.0)

    def test_an_arm_carrying_a_fruit_out_of_the_canopy_keeps_pace_with_the_row(self):
        """Carrying a picked fruit back while still 0.3 m into the canopy, the arm must counter the platform's motion, or its tube sweeps
        along the row through the branches (which tripped the middle arm's protective stop at 0.1 m/s)"""
        obs = self.blocks(1)
        obs[:, len(ARMS) * ARM_BLOCK_SIZE] = 1.0  # 0.1 m/s
        for name in ("has_target", "gripped", "carrying"):
            obs[0, ARM_INDEX[name].start] = 1.0
        obs[0, ARM_INDEX["joints"].start + 2] = 0.3  # extended 0.3 m
        actions = scripted_actions(obs)
        assert actions[0, 0] == pytest.approx(-0.1 / 0.4, abs=1e-6)
        assert actions[0, 2] < 0  # retracting

    def test_an_arm_whose_fruit_is_settling_lines_up_for_the_next_but_does_not_extend(self):
        """While the fruit it let go falls into its tray, an arm may move up, down or along the row toward its next fruit, but extending
        would push the falling fruit out over the tray's lip (as the middle arm did), and sealing could pick it up again"""
        obs = self.blocks(2)
        extra = {name: k for k, (name, _) in enumerate(ARM_EXTRA_OBSERVATIONS)}
        middle = ARM_BLOCK_SIZE
        for row, settling in enumerate((0.5, 0.0)):
            obs[row, middle + ARM_INDEX["has_target"].start] = 1.0
            obs[row, middle + ARM_INDEX["to_target"].start] = 0.4  # the next fruit 0.4 m ahead, at the arm's height and place
            obs[row, middle + ARM_INDEX["joints"].start + 2] = -0.14
            obs[row, middle + ARM_OBSERVATION_SIZE + extra["settling"]] = settling
        actions = scripted_actions(obs)
        assert actions[0, 4 + 2] == -1.0 and actions[0, 4 + 3] == -1.0  # settling: no extending, no sealing
        assert actions[1, 4 + 2] > 0  # settled: extends toward the next fruit
        obs[0, middle + ARM_INDEX["to_target"].start + 2] = 0.3  # the next fruit 0.3 m higher: it still moves up toward it
        assert scripted_actions(obs)[0, 4 + 1] > 0

    def test_an_idle_arm_moves_to_the_middle_of_its_room(self):
        obs = self.blocks(1)
        extra = {name: k for k, (name, _) in enumerate(ARM_EXTRA_OBSERVATIONS)}
        middle = ARM_BLOCK_SIZE
        obs[0, middle + ARM_OBSERVATION_SIZE + extra["room_below"]] = 0.05
        obs[0, middle + ARM_OBSERVATION_SIZE + extra["room_above"]] = 0.45
        actions = scripted_actions(obs)
        assert actions[0, 4 + 1] > 0  # up, toward the middle
        assert actions[0, 4 + 2] < 0  # retracting

    def test_an_arm_sent_to_wait_while_in_the_canopy_retracts_before_moving_up_or_down(self):
        """An arm that loses its fruit 0.4 m into the canopy and is given a later one (or none) must come straight out before moving to
        the middle of its room, or it sweeps up or down through the branches (which tripped the top arm's protective stop on row 38)"""
        obs = self.blocks(2)
        extra = {name: k for k, (name, _) in enumerate(ARM_EXTRA_OBSERVATIONS)}
        top = 2 * ARM_BLOCK_SIZE
        for row, (has_target, wait) in enumerate(((1.0, 0.22), (0.0, 0.0))):
            obs[row, top + ARM_INDEX["has_target"].start] = has_target
            obs[row, top + ARM_INDEX["to_target"].start + 2] = 0.28 * has_target
            obs[row, top + ARM_INDEX["joints"].start + 2] = 0.4
            obs[row, top + ARM_OBSERVATION_SIZE + extra["room_below"]] = 0.05
            obs[row, top + ARM_OBSERVATION_SIZE + extra["room_above"]] = 0.45
            obs[row, top + ARM_OBSERVATION_SIZE + extra["wait"]] = wait
        actions = scripted_actions(obs)
        for row in range(2):
            assert actions[row, 8 + 1] == 0.0 and actions[row, 8 + 2] == -1.0, actions[row, 8:12]

    def test_an_arm_not_yet_due_to_set_off_waits_in_the_middle_of_its_room(self):
        """With a target 0.3 m below but 4 s before the plan has it set off, the middle arm moves up to the middle of its room and stays
        retracted, out of its neighbors' way, rather than parking at the target's height"""
        obs = self.blocks(2)
        extra = {name: k for k, (name, _) in enumerate(ARM_EXTRA_OBSERVATIONS)}
        middle = ARM_BLOCK_SIZE
        for row, wait in enumerate((0.4, 0.0)):
            obs[row, middle + ARM_INDEX["has_target"].start] = 1.0
            obs[row, middle + ARM_INDEX["to_target"].start + 2] = -0.3
            obs[row, middle + ARM_OBSERVATION_SIZE + extra["room_below"]] = 0.05
            obs[row, middle + ARM_OBSERVATION_SIZE + extra["room_above"]] = 0.45
            obs[row, middle + ARM_OBSERVATION_SIZE + extra["wait"]] = wait
        actions = scripted_actions(obs)
        assert actions[0, 4 + 1] > 0 and actions[0, 4 + 2] == -1.0  # waiting: up, toward the middle, and retracted
        assert actions[1, 4 + 1] < 0  # due: down, toward its target


@pytest.mark.native_only
@pytest.mark.slow
class TestThreeLevelTask:

    @pytest.fixture(scope="class")
    def env(self):
        pytest.importorskip("gymnasium")
        from pyhelios.robotlearning import make_vec_env
        environment = make_vec_env("three_level_apple_harvest", variants=[33], copies_per_variant=1, threads=1, seed=1,
                                   config={"episode_seconds": 12, "speed_range": (0.05, 0.05)})
        yield environment
        environment.close()

    def test_a_scripted_episode_picks_without_breaking_wood_or_letting_levels_cross(self, env):
        task = env.task
        h = task.harvester
        assert env.action_space.shape == (12,)
        assert env.observation_space.shape == (len(ARMS) * ARM_BLOCK_SIZE + 2,)
        obs = env.reset()
        start_y = task.robot.joint_positions()[0, 0]
        least_gap = np.inf
        info = None
        for _ in range(task.max_steps + 2):
            obs, reward, done, infos = env.step(scripted_actions(obs))
            q = task.robot.joint_positions()[0]
            z = [q[1 + 3 * k] for k in range(len(ARMS))]
            least_gap = min(least_gap, min(z[k + 1] - z[k] for k in range(len(ARMS) - 1)))
            if done[0]:
                info = infos[0]
                break
        assert info is not None and info["outcome"] == "timeout"
        assert least_gap >= h.level_gap - 0.01  # the tendons hold the levels apart
        assert info["picks"] >= 1
        # A pull loads the spur the fruit hangs from to most of the strength of green apple wood (50 MPa), so now and then a thin spur
        # breaks while an arm pulls; wood broken at any other time, or fruit knocked off without being held, would mean an arm or the
        # frame sweeping through the canopy
        assert info["branches_snapped"] == info["snapped_while_pulling"]
        assert info["knocked_off"] == 0
        assert info["solves"] >= 1 and info["mean_solve_ms"] < 500
        for pick in info["pick_log"]:
            assert pick["assigned"] <= pick["sealed"] <= pick["detached"] <= pick["delivered"]
            # A pick counts only once the fruit has been let go over the tray and has come to rest in it, not when it is let go (a fruit
            # let go can still roll out over the tray's lip)
            assert pick["delivered"] - pick["released"] >= env.task.settle_seconds - 1e-6

    def test_an_untouched_fruit_on_a_settled_tree_reads_no_stem_bend(self, env):
        task = env.task
        env.reset()
        bends = [task.stem_bend_now(0, i) for i in range(len(task.fruit[0]))]
        assert max(bends) < 3.0, bends

    def test_the_platform_drives_at_its_speed(self, env):
        """With the arms holding still, the platform keeps its speed once under way (from rest it settles a few millimetres behind its
        target). Arms pulling fruit push back on it along the row and can slow it briefly, which is not what this measures."""
        task = env.task
        env.reset()
        still = np.zeros((env.num_envs, env.action_space.shape[0]), np.float32)
        for _ in range(25):  # 1 s
            env.step(still)
        y0 = task.robot.joint_positions()[0, 0]
        for _ in range(50):  # 2 s
            env.step(still)
        y1 = task.robot.joint_positions()[0, 0]
        assert (y1 - y0) / 2.0 == pytest.approx(0.05, rel=0.01)


@pytest.mark.native_only
@pytest.mark.slow
def test_row_screening_rejects_a_row_with_a_tree_touching_the_ground():
    """Row 34 holds tree 103, whose newest internode still touches the ground after ground clipping; the task would refuse to build it"""
    from pyhelios.robotlearning.tasks.three_level_harvest import screen_row
    good, bad = screen_row(33), screen_row(34)
    assert good["usable"] and sum(good["candidates"]) > 0 and not any(good["links_below_ground"])
    assert not bad["usable"] and bad["links_below_ground"][1] > 0
