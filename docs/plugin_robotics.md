# Robotics Plugin Documentation {#RoboticsDoc}

[TOC]

<table>
<tr><th>Dependencies</th><td>The physics engine and plant architecture plug-ins. Cameras need the visualizer; radiation movie cameras need radiation and leafoptics.</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import FruitHarvestTask, Robot, VacuumCup, ToolVelocityAction, ControlLoop, ParallelRobotSimulations, RobotCamera`</td></tr>
<tr><th>Main Classes</th><td>\ref pyhelios.FruitHarvestTask.FruitHarvestTask "FruitHarvestTask", \ref pyhelios.Robotics.Robot "Robot", \ref pyhelios.Robotics.ParallelRobotSimulations "ParallelRobotSimulations"</td></tr>
</table>

> **Source builds only.** The physics engine and robotics plug-ins are built by default by `build_scripts/build_helios` (which downloads and builds MuJoCo), but the PyPI wheels do not include them yet.

## Overview

The robotics plug-in simulates robot arms and their tools on the \ref PhysicsEngineDoc "physics engine", working on plants. It has three levels:

1. **The fruit harvest task** (`FruitHarvestTask`): a complete reinforcement learning task, written in C++, in which a mobile arm with a vacuum cup picks apples (or the fruit of any library plant). `pyhelios.robotlearning.FruitHarvestVecEnv` makes it a vector environment that Stable-Baselines3 trains on unchanged.
2. **Building blocks** for writing other robot simulations: `Robot`, components that run every physics step (`VacuumCup`, `ParallelGripper`, `ToolVelocityAction`, `JointPositionAction`, `JointVelocityAction`, `BaseVelocityAction`, `VacuumCupGripAction`, `ParallelGripperAction`, `ProtectiveStop`), `ControlLoop`, and `ParallelRobotSimulations`, which steps many copies of several scenes together.
3. **`RobotCamera`**: color, depth and per-pixel primitive and object images from a fixed camera or one mounted on the robot.

For writing a whole task in Python on the building blocks, see \ref RobotLearningDoc "Robot Learning".

## System Requirements

<table>
  <tr><th>Dependencies</th><td>physicsengine (MuJoCo 3.16.0, built automatically) and plantarchitecture. RobotCamera and the task's cameras need visualizer; its radiation movie cameras need radiation and leafoptics and an RTX-class GPU.</td></tr>
  <tr><th>Platforms</th><td>Windows, Linux, macOS</td></tr>
  <tr><th>Wheels</th><td>Not yet included in PyPI wheels: build from source to use it.</td></tr>
  <tr><th>Python packages</th><td>For the vector environments, training, export and movies: `pip install pyhelios3d[rl]`</td></tr>
</table>

## The Fruit Harvest Task

`FruitHarvestTask(tree_seeds, copies_per_tree, thread_count, seed, parameters)` grows each tree (one physics engine each) and its copies. Every per-step call covers all copies at once, with one row per copy.

```python
import numpy as np
from pyhelios import FruitHarvestTask, FruitHarvestTaskParameters, FruitHarvestOutcome

with FruitHarvestTask([301, 302], copies_per_tree=2, thread_count=8, seed=2000) as task:
    observations = task.reset()                                   # (4, 26)
    actions = np.zeros((task.getCopyCount(), 4), np.float32)      # tool velocity (3) and grip (1), in [-1, 1]
    observations, rewards, outcomes, terminal = task.step(actions)
    for copy in np.flatnonzero(outcomes != FruitHarvestOutcome.RUNNING):
        print(copy, FruitHarvestOutcome(outcomes[copy]).name, task.getLastEpisode(copy))
```

A copy whose episode ends is reset inside `step()`: its row of observations is then the first of its next episode, and its row of `terminal` holds its last. Outcomes are `RUNNING`, `SUCCESS`, `TIMEOUT`, `SLIPPED`, `KNOCKED_OFF` and `COLLISION` (a protective stop). `getLastEpisode()` gives a `FruitHarvestEpisodeRecord` (detachment force, peak contact force, steps to grip, and so on) for understanding how a controller succeeds or fails.

`FruitHarvestTaskParameters` hold the settings; the defaults are the apple harvest of the Helios sample (a mature tall-spindle apple wall, grown to 2114 days). A small plant builds in seconds, which suits tests:

```python
small = FruitHarvestTaskParameters(plant_model="tomato", plant_age=100, min_fruit_height=0, max_fruit_height=3, candidates_per_tree=3, settling_physics_steps=250)
```

### Training, evaluation and the scripted controller

```python
from stable_baselines3 import PPO
from pyhelios.robotlearning import FruitHarvestVecEnv, evaluate, scripted_actions, report

env = FruitHarvestVecEnv(range(1, 9), copies_per_tree=2, threads=16, seed=0)
env.set_near_start_fraction(0.5)                    # practise the last part of the task
model = PPO("MlpPolicy", env, device="cpu").learn(1_000_000)

held_out = FruitHarvestVecEnv(range(301, 313), copies_per_tree=2, threads=16, seed=2000)
print(report(*evaluate(held_out, scripted_actions, 10)))
print(report(*evaluate(held_out, model, 10)))
```

The environment's infos carry `outcome`, `is_success`, `TimeLimit.truncated` (true for a timeout, so its value is still bootstrapped) and `episode`, so no `VecMonitor` is needed. On Linux, the scripted controller reproduces the Helios C++ sample's 240 episodes on trees 301–312 (2 copies × 10 episodes, seed 2000) record for record.

### Cameras and movies

- `enableWristCamera(width, height)` and `renderWristCameras()` give an image per copy for image observations; `measureWristCameraView()` tells what fraction of the image shows the target fruit, other fruit, leaves and wood.
- `getDisplayState(copy)` gives every tree link's pose and the robot's joints; `addMovieScenery()`, `enableMovieCamera()` and `renderMovieFrame()` draw a copy from outside in any recorded pose, and `enableRadiationMovieCameras()` and `renderRadiationMovieFrame()` draw it with the radiation model's cameras.

## Building Blocks

```python
from pyhelios import Context, PhysicsEngine, ContactSensor, Robot, VacuumCup, VacuumCupGripAction, ToolVelocityAction, ProtectiveStop, ControlLoop, ParallelRobotSimulations
from pyhelios.types import vec3

context = Context()
engine = PhysicsEngine(context)
robot = Robot(engine, "my_arm.urdf", "arm", vec3(0, 0, 0))        # before engine.initialize()
robot.addJointServo("shoulder", 500, 50)
robot.setTool("tool", vec3(0.1, 0, 0), vec3(1, 0, 0))
engine.initialize()
robot.initialize()
for _ in range(3):
    engine.createInstance()
robot.prepareInstances()

cup = VacuumCup(robot, "tool", vec3(0.1, 0, 0), vec3(1, 0, 0))
stop = ProtectiveStop(ContactSensor(engine, "arm/base"), 50.0)
move = ToolVelocityAction(robot, max_speed=0.3, max_lead=0.05)
grip = VacuumCupGripAction(cup)
loop = ControlLoop(engine, 20)                 # 20 physics steps (40 ms) per control step
for component in (cup, stop, move):
    loop.addComponent(component)

simulations = ParallelRobotSimulations(4)
simulations.addVariant(engine, loop, [move, grip])   # 4 copies, 4 action numbers each
steps, events = simulations.step(actions)             # actions: (copies, 4)
tool = Robot.getToolPositionAll(simulations, [robot])   # (copies, 3)
held = VacuumCup.isGrippedAll(simulations, [cup])
```

**Stepping without a ControlLoop.** A `ControlLoop` applies the grip of every `VacuumCup` and `ParallelGripper` added to it before each physics step, and lets go of a target whose seal breaks or which slips. When stepping the engine yourself with `PhysicsEngine.step()`, call `applyForces(dt, instance=0)` (helios-core 1.3.101+) on each cup or gripper before every step, gripping or not, with `dt` the physics time step (`engine.getTimestep()`): `grip()` and `grasp()` only capture the target, and without `applyForces()` they apply no force, so a freed fruit falls away. `applyForces()` also clears the forces of the previous step, and it does not release the target by itself: check `isSealOverloaded()` (cup) or `getGripLoad() > 1` (gripper) after each step and call `release()`.

```python
cup.setTarget(fruit_articulation, 1)
if cup.grip():
    for _ in range(500):
        cup.applyForces(engine.getTimestep())
        engine.step()
        if cup.isSealOverloaded():
            cup.release()
            break
```

`ParallelGripper(robot, body_name, grasp_point, approach_axis, finger_joints)` is a two-finger gripper such as a Franka hand. `grasp()` closes it on its target only when the target's center is within `ParallelGripperParameters.capture_radius` (22 mm) of the grasp point between the fingers; it then drives the finger servos onto the target and holds it with springs, as friction between closed fingers would, until the load passes `slip_force` or `slip_moment`. In a `ControlLoop` it lets go of a fruit that slips and ends the control step. `ParallelGripperAction` commands it with one number per control step.

`BaseVelocityAction(robot, x_joint, y_joint, yaw_joint, max_speed, max_lateral_speed, max_turn_rate, max_lead, max_turn_lead)` drives a mobile base modeled the way Ridgeback-like bases are in simulation, by slides along x and y and a hinge about z rather than wheels. Its three numbers are forward speed, sideways speed and turn rate in the base's own frame; the joints' servo targets follow, each leading its joint by at most a set amount, so a base driven into a trunk pushes on it with its servos' force limits.

Methods ending in `All` read every copy in one native call, from one object per variant; methods ending in `For` set the listed copies. Every Python object keeps what it was built on alive (a component its robot, a control loop its components, the simulations their engines, loops and actions), and refuses calls once any of those has been destroyed.

## RobotCamera

`RobotCamera(engine, context, width, height)` renders a Context as it stands in one instance: `setPose()` or `mountOnBody()`, then `render(instance)` and `getColorImage()`, `getDepthImage()`, `getPrimitiveImage()` and `getObjectImage()`. `RobotCamera.renderAll(simulations, cameras)` renders every copy.

## Threads

- OpenGL is tied to a thread: create a camera (or enable the task's cameras) and render on the same thread. PyHelios raises an error when a render call comes from another thread.
- The worker threads of the task and of `ParallelRobotSimulations` are kept for their lifetime and never touch Python objects. Native calls release the GIL.

## Cost and Scale

- A mature apple tree takes minutes and about 0.7 GB to build; 12 trees with 2 copies each build in a few minutes on 16 threads. A 100-day tomato builds in seconds.
- Training on state observations runs at about 300 control steps per second on 16 threads; rendering wrist cameras is much slower.
- A 1280 × 720 radiation movie frame takes tens of seconds on an RTX-class GPU.
