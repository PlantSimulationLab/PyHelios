# Robot Learning {#RobotLearningDoc}

[TOC]

<table>
<tr><th>Dependencies</th><td>The \ref RoboticsDoc "robotics plug-in"; `pip install pyhelios3d[rl]` (gymnasium, Stable-Baselines3, ONNX export, movies)</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import robotlearning as rl`</td></tr>
<tr><th>Main Classes</th><td>\ref pyhelios.robotlearning.task.RobotTask "RobotTask", \ref pyhelios.robotlearning.vec_env.HeliosVecEnv "HeliosVecEnv"</td></tr>
</table>

> **Experimental.** `pyhelios.robotlearning` and its tasks are new: observation layouts, configs and episode infos may change between releases, so pin the PyHelios version that a trained policy was trained with (`export_policy()` saves the observation layout in the model, and `check_observation_layout()` refuses a mismatched one). It needs the robotics plug-in, which the PyPI wheels do not include yet: build PyHelios from source (`build_scripts/build_helios`).

## Overview

`pyhelios.robotlearning` turns a robot task written in Python into a vector environment that any Stable-Baselines3 algorithm trains on unchanged, and evaluates, records, films and exports what it learns. A task is one class. The physics and everything that must run every physics step (inverse kinematics, the vacuum cup's seal, the protective stop) stay in native code; the task's Python runs once per control step, on arrays covering every copy.

| Piece | Where it runs | How often |
|---|---|---|
| Physics, plants, robot, components | Native, on worker threads | Every physics step |
| The task: scene, resets, observations, rewards, outcomes | Python, numpy over all copies | Every control step |
| Training and evaluation | Python, any Stable-Baselines3 algorithm | Every control step |

The fruit harvest task (`FruitHarvestVecEnv`) is written in C++ for speed and fidelity to the Helios sample; it shares the evaluation, recording, movie and export functions.

## Writing a Task

```python
import numpy as np
from pyhelios import PlantPhysicsParameters, PlantArticulationLinkType
from pyhelios.types import vec3
from pyhelios import robotlearning as rl
from pyhelios.robotlearning.components import VacuumCup, ContactByOrgan, ProtectiveStop
from pyhelios.robotlearning.actions import ToolVelocityAction, GripAction

@rl.register_task("reach_grip")
class ReachGrip(rl.RobotTask):
    control_hz = 25
    max_steps = 150

    def build_scene(self, scene, variant):              # once per variant
        self.plant = scene.add_plant_from_library("tomato", age=100, seed=variant, physics=PlantPhysicsParameters(rigid_internodes=True))
        self.robot = scene.add_robot("harvest_arm.urdf", base=vec3(-1.55, 0, 0), servos=SERVOS, tool=("tool", vec3(0.32, 0, 0), vec3(1, 0, 0)))
        self.cup = self.robot.add(VacuumCup("tool", vec3(0.32, 0, 0)))
        self.contact = self.robot.add(ContactByOrgan("world_base"))
        self.stop = self.robot.add(ProtectiveStop(self.contact, 50.0))

    def define_actions(self):
        return [ToolVelocityAction(self.robot, max_speed=0.3), GripAction(self.cup)]

    def reset(self, ids, rng):                           # the copies starting a new episode
        ...

    def observe(self):                                   # one row per copy
        return {"to_fruit": self.plant.link_position(self.target) - self.cup.point(), "gripped": self.cup.gripped()}

    def outcome(self, events):
        return rl.Outcomes(success=self.cup.gripped(), protective_stop=self.stop.stopped())

    def reward(self, observation, outcomes):             # shaping only: evaluation uses the outcomes
        return -np.linalg.norm(observation["to_fruit"], axis=1) + 10.0 * outcomes.is_("success")
```

`build_scene()` is called once for each variant (such as each plant seed). Every call on the scene returns a *view* that covers every copy of every variant; the k-th call in each variant returns the same view, so each variant must add the same things in the same order. Views read every copy at once (`self.cup.gripped()`, `self.robot.tool_position()`, `self.plant.link_position(links)`) and set the copies given (`set_target(ids, ...)`, `set_joint_positions(ids, ...)`, `set_detach_force(ids, ...)`).

`docs/examples/robotlearning_reach_grip.py` is a complete task: the harvest arm reaches a tomato fruit, with a scripted controller, PPO training and ONNX export.

## Training and Evaluation

```python
from stable_baselines3 import PPO

env = rl.make_vec_env("reach_grip", variants=range(1, 9), copies_per_variant=2, threads=16)
model = PPO("MlpPolicy", rl.sb3(env)).learn(1_000_000)

held_out = rl.make_vec_env("reach_grip", variants=range(301, 313), copies_per_variant=2, threads=16, seed=1)
print(rl.report(*rl.evaluate(held_out, model, 10)))      # outcome rates with 95% intervals
```

A copy whose episode ends is reset at once: the observation returned for it starts its next episode, and its info carries `terminal_observation`, `outcome`, `is_success`, `TimeLimit.truncated` (true for a timeout) and `episode`. `evaluate()` counts exactly the first episodes of each copy, so that outcomes that end episodes sooner are not favored, and takes a trained model or any function of observations (scripted controllers, demonstrations).

`env.timing()` gives the time per control step spent in native code and in the task's Python. If the Python share grows past a few percent, the slow piece belongs in a native component.

## Recording, Movies and Export

```python
rl.record(env, model, "run.npz", steps=300)              # every copy's pose per step
rl.render_movie(env, "run.npz", "run.mp4", copy=0)      # drawn by the Visualizer
rl.export_policy(model, "policy.onnx", env.observation_layout)
```

`export_policy()` writes the policy's deterministic action (clipped to the action space, with any `VecNormalize` observation statistics built in) as an ONNX model that runs from C++ without Python. It saves the observation layout in the model, and `check_observation_layout()` raises if a policy is used with an environment whose observations differ.

## Example: a Two-Arm Gantry Harvester

`pyhelios.robotlearning.tasks.two_arm_harvest` is a complete task in this framework. A harvester in the alley beside an apple fruiting wall carries two suction arms on a gantry. Each arm slides in a vertical plane parallel to the row, along the row and up and down, and extends toward the tree, normal to that plane; none of its joints turn. The plane is split at y = 0 into one vertical slice per arm, and an arm's travel along the row stops short of the split, so the arms can never cross.

| | |
|---|---|
| Episode | 30 s of picking as many fruit as possible: a fruit counts once an arm has pulled it off and carried it back to the plane, where the cup lets it go into a bin. Ends early only if an arm presses on the wood hard enough for its protective stop |
| Actions (8) | Per arm: velocity along the row, vertical velocity, extension velocity (each in [-1, 1] of 0.4 m/s), and grip |
| Observations (35) | Per arm: its target fruit from the cup's mouth, the wood the target hangs from (where it is now), whether it has a target, its joints, whether it holds the target, whether it is carrying a picked fruit back, the seal's load, its contact force on the wood, the offset to the nearest wood (where it is now); and the time elapsed |
| Trees | Rigid wood, except the 0.6 m of branch behind each fruit in reach, which bends as the fruit is pulled (`flexible_wood_length`); each fruit takes 18 ± 7 N (within 7-38 N) to detach by a straight pull, drawn per episode after measurements on apple stems, and less when its stem is bent while held (about 60% at 10°, 19% at 30°, after Li et al. 2016), coming off by bending alone past 47 ± 9°; fruit stems bend at the spur like a 0.05 N·m/rad spring; fallen fruit come to rest on the ground; overloaded wood breaks (green-wood modulus of rupture, 50 MPa) and each break costs reward |
| Targets | Each arm's target is the fruit left in its slice nearest it, among the fruit it can reach in a straight line without passing the wood; a fruit the arm lets go of while it is still on the tree, or that slips from the cup twice, is skipped |
| Episode infos | `picks` (delivered), `picks_left`, `picks_right`, `detached` (pulled off by a cup), `dropped`, `knocked_off`, `slips`, `let_go` (fruit given up on), `skipped`, `branch_drag_mm`, `peak_pull_n`, `branches_snapped` and `candidates` (the fruit in reach) |

```python
from pyhelios import robotlearning as rl
from pyhelios.robotlearning.tasks.two_arm_harvest import scripted_actions, TwoArmGantry

env = rl.make_vec_env("two_arm_apple_harvest", variants=range(1, 9), copies_per_variant=2, threads=16,
                      config={"gantry": TwoArmGantry(reach=1.2), "episode_seconds": 30})
records = []
rl.evaluate(env, scripted_actions, 3, records)
print(sum(info["picks"] for _, info in records) / len(records), "fruit picked per episode")
```

`docs/examples/two_arm_harvest.py` trains a policy: it imitates the scripted controller (behaviour cloning, then DAgger rounds), warms up the value function, and fine-tunes with PPO, keeping the best policy seen. It screens seeds for usable trees and keeps three disjoint sets: training trees, validation trees on which the best policy is chosen, and test trees used only in the final report, which compares each policy with the scripted controller on the same trees and episodes (with a 95% interval on the difference). It exports both policies to ONNX and resumes from its last checkpoint when run again.

The task shows the hooks a task can use beyond the required ones: `after_step()` releases a delivered fruit and chooses the arm's next target before the observation is taken, `episode_info()` adds the pick counts to the infos of finished episodes, and the class attribute `physics` gives the engine settings the task needs.

## Example: a Three-Level Harvester Driving Down a Row

`pyhelios.robotlearning.tasks.three_level_harvest` (task `three_level_apple_harvest`) is a harvester that drives continuously along a row of fruiting-wall trees while it picks. Its platform carries three levels stacked one above another, each with one suction arm: a level moves up and down, its arm slides along the row on the level and extends toward the trees, with a vacuum cup at its tip. The levels cannot pass each other; the simulation holds adjacent levels at least `level_gap` (0.25 m) apart as a hard constraint (fixed tendons on the level joints), so a level driven into its neighbor stalls against it. Each arm retracts behind the plane of the arms to let a picked fruit go into its level's tray, and a fruit counts as picked only once it is resting in the tray; one that falls or rolls out of it counts as dropped.

| | |
|---|---|
| Harvester | `ThreeLevelHarvester`: arms' plane at x = -0.7 m, 0.6 m stroke (and 0.15 m behind the plane), ±0.3 m along the row, cups from 0.3 to 3.1 m (the trees' highest fruit), 0.25 m between levels |
| Row and episode | Each variant is a row of `tree_count` (3) fruiting-wall trees `tree_spacing` (0.9 m) apart (row r holds tree seeds 3r to 3r + 2), hedged so no shoot reaches beyond 0.62 m from the row's center. Each episode is a 30 s window of a pass at a speed drawn from `speed_range` (0.02-0.10 m/s), starting where the window stays within the row |
| Scheduling | Which arm picks which fruit, and when, is decided by a scheduler (`harvest_scheduling`): each fruit is a job with a window (while it is within the arms' reach along the row), a pick time, and a latest start that gets the arm back out of the canopy while the fruit is still in reach. A job holds its fruit's height from when its arm sets off for it (a time the plan chooses) until it is done, and arms never hold heights that break the levels' gaps at the same time; until an arm sets off it waits in the middle of the room its neighbors leave it, out of their way, as an arm with no job does. `schedule()` maximizes the fruit picked with the constraint solver CP-SAT (OR-Tools, in the `rl` extra) over a 20 s horizon, re-solved whenever an arm finishes or gives up a pick and once a second; `greedy_schedule()` (earliest deadline first) is the baseline and fallback; `upper_bound()` bounds what any schedule could pick |
| Actions (12) | Per arm, as on the two-arm harvester: velocity along the row, vertical velocity, extension velocity, and grip |
| Observations (71) | Per arm, the two-arm harvester's observations of its target and state, then the seconds until its target leaves its reach, its room to the levels below and above, the seconds until the plan has it set off for its target's height, and the time left before the fruit it let go is judged (it must not extend meanwhile); then the platform's speed and the time elapsed |
| Episode infos | As the two-arm task's, with `picks_bottom`, `picks_middle`, `picks_top`, `snapped_while_pulling` (the branches that broke while an arm held a fruit in the canopy), `promised` (the picks a plan of the whole episode from its start promises), `speed`, `solves`, `mean_solve_ms`, `stopped_by` (the arms whose protective stop ended the episode) and `pick_log` (when each pick was assigned, sealed, detached, released over the tray and delivered) |

```python
from pyhelios import robotlearning as rl
from pyhelios.robotlearning.tasks.three_level_harvest import scripted_actions

env = rl.make_vec_env("three_level_apple_harvest", variants=[33, 34], copies_per_variant=1, threads=2, config={"speed_range": (0.05, 0.05)})
records = []
rl.evaluate(env, scripted_actions, 2, records)
print(sum(info["picks"] for _, info in records) / len(records), "fruit picked per episode")
```
