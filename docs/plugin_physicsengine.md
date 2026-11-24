# Physics Engine Plugin Documentation {#PhysicsEngineDoc}

[TOC]

<table>
<tr><th>Dependencies</th><td>MuJoCo 3.16.0, downloaded and built automatically (or an installed copy through `-Dmujoco_DIR`). Plant support needs the plant architecture plug-in.</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import PhysicsEngine, PlantArticulation, ContactSensor`</td></tr>
<tr><th>Main Class</th><td>\ref pyhelios.PhysicsEngine.PhysicsEngine "PhysicsEngine"</td></tr>
</table>

## Overview

The physics engine simulates rigid and articulated bodies with [MuJoCo](https://mujoco.org): plants grown with PlantArchitecture (as articulations of capsule links joined by springy joints), articulations described link by link, kinematic boxes that push what they touch, and robot models loaded from URDF or MJCF files. One engine holds one scene. `createInstance()` adds independent parallel copies of it, which `stepInstances()` advances on worker threads. Context geometry bound to links follows the simulation through `updateContextGeometry()`.

Robots and their components are in the \ref RoboticsDoc "robotics plug-in", which is built on this one.

## System Requirements

<table>
  <tr><th>Dependencies</th><td>MuJoCo 3.16.0. A bare `build_scripts/build_helios` downloads and builds it (network access needed at build time); it is a shared library placed beside libhelios.</td></tr>
  <tr><th>Platforms</th><td>Windows, Linux, macOS</td></tr>
  <tr><th>GPU</th><td>Not used</td></tr>
  <tr><th>Wheels</th><td>Not yet included in PyPI wheels: build from source to use it.</td></tr>
</table>

## Building a Scene

Add everything to simulate, then `initialize()`. After that, add instances and step.

```python
from pyhelios import Context, PlantArchitecture, PhysicsEngine, PhysicsEngineParameters, PlantPhysicsParameters, PlantArticulation, PlantArticulationLinkType
from pyhelios.types import vec3

with Context() as context:
    plants = PlantArchitecture(context)
    plants.loadPlantModelFromLibrary("tomato")
    plant = plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 100)

    # Choose which links can come off: here every fruit
    articulation = PlantArticulation(plants, plant)
    fruit = articulation.findLinksInBox(PlantArticulationLinkType.FRUIT, vec3(-5, -5, -5), vec3(5, 5, 5))

    engine = PhysicsEngine(context)
    plant_id = engine.addPlant(plants, plant, parameters=PlantPhysicsParameters(rigid_internodes=True, detachable_links=fruit))
    engine.initialize(PhysicsEngineParameters(ground_collisions=True))

    engine.setDetachForce(plant_id, fruit[0], 5.0)   # newtons
    engine.step(500)                                  # 1 s at the default 2 ms time step
    print(engine.isLinkDetached(plant_id, fruit[0]), engine.getDetachableLinkLoad(plant_id, fruit[0]))
    engine.updateContextGeometry()                    # move the plant's Context geometry to where it settled
```

`PlantPhysicsParameters` choose how a plant is simulated: `rigid_internodes` welds the wood (much faster), with `flexible_links` left springy; `detachable_links` (fruit) are held by joints that break at the force `setDetachForce()` gives. `USDExportParameters` give the physical properties of wood and organs (Young's modulus, density, organ masses).

Articulations can also be described directly with `PhysicsArticulation`, `PhysicsLink` and `PhysicsCollisionShape`, and models loaded with `addModelFile(filename, prefix)`; `addPositionServo()` drives a model's joint toward a target.

## Parallel Instances

```python
for _ in range(7):
    engine.createInstance()          # 8 instances, each starting from the reset pose
engine.stepInstances(1000, 0)        # every instance, one thread per hardware thread
engine.resetInstance(3)              # back to the reset pose (setResetPose() changes it)
```

Instances share the compiled model but have separate states, so stepping them in parallel gives exactly what stepping them one at a time would.

## Plant Queries

`PlantArticulation` gives a plant's links (names, organ types, parents, positions, radii, masses, the Context object of each) for choosing links to simulate or to target, and `findBearingInternode()` and `findSupportingInternodes()` walk from an organ toward the trunk. `NearestPlantOrgan` finds the organ of a type nearest each of many points, such as the wood behind a fruit.

## Contact Sensing

`ContactSensor(engine, body_name)` measures the contact force on a body of a loaded model and everything it carries, split by partner: plant links by their label (`plantLinkLabel()`: such as wood, fruit and leaf), kinematic boxes, other bodies, and a "target" link set with `setTargetLink()`.

## Notes and Limits

- MuJoCo's memory arena is allocated in full for every instance: with many instances of a large model, set `PhysicsEngineParameters.memory_arena_megabytes`. MuJoCo ends the process (rather than raising an error) if its solver runs out of this memory, so leave a wide margin.
- `PhysicsEngine` methods raise `PhysicsEngineError` with the native error, and raise if the Context has been destroyed.
- The MuJoCo model and data (`getMuJoCoModel()`, `getMuJoCoData()` in C++) are not exposed.
