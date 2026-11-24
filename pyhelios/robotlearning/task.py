"""
The task class users write: scene, actions, resets, observations, rewards and outcomes, each over every copy at once.
"""

from typing import Callable, Dict, Optional, Sequence

import numpy as np


class Outcomes:
    """
    How each copy's episode stands after a control step: named boolean arrays with one value per copy, kept apart from the reward
    so that evaluation does not depend on reward shaping.

    A copy whose arrays are all false goes on. When several are true for a copy, the first given wins.

    Example:
        >>> Outcomes(success=detached & gripped, knocked_off=detached & ~gripped, protective_stop=stopped)
    """

    def __init__(self, **named):
        if not named:
            raise ValueError("Outcomes needs at least one named outcome")
        arrays = {name: np.asarray(value, dtype=bool).reshape(-1) for name, value in named.items()}
        sizes = {a.size for a in arrays.values()}
        if len(sizes) != 1:
            raise ValueError(f"Every outcome needs one value per copy; got sizes {sorted(sizes)}")
        self._arrays = arrays
        self.names = list(arrays)

    @property
    def count(self) -> int:
        return next(iter(self._arrays.values())).size

    def is_(self, name: str) -> np.ndarray:
        """Copies whose episode ended with this outcome"""
        if name not in self._arrays:
            raise KeyError(f"No outcome named '{name}'; the outcomes are {self.names}")
        return self.first() == name

    def any(self) -> np.ndarray:
        """Copies whose episode ended"""
        return np.logical_or.reduce(list(self._arrays.values()))

    def failed(self, success: str = "success") -> np.ndarray:
        """Copies whose episode ended with anything but success"""
        return self.any() & (self.first() != success)

    def first(self) -> np.ndarray:
        """Each copy's outcome name ('' for copies that go on), the first given winning"""
        result = np.full(self.count, "", dtype=object)
        for name in reversed(self.names):
            result[self._arrays[name]] = name
        return result

    def __repr__(self):
        return f"Outcomes({', '.join(f'{n}={int(a.sum())}' for n, a in self._arrays.items())})"


class RobotTask:
    """
    Base class of a robot learning task. One object describes every copy of every scene variant.

    The framework (make_vec_env) calls, in order:
      - build_scene(scene, variant) once per variant: add plants, robots and components to the scene. Calls on scene return views
        that cover every copy of every variant: the k-th call in each variant returns the same view.
      - define_actions() once: the actions, as views, in the order their numbers appear in a copy's row of actions.
      - setup(env) once, after every variant is built and the parallel simulations exist.
      - reset(ids, rng) with the copies that start a new episode (their simulations are already reset to the scene's start).
      - after each control step: after_step(events), observe(), outcome(events), then reward(observation, outcomes); and for copies
        whose episode ended, episode_info(ids) before they are reset.

    observe() returns a dict of arrays with one row per copy; the framework flattens them in order and saves the layout with
    each policy. Episodes that last max_steps control steps end as "timeout", which is a truncation, not a failure.
    """

    #: Control steps per second; the physics steps per control step follow from the engine's time step
    control_hz: float = 25.0
    #: Control steps after which an episode ends as a timeout
    max_steps: int = 250
    #: Name of the outcome that counts as success
    success_outcome: str = "success"
    #: Settings of every variant's physics engine, when make_vec_env() is not given any (None: the engine's defaults)
    physics = None

    def __init__(self, config: Optional[dict] = None):
        self.config = dict(config or {})
        self.env = None

    def build_scene(self, scene, variant):
        raise NotImplementedError("A RobotTask must implement build_scene(scene, variant)")

    def define_actions(self) -> Sequence:
        raise NotImplementedError("A RobotTask must implement define_actions()")

    def setup(self, env) -> None:
        """Called once the simulations exist, e.g. to allocate per-copy arrays (env.num_envs copies)"""

    def reset(self, ids: np.ndarray, rng: np.random.Generator) -> None:
        """Start new episodes in the given copies"""

    def after_step(self, events: np.ndarray) -> None:
        """Called right after each control step's physics, before observe(): for bookkeeping that changes the scene, such as
        releasing a picked fruit and choosing the next"""

    def episode_info(self, ids: np.ndarray) -> list:
        """Extra entries for the infos of copies whose episode just ended, one dict per copy in ids (such as how many fruit it picked)"""
        return [{} for _ in ids]

    def observe(self) -> Dict[str, np.ndarray]:
        raise NotImplementedError("A RobotTask must implement observe()")

    def reward(self, observation: Dict[str, np.ndarray], outcomes: Outcomes) -> np.ndarray:
        raise NotImplementedError("A RobotTask must implement reward(observation, outcomes)")

    def outcome(self, events: np.ndarray) -> Outcomes:
        """
        Args:
            events: Whether a component (such as a protective stop) ended each copy's control step early
        """
        raise NotImplementedError("A RobotTask must implement outcome(events)")


_REGISTRY: Dict[str, type] = {}


def register_task(name: str) -> Callable[[type], type]:
    """Class decorator: register a RobotTask under a name, so make_vec_env(name, ...) can build it"""

    def decorate(cls):
        if not (isinstance(cls, type) and issubclass(cls, RobotTask)):
            raise TypeError(f"register_task('{name}') must decorate a RobotTask subclass")
        _REGISTRY[name] = cls
        return cls

    return decorate


def get_task(name: str) -> type:
    """The RobotTask registered under a name; the tasks shipped in pyhelios.robotlearning.tasks are found without importing them first"""
    if name not in _REGISTRY:
        import importlib
        import pkgutil
        from . import tasks
        for module in pkgutil.iter_modules(tasks.__path__):
            importlib.import_module(f"{tasks.__name__}.{module.name}")
    if name not in _REGISTRY:
        raise KeyError(f"No task registered as '{name}'; registered tasks: {sorted(_REGISTRY)}")
    return _REGISTRY[name]
