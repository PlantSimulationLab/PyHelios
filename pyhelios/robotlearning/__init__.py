"""
Robot learning with PyHelios: vector environments for reinforcement learning libraries, scripted controllers and evaluation.

The reinforcement learning libraries are optional. Install them with:

    pip install pyhelios3d[rl]

Names are imported on first use, so importing this package needs neither gymnasium nor Stable-Baselines3; the vector
environments (HeliosVecEnv, FruitHarvestVecEnv) do. A task is a RobotTask subclass; its components and actions are in
pyhelios.robotlearning.components and pyhelios.robotlearning.actions.
"""

import importlib

_LAZY = {
    # Writing tasks
    "RobotTask": ".task",
    "Outcomes": ".task",
    "register_task": ".task",
    "get_task": ".task",
    "Scene": ".scene",
    # Training (need gymnasium and Stable-Baselines3)
    "HeliosVecEnv": ".vec_env",
    "make_vec_env": ".vec_env",
    "sb3": ".vec_env",
    "FruitHarvestVecEnv": ".harvest_env",
    # Evaluation, recording, movies and export
    "evaluate": ".evaluation",
    "wilson_interval": ".evaluation",
    "report": ".evaluation",
    "record": ".recording",
    "load_recording": ".recording",
    "render_movie": ".movie",
    "export_policy": ".export",
    "read_policy_metadata": ".export",
    "check_observation_layout": ".export",
    # The fruit harvest task
    "OUTCOME_NAMES": ".harvest",
    "scripted_actions": ".harvest",
    "usable_tree_seeds": ".harvest",
}

__all__ = sorted(_LAZY)


def __getattr__(name):
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module 'pyhelios.robotlearning' has no attribute '{name}'")
    value = getattr(importlib.import_module(module, __name__), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_LAZY))
