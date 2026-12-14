"""
Tests for the robotics plug-in: FruitHarvestTask, its parameters, and the fruit harvest vector environment.

Native tests use a small fruiting plant (a 100-day tomato) that builds in seconds, mirroring
smallHarvestParameters() in helios-core/plugins/robotics/tests/selfTest.cpp.
"""

import ctypes
import os
import re
import subprocess
import sys
import textwrap
import threading
from dataclasses import fields, replace
from pathlib import Path

import numpy as np
import pytest

from pyhelios import (
    FruitHarvestTask,
    FruitHarvestTaskError,
    FruitHarvestTaskParameters,
    FruitHarvestOutcome,
    FruitHarvestEpisodeRecord,
    VacuumCupParameters,
)
from pyhelios.types import vec3, RGBcolor
from pyhelios.wrappers import URoboticsWrapper as robotics_wrapper

REPO_ROOT = Path(__file__).resolve().parent.parent


def small_harvest_parameters(**overrides) -> FruitHarvestTaskParameters:
    """A small fruiting plant for the fruit harvest task, which builds in seconds. Episodes are two control steps long."""
    parameters = FruitHarvestTaskParameters(plant_model="tomato", plant_age=100.0, min_fruit_height=0.0, max_fruit_height=3.0, candidates_per_tree=3,
                                            settling_physics_steps=250, max_control_steps=2)
    return replace(parameters, **overrides)


# ----------------------------------------------------------------------------------------------
# Tests that need no native library
# ----------------------------------------------------------------------------------------------

@pytest.mark.cross_platform
def test_robot_functions_compiled_only_with_plantarchitecture_are_optional():
    """
    A build may have robotics without plantarchitecture. Functions the native robot wrapper compiles only with plantarchitecture must
    not be in URobotWrapper's required prototypes, or a single missing symbol marks the whole robot API unavailable.
    """
    import re
    from pyhelios.wrappers import URobotWrapper
    wrapper = REPO_ROOT / "native" / "src" / "pyhelios_wrapper_robot.cpp"
    if not wrapper.exists():
        pytest.skip("native/src not available in this test environment")
    source = wrapper.read_text(encoding="utf-8")
    plant_only = set()
    for block in re.findall(r"#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE(.*?)#endif", source, re.S):
        plant_only.update(re.findall(r"PYHELIOS_API\s+[\w\s\*]+?\b(\w+)\s*\(", block))
    assert plant_only, "expected plant-only functions in the robot wrapper"
    assert not plant_only & set(URobotWrapper._PROTOTYPES), plant_only & set(URobotWrapper._PROTOTYPES)
    assert plant_only <= set(URobotWrapper._PLANT_PROTOTYPES)


@pytest.mark.cross_platform
@pytest.mark.parametrize("render", ["renderMovieFrame", "renderWristFrame", "renderWristCameras"])
def test_render_buffers_must_be_contiguous_uint8(render):
    """The native renderers write image.size bytes from the buffer's start: a strided view would have pixels written over the rows
    and columns it skips, and another dtype would be miscounted"""
    strided = np.zeros((8, 16, 3), np.uint8)[:, ::2]
    args = {"renderMovieFrame": (0, [], [], [0, 0, 0], [0, 0, 1]), "renderWristFrame": (0, [], []), "renderWristCameras": ()}[render]
    for bad in (strided, np.zeros((8, 8, 3), np.float32)):
        with pytest.raises(ValueError, match="C-contiguous numpy uint8"):
            getattr(robotics_wrapper, render)(None, *args, bad)


@pytest.mark.cross_platform
def test_robotics_asset_check_uses_the_path_helios_reads(monkeypatch, tmp_path):
    """The robotics plug-in finds its robot model only through HELIOS_BUILD: the check before a native call must look there, and fail
    with an actionable message when it is unset, rather than pass on another directory that the native code never reads"""
    from pyhelios.FruitHarvestTask import _robotics_assets, FruitHarvestTaskError
    monkeypatch.delenv("HELIOS_BUILD", raising=False)
    with pytest.raises(FruitHarvestTaskError, match="HELIOS_BUILD"):
        with _robotics_assets():
            pass
    monkeypatch.setenv("HELIOS_BUILD", str(tmp_path))  # a directory without the robotics assets
    with pytest.raises(FruitHarvestTaskError, match="harvest_arm.urdf"):
        with _robotics_assets():
            pass


@pytest.mark.cross_platform
class TestRoboticsMetadata:

    @pytest.mark.parametrize("plugin, symbol", [("physicsengine", "createPhysicsEngine"), ("robotics", "createFruitHarvestTask")])
    def test_plugin_metadata_exists(self, plugin, symbol):
        from pyhelios.config.plugin_metadata import get_plugin_metadata
        metadata = get_plugin_metadata(plugin)
        assert metadata is not None
        assert metadata.name == plugin
        assert symbol in metadata.test_symbols
        assert metadata.gpu_required is False
        assert set(metadata.platforms) == {'windows', 'linux', 'macos'}

    def test_robotics_depends_on_physicsengine_and_plantarchitecture(self):
        from pyhelios.config.plugin_metadata import get_plugin_metadata
        assert set(get_plugin_metadata('robotics').plugin_dependencies) == {'physicsengine', 'plantarchitecture'}

    def test_dependency_resolver_adds_robotics_dependencies(self):
        from pyhelios.config.dependency_resolver import PluginDependencyResolver
        result = PluginDependencyResolver().resolve_dependencies(['robotics'])
        assert {'robotics', 'physicsengine', 'plantarchitecture'} <= set(result.final_plugins)

    @pytest.mark.parametrize("plugin", ["physicsengine", "robotics"])
    def test_plugin_in_integrated_list(self, plugin):
        build_script = REPO_ROOT / 'build_scripts' / 'build_helios.py'
        if not build_script.exists():
            pytest.skip("Build script not available in wheel testing environment (build_scripts/build_helios.py not found)")
        integrated = build_script.read_text().split('INTEGRATED_PLUGINS = [')[1].split(']')[0]
        assert f'"{plugin}"' in integrated

    @pytest.mark.parametrize("plugin, symbol", [("physicsengine", "createPhysicsEngine"), ("robotics", "createFruitHarvestTask")])
    def test_loader_detects_plugin(self, plugin, symbol):
        """The loader's symbol table, not the metadata, decides availability: a missing entry silently skips every native test."""
        import pyhelios.plugins.loader as loader_module
        loader = Path(loader_module.__file__).read_text()
        assert f"'{plugin}': ['{symbol}']" in loader

    def test_wheel_builds_exclude_physicsengine_and_robotics(self):
        script = REPO_ROOT / 'build_scripts' / 'prepare_wheel.py'
        if not script.exists():
            pytest.skip("build_scripts not available in wheel testing environment")
        sys.path.insert(0, str(script.parent))
        try:
            import prepare_wheel
        finally:
            sys.path.pop(0)
        assert prepare_wheel.add_wheel_exclusions(['--buildmode', 'release']) == ['--buildmode', 'release', '--exclude', 'physicsengine', 'robotics']
        assert prepare_wheel.add_wheel_exclusions(['--exclude', 'radiation', '--clean']) == ['--clean', '--exclude', 'radiation', 'physicsengine', 'robotics']
        assert prepare_wheel.add_wheel_exclusions(['--exclude=radiation', '--cmake-args', '-DX=1']) == ['--cmake-args', '-DX=1', '--exclude', 'radiation', 'physicsengine', 'robotics']
        assert prepare_wheel.add_wheel_exclusions(['--plugins', 'visualizer']) == ['--plugins', 'visualizer']

    def test_wheel_plugin_check_agrees_with_wheel_build_exclusions(self):
        """build-wheels.yml fails a wheel missing any plugin get_wheel_plugins() lists, so it must leave out every plugin prepare_wheel.py excludes."""
        from pyhelios.config.plugin_metadata import get_wheel_plugins, get_wheel_excluded_plugins, get_platform_compatible_plugins
        assert {'physicsengine', 'robotics'} <= set(get_wheel_excluded_plugins())
        assert not set(get_wheel_plugins()) & set(get_wheel_excluded_plugins())
        assert set(get_wheel_plugins()) | (set(get_wheel_excluded_plugins()) & set(get_platform_compatible_plugins())) == set(get_platform_compatible_plugins())
        workflow = REPO_ROOT / '.github' / 'workflows' / 'build-wheels.yml'
        if workflow.exists():
            text = workflow.read_text(encoding='utf-8')
            assert 'expected_plugins = get_platform_compatible_plugins()' not in text
            assert 'expected_plugins = get_wheel_plugins()' in text


@pytest.mark.cross_platform
class TestFruitHarvestParameters:

    def test_ctypes_structs_match_c_header(self):
        """Field names, order and types of the ctypes mirrors match native/include/pyhelios_wrapper_robotics.h."""
        header = REPO_ROOT / "native" / "include" / "pyhelios_wrapper_robotics.h"
        if not header.exists():
            pytest.skip("native/include not available in this test environment")
        text = header.read_text()
        macros = dict(re.findall(r"#define (\w+) (\d+)", text))
        scalar = {"float": ctypes.c_float, "int": ctypes.c_int, "unsigned int": ctypes.c_uint, "char": ctypes.c_char}
        mirrors = {"PyHeliosVacuumCupParameters": robotics_wrapper.CVacuumCupParameters,
                   "PyHeliosFruitHarvestTaskParameters": robotics_wrapper.CFruitHarvestTaskParameters,
                   "PyHeliosFruitHarvestEpisodeRecord": robotics_wrapper.CFruitHarvestEpisodeRecord,
                   "PyHeliosFruitHarvestCameraView": robotics_wrapper.CFruitHarvestCameraView}
        parsed = re.findall(r"typedef struct \{(.*?)\} (\w+);", text, flags=re.S)
        assert {name for _, name in parsed} == set(mirrors)
        for body, name in parsed:
            fields_ = []
            for line in body.splitlines():
                m = re.match(r"\s*(unsigned int|float|int|char|PyHelios\w+)\s+(\w+)(?:\[(\w+)\])?;", line)
                if not m:
                    continue
                type_name, field_name, count = m.groups()
                c_type = mirrors[type_name] if type_name in mirrors else scalar[type_name]
                if count is not None:
                    c_type = c_type * int(macros.get(count, count))
                fields_.append((field_name, c_type))
            mirror_fields = list(mirrors[name]._fields_)
            assert [f[0] for f in fields_] == [f[0] for f in mirror_fields], name
            for (field_name, expected), (_, actual) in zip(fields_, mirror_fields):
                assert ctypes.sizeof(expected) == ctypes.sizeof(actual) and getattr(expected, '_type_', expected) == getattr(actual, '_type_', actual), f"{name}.{field_name}"

    def test_vacuum_cup_dataclass_matches_mirror(self):
        assert [f.name for f in fields(VacuumCupParameters)] == [f[0] for f in robotics_wrapper.CVacuumCupParameters._fields_]

    def test_parameters_cover_every_mirror_field(self):
        mirror = {f[0] for f in robotics_wrapper.CFruitHarvestTaskParameters._fields_} - {"start_pose_count"}
        assert {f.name for f in fields(FruitHarvestTaskParameters)} == mirror

    def test_to_c_and_back(self):
        parameters = small_harvest_parameters(robot_base=vec3(-1.2, 0.5, 0.1), start_pose=[0.1, 2, 3, 4, 5, 6, 7], leaves=True, cup=VacuumCupParameters(pull_limit=33.0))
        back = FruitHarvestTaskParameters._from_c(parameters._to_c())
        assert back.plant_model == "tomato"
        assert back.leaves is True and back.show_arm is False
        assert back.max_control_steps == 2 and back.candidates_per_tree == 3
        assert (back.robot_base.x, back.robot_base.y, back.robot_base.z) == pytest.approx((-1.2, 0.5, 0.1))
        assert back.start_pose == pytest.approx([0.1, 2, 3, 4, 5, 6, 7])
        assert back.cup.pull_limit == pytest.approx(33.0)
        assert back.plant_age == pytest.approx(100.0)

    @pytest.mark.parametrize("overrides", [
        {"robot_base": RGBcolor(1, 0, 0)},
        {"robot_base": (-1.55, 0, 0)},
        {"plant_model": 7},
        {"plant_model": "x" * 300},
        {"leaves": 1},
        {"start_pose": "0,0,110"},
        {"start_pose": [0.0] * 17},
        {"start_pose": [0, 0, "a"]},
        {"cup": {"pull_limit": 40}},
        {"max_control_steps": 2.5},
        {"candidates_per_tree": -1},
        {"plant_age": "old"},
    ])
    def test_wrong_types_are_rejected(self, overrides):
        with pytest.raises(ValueError):
            replace(FruitHarvestTaskParameters(), **overrides).validate()

    @pytest.mark.parametrize("overrides", [{"plant_age": float("nan")}, {"fruit_mass": float("inf")}, {"start_pose": [0, 0, float("nan"), 0, 0, 0]},
                                           {"max_control_steps": 2 ** 32}])
    def test_non_finite_and_overflowing_values_are_rejected(self, overrides):
        with pytest.raises(ValueError):
            replace(FruitHarvestTaskParameters(), **overrides).validate()

    @pytest.mark.parametrize("kwargs", [{"seed": 2 ** 32}, {"copies_per_tree": 2 ** 32}, {"thread_count": 2 ** 40}])
    def test_constructor_rejects_values_that_would_wrap(self, kwargs):
        with pytest.raises(ValueError):
            FruitHarvestTask([1], **kwargs)
        with pytest.raises(ValueError):
            FruitHarvestTask([2 ** 31], 1)

    def test_cup_wrong_types_are_rejected(self):
        with pytest.raises(ValueError, match="pull_limit"):
            VacuumCupParameters(pull_limit="strong").validate()

    @pytest.mark.parametrize("args, kwargs", [
        (("301",), {}),
        (([301.5],), {}),
        (([301], -1), {}),
        (([301],), {"copies_per_tree": True}),
        (([301],), {"parameters": VacuumCupParameters()}),
        (([301], 1, 0, 0, VacuumCupParameters()), {}),
    ])
    def test_constructor_rejects_wrong_types_positionally_and_by_keyword(self, args, kwargs):
        """Argument types are checked before the plug-in, so this holds with or without the native library."""
        with pytest.raises(ValueError):
            FruitHarvestTask(*args, **kwargs)

    def test_outcome_values(self):
        assert [int(o) for o in FruitHarvestOutcome] == [0, 1, 2, 3, 4, 5]
        assert FruitHarvestOutcome.COLLISION.name == "COLLISION"


@pytest.mark.cross_platform
class TestScriptedController:

    def test_shape_and_grip(self):
        from pyhelios.robotlearning import scripted_actions
        rng = np.random.default_rng(3)
        observations = rng.normal(scale=0.2, size=(5, 26)).astype(np.float32)
        observations[:, 16] = 0.0
        actions = scripted_actions(observations)
        assert actions.shape == (5, 4) and actions.dtype == np.float32
        assert np.all(actions[:, 3] == 1.0)

    def test_gripped_copies_pull_straight_out(self):
        from pyhelios.robotlearning import scripted_actions
        observations = np.zeros((2, 26), np.float32)
        observations[:, :3] = [[0.03, 0.0, 0.04], [0.1, 0.2, 0.0]]
        observations[0, 16] = 1.0
        actions = scripted_actions(observations)
        assert actions[0, :3] == pytest.approx(-observations[0, :3] / np.linalg.norm(observations[0, :3]))
        assert not np.allclose(actions[1, :3], -observations[1, :3] / np.linalg.norm(observations[1, :3]))


class _FakeTask:
    """Stands in for the native FruitHarvestTask: three copies whose outcomes are scripted per step."""

    outcome_script = [[0, 0, 0], [0, 1, 2], [3, 0, 0]]

    def __init__(self, tree_seeds, copies_per_tree=1, thread_count=0, seed=0, parameters=None):
        self.parameters = parameters
        self.steps = 0
        self.destroyed = False

    def getMaxControlSteps(self):
        return 250

    def getCopyCount(self):
        return 3

    @staticmethod
    def getObservationSize():
        return 26

    @staticmethod
    def getActionSize():
        return 4

    def reset(self):
        self.steps = 0
        return np.zeros((3, 26), np.float32)

    def step(self, actions):
        assert actions.shape == (3, 4)
        outcomes = np.array(self.outcome_script[self.steps % len(self.outcome_script)], np.int32)
        self.steps += 1
        observations = np.full((3, 26), self.steps, np.float32)
        terminal = np.full((3, 26), -self.steps, np.float32)
        rewards = np.array([1.0, 2.0, 3.0], np.float32)
        return observations, rewards, outcomes, terminal

    def getLastEpisode(self, copy):
        return FruitHarvestEpisodeRecord(1.0, 2.0, 3.0, vec3(0, 0, 1), 4.0, 5.0, 6.0, -1, self.steps)

    def destroy(self):
        self.destroyed = True


@pytest.fixture
def fake_vec_env(monkeypatch):
    pytest.importorskip("stable_baselines3")
    from pyhelios.robotlearning import harvest_env
    monkeypatch.setattr(harvest_env, "FruitHarvestTask", _FakeTask)
    env = harvest_env.FruitHarvestVecEnv([1], copies_per_tree=3, threads=1, seed=0)
    yield env
    env.close()


@pytest.mark.cross_platform
class TestFruitHarvestVecEnvContract:
    """The mapping of the task's immediate resets onto Stable-Baselines3's VecEnv, against a fake task."""

    def test_spaces_and_counts(self, fake_vec_env):
        assert fake_vec_env.num_envs == 3
        assert fake_vec_env.observation_space.shape == (26,)
        assert fake_vec_env.action_space.shape == (4,)
        assert float(fake_vec_env.action_space.low.min()) == -1.0 and float(fake_vec_env.action_space.high.max()) == 1.0
        assert fake_vec_env.render_mode is None
        assert fake_vec_env.max_steps == 250

    def test_infos_of_finished_episodes(self, fake_vec_env):
        fake_vec_env.reset()
        _, _, dones, infos = fake_vec_env.step(np.zeros((3, 4), np.float32))
        assert not dones.any() and infos == [{}, {}, {}]
        observations, rewards, dones, infos = fake_vec_env.step(np.zeros((3, 4), np.float32))
        assert dones.tolist() == [False, True, True]
        assert infos[0] == {}
        success, timeout = infos[1], infos[2]
        assert success["outcome"] == FruitHarvestOutcome.SUCCESS and success["is_success"] and not success["TimeLimit.truncated"]
        assert timeout["outcome"] == FruitHarvestOutcome.TIMEOUT and not timeout["is_success"] and timeout["TimeLimit.truncated"]
        # The observation returned is the next episode's first; the last one is in the info
        assert np.all(observations[1] == 2) and np.all(success["terminal_observation"] == -2)
        assert success["episode"] == {"r": 4.0, "l": 2, "t": 0.0}
        assert timeout["episode"] == {"r": 6.0, "l": 2, "t": 0.0}

    def test_episode_statistics_restart_after_an_episode(self, fake_vec_env):
        fake_vec_env.reset()
        for _ in range(3):
            _, _, dones, infos = fake_vec_env.step(np.zeros((3, 4), np.float32))
        assert dones.tolist() == [True, False, False]
        assert infos[0]["outcome"] == FruitHarvestOutcome.SLIPPED
        assert infos[0]["episode"]["l"] == 3
        _, _, _, infos = fake_vec_env.step(np.zeros((3, 4), np.float32))
        _, _, _, infos = fake_vec_env.step(np.zeros((3, 4), np.float32))
        # Copy 1 succeeded at step 2 and again at step 5: its second episode is 3 steps long
        assert infos[1]["episode"]["l"] == 3

    def test_get_attr_and_env_method(self, fake_vec_env):
        assert fake_vec_env.get_attr("max_steps") == [250, 250, 250]
        assert fake_vec_env.get_attr("max_steps", indices=1) == [250]
        assert fake_vec_env.env_is_wrapped(object) == [False, False, False]
        with pytest.raises(NotImplementedError):
            fake_vec_env.env_method("reset")

    def test_seed_cannot_change_the_episodes_and_says_so(self, fake_vec_env):
        """The task's episodes are seeded natively by the constructor's seed; seed() (which Stable-Baselines3 calls for PPO(seed=...))
        cannot change them, so the next reset warns instead of silently ignoring it"""
        fake_vec_env.seed(3)
        with pytest.warns(UserWarning, match="constructor"):
            fake_vec_env.reset()
        assert fake_vec_env._seeds == [None, None, None]

    def test_close_destroys_task(self, fake_vec_env):
        task = fake_vec_env.task
        fake_vec_env.close()
        assert task.destroyed

    def test_evaluate_counts_first_episodes_of_each_copy(self, fake_vec_env):
        from pyhelios.robotlearning import evaluate
        records = []
        rates, total = evaluate(fake_vec_env, lambda obs: np.zeros((obs.shape[0], 4), np.float32), 1, records)
        # Copies 1 and 2 finish at step 2 (success, timeout), copy 0 at step 3 (slipped)
        assert total == 3
        assert rates["success"] == pytest.approx(1 / 3) and rates["timeout"] == pytest.approx(1 / 3) and rates["slipped"] == pytest.approx(1 / 3)
        assert sorted(name for name, _ in records) == ["slipped", "success", "timeout"]
        assert all(isinstance(record, FruitHarvestEpisodeRecord) for _, record in records)


# ----------------------------------------------------------------------------------------------
# Native tests
# ----------------------------------------------------------------------------------------------

def gl_rendering_available() -> bool:
    """Whether a headless OpenGL visualizer can be created here, probed in a child process so a failing GL stack cannot take down the test runner."""
    if sys.platform == 'darwin' and os.environ.get('PYHELIOS_TEST_VISUALIZER') != '1':
        return False
    probe = textwrap.dedent("""
        from pyhelios import Visualizer
        with Visualizer(16, 16, headless=True) as v:
            pass
    """)
    try:
        result = subprocess.run([sys.executable, '-c', probe], capture_output=True, timeout=120, cwd=str(REPO_ROOT), env=dict(os.environ, PYTHONPATH=str(REPO_ROOT)))
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


@pytest.fixture
def harvest_task(check_native_library):
    task = FruitHarvestTask([1], copies_per_tree=2, thread_count=2, seed=7, parameters=small_harvest_parameters())
    yield task
    task.destroy()


@pytest.mark.native_only
class TestFruitHarvestTaskNative:

    def test_python_defaults_match_native_defaults(self, check_native_library):
        native = FruitHarvestTask.getDefaultParameters()
        python = FruitHarvestTaskParameters()
        for f in fields(FruitHarvestTaskParameters):
            a, b = getattr(native, f.name), getattr(python, f.name)
            if isinstance(a, vec3):
                assert (a.x, a.y, a.z) == pytest.approx((b.x, b.y, b.z)), f.name
            elif isinstance(a, VacuumCupParameters):
                for g in fields(VacuumCupParameters):
                    assert getattr(a, g.name) == pytest.approx(getattr(b, g.name)), f"cup.{g.name}"
            elif isinstance(a, float):
                assert a == pytest.approx(b, rel=1e-6), f.name
            else:
                assert a == b, f.name

    @pytest.mark.parametrize("args, overrides", [
        (([], 1), {}),
        (([1], 0), {}),
        (([1], 1), {"start_pose": [0.0, 0.0, 110.0]}),
        (([1], 1), {"min_fruit_height": 2.0, "max_fruit_height": 1.0}),
        (([1], 1), {"min_detach_force": 30.0, "max_detach_force": 20.0}),
        (([1], 1), {"candidates_per_tree": 0}),
    ])
    def test_settings_are_checked_before_any_tree_is_built(self, check_native_library, args, overrides):
        with pytest.raises(FruitHarvestTaskError):
            FruitHarvestTask(*args, thread_count=1, seed=0, parameters=small_harvest_parameters(**overrides))

    def test_tree_has_reachable_fruit(self, check_native_library):
        assert FruitHarvestTask.treeHasReachableFruit(1, small_harvest_parameters())
        assert not FruitHarvestTask.treeHasReachableFruit(1, small_harvest_parameters(min_fruit_height=50.0, max_fruit_height=51.0))
        with pytest.raises(FruitHarvestTaskError):
            FruitHarvestTask.treeHasReachableFruit(1, small_harvest_parameters(plant_model=""))

    def test_tree_without_reachable_fruit_cannot_be_used(self, check_native_library):
        with pytest.raises(FruitHarvestTaskError, match="no fruit within reach"):
            FruitHarvestTask([1], 1, 1, 0, small_harvest_parameters(min_fruit_height=50.0, max_fruit_height=51.0))

    def test_copies_reset_step_and_end_their_episodes_together(self, harvest_task):
        task = harvest_task
        parameters = small_harvest_parameters()
        assert task.getCopyCount() == 2
        assert task.getMaxControlSteps() == 2
        assert FruitHarvestTask.getObservationSize() == 26 and FruitHarvestTask.getActionSize() == 4

        with pytest.raises(FruitHarvestTaskError):
            task.step(np.zeros((2, 4), np.float32))
        with pytest.raises(FruitHarvestTaskError):
            task.getLastEpisode(0)
        with pytest.raises(FruitHarvestTaskError):
            task.getLastEpisode(2)

        observations = task.reset()
        assert observations.shape == (2, 26) and np.all(np.isfinite(observations))
        for c in range(2):
            assert np.linalg.norm(observations[c, :3]) > 0.05
            assert observations[c, 16] == 0 and observations[c, 19] == 0
            target = task.getTargetFruitPosition(c)
            assert np.isfinite(target.x)

        with pytest.raises(ValueError):
            task.step(np.zeros((3, 4), np.float32))

        observations, rewards, outcomes, terminal = task.step(np.zeros((2, 4), np.float32))
        assert outcomes.tolist() == [FruitHarvestOutcome.RUNNING] * 2
        assert np.all(np.isfinite(rewards))
        assert observations[:, 19] == pytest.approx([0.5, 0.5])

        observations, rewards, outcomes, terminal = task.step(np.zeros((2, 4), np.float32))
        assert outcomes.tolist() == [FruitHarvestOutcome.TIMEOUT] * 2
        assert terminal[:, 19] == pytest.approx([1.0, 1.0])
        assert np.all(observations[:, 19] == 0)  # already reset

        record = task.getLastEpisode(0)
        assert record.steps == 2 and record.steps_to_grip == -1
        assert parameters.min_detach_force <= record.detach_force <= parameters.max_detach_force

        links = task.getPlantLinkCount(0)
        assert links > 0
        poses, joints = task.getDisplayState(0, last_episode=True)
        assert poses.shape == (links, 7) and joints.shape == (6,)
        assert task.getRestLinkPoses(0).shape == (links, 7)
        names = task.getPlantLinkNames(0)
        assert len(names) == links and all(isinstance(n, str) and n for n in names)

    def test_rows_of_copies_that_go_on_keep_their_terminal_observations(self, check_native_library):
        with FruitHarvestTask([1], 2, 1, 7, small_harvest_parameters(max_control_steps=3)) as task:
            task.reset()
            task.step(np.zeros((2, 4), np.float32))
            task.step(np.zeros((2, 4), np.float32))
            _, _, outcomes, terminal = task.step(np.zeros((2, 4), np.float32))
            assert outcomes.tolist() == [FruitHarvestOutcome.TIMEOUT] * 2
            _, _, outcomes, terminal_after = task.step(np.zeros((2, 4), np.float32))
            assert outcomes.tolist() == [FruitHarvestOutcome.RUNNING] * 2
            assert np.array_equal(terminal_after, terminal)

    def test_parameters_round_trip_through_the_task(self, harvest_task):
        back = harvest_task.getParameters()
        assert back.plant_model == "tomato" and back.max_control_steps == 2 and back.candidates_per_tree == 3
        assert back.start_pose == pytest.approx(FruitHarvestTaskParameters().start_pose)

    def test_same_seed_gives_same_episodes_on_any_thread_count(self, harvest_task):
        first = harvest_task.reset()
        with FruitHarvestTask([1], 2, 1, 7, small_harvest_parameters()) as again:
            assert np.array_equal(again.reset(), first)
        # The random draws continue in each copy, so the next episodes differ
        assert not np.array_equal(harvest_task.reset(), first)

    def test_destroyed_task_raises(self, harvest_task):
        harvest_task.destroy()
        with pytest.raises(FruitHarvestTaskError, match="destroyed"):
            harvest_task.reset()
        harvest_task.destroy()  # a second destroy is a no-op

    def test_follow_through_and_near_start_settings(self, harvest_task):
        harvest_task.setFollowThrough(5)
        harvest_task.setNearStartFraction(0.5)
        with pytest.raises(FruitHarvestTaskError):
            harvest_task.setNearStartFraction(1.5)
        with pytest.raises(ValueError):
            harvest_task.setFollowThrough(-1)


@pytest.mark.native_only
class TestFruitHarvestTaskCameras:

    @pytest.fixture(autouse=True)
    def _require_gl(self, check_native_library):
        if not gl_rendering_available():
            pytest.skip("No headless OpenGL rendering here (set PYHELIOS_TEST_VISUALIZER=1 on macOS with a display)")

    def test_wrist_camera(self, harvest_task):
        task = harvest_task
        with pytest.raises(FruitHarvestTaskError):
            task.renderWristCameras()
        task.enableWristCamera(32, 24)
        task.reset()
        images = task.renderWristCameras()
        assert images.shape == (2, 24, 32, 3) and images.dtype == np.uint8
        assert images.std() > 0
        view = task.measureWristCameraView(0)
        assert 0.0 <= view.target_fruit + view.other_fruit + view.leaves + view.wood <= 1.0 + 1e-6
        with pytest.raises(FruitHarvestTaskError):
            task.enableMovieCamera(32, 24)

    def test_render_from_another_thread_is_refused(self, harvest_task):
        harvest_task.enableWristCamera(16, 16)
        harvest_task.reset()
        errors = []

        def render():
            try:
                harvest_task.renderWristCameras()
            except FruitHarvestTaskError as e:
                errors.append(str(e))

        worker = threading.Thread(target=render)
        worker.start()
        worker.join()
        assert errors and "thread" in errors[0]

    def test_movie_frames(self, harvest_task):
        task = harvest_task
        task.reset()
        task.step(np.zeros((2, 4), np.float32))
        task.step(np.zeros((2, 4), np.float32))
        poses, joints = task.getDisplayState(0, last_episode=True)
        with pytest.raises(FruitHarvestTaskError):
            task.renderMovieFrame(0, poses, joints, vec3(-3, 0, 1.2), vec3(0, 0, 1))
        task.enableMovieCamera(40, 30)
        image = task.renderMovieFrame(0, poses, joints, vec3(-3, 0, 1.2), vec3(0, 0, 1))
        assert image.shape == (30, 40, 3) and image.std() > 0
        assert task.renderWristFrame(0, poses, joints).shape == (30, 40, 3)
        with pytest.raises(ValueError):
            task.renderMovieFrame(0, poses, joints, RGBcolor(1, 0, 0), vec3(0, 0, 1))


@pytest.mark.native_only
@pytest.mark.requires_gpu
@pytest.mark.slow
def test_radiation_movie_frame(check_native_library, tmp_path):
    with FruitHarvestTask([1], 1, 1, 7, small_harvest_parameters(show_arm=True)) as task:
        task.addMovieScenery(0, False)
        task.enableRadiationMovieCameras(32, 24, 16, 12, antialiasing_samples=1)
        task.reset()
        poses, joints = task.getDisplayState(0)
        movie_file, wrist_file = task.renderRadiationMovieFrame(0, poses, joints, vec3(-3, 0, 1.2), vec3(0, 0, 1), str(tmp_path))
        assert Path(movie_file).exists() and Path(wrist_file).exists()


@pytest.mark.native_only
class TestFruitHarvestVecEnvNative:

    @pytest.fixture
    def env(self, check_native_library):
        pytest.importorskip("stable_baselines3")
        from pyhelios.robotlearning import FruitHarvestVecEnv
        env = FruitHarvestVecEnv([1], copies_per_tree=2, threads=2, seed=7, parameters=small_harvest_parameters())
        yield env
        env.close()

    def test_timeouts_are_truncations(self, env):
        env.reset()
        env.step(np.zeros((2, 4), np.float32))
        observations, rewards, dones, infos = env.step(np.zeros((2, 4), np.float32))
        assert dones.tolist() == [True, True]
        assert all(info["TimeLimit.truncated"] and info["outcome"] == FruitHarvestOutcome.TIMEOUT for info in infos)
        assert all(info["terminal_observation"][19] == pytest.approx(1.0) for info in infos)
        assert np.all(observations[:, 19] == 0)

    def test_scripted_evaluation(self, env):
        from pyhelios.robotlearning import evaluate, scripted_actions
        records = []
        rates, total = evaluate(env, scripted_actions, 2, records)
        assert total == 4 and len(records) == 4
        assert sum(rates.values()) == pytest.approx(1.0)

    @pytest.mark.slow
    def test_ppo_trains_with_torch_loaded(self, env):
        """Stable-Baselines3 trains unchanged on the environment, with torch's OpenMP runtime in the same process as libhelios."""
        torch = pytest.importorskip("torch")
        from stable_baselines3 import PPO
        torch.set_num_threads(2)
        model = PPO("MlpPolicy", env, n_steps=8, batch_size=16, n_epochs=1, device="cpu", seed=0)
        model.learn(32)
        actions, _ = model.predict(env.reset(), deterministic=True)
        assert actions.shape == (2, 4) and np.all(np.isfinite(actions))


# Scripted controller on tree 301 (2 copies x 3 episodes, episode seed 2000), in the order the episodes finish. Recorded from
# PyHelios on Linux/gcc after it reproduced all 240 episodes of the Helios C++ sample on trees 301-312, record for record.
PINNED_TREE_301 = [
    ("collision", 54, -1, 25.59515380859375),
    ("success", 83, 82, 15.145184516906738),
    ("collision", 62, -1, 20.838184356689453),
    ("success", 83, 82, 27.443161010742188),
    ("success", 78, 70, 22.2972412109375),
    ("collision", 58, -1, 22.556943893432617),
]


@pytest.mark.native_only
@pytest.mark.linux_only
@pytest.mark.slow
@pytest.mark.skipif(os.environ.get("PYHELIOS_TEST_PINNED_HARVEST") != "1",
                    reason="Opt in with PYHELIOS_TEST_PINNED_HARVEST=1: the records were pinned on one Linux/gcc machine, and other compilers or C libraries can change them")
def test_scripted_controller_reproduces_pinned_apple_episodes(check_native_library):
    """Grows a mature apple tree (minutes, about 0.7 GB)."""
    pytest.importorskip("stable_baselines3")
    from pyhelios.robotlearning import FruitHarvestVecEnv, evaluate, scripted_actions
    env = FruitHarvestVecEnv([301], copies_per_tree=2, threads=2, seed=2000)
    try:
        records = []
        evaluate(env, scripted_actions, 3, records)
    finally:
        env.close()
    got = [(name, r.steps, r.steps_to_grip, r.detach_force) for name, r in records]
    assert [g[:3] for g in got] == [p[:3] for p in PINNED_TREE_301]
    assert [g[3] for g in got] == pytest.approx([p[3] for p in PINNED_TREE_301], rel=1e-6)


@pytest.mark.native_only
def test_scripted_episodes_are_the_same_every_run(check_native_library):
    """The same seeds give the same episodes on every platform (the cross-platform counterpart of the pinned apple episodes)."""
    from pyhelios.robotlearning.harvest import scripted_actions
    parameters = small_harvest_parameters(max_control_steps=40)

    def run(threads):
        with FruitHarvestTask([1], 2, threads, 11, parameters) as task:
            observations = task.reset()
            history = []
            for _ in range(60):
                observations, rewards, outcomes, _ = task.step(scripted_actions(observations))
                history.append((observations.copy(), rewards.copy(), outcomes.copy()))
            return history

    first, second = run(1), run(2)
    for (o1, r1, c1), (o2, r2, c2) in zip(first, second):
        assert np.array_equal(o1, o2) and np.array_equal(r1, r2) and np.array_equal(c1, c2)


@pytest.mark.native_only
class TestFruitHarvestTaskStatics:

    def test_servos_and_cup(self, check_native_library):
        from pyhelios import FruitHarvestJointServo
        servos = FruitHarvestTask.getJointServos()
        assert [s.joint for s in servos] == ["drive", "yaw", "shoulder", "elbow", "wrist", "roll"]
        assert all(isinstance(s, FruitHarvestJointServo) and s.stiffness > 0 and s.force_limit > 0 for s in servos)
        face = FruitHarvestTask.getCupFace()
        assert (face.x, face.y, face.z) == pytest.approx((0.32, 0, 0))

    def test_candidates_flexible_wood_and_plant_physics(self, check_native_library):
        from pyhelios import Context, PlantArchitecture, PlantPhysicsArticulation, PlantArticulationLinkType
        parameters = small_harvest_parameters()
        with Context() as context:
            # Unseeded, the tomato sometimes grows no fruit and there is no candidate to choose
            context.seedRandomGenerator(4)
            plants = PlantArchitecture(context)
            plants.loadPlantModelFromLibrary("tomato")
            plant = plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 100)
            plants.removePlantLeaves(plant)
            plant_physics = FruitHarvestTask.plantArticulationParameters(parameters)
            assert plant_physics.fruit_mass == pytest.approx(parameters.fruit_mass)
            assert plant_physics.elastic_modulus == pytest.approx(parameters.wood_elastic_modulus, rel=1e-6)
            articulation = PlantPhysicsArticulation(plants, plant, plant_physics)
            types = articulation.getLinkTypes()
            candidates = FruitHarvestTask.chooseCandidateFruit(articulation, parameters)
            assert 1 <= len(candidates) <= parameters.candidates_per_tree
            assert all(types[c] == PlantArticulationLinkType.FRUIT for c in candidates)
            flexible = FruitHarvestTask.chooseFlexibleInternodes(articulation, candidates, parameters)
            assert flexible and all(types[i] == PlantArticulationLinkType.INTERNODE for i in flexible)
            parents, children, stiffnesses, dampings = articulation.getJoints()
            assert parents.shape == children.shape == stiffnesses.shape == dampings.shape
            assert np.all(children > parents)
            with pytest.raises(FruitHarvestTaskError):
                FruitHarvestTask.chooseCandidateFruit(articulation, small_harvest_parameters(min_fruit_height=50.0, max_fruit_height=51.0))
            with pytest.raises(ValueError):
                FruitHarvestTask.chooseCandidateFruit("articulation", parameters)


@pytest.mark.native_only
class TestFruitHarvestVecEnvTools:
    """record(), render_movie() and export_policy() on the fruit harvest environment"""

    @pytest.fixture
    def env(self, check_native_library):
        pytest.importorskip("stable_baselines3")
        from pyhelios.robotlearning import FruitHarvestVecEnv
        env = FruitHarvestVecEnv([1], copies_per_tree=2, threads=2, seed=7, parameters=small_harvest_parameters(max_control_steps=4), show_arm=True)
        yield env
        env.close()

    def test_record_and_movie(self, env, tmp_path):
        from pyhelios.robotlearning import record, load_recording, render_movie, scripted_actions
        meta = record(env, scripted_actions, str(tmp_path / "run.npz"), 6)
        meta2, arrays = load_recording(str(tmp_path / "run.npz"))
        assert meta2 == meta and meta["kind"] == "fruit_harvest" and meta["copies_per_tree"] == 2
        links = len(meta["link_names"]["0"])
        assert arrays["poses_0"].shape == (6, 2, links, 7) and arrays["joints_0"].shape == (6, 2, 6)
        assert arrays["dones"][3].all()  # episodes are 4 steps long
        # Each copy's last recorded pose is its own (the copies pick different fruit and move differently)
        for copy in range(2):
            poses, joints = env.task.getDisplayState(copy)
            assert np.array_equal(arrays["poses_0"][-1, copy], poses, equal_nan=True)
            assert np.array_equal(arrays["joints_0"][-1, copy], joints)
        assert not np.array_equal(arrays["joints_0"][-1, 0], arrays["joints_0"][-1, 1])
        if not gl_rendering_available():
            pytest.skip("No headless OpenGL rendering here for the movie")
        pytest.importorskip("imageio")
        frames = render_movie(env, str(tmp_path / "run.npz"), str(tmp_path / "frames"), copy=1, width=48, height=32)
        assert frames == 6 and len(list((tmp_path / "frames").glob("*.png"))) == 6
        # The task's movie camera keeps the size it was enabled with, so another size is an error rather than ignored
        with pytest.raises(ValueError, match="48 x 32"):
            render_movie(env, str(tmp_path / "run.npz"), str(tmp_path / "frames2"), copy=1, width=64, height=48)

    @pytest.mark.slow
    def test_export_with_observation_normalization(self, env, tmp_path):
        pytest.importorskip("onnxscript")
        ort = pytest.importorskip("onnxruntime")
        from stable_baselines3 import PPO
        from stable_baselines3.common.vec_env import VecNormalize
        from pyhelios.robotlearning import export_policy
        normalized = VecNormalize(env, norm_obs=True, norm_reward=True)
        model = PPO("MlpPolicy", normalized, n_steps=16, batch_size=32, n_epochs=1, device="cpu", seed=0)
        model.learn(64)
        path = tmp_path / "policy.onnx"
        export_policy(model, str(path), normalization=normalized)
        observations = env.reset()
        expected, _ = model.predict(normalized.normalize_obs(observations), deterministic=True)
        got = ort.InferenceSession(str(path)).run(["action"], {"observation": observations.astype(np.float32)})[0]
        assert np.allclose(got, expected, atol=1e-5)


@pytest.mark.native_only
def test_too_small_memory_arena_raises_instead_of_ending_the_process(check_native_library):
    """MuJoCo ends the process when its solver runs out of arena memory mid-simulation; an arena too small to compile the model is
    reported as an error. Run in a subprocess so that a crash fails this test instead of taking down the test runner."""
    source = textwrap.dedent("""
        import sys
        sys.path.insert(0, "tests")
        from test_robotics import small_harvest_parameters
        from pyhelios import FruitHarvestTask, FruitHarvestTaskError
        try:
            FruitHarvestTask([1], 1, 1, 7, small_harvest_parameters(memory_arena_megabytes=0.01))
        except FruitHarvestTaskError as e:
            print("RAISED", "out of memory" in str(e))
    """)
    result = subprocess.run([sys.executable, "-c", source], capture_output=True, text=True, timeout=600, cwd=str(REPO_ROOT), env=dict(os.environ, PYTHONPATH=str(REPO_ROOT)))
    assert result.returncode == 0, result.stderr[-2000:]
    assert "RAISED True" in result.stdout
