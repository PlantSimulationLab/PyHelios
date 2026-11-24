"""
A Stable-Baselines3 vector environment over the fruit harvest task.
"""

import warnings
from typing import Optional, Sequence

import numpy as np

from ._deps import require
from ..FruitHarvestTask import FruitHarvestOutcome, FruitHarvestTask, FruitHarvestTaskParameters
from .harvest import OUTCOME_NAMES

gym = require("gymnasium", "FruitHarvestVecEnv")
_vec_env = require("stable_baselines3.common.vec_env", "FruitHarvestVecEnv")


class FruitHarvestVecEnv(_vec_env.VecEnv):
    """
    The fruit harvest task as a Stable-Baselines3 vector environment, with one environment per copy of every tree.

    Every copy steps in one native call. A copy whose episode ends is reset inside that call, so the observation returned
    for it is the first of its next episode, as Stable-Baselines3 expects, and its last observation is in its info's
    "terminal_observation". Infos of finished episodes also carry "outcome" (a FruitHarvestOutcome value), "is_success",
    "TimeLimit.truncated" (true for a timeout, so that the value of what follows is still estimated) and "episode"
    (return and length), so no VecMonitor is needed.

    Example:
        >>> from stable_baselines3 import PPO
        >>> from pyhelios.robotlearning import FruitHarvestVecEnv
        >>> env = FruitHarvestVecEnv([1, 2, 3, 4], copies_per_tree=2, threads=8)
        >>> model = PPO("MlpPolicy", env).learn(100_000)
    """

    def __init__(self, tree_seeds: Sequence[int], copies_per_tree: int = 2, threads: int = 4, seed: int = 0, parameters: Optional[FruitHarvestTaskParameters] = None,
                 leaves: Optional[bool] = None, show_arm: Optional[bool] = None):
        """
        Args:
            tree_seeds: Random seed of each tree
            copies_per_tree: Parallel simulations of each tree
            threads: Threads that run copies, counting the calling thread
            seed: Seed of the random draws of the episodes
            parameters: Settings of the task (defaults: the apple harvest)
            leaves: If given, overrides parameters.leaves
            show_arm: If given, overrides parameters.show_arm
        """
        if parameters is None:
            parameters = FruitHarvestTaskParameters()
        if leaves is not None or show_arm is not None:
            from dataclasses import replace
            parameters = replace(parameters, **{k: v for k, v in (("leaves", leaves), ("show_arm", show_arm)) if v is not None})
        self.task = FruitHarvestTask(tree_seeds, copies_per_tree=copies_per_tree, thread_count=threads, seed=seed, parameters=parameters)
        self.tree_seeds = list(tree_seeds)
        self.copies_per_tree = int(copies_per_tree)
        self.max_steps = self.task.getMaxControlSteps()
        self.render_mode = None
        #: Names of the ways an episode can end, as evaluate() counts them
        self.outcome_names = list(OUTCOME_NAMES.values())
        count = self.task.getCopyCount()
        observation_space = gym.spaces.Box(-np.inf, np.inf, (self.task.getObservationSize(),), np.float32)
        action_space = gym.spaces.Box(-1.0, 1.0, (self.task.getActionSize(),), np.float32)
        super().__init__(count, observation_space, action_space)
        self._actions = None
        self._episode_rewards = np.zeros(count)
        self._episode_lengths = np.zeros(count, np.int64)
        self._images = None

    def set_near_start_fraction(self, fraction: float) -> None:
        """Start this share of episodes with the cup near its fruit; for training only"""
        self.task.setNearStartFraction(fraction)

    def set_follow_through(self, control_steps: int) -> None:
        """For showing: after a success, go on for this many control steps with the cup backing away"""
        self.task.setFollowThrough(control_steps)

    def reset(self) -> np.ndarray:
        if any(seed is not None for seed in self._seeds):
            warnings.warn("FruitHarvestVecEnv's episodes are drawn from the seed given to its constructor, which seed() cannot change; "
                          "build the environment with seed=... instead.", UserWarning, stacklevel=2)
        self._reset_seeds()
        observations = self.task.reset()
        self._episode_rewards[:] = 0
        self._episode_lengths[:] = 0
        return observations

    def step_async(self, actions) -> None:
        self._actions = np.asarray(actions, np.float32)

    def step_wait(self):
        observations, rewards, outcomes, terminal = self.task.step(self._actions)
        self._episode_rewards += rewards
        self._episode_lengths += 1
        dones = outcomes != int(FruitHarvestOutcome.RUNNING)
        infos = [{} for _ in range(self.num_envs)]
        for i in np.flatnonzero(dones):
            outcome = int(outcomes[i])
            infos[i] = {
                "terminal_observation": terminal[i].copy(),
                "outcome": outcome,
                "is_success": outcome == int(FruitHarvestOutcome.SUCCESS),
                # A timeout is not a failure of the state: the value of what follows should still be estimated
                "TimeLimit.truncated": outcome == int(FruitHarvestOutcome.TIMEOUT),
                "episode": {"r": float(self._episode_rewards[i]), "l": int(self._episode_lengths[i]), "t": 0.0},
            }
            self._episode_rewards[i] = 0
            self._episode_lengths[i] = 0
        return observations, rewards, dones, infos

    def enable_camera(self, size: int) -> None:
        """Add a square camera of size pixels on the wrist of the robot in every simulation. Call it on the thread that will render."""
        self.task.enableWristCamera(size, size)

    def render_images(self) -> np.ndarray:
        """The current image of every simulation, shape (simulations, height, width, 3), the first row at the top"""
        return self.task.renderWristCameras()

    def save_camera_image(self, index: int, filename: str) -> None:
        self.task.saveWristCameraImage(index, filename)

    def measure_camera_view(self, index: int):
        """What the camera of one simulation sees now. Slow: for understanding a policy, not for training."""
        return self.task.measureWristCameraView(index)

    def last_episode(self, index: int):
        """The FruitHarvestEpisodeRecord of a simulation's last finished episode"""
        return self.task.getLastEpisode(index)

    def close(self) -> None:
        if getattr(self, "task", None) is not None:
            self.task.destroy()

    def get_attr(self, attr_name, indices=None):
        return [getattr(self, attr_name)] * len(self._get_indices(indices))

    def set_attr(self, attr_name, value, indices=None) -> None:
        setattr(self, attr_name, value)

    def env_method(self, method_name, *args, indices=None, **kwargs):
        raise NotImplementedError("The simulations are not separate objects, so methods cannot be called on them one at a time.")

    def env_is_wrapped(self, wrapper_class, indices=None):
        return [False] * len(self._get_indices(indices))
