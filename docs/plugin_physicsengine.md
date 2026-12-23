# Physics Engine Plugin Documentation {#PhysicsEngineDoc}

[TOC]

<table>
<tr><th>Dependencies</th><td>MuJoCo 3.16.0, downloaded and built automatically (or an installed copy through `-Dmujoco_DIR`). Plant support needs the plant architecture plug-in.</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import PhysicsEngine, PlantPhysicsArticulation, ContactSensor`</td></tr>
<tr><th>Main Class</th><td>\ref pyhelios.PhysicsEngine.PhysicsEngine "PhysicsEngine"</td></tr>
</table>

> **Source builds only.** The physics engine plug-in is built by default by `build_scripts/build_helios` (which downloads and builds MuJoCo), but the PyPI wheels do not include it yet.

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
from pyhelios import Context, PlantArchitecture, PhysicsEngine, PhysicsEngineParameters, PlantPhysicsParameters, PlantPhysicsArticulation, PlantArticulationLinkType
from pyhelios.types import vec3

with Context() as context:
    plants = PlantArchitecture(context)
    plants.loadPlantModelFromLibrary("tomato")
    plant = plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 100)

    # Choose which links can come off: here every fruit
    articulation = PlantPhysicsArticulation(plants, plant)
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

- `stiffness_scaled_links` and `stiffness_scales` multiply chosen joints' stiffness (with their damping and armature). With `rigid_internodes`, a flexible internode carries the welded internodes beyond it, so its joint should be about as compliant as all of them in series: for n welded internodes, the factor 1 / (1 + n). Summing the welded joints' own compliances over-softens the branch, since the thin internodes nearest the fruit, which bend little under a load there, then dominate.
- `apply_joint_armature` adds the joint armature the plant model computes. The discrete integrator is stable without it, but the iterative solvers (PGS, CG) then need several times more iterations on plants, whose stiff joints on very light links (such as fruit stem tips) leave their problem badly conditioned.
- `modulus_of_rupture` (Pa, off by default) makes flexible wood break when its bending moment passes modulus_of_rupture × πr³/4 (green apple wood is about 45–60 MPa). A broken joint loses its spring and hangs limp, in that instance only, until `resetInstance()`; `isLinkBroken()`, `getBrokenLinkCount()` and `setBreakageEnabled()` go with it.
- With `ground_collisions` and `articulation_collisions`, the ground is frictionless unless `PhysicsEngineParameters.ground_friction` is positive; `ground_rolling_friction` (a few millimeters) stops fallen fruit from rolling away.

### Leaves That Bend

Leaves are rigid by default. Setting `leaf_segments` and `leaf_bending_stiffness` in `USDExportParameters` divides their blades into segments joined by hinges, so that a leaf bends when it is pushed and springs back when it is let go (helios-core 1.3.102). How to choose the values is described under \ref PlantArchBendingLeaves "Leaves That Bend in a Physics Simulation" in the plant architecture documentation.

```python
settings = USDExportParameters(leaf_segments=3, leaf_bending_stiffness=2e-4, petiole_elastic_modulus=1e8,  # placeholders, not measurements
                               gravity_preload=True, damping_ratio=0.5,
                               segmented_leaf_objIDs=plants.getPlantLeafObjectIDsNearFruit(plant, 0.05))
plant_id = engine.addPlant(plants, plant, settings, PlantPhysicsParameters(rigid_internodes=True))
```

Each segment has its own collision shape, and segments of one leaf do not collide with each other. `updateContextGeometry()` bends the leaf's mesh with its segments. `PlantPhysicsArticulation.getLinkLeafSegments()` tells which segment of its leaf each link is. Preloads are left out when `PhysicsEngineParameters.gravity` is off.

### Articulations Built by Hand

Articulations can also be described directly with `PhysicsArticulation`, `PhysicsLink` and `PhysicsCollisionShape`, and models loaded with `addModelFile(filename, prefix)`; `addPositionServo()` drives a model's joint toward a target. A `PhysicsLink` with joint type `PhysicsJointType.HINGE` turns only about its `hinge_axis`; `spring_preload` holds a link in its rest pose against its weight; and `bindPolymeshVerticesToLinks()` makes a mesh bend with the links its vertices follow.

## Parallel Instances

```python
for _ in range(7):
    engine.createInstance()          # 8 instances, each starting from the reset pose
engine.stepInstances(1000, 0)        # every instance, one thread per hardware thread
engine.resetInstance(3)              # back to the reset pose (setResetPose() changes it)
```

Instances share the compiled model but have separate states, so stepping them in parallel gives exactly what stepping them one at a time would.

## Plant Queries

`PlantPhysicsArticulation` gives a plant's links (names, organ types, parents, positions, radii, masses, the Context object of each) for choosing links to simulate or to target, and `findBearingInternode()` and `findSupportingInternodes()` walk from an organ toward the trunk. `NearestPlantOrgan` finds the organ of a type nearest each of many points, such as the wood behind a fruit: `find()` searches the plant's rest shape, and `find_live(points, engine, articulationID)` searches it where it is now in a simulation, following wood that bends. `PhysicsEngine.getLinkPointPosition()` gives where a point fixed to a link has moved to.

## Contact Sensing

`ContactSensor(engine, body_name)` measures the contact force on a body of a loaded model and everything it carries, split by partner: plant links by their label (`plantLinkLabel()`: such as wood, fruit and leaf), kinematic boxes, other bodies, and a "target" link set with `setTargetLink()`.

With `PhysicsEngineParameters.merge_welded_links` (on by default), a welded link is simulated as part of the body of the nearest link above it that can move, so one MuJoCo body can carry the collision shapes of several links. `hasOwnBody(articulationID, link_index)` tells whether a link kept a body of its own and `getLinkBodyID()` gives the body that carries it; `getGeomLink(geom_ID)` (helios-core 1.3.101+) gives the `(articulationID, link_index)` a MuJoCo collision shape (geom) belongs to, or `None` for a shape that belongs to no articulation link, such as a kinematic box, the ground, or a shape of a model loaded with `addModelFile()`. A geom ID outside the model raises `PhysicsEngineError`.

## Soft Contact with Twigs

Contact between a robot and wood is rigid by default. With `PhysicsEngineParameters(soft_contact_radius=r)`, wood capsules thinner than `r` (twigs) make soft contact with robots (loaded models) instead: a spring on the overlap (`soft_contact_stiffness`, N/m) and a damper on the closing speed (`soft_contact_damping`, N·s/m), capped at `soft_contact_max_force` (N) per pair of robot geom and twig, so a robot pushes twigs aside with a bounded force. This is how OrchardBench models twigs; the defaults (1200 N/m, 45 N·s/m, 30 N) are theirs, and its twigs are those under 10 mm in radius. Twigs keep colliding rigidly with kinematic boxes, the ground and other links. `getSoftContactForce()` gives the total soft contact force in an instance's last step. Soft contacts are applied forces rather than MuJoCo contacts, so `ContactSensor` (and a `ProtectiveStop` built on it) does not count them.

## Notes and Limits

- MuJoCo's memory arena is allocated in full for every instance: with many instances of a large model, set `PhysicsEngineParameters.memory_arena_megabytes`. MuJoCo ends the process (rather than raising an error) if its solver runs out of this memory, so leave a wide margin.
- `PhysicsEngine` methods raise `PhysicsEngineError` with the native error, and raise if the Context has been destroyed.
- The MuJoCo model and data (`getMuJoCoModel()`, `getMuJoCoData()` in C++) are not exposed.
