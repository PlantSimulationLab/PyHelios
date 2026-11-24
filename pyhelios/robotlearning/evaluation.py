"""
Evaluation of a controller (a trained policy or any function of observations) by the outcomes of its episodes.
"""

import math
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np


def as_controller(policy) -> Callable[[np.ndarray], np.ndarray]:
    """A function from observations to actions: a Stable-Baselines3 model (acting deterministically) or a function as it is"""
    if hasattr(policy, "predict"):
        return lambda observations: policy.predict(observations, deterministic=True)[0]
    if callable(policy):
        return policy
    raise TypeError(f"policy must be a function of observations or have predict(), got {type(policy).__name__}")


def outcome_name(env, outcome) -> str:
    """An info's outcome as a name: the fruit harvest task gives FruitHarvestOutcome values, task environments give names"""
    if isinstance(outcome, str):
        return outcome
    from .harvest import OUTCOME_NAMES
    return OUTCOME_NAMES[int(outcome)]


def evaluate(env, policy, episodes_per_simulation: int, records: Optional[list] = None) -> Tuple[Dict[str, float], int]:
    """
    Outcome rates over exactly the first episodes of each copy. Counting all episodes within a number of steps would favor outcomes
    that end episodes sooner.

    Args:
        env: A FruitHarvestVecEnv or HeliosVecEnv
        policy: A function from observations to actions (a scripted controller), or a Stable-Baselines3 model
        episodes_per_simulation: Episodes counted in each copy
        records: If a list, (outcome name, record) of each counted episode is appended to it: the FruitHarvestEpisodeRecord for the
            fruit harvest task, and otherwise the episode's info

    Returns:
        ({outcome name: fraction of episodes}, number of episodes)
    """
    if isinstance(episodes_per_simulation, bool) or int(episodes_per_simulation) != episodes_per_simulation or episodes_per_simulation < 1:
        raise ValueError(f"episodes_per_simulation must be a positive integer, got {episodes_per_simulation!r}")
    choose_actions = as_controller(policy)
    observations = env.reset()
    finished = np.zeros(env.num_envs, np.int64)
    outcomes = {name: 0 for name in getattr(env, "outcome_names", [])}
    while finished.min() < episodes_per_simulation:
        observations, _, dones, infos = env.step(choose_actions(observations))
        for i in np.flatnonzero(dones):
            if finished[i] < episodes_per_simulation:
                finished[i] += 1
                name = outcome_name(env, infos[i]["outcome"])
                outcomes[name] = outcomes.get(name, 0) + 1
                if records is not None:
                    records.append((name, env.last_episode(int(i)) if hasattr(env, "last_episode") else infos[i]))
    total = int(finished.sum())
    return {name: count / total for name, count in outcomes.items()}, total


def wilson_interval(successes: int, total: int, z: float = 1.96) -> Tuple[float, float]:
    """Wilson score interval of a rate (95% by default)"""
    if total == 0:
        return 0.0, 1.0
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


def report(rates: Dict[str, float], total: int) -> str:
    """One line per outcome: its rate and 95% interval"""
    lines = [f"{total} episodes"]
    for name, rate in rates.items():
        low, high = wilson_interval(int(round(rate * total)), total)
        lines.append(f"  {name}: {rate:.1%} (95% interval {low:.1%} to {high:.1%})")
    return "\n".join(lines)
