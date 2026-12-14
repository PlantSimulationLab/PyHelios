"""
Tests for pyhelios.robotlearning: RobotTask, Outcomes, the HeliosVecEnv built from a task, evaluation, recording, movies and ONNX export.

The native tests use a reach-and-grip task with the planar arm of test_robotics_components.py and a fruit hanging from a fixed point.
(The file name contains "robotics" so that the conftest skips its native tests when the robotics plug-in is not built.)
"""

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from pyhelios.robotlearning.task import Outcomes, RobotTask, register_task, get_task
from pyhelios.robotlearning.evaluation import wilson_interval, report
from pyhelios.types import vec3

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))


# ----------------------------------------------------------------------------------------------
# Tests that need no native library
# ----------------------------------------------------------------------------------------------

@pytest.mark.cross_platform
class TestOutcomes:

    def test_first_outcome_wins(self):
        outcomes = Outcomes(success=[True, False, True, False], slipped=[False, True, True, False])
        assert outcomes.first().tolist() == ["success", "slipped", "success", ""]
        assert outcomes.any().tolist() == [True, True, True, False]
        assert outcomes.is_("slipped").tolist() == [False, True, False, False]
        assert outcomes.failed().tolist() == [False, True, False, False]
        assert outcomes.count == 4

    def test_mismatched_and_unknown(self):
        with pytest.raises(ValueError):
            Outcomes(success=[True], slipped=[True, False])
        with pytest.raises(ValueError):
            Outcomes()
        with pytest.raises(KeyError):
            Outcomes(success=[True]).is_("knocked_off")

    def test_registration(self):
        @register_task("test_registered_task")
        class Registered(RobotTask):
            pass

        assert get_task("test_registered_task") is Registered
        with pytest.raises(KeyError):
            get_task("no_such_task")
        with pytest.raises(TypeError):
            register_task("not_a_task")(object)

    def test_wilson_interval(self):
        low, high = wilson_interval(146, 240)
        assert low == pytest.approx(0.545, abs=0.002) and high == pytest.approx(0.668, abs=0.002)
        assert wilson_interval(0, 0) == (0.0, 1.0)
        assert "success: 50.0%" in report({"success": 0.5, "timeout": 0.5}, 10)

    def test_evaluate_needs_at_least_one_episode(self):
        from pyhelios.robotlearning import evaluate

        class NoEnv:
            num_envs = 2
            outcome_names = ["success"]

            def reset(self):
                raise AssertionError("evaluate() must check its arguments before stepping")

        with pytest.raises(ValueError):
            evaluate(NoEnv(), lambda obs: obs, 0)

    def test_base_task_methods_must_be_written(self):
        task = RobotTask({"a": 1})
        assert task.config == {"a": 1}
        for call in (lambda: task.build_scene(None, 0), task.define_actions, task.observe, lambda: task.outcome(None), lambda: task.reward(None, None)):
            with pytest.raises(NotImplementedError):
                call()


@pytest.mark.cross_platform
def test_shipped_tasks_are_found_by_name_without_importing_them():
    """make_vec_env("two_arm_apple_harvest", ...) must work in a fresh interpreter that never imported the task's module"""
    code = "from pyhelios.robotlearning.task import get_task; print(get_task('two_arm_apple_harvest').__name__)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip().splitlines()[-1] == "TwoArmAppleHarvest"


@pytest.mark.cross_platform
class TestEarlyValidation:
    """Arguments of components and actions are checked where they are given, not later once every variant's scene is built"""

    def test_nearest_organ_accepts_only_capsule_organs(self):
        from pyhelios.robotlearning.scene import PlantView
        from pyhelios.robotlearning.components import NearestOrgan
        plant = PlantView("plant")
        for organ in ("wood", "internode", "petiole", "peduncle"):
            NearestOrgan(plant, organ)
        for organ in ("leaf", "fruit", "flower"):
            with pytest.raises(ValueError):
                NearestOrgan(plant, organ)

    def test_vacuum_cup_vectors(self):
        from pyhelios.types import RGBcolor
        from pyhelios.robotlearning.components import VacuumCup
        VacuumCup("tool", vec3(0.1, 0, 0), vec3(1, 0, 0))
        with pytest.raises(ValueError):
            VacuumCup("tool", RGBcolor(1, 0, 0))
        with pytest.raises(ValueError):
            VacuumCup("tool", face_center=vec3(0.1, 0, 0), face_normal=RGBcolor(1, 0, 0))
        with pytest.raises(ValueError):
            VacuumCup("tool", vec3(0.1, 0, 0), parameters={"pull_limit": 40})

    def test_parallel_gripper_arguments(self):
        from pyhelios.types import RGBcolor
        from pyhelios.robotlearning.components import ParallelGripper
        from pyhelios.robotlearning.actions import GraspAction
        ParallelGripper("hand", vec3(0, 0, 0.1), vec3(0, 0, 1), ["finger_1", "finger_2"])
        with pytest.raises(ValueError):
            ParallelGripper("hand", RGBcolor(1, 0, 0))
        with pytest.raises(ValueError):
            ParallelGripper("hand", vec3(0, 0, 0.1), approach_axis=RGBcolor(0, 0, 1))
        with pytest.raises(ValueError):
            ParallelGripper("hand", vec3(0, 0, 0.1), finger_joints="finger_1")
        with pytest.raises(ValueError):
            ParallelGripper("hand", vec3(0, 0, 0.1), parameters={"slip_force": 100})
        with pytest.raises(ValueError):
            GraspAction("not a gripper view")

    def test_action_vectors(self):
        from pyhelios.types import RGBcolor, vec2
        from pyhelios.robotlearning.scene import RobotView
        from pyhelios.robotlearning.actions import ToolVelocityAction, JointPositionAction
        robot = RobotView("robot")
        ToolVelocityAction(robot, 0.3, axis=vec3(1, 0, 0), axis_away_from_pivot=(vec3(0, 0, 0), "drive"))
        with pytest.raises(ValueError):
            ToolVelocityAction(robot, 0.3, 0.05, [], RGBcolor(1, 0, 0))
        with pytest.raises(ValueError):
            ToolVelocityAction(robot, 0.3, axis_away_from_pivot=(RGBcolor(0, 0, 0), "drive"))
        with pytest.raises(ValueError):
            ToolVelocityAction("robot", 0.3)
        JointPositionAction(robot, ["shoulder"], [vec2(-1, 1)])
        with pytest.raises(ValueError):
            JointPositionAction(robot, ["shoulder"], [(-1, 1)])


# ----------------------------------------------------------------------------------------------
# Native tests
# ----------------------------------------------------------------------------------------------

def reach_grip_task_class():
    from test_robotics_components import add_arm_servos, make_fruit
    from pyhelios.robotlearning.components import VacuumCup, ContactByOrgan, ProtectiveStop
    from pyhelios.robotlearning.actions import ToolVelocityAction, GripAction
    from pyhelios import VacuumCupParameters

    cup_parameters = VacuumCupParameters()
    radius = 0.03
    reach = radius + cup_parameters.lip_thickness
    seat_distance = float(np.sqrt(reach ** 2 - cup_parameters.lip_radius ** 2))

    class ReachGripTask(RobotTask):
        """Reach a fruit hanging in front of a planar arm and seal the cup on it. Each variant hangs the fruit at its own height."""

        control_hz = 25.0
        max_steps = 30
        seat = seat_distance

        def build_scene(self, scene, variant):
            height = 0.2 + 0.05 * variant
            self.fruit = scene.engine.addArticulation(make_fruit(vec3(0.55 + seat_distance, 0, height), radius))
            servos = [("slide", 5000.0, 500.0, 0.0, 5.0), ("shoulder", 500.0, 50.0, 0.0, 0.5), ("elbow", 500.0, 50.0, 0.0, 0.5), ("wrist", 100.0, 10.0, 0.0, 0.1)]
            self.robot = scene.add_robot(self.config["arm_file"], name="arm", servos=servos, tool=("tool", vec3(0.1, 0, 0), vec3(1, 0, 0)))
            self.cup = self.robot.add(VacuumCup("tool", vec3(0.1, 0, 0), vec3(1, 0, 0), cup_parameters))
            self.contact = self.robot.add(ContactByOrgan("base"))
            self.stop = self.robot.add(ProtectiveStop(self.contact, 50.0))

        def define_actions(self):
            return [ToolVelocityAction(self.robot, 0.3, 0.05, locked_joints=["slide"], axis=vec3(1, 0, 0)), GripAction(self.cup)]

        def setup(self, env):
            self.links = np.ones(env.num_envs, np.uint32)
            robot = self.robot.per_variant[0]
            converged, joints, _, _ = robot.solveInverseKinematics(vec3(0.45, 0, 0.05), vec3(1, 0, 0), ["slide"])
            assert converged
            self.start = np.tile(joints, (env.num_envs, 1))

        def reset(self, ids, rng):
            self.robot.set_joint_positions(ids, self.start[ids])
            self.cup.set_target(ids, self.fruit, self.links[ids])

        def fruit_position(self):
            return self.env.simulations.getLinkPositionAll(self.fruit, self.links)

        def observe(self):
            return {"to_fruit": self.fruit_position() - self.cup.point(), "gripped": self.cup.gripped().astype(np.float32)}

        def outcome(self, events):
            return Outcomes(success=self.cup.gripped(), protective_stop=self.stop.stopped())

        def reward(self, observation, outcomes):
            return -np.linalg.norm(observation["to_fruit"], axis=1) + 5.0 * outcomes.is_("success")

    return ReachGripTask


def scripted_reach(observations):
    """Head for the point where the fruit seats in the cup's mouth, with the grip always on"""
    actions = np.zeros((observations.shape[0], 4), np.float32)
    target = observations[:, :3] - np.array([reach_grip_task_class().seat, 0, 0], np.float32)
    actions[:, :3] = np.clip(10.0 * target, -1, 1)
    actions[:, 3] = 1.0
    return actions


@pytest.fixture
def env(tmp_path, check_native_library):
    pytest.importorskip("stable_baselines3")
    from test_robotics_components import write_arm
    from pyhelios.robotlearning import make_vec_env
    env = make_vec_env(reach_grip_task_class(), variants=[0, 1], copies_per_variant=2, threads=2, seed=3, config={"arm_file": write_arm(tmp_path)})
    yield env
    env.close()


@pytest.mark.native_only
class TestHeliosVecEnv:

    def test_layout_spaces_and_copies(self, env):
        assert env.num_envs == 4 and env.variant_count == 2
        assert env.copy_variants.tolist() == [0, 0, 1, 1]
        assert env.observation_layout == [("to_fruit", 3), ("gripped", 1)]
        assert env.observation_space.shape == (4,) and env.action_space.shape == (4,)
        assert env.physics_steps_per_control == 20
        observations = env.reset()
        assert observations.shape == (4, 4) and np.all(observations[:, 3] == 0)
        # The fruit hangs higher in the second variant
        assert observations[2, 2] > observations[0, 2]

    def test_scripted_reach_succeeds_and_episodes_restart(self, env):
        from pyhelios.robotlearning import evaluate
        records = []
        rates, total = evaluate(env, scripted_reach, 2, records)
        assert total == 8 and sum(rates.values()) == pytest.approx(1.0)
        assert rates.get("success", 0) >= 0.75
        assert all(info["episode"]["l"] <= 30 for _, info in records)
        timing = env.timing()
        assert timing["steps"] > 0 and timing["native_per_step"] > 0

    def test_timeouts_are_truncations(self, env):
        env.reset()
        for _ in range(30):
            observations, rewards, dones, infos = env.step(np.zeros((4, 4), np.float32))
        assert dones.all()
        assert all(info["outcome"] == "timeout" and info["TimeLimit.truncated"] and not info["is_success"] for info in infos)
        assert all(info["episode"]["l"] == 30 for info in infos)

    def test_seed_reseeds_the_episode_draws(self, env):
        """Stable-Baselines3 calls seed() for PPO(seed=...); the next reset draws episodes from it"""
        env.seed(5)
        env.reset()
        assert env._seeds == [None] * 4
        # The reach task's reset draws nothing, so the generator is where seed 5 starts
        assert env.rng.random() == np.random.default_rng(5).random()

    def test_actions_of_the_wrong_shape(self, env):
        env.reset()
        with pytest.raises(ValueError):
            env.step(np.zeros((4, 3), np.float32))

    def test_every_variant_must_declare_the_same(self, tmp_path, check_native_library):
        pytest.importorskip("stable_baselines3")
        from test_robotics_components import write_arm
        from pyhelios.robotlearning import make_vec_env
        base = reach_grip_task_class()

        class Uneven(base):
            def build_scene(self, scene, variant):
                super().build_scene(scene, variant)
                if variant == 1:
                    from pyhelios.robotlearning.components import ContactByOrgan
                    self.robot.add(ContactByOrgan("base"))

        with pytest.raises(RuntimeError, match="same things in the same order"):
            make_vec_env(Uneven, variants=[0, 1], copies_per_variant=1, threads=1, config={"arm_file": write_arm(tmp_path)})

    def test_record(self, env, tmp_path):
        from pyhelios.robotlearning import record, load_recording
        meta = record(env, scripted_reach, str(tmp_path / "run.npz"), 12)
        meta2, arrays = load_recording(str(tmp_path / "run.npz"))
        assert meta2 == meta and meta["kind"] == "task"
        assert arrays["poses_0"].shape[:2] == (12, 2) and arrays["poses_0"].shape[3] == 7
        assert arrays["dones"].shape == (12, 4)
        # Each copy's last recorded pose is its own: the simulations have not moved since
        for copy in range(env.num_envs):
            variant, instance = int(env.copy_variants[copy]), int(env.copy_instances[copy])
            within = list(np.flatnonzero(env.copy_variants == variant)).index(copy)
            assert np.array_equal(arrays[f"poses_{variant}"][-1, within], env.scenes[variant].engine.getDisplayBodyPoses(instance))
        # The fruit hangs higher in the second variant
        assert not np.array_equal(arrays["poses_0"][0], arrays["poses_1"][0])

    def test_export_leaves_the_model_as_it_was(self, env, tmp_path):
        torch = pytest.importorskip("torch")
        pytest.importorskip("onnxscript")
        from stable_baselines3 import PPO
        from pyhelios.robotlearning import export_policy
        model = PPO("MlpPolicy", env, n_steps=8, batch_size=16, device="cpu", seed=0)
        model.policy.train()
        export_policy(model, str(tmp_path / "policy.onnx"))
        assert model.policy.training

    @pytest.mark.slow
    @pytest.mark.parametrize("algorithm", ["SAC", "TD3", "PPO_squashed"])
    def test_export_matches_predict(self, env, tmp_path, algorithm):
        torch = pytest.importorskip("torch")
        pytest.importorskip("onnxscript")
        ort = pytest.importorskip("onnxruntime")
        import stable_baselines3 as sb3_module
        from pyhelios.robotlearning import export_policy
        torch.set_num_threads(2)
        if algorithm == "PPO_squashed":
            model = sb3_module.PPO("MlpPolicy", env, n_steps=8, batch_size=16, use_sde=True, policy_kwargs=dict(squash_output=True), device="cpu", seed=0)
        else:
            model = getattr(sb3_module, algorithm)("MlpPolicy", env, learning_starts=8, buffer_size=1000, batch_size=16, device="cpu", seed=0)
        model.learn(64)
        if algorithm == "PPO_squashed":
            # Large means, where tanh(x) differs from x, so that a missing squash shows
            with torch.no_grad():
                model.policy.action_net.weight.mul_(50.0)
                model.policy.action_net.bias.fill_(0.8)
        path = tmp_path / "policy.onnx"
        export_policy(model, str(path))
        observations = env.reset()
        expected, _ = model.predict(observations, deterministic=True)
        session = ort.InferenceSession(str(path))
        for _ in range(2):
            got = session.run(["action"], {"observation": observations.astype(np.float32)})[0]
            assert np.allclose(got, expected, atol=1e-5)

    @pytest.mark.slow
    def test_ppo_trains_and_exports_to_onnx(self, env, tmp_path):
        torch = pytest.importorskip("torch")
        pytest.importorskip("onnxscript")
        ort = pytest.importorskip("onnxruntime")
        from stable_baselines3 import PPO
        from pyhelios.robotlearning import sb3, export_policy, read_policy_metadata, check_observation_layout
        torch.set_num_threads(2)
        model = PPO("MlpPolicy", sb3(env), n_steps=16, batch_size=32, n_epochs=2, device="cpu", seed=0)
        model.learn(2048)
        path = tmp_path / "policy.onnx"
        export_policy(model, str(path), env.observation_layout)
        metadata = read_policy_metadata(str(path))
        assert metadata["observation_layout"] == [("to_fruit", 3), ("gripped", 1)]
        check_observation_layout(str(path), env)
        observations = env.reset()
        expected, _ = model.predict(observations, deterministic=True)
        session = ort.InferenceSession(str(path))
        got = session.run(["action"], {"observation": observations.astype(np.float32)})[0]
        assert np.allclose(got, expected, atol=1e-5)
        env.observation_layout = [("other", 4)]
        with pytest.raises(ValueError):
            check_observation_layout(str(path), env)


def gl_rendering_available() -> bool:
    from test_robotics_components import gl_rendering_available as probe
    return probe()


@pytest.mark.native_only
def test_render_movie_frames(env, tmp_path):
    if not gl_rendering_available():
        pytest.skip("No headless OpenGL rendering here (set PYHELIOS_TEST_VISUALIZER=1 on macOS with a display)")
    pytest.importorskip("imageio")
    from pyhelios.robotlearning import record, render_movie, load_recording
    record(env, scripted_reach, str(tmp_path / "run.npz"), 5)
    # The movie of copy 2 (variant 1, instance 0) shows that copy's recorded poses
    engine = env.scenes[1].engine
    shown = []
    original = engine.showDisplayBodyPoses
    engine.showDisplayBodyPoses = lambda poses, instance=0: (shown.append((np.array(poses), instance)), original(poses, instance))
    frames = render_movie(env, str(tmp_path / "run.npz"), str(tmp_path / "frames"), copy=2, eye=vec3(0.3, -1.5, 0.3), look_at=vec3(0.5, 0, 0.1), width=64, height=48)
    assert frames == 5
    assert len(list((tmp_path / "frames").glob("frame_*.png"))) == 5
    _, arrays = load_recording(str(tmp_path / "run.npz"))
    assert [instance for _, instance in shown] == [0] * 5
    for k, (poses, _) in enumerate(shown):
        assert np.array_equal(poses, arrays["poses_1"][k, 0])


@pytest.mark.native_only
def test_scene_checks_plant_position_before_growing(check_native_library):
    from types import SimpleNamespace
    from pyhelios.types import RGBcolor
    from pyhelios.robotlearning.scene import Scene
    scene = Scene(SimpleNamespace(seed=0, views=[], pending=[]), 0, 0)
    with pytest.raises(ValueError):
        scene.add_plant_from_library("tomato", 100, None, RGBcolor(1, 0, 0))
    with pytest.raises(ValueError):
        scene.add_plant_from_library("tomato", 100, position=(0, 0, 0))
    # Nothing was declared, so a correct call can follow
    assert scene._declarations == 0


def falling_fruit_task_class():
    """The reach task with a fruit that comes off at once: an episode succeeds when the fruit has fallen 5 cm, which the next reset undoes"""
    base = reach_grip_task_class()

    class FallingFruit(base):
        max_steps = 40

        def reset(self, ids, rng):
            super().reset(ids, rng)
            self.env.simulations.setDetachForceFor(ids, [self.fruit] * len(ids), self.links[ids], [0.01] * len(ids))
            if not hasattr(self, "rest_height"):
                self.rest_height = self.fruit_position()[:, 2].copy()

        def outcome(self, events):
            return Outcomes(success=self.fruit_position()[:, 2] < self.rest_height - 0.05)

    return FallingFruit


@pytest.mark.native_only
def test_record_saves_finished_copies_as_their_episode_ended(tmp_path, check_native_library):
    pytest.importorskip("stable_baselines3")
    from test_robotics_components import write_arm
    from pyhelios.robotlearning import make_vec_env, record, load_recording
    env = make_vec_env(falling_fruit_task_class(), variants=[0], copies_per_variant=1, threads=1, config={"arm_file": write_arm(tmp_path)})
    try:
        record(env, lambda obs: np.zeros((obs.shape[0], 4), np.float32), str(tmp_path / "run.npz"), 40)
        _, arrays = load_recording(str(tmp_path / "run.npz"))
    finally:
        env.close()
    done_steps = np.flatnonzero(arrays["dones"][:, 0])
    assert done_steps.size >= 1 and arrays["outcomes"][done_steps[0], 0] == "success"
    fruit = env_fruit_body = 1  # display bodies are ['world', 'fruit_body']
    k = done_steps[0]
    # The fruit has fallen in the recorded pose of the step that ended the episode, not jumped back to where the reset puts it
    assert arrays["poses_0"][k, 0, fruit, 2] < arrays["poses_0"][0, 0, fruit, 2] - 0.05
    assert arrays["poses_0"][k + 1, 0, fruit, 2] > arrays["poses_0"][k, 0, fruit, 2] + 0.04


@pytest.mark.native_only
def test_movie_size_and_gif_timing(env, tmp_path):
    if not gl_rendering_available():
        pytest.skip("No headless OpenGL rendering here (set PYHELIOS_TEST_VISUALIZER=1 on macOS with a display)")
    imageio = pytest.importorskip("imageio")
    from PIL import Image
    from pyhelios.robotlearning import record, render_movie
    record(env, scripted_reach, str(tmp_path / "run.npz"), 3)
    render_movie(env, str(tmp_path / "run.npz"), str(tmp_path / "a"), copy=0, width=64, height=48)
    render_movie(env, str(tmp_path / "run.npz"), str(tmp_path / "b"), copy=0, width=32, height=24)
    assert imageio.v3.imread(str(tmp_path / "b" / "frame_00000.png")).shape[:2] == (24, 32)
    render_movie(env, str(tmp_path / "run.npz"), str(tmp_path / "run.gif"), copy=0, width=32, height=24, fps=25)
    # 3 frames at 25 per second last 120 ms (Pillow merges identical frames and adds up their durations)
    from PIL import ImageSequence
    gif = Image.open(str(tmp_path / "run.gif"))
    assert sum(frame.info["duration"] for frame in ImageSequence.Iterator(gif)) == 120
