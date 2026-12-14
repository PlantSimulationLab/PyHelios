"""
Controllers and helpers for the fruit harvest task that need no reinforcement learning library.
"""

from typing import List, Optional

import numpy as np

from ..FruitHarvestTask import FruitHarvestOutcome, FruitHarvestTask, FruitHarvestTaskParameters

#: Name of each way an episode can end, by FruitHarvestOutcome value
OUTCOME_NAMES = {
    int(FruitHarvestOutcome.SUCCESS): "success",
    int(FruitHarvestOutcome.TIMEOUT): "timeout",
    int(FruitHarvestOutcome.SLIPPED): "slipped",
    int(FruitHarvestOutcome.KNOCKED_OFF): "knocked_off",
    int(FruitHarvestOutcome.COLLISION): "collision",
}


def usable_tree_seeds(count: int, first_seed: int = 1, parameters: Optional[FruitHarvestTaskParameters] = None, verbose: bool = True) -> List[int]:
    """The first seeds from first_seed that give a tree with fruit within reach of the robot, since not all do. Each check takes about as long as growing the tree."""
    seeds = []
    skipped = []
    seed = first_seed
    while len(seeds) < count:
        if FruitHarvestTask.treeHasReachableFruit(seed, parameters):
            seeds.append(seed)
        else:
            skipped.append(seed)
        seed += 1
    if skipped and verbose:
        print(f"Skipped tree seeds with no fruit within reach: {skipped}", flush=True)
    return seeds


def scripted_actions(observations: np.ndarray) -> np.ndarray:
    """
    A scripted controller for the fruit harvest task: line the cup up with the fruit, short of it, then push straight in until the lip
    seals, and once gripped pull straight out of the cup.

    The cup points horizontally away from the robot's turret, so it is lined up when the fruit is on the horizontal line from the turret
    through the cup, at the cup's height.

    Args:
        observations: Shape (copies, 26), as FruitHarvestTask.reset() and step() give them

    Returns:
        Actions, shape (copies, 4)
    """
    observations = np.asarray(observations, np.float32)
    actions = np.zeros((observations.shape[0], 4), np.float32)
    toward_fruit = observations[:, :3]
    # The fruit from the turret's column, horizontally: the cup's position from it is in observations 4 and 5
    from_turret = np.stack([observations[:, 4] - 0.15 + toward_fruit[:, 0], observations[:, 5] + toward_fruit[:, 1]], axis=1)
    line = from_turret / np.maximum(np.linalg.norm(from_turret, axis=1, keepdims=True), 1e-6)
    along = np.sum(toward_fruit[:, :2] * line, axis=1)
    sideways = toward_fruit[:, :2] - along[:, None] * line
    off_line = np.hypot(np.linalg.norm(sideways, axis=1), toward_fruit[:, 2])
    lined_up = off_line < 0.004
    # While lining up, head for a point short of the fruit by 8 cm plus three quarters of the distance still off the line (up to 15 cm
    # more), then go in to where the lip meets the fruit. Staying back while far off the line moves the cup outside the canopy, where the
    # 32 cm tool sweeping across would otherwise hit the branches around the fruit.
    wanted_along = np.where(lined_up, 0.0, 0.08 + np.minimum(0.75 * off_line, 0.15))
    actions[:, :2] = 8.0 * (sideways + (along - wanted_along)[:, None] * line)
    actions[:, 2] = 8.0 * toward_fruit[:, 2]
    gripped = observations[:, 16] > 0.5
    actions[gripped, :3] = -toward_fruit[gripped] / np.maximum(np.linalg.norm(toward_fruit[gripped], axis=1, keepdims=True), 1e-6)
    actions[:, 3] = 1.0
    return actions


def evaluate(env, choose_actions, episodes_per_simulation: int, records: Optional[list] = None):
    """
    Outcome rates over exactly the first episodes of each simulation (see pyhelios.robotlearning.evaluation.evaluate()).

    Args:
        env: A FruitHarvestVecEnv
        choose_actions: Function from observations (copies, 26) to actions (copies, 4), or a Stable-Baselines3 model
        episodes_per_simulation: Episodes counted in each copy
        records: If a list, the outcome name and FruitHarvestEpisodeRecord of each counted episode are appended to it

    Returns:
        ({outcome name: fraction of episodes}, number of episodes)
    """
    from .evaluation import evaluate as evaluate_policy
    return evaluate_policy(env, choose_actions, episodes_per_simulation, records)
