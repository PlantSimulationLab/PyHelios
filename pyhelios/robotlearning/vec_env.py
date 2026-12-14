"""
The vector environment that turns a RobotTask into something any Stable-Baselines3 algorithm trains on.
"""

import time
from typing import Optional, Sequence, Union

import numpy as np

from ._deps import require
from ..PhysicsEngine import PhysicsEngineParameters
from ..Robotics import ControlLoop, ParallelRobotSimulations
from .scene import Scene
from .task import RobotTask, Outcomes, get_task

gym = require("gymnasium", "HeliosVecEnv")
_vec_env = require("stable_baselines3.common.vec_env", "HeliosVecEnv")

TIMEOUT = "timeout"


class _Builder:
    def __init__(self, seed):
        self.seed = seed
        self.views = []
        self.pending = []


class HeliosVecEnv(_vec_env.VecEnv):
    """
    A RobotTask as a Stable-Baselines3 vector environment, with one environment per copy of every variant.

    Every copy steps in one native call. A copy whose episode ends is reset at once, so the observation returned for it is the
    first of its next episode, and its last is in its info's "terminal_observation". Infos of finished episodes also carry
    "outcome" (the outcome's name), "is_success", "TimeLimit.truncated" (true for a timeout) and "episode" (return and length).

    The observation layout (each named observation and its size) is in observation_layout; export_policy() saves it with a policy.
    """

    def __init__(self, task: RobotTask, variants: Sequence, copies_per_variant: int = 1, threads: int = 0, seed: int = 0, physics: Optional[PhysicsEngineParameters] = None):
        if not isinstance(task, RobotTask):
            raise ValueError(f"task must be a RobotTask, got {type(task).__name__}")
        variants = list(variants)
        if not variants:
            raise ValueError("variants must name at least one scene variant")
        if isinstance(copies_per_variant, bool) or int(copies_per_variant) != copies_per_variant or copies_per_variant < 1:
            raise ValueError(f"copies_per_variant must be a positive integer, got {copies_per_variant!r}")
        self.task = task
        self.variants = variants
        self.seed_value = int(seed)
        self.rng = np.random.default_rng(self.seed_value)
        self.render_mode = None
        physics = physics if physics is not None else (task.physics if task.physics is not None else PhysicsEngineParameters())

        start = time.perf_counter()
        builder = _Builder(seed)
        self.scenes = []
        self.control_loops = []
        for index, variant in enumerate(variants):
            scene = Scene(builder, index, variant)
            task.build_scene(scene, variant)
            if index > 0 and scene._declarations != len(builder.views):
                raise RuntimeError(f"Variant {index} declared {scene._declarations} things, but the first variant declared {len(builder.views)}. Every variant must add the same things in the same order.")
            scene.engine.initialize(physics)
            for robot, _ in scene._robots:
                robot.initialize()
            while scene.engine.getInstanceCount() < copies_per_variant:
                scene.engine.createInstance()
            for robot, home_pose in scene._robots:
                robot.prepareInstances()
                if home_pose is not None:
                    robot.setHomePose(home_pose)
            self.scenes.append(scene)
        self.views = builder.views
        # Components are created once every variant's engine is initialized, in the order they were declared
        for index, scene in enumerate(self.scenes):
            for variant_index, view, _ in builder.pending:
                if variant_index == index:
                    view._instantiate(scene)
        self.actions = list(task.define_actions())
        if not self.actions:
            raise ValueError("define_actions() must return at least one action")
        timestep = physics.timestep
        self.physics_steps_per_control = max(1, int(round(1.0 / (task.control_hz * timestep))))
        self.simulations = ParallelRobotSimulations(threads)
        for scene in self.scenes:
            for action in self.actions:
                action._instantiate(scene)
            loop = ControlLoop(scene.engine, self.physics_steps_per_control)
            for view in self.views:
                if getattr(view, "in_control_loop", False):
                    loop.addComponent(view.per_variant[scene.variant_index])
            for action in self.actions:
                loop.addComponent(action.per_variant[scene.variant_index])
            self.control_loops.append(loop)
            self.simulations.addVariant(scene.engine, loop, [a.per_variant[scene.variant_index] for a in self.actions])
        self.build_seconds = time.perf_counter() - start

        count = self.simulations.getCopyCount()
        self.copy_variants, self.copy_instances = self.simulations.getCopies()
        self.variant_count = len(variants)
        for view in self.views + self.actions:
            view._bind(self)
        task.env = self
        self.num_envs = count
        task.setup(self)

        self.action_size = self.simulations.getActionSize()
        self.max_steps = int(task.max_steps)
        self._steps = np.zeros(count, np.int64)
        self._episode_rewards = np.zeros(count)
        self._actions = None
        self._timing = {"native": 0.0, "python": 0.0, "steps": 0}
        # record() sets this to have the display body poses of finished copies, before their reset, in their infos
        self.capture_terminal_poses = False

        # The observation layout comes from the task's first observation
        self.simulations.reset(list(range(count)))
        task.reset(np.arange(count), self.rng)
        first = self._observe()
        observation_space = gym.spaces.Box(-np.inf, np.inf, (first.shape[1],), np.float32)
        action_space = gym.spaces.Box(-1.0, 1.0, (self.action_size,), np.float32)
        super().__init__(count, observation_space, action_space)

    # ---------------------------------------------------------------- observations

    def _observe(self) -> np.ndarray:
        named = self.task.observe()
        if not isinstance(named, dict) or not named:
            raise ValueError("observe() must return a non-empty dict of arrays with one row per copy")
        columns = []
        layout = []
        for name, value in named.items():
            array = np.asarray(value, np.float32)
            if array.ndim == 1:
                array = array[:, None]
            if array.ndim != 2 or array.shape[0] != self.num_envs:
                raise ValueError(f"observation '{name}' must have one row per copy ({self.num_envs}), got shape {np.shape(value)}")
            columns.append(array)
            layout.append((name, array.shape[1]))
        if getattr(self, "observation_layout", None) is None:
            self.observation_layout = layout
        elif layout != self.observation_layout:
            raise ValueError(f"observe() changed its layout from {self.observation_layout} to {layout}")
        self._last_named = named
        return np.concatenate(columns, axis=1)

    # ---------------------------------------------------------------- VecEnv

    def reset(self) -> np.ndarray:
        # Stable-Baselines3's seed() (called for PPO(seed=...)) sets the seeds this reset uses: the episode draws restart from the first
        if self._seeds[0] is not None:
            self.rng = np.random.default_rng(self._seeds[0])
        self._reset_seeds()
        ids = np.arange(self.num_envs)
        self.simulations.reset(list(ids))
        self.task.reset(ids, self.rng)
        self._steps[:] = 0
        self._episode_rewards[:] = 0
        return self._observe()

    def step_async(self, actions) -> None:
        self._actions = np.asarray(actions, np.float32)

    def step_wait(self):
        start = time.perf_counter()
        _, events = self.simulations.step(self._actions)
        native = time.perf_counter() - start
        self.task.after_step(events)
        observations = self._observe()
        outcomes = self.task.outcome(events)
        if not isinstance(outcomes, Outcomes) or outcomes.count != self.num_envs:
            raise ValueError("outcome() must return Outcomes with one value per copy")
        rewards = np.asarray(self.task.reward(self._last_named, outcomes), np.float32).reshape(-1)
        if rewards.size != self.num_envs:
            raise ValueError(f"reward() must return one value per copy ({self.num_envs}), got {rewards.size}")
        self._steps += 1
        self._episode_rewards += rewards
        names = outcomes.first()
        ended = outcomes.any()
        timeout = ~ended & (self._steps >= self.max_steps)
        names[timeout] = TIMEOUT
        dones = ended | timeout
        infos = [{} for _ in range(self.num_envs)]
        done_ids = np.flatnonzero(dones)
        for i in done_ids:
            name = names[i]
            infos[i] = {
                "terminal_observation": observations[i].copy(),
                "outcome": name,
                "is_success": name == self.task.success_outcome,
                "TimeLimit.truncated": name == TIMEOUT,
                "episode": {"r": float(self._episode_rewards[i]), "l": int(self._steps[i]), "t": 0.0},
            }
        if done_ids.size:
            extra = self.task.episode_info(done_ids)
            if len(extra) != done_ids.size:
                raise ValueError(f"episode_info() must return one dict per finished copy ({done_ids.size}), got {len(extra)}")
            for i, entries in zip(done_ids, extra):
                infos[i].update(entries)
        if done_ids.size and self.capture_terminal_poses:
            for i in done_ids:
                engine = self.scenes[int(self.copy_variants[i])].engine
                infos[i]["terminal_display_poses"] = engine.getDisplayBodyPoses(int(self.copy_instances[i]))
        if done_ids.size:
            self.simulations.reset(list(done_ids))
            self.task.reset(done_ids, self.rng)
            fresh = self._observe()
            observations[done_ids] = fresh[done_ids]
            self._steps[done_ids] = 0
            self._episode_rewards[done_ids] = 0
        self._timing["native"] += native
        self._timing["python"] += time.perf_counter() - start - native
        self._timing["steps"] += 1
        return observations, rewards, dones, infos

    def timing(self) -> dict:
        """Seconds spent per control step in the native step and in Python (observations, rewards, outcomes, resets)"""
        steps = max(self._timing["steps"], 1)
        return {"native_per_step": self._timing["native"] / steps, "python_per_step": self._timing["python"] / steps, "steps": self._timing["steps"]}

    def close(self) -> None:
        sims = getattr(self, "simulations", None)
        if sims is not None:
            sims.destroy()
            self.simulations = None

    def get_attr(self, attr_name, indices=None):
        return [getattr(self, attr_name)] * len(self._get_indices(indices))

    def set_attr(self, attr_name, value, indices=None) -> None:
        setattr(self, attr_name, value)

    def env_method(self, method_name, *args, indices=None, **kwargs):
        raise NotImplementedError("The simulations are not separate objects, so methods cannot be called on them one at a time.")

    def env_is_wrapped(self, wrapper_class, indices=None):
        return [False] * len(self._get_indices(indices))


def make_vec_env(task: Union[type, str, RobotTask], variants: Sequence, copies_per_variant: int = 1, threads: int = 0, seed: int = 0, config: Optional[dict] = None,
                 physics: Optional[PhysicsEngineParameters] = None) -> HeliosVecEnv:
    """
    Build a vector environment from a RobotTask class (or its registered name, or an instance).

    Args:
        task: The task
        variants: One value per scene variant, handed to build_scene() (such as a plant's random seed)
        copies_per_variant: Parallel simulations of each variant
        threads: Threads that step copies (zero: one per hardware thread)
        seed: Seed of the random draws handed to reset()
        config: Settings handed to the task's constructor
        physics: Settings of every variant's physics engine (default: the task's physics attribute, else the engine's defaults)
    """
    if isinstance(task, str):
        task = get_task(task)
    if isinstance(task, type):
        task = task(config)
    elif config is not None:
        raise ValueError("config is only used when task is a class or a registered name")
    return HeliosVecEnv(task, variants, copies_per_variant, threads, seed, physics)


def sb3(env):
    """The environment for Stable-Baselines3. HeliosVecEnv and FruitHarvestVecEnv already are Stable-Baselines3 vector environments."""
    if not isinstance(env, _vec_env.VecEnv):
        raise TypeError(f"sb3() expects a HeliosVecEnv or FruitHarvestVecEnv, got {type(env).__name__}")
    return env
