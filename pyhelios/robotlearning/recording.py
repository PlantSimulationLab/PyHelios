"""
Recording what every copy does, step by step, for movies and debugging.
"""

import json
from typing import Optional

import numpy as np

from .evaluation import as_controller, outcome_name


def record(env, policy, path: str, steps: int) -> dict:
    """
    Run a controller for a number of control steps and save, per step and copy, the pose of the scene to an .npz file.

    For a HeliosVecEnv the pose is every display body of each copy's engine (PhysicsEngine.getDisplayBodyPoses()), grouped by
    variant since variants can differ in their bodies. For a FruitHarvestVecEnv it is each copy's tree link poses and robot joints
    (FruitHarvestTask.getDisplayState()), grouped by tree. In both, a copy whose episode ends in a step is saved as its episode
    ended, not as the next episode starts.

    Args:
        env: A HeliosVecEnv or FruitHarvestVecEnv
        policy: A function of observations or a Stable-Baselines3 model
        path: The .npz file to write
        steps: Control steps to record

    Returns:
        The recording's metadata, which is also saved in it as JSON under 'meta'
    """
    choose_actions = as_controller(policy)
    harvest = hasattr(env, "task") and hasattr(env.task, "getDisplayState")
    observations = env.reset()
    outcomes = np.full((steps, env.num_envs), "", dtype=object)
    dones = np.zeros((steps, env.num_envs), bool)
    frames = {}

    if harvest:
        task = env.task
        copies = env.num_envs
        group_of = lambda copy: copy // _copies_per_tree(env)
        meta = {"kind": "fruit_harvest", "copies": copies, "steps": steps, "copies_per_tree": _copies_per_tree(env),
                "link_names": {str(g): task.getPlantLinkNames(g * _copies_per_tree(env)) for g in range(copies // _copies_per_tree(env))}}
    else:
        meta = {"kind": "task", "copies": env.num_envs, "steps": steps, "variant_count": env.variant_count,
                "copy_variants": env.copy_variants.tolist(), "copy_instances": env.copy_instances.tolist(),
                "display_bodies": {str(v): env.scenes[v].engine.getDisplayBodyNames() for v in range(env.variant_count)},
                "observation_layout": [[name, int(size)] for name, size in env.observation_layout]}

    episodes = []
    if not harvest:
        env.capture_terminal_poses = True
    try:
        _record_steps(env, choose_actions, observations, steps, harvest, outcomes, dones, frames, group_of if harvest else None, episodes)
    finally:
        if not harvest:
            env.capture_terminal_poses = False

    arrays = {}
    for key, values in frames.items():
        stacked = np.stack(values)
        if harvest:
            # One entry per copy and step, grouped by tree: (steps, copies of the tree, ...)
            per_tree = _copies_per_tree(env)
            stacked = stacked.reshape((steps, per_tree) + stacked.shape[1:])
        arrays[key] = stacked
    # The infos of the episodes that ended, without their arrays (such as the terminal observation)
    meta["episodes"] = episodes
    np.savez_compressed(path, meta=json.dumps(meta), outcomes=outcomes.astype(str), dones=dones, **arrays)
    return meta


def _record_steps(env, choose_actions, observations, steps, harvest, outcomes, dones, frames, group_of, episodes) -> None:
    for k in range(steps):
        observations, _, done, infos = env.step(choose_actions(observations))
        for i in np.flatnonzero(done):
            entry = {"step": k, "copy": int(i)}
            entry.update({key: _plain(value) for key, value in infos[i].items() if not isinstance(value, np.ndarray)})
            episodes.append(entry)
        dones[k] = done
        for i in np.flatnonzero(done):
            outcomes[k, i] = outcome_name(env, infos[i]["outcome"])
        if harvest:
            for copy in range(env.num_envs):
                poses, joints = env.task.getDisplayState(copy, last_episode=bool(done[copy]))
                g = group_of(copy)
                frames.setdefault(f"poses_{g}", []).append(poses)
                frames.setdefault(f"joints_{g}", []).append(joints)
        else:
            for v in range(env.variant_count):
                engine = env.scenes[v].engine
                rows = []
                for copy, instance in enumerate(env.copy_instances):
                    if env.copy_variants[copy] != v:
                        continue
                    # A finished copy has already been reset; its pose as the episode ended is in its info
                    rows.append(infos[copy]["terminal_display_poses"] if done[copy] else engine.getDisplayBodyPoses(int(instance)))
                frames.setdefault(f"poses_{v}", []).append(np.stack(rows))


def _plain(value):
    """A value as JSON can hold it"""
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    if isinstance(value, np.floating):
        return float(value)
    return value


def _copies_per_tree(env) -> int:
    return env.copies_per_tree


def load_recording(path: str):
    """The metadata and arrays of a recording made by record()"""
    data = np.load(path, allow_pickle=False)
    meta = json.loads(str(data["meta"]))
    return meta, {key: data[key] for key in data.files if key != "meta"}
