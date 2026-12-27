# Changelog

# [v0.1.46] YYYY-XX-XX

- Updated helios-core to v1.3.102

## Plant Architecture
- Added `leaf_segments` and `leaf_bending_stiffness` to `writePlantStructureUSD()`, `getPlantArticulation()` and `USDExportParameters`, which divide leaf blades into hinged segments so that leaves bend in a physics simulation
- Added `segmented_leaf_objIDs`, which limits the division to chosen leaves, and `getPlantLeafObjectIDsNearFruit()`, which finds the leaves close to fruit
- Added `petiole_elastic_modulus`, a Young's modulus for petioles separate from that of wood
- Added `gravity_preload`, which makes the joints carry the plant's weight in the pose it was grown in, so that it does not sag under gravity
- Added `damping_ratio`, which damps each joint for the weight it carries; `writePlantStructureUSD()` had rejected this name as removed
- `PlantArticulationLink` now gives the leaf segment a link stands for, and `PlantArticulationJoint` its hinge axis and spring preload
- `writePlantStructureUSD()` now raises `ValueError` for a negative or non-finite value of any physical parameter
- Fixed the mass of leaves in `writePlantStructureUSD()` and `getPlantArticulation()`, which was far too large for young leaves and small leaflets
- Fixed leaves and fruit missing from `writePlantStructureUSD()` and `getPlantArticulation()` on plants with a compressed crown, such as strawberry
- Fixed leaflets, flowers and fruit pivoting at the wrong point in `writePlantStructureUSD()` and `getPlantArticulation()`; each now hangs from where it grows
- Fixed masses in the file written by `writePlantStructureUSD()` being rounded to the nearest milligram
- Fixed the center of mass and inertia of leaves, flowers and fruit in `writePlantStructureUSD()` and `getPlantArticulation()`, which was centimeters off for many leaflets and fruit
- `writePlantStructureUSD()` now writes the center of mass of every link, which PhysX had taken from the collision shape
- Added `physx_solver_type`, `contact_stiffness`, `contact_damping` and `max_joint_velocity` to `writePlantStructureUSD()`
- `writePlantStructureUSD()` now asks for the PGS solver with 8 iterations, slightly soft contact and a joint speed cap by default, instead of settings with which PhysX threw about 1 in 10 pushed plants apart; a stage that references the plant has to set the solver and its robot's iteration count itself
- The default `armature_stability_ratio` is now 1 instead of 8, at which PhysX does not hold plants up
- Fixed the display mesh of peduncles in the file written by `writePlantStructureUSD()`, which was drawn away from the peduncle

## Physics Engine
- Leaves divided with `USDExportParameters.leaf_segments` bend in the simulation, and their Context meshes bend with them
- Added a hinge joint (`PhysicsJointType.HINGE`, `PhysicsLink.hinge_axis`)
- Added `PhysicsLink.spring_preload`, which holds a link in its rest pose against its weight
- Added `PhysicsEngine.bindPolymeshVerticesToLinks()`, which makes a Context mesh bend with the links its vertices follow
- Added `PlantPhysicsArticulation.getLinkLeafSegments()`
- Fixed plants with compound leaves being thrown apart when `PhysicsEngineParameters.articulation_collisions` is enabled

# [v0.1.45] 2026-12-14

- Updated helios-core to v1.3.101

## Context
- Added `getAllMaterialIDs()`, `getPrimitiveMaterialIDs()` and `isMaterialAutomatic()`
- Added `copyMaterialData()` and `doMaterialsHaveSameData()`
- Added `getPrimitiveDataLabelCount()`, the number of primitives that hold a primitive data label
- Added `Global.readEXR()`, which reads the channels of an EXR image as Helios writes them
- Radiation and energy balance optical properties (spectra, `reflectivity_<band>`, `emissivity_<band>`, ...) can now be set once on a named material with `setMaterialData()`, the material's value taking precedence over primitive data
- The copy of an automatic material made when a primitive changes appearance is now named `__auto_copy_...` and is left out of `listMaterials()` and `getMaterialCount()`
- `annotation.writeLabelBoundingBoxes()` now creates an output directory with more than one missing level instead of raising

## Visualizer
- Added path-traced rendering (`renderPathTraced()`, `PathTraceSettings`), on the CPU or a Vulkan GPU, with denoising, depth of field and EXR channel output
- Added a uniform sky (`setPathTraceSkyUniform()`), a physical Nishita sky (`setPathTraceSkyNishita()`, `PathTraceNishitaSky`) and a sun disc (`setPathTraceSun()`) for path-traced renders
- Added sphere, rectangle and disk light sources (`addSphereLightSource()`, `addRectangleLightSource()`, `addDiskLightSource()`) with settable position, size, rotation, color, intensity and soft shadows
- Added `setLightColor()`, `getLightColor()` and `getLightDirection()`
- Added `enableDepthPrepass()` / `disableDepthPrepass()`; the depth pre-pass is on by default and speeds up lit canopy renders
- Added `prepareContextGeometry()` and `makeContextCurrent()` for working with several visualizers
- `getWindowPixelsRGB()` and `getDepthMap()` now return rows top-down, as `getPixelUUIDs()` and saved images do; code that flipped their rows must stop

## Photosynthesis
- Added leaf nitrogen scaling of photosynthetic capacities (`enableLeafNitrogenScaling()`, `disableLeafNitrogenScaling()`, `LeafNitrogenPhotosynthesisScaling`), with the optional outputs `Vcmax25`, `Jmax25` and `Vpmax25`
- Fixed the Farquhar model lowering net photosynthesis by up to about 0.25 umol/m^2/s where two limiting rates are nearly equal

## LeafOptics
- Added `runOnMaterial()`, which sets leaf spectra once on a named material instead of on every leaf primitive

## Packaging
- Wheel builds now fail if any plug-in `plugin_metadata.py` ships for the platform is missing from the wheel, instead of checking a fixed list that left out five plug-ins (including LiDAR and SimpleCanopy)

## Build
- The `physicsengine` and `robotics` plugins are built by default, downloading and building MuJoCo 3.16.0; PyPI wheels do not include them yet
- Source builds on macOS now use the OpenMP runtime already in the Python process, or PyTorch's when it is installed, instead of one fixed at build time
- Fixed the process aborting with "OMP: Error #15" on macOS when PyTorch was imported after PyHelios, and PyHelios refusing to import after PyTorch

## PhysicsEngine
- Added the `PhysicsEngine` plugin, which simulates plants, articulations, kinematic boxes and robot models with MuJoCo in many parallel instances
- Added `PlantPhysicsArticulation`, which chooses which links of a plant are simulated, and how
- Added `NearestPlantOrgan`, which finds the plant organ nearest a point, at rest or where the plant is now in a simulation
- Added `ContactSensor`, which splits the contact force on a robot body by what touches it
- Added `PlantPhysicsParameters.stiffness_scaled_links` and `stiffness_scales`, which scale the stiffness of chosen plant joints
- Added `PhysicsEngineParameters.ground_friction` and `ground_rolling_friction`, so that fallen links come to rest on the ground
- Added soft, force-capped contact between robots and wood thinner than `PhysicsEngineParameters.soft_contact_radius`
- Added breaking wood: a plant joint whose bending moment passes `PlantPhysicsParameters.modulus_of_rupture` breaks and hangs limp until its instance is reset
- Added `PhysicsEngine.getGeomLink()`, which finds the articulation link a MuJoCo geom belongs to

## Robotics
- Added `Robot`, which loads a URDF or MJCF robot into a physics simulation with servo-driven joints, inverse kinematics and tool force
- Added `ControlLoop` and `ParallelRobotSimulations`, which step many copies of a robot simulation in parallel and read or set every copy in one call
- Added the end effectors `VacuumCup` and `ParallelGripper`, with their grip actions
- Added the robot actions `ToolVelocityAction`, `JointPositionAction`, `JointVelocityAction` and `BaseVelocityAction`
- Added `ProtectiveStop`, which stops a robot when its contact force passes a limit
- Added `VacuumCup.applyForces()` and `ParallelGripper.applyForces()`, needed to hold a grip when stepping a `PhysicsEngine` without a `ControlLoop`
- Added `RobotCamera`, which renders color, depth, primitive and object images of a simulation instance
- Added `FruitHarvestTask`, the robotics plugin's fruit-picking reinforcement learning task, with its wrist camera and movie rendering

## RobotLearning
- Added `pyhelios.robotlearning` (experimental: its interfaces may still change), which turns a robot task written in Python as a `RobotTask` into a Stable-Baselines3 vector environment with `make_vec_env()`
- Added `FruitHarvestVecEnv`, a Stable-Baselines3 vector environment over the fruit harvest task, with its scripted controller
- Added `evaluate()`, `record()`, `render_movie()` and `export_policy()` (to ONNX) for robot learning environments
- Added the `two_arm_apple_harvest` task, in which a gantry with two suction arms picks apples from a fruiting wall into a bin
- Added the `three_level_apple_harvest` task, in which a harvester with three stacked suction arms that cannot pass each other picks apples from a row of fruiting-wall trees while driving down it
- Added `harvest_scheduling`, which assigns fruit to the arms of a multi-level harvester and decides when each arm sets off, using CP-SAT or earliest-deadline-first
- Added the `rl` install extra (`pip install pyhelios3d[rl]`), with Stable-Baselines3, ONNX export, movie writing and OR-Tools

## PlantArchitecture
- Added the `PlantJointType.PEDICEL` joint and `PlantJointID.flower_index`, which turn a single flower or fruit on its peduncle
- Peduncle joints can now be lengthened and bent (`length_scale`, `bend_degrees`, `bend_lateral_degrees`, `setPlantJointLength()`)
- Added `setPeduncleTipPosition()`, which bends and stretches a peduncle so that its tip reaches a given point
- Added `setPeduncleNodePositions()`, `setPeduncleFlowerCount()` and `setPeduncleFlowerGeometry()`, which prescribe a floral bud's peduncle, number of flowers or fruit, and their placement from measurements
- Added `getFloralBudState()` (`FloralBudState`, `FloralPlacement`), which tells whether a peduncle, flower or fruit was grown, posed or prescribed and how each organ is oriented, and `pedicelHasJoint()`
- Added the low-level floral placement functions `moveFloralOrganToFrame()`, `replacePeduncleCenterline()` and `recordFloralOrganCollisionTurn()`
- Added `LeafPrototype.sweep_curvature` and `setPetioleLeafSweep()`, which sweep a leaf blade sideways within its own plane
- Added `pruneSelfIntersectingShoots()`, which cuts the branches that pass through other branches of the same plant
- Added light-dependent leaf nitrogen (`NitrogenParameters.light_dependent_leaf_N` and its three parameters) and `accumulateLeafPAR()`, which collects the PAR each leaf absorbs
- A posed peduncle, flower or fruit is now kept when its bud changes from flower to fruit instead of being rebuilt
- Flower and fruit links of `getPlantArticulation()` now name their own pedicel joint instead of the peduncle joint
- In the nitrogen model, `max_N_accumulation_rate` now limits mature leaves only; expanding leaves take the nitrogen they need to reach their target

# [v0.1.44] 2026-12-04

- Updated helios-core to v1.3.100

## SimpleCanopy
- Added the `simplecanopy` plug-in as `SimpleCanopyModel`, which computes per-plant absorbed direct and diffuse radiation and sunlit/shaded leaf fractions from envelopes fit to each plant's crown
- Added crown envelope fitting for every plant of a `PlantArchitecture` (`fitCrownEnvelopes()`) or from primitive UUIDs (`fitCrownEnvelopeFromUUIDs()`)
- Added shared envelopes for groups of plants whose foliage intermingles (`fitGroupEnvelopes()`, `fitGroupEnvelopeFromUUIDs()`)
- Added moment-matched envelope sizing as an alternative to percentile trimming (`setEnvelopeSizing()`)
- Added `setCrownEnvelope()`, which injects an envelope with a given leaf-angle distribution instead of fitting one
- Added canopy-wide sampling with shading between crowns (`setSamplingMode()`)
- Added periodic lateral boundaries for row crops (`setLateralBC()`, `setCanopyFootprint()`)
- Added leaf scattering and soil reflection, set per band with `setBand()`
- Added uneven terrain that shades crowns and reflects radiation (`setTerrain()`)
- Added sunlit and shaded proxy leaves (`createProxyLeaves()`), so the leaf-level plug-ins can be run on two primitives per plant
- Added `runLongwave()`, which writes absorbed longwave radiation to the proxy leaves
- Added `getPlantLeafExchange()`, which scales the proxy leaves' photosynthesis, transpiration and temperature up to a plant
- Added fruit probes placed from plant geometry, at given positions or from a fruit distribution (`addFruitProbesFromPlant()`, `addFruitProbes()`, `addFruitProbesFromDistribution()`)
- Added fruit temperature results (`getFruitProbeStates()`, `getPlantFruitTemperature()`, `getFruitFractionAbove()`)

## Context
- `loadOBJ()` now reads the "Ks", "Ns" and "illum" lines of a .mtl file as a specular surface layer, so models exported from Blender reflect specularly in radiation simulations; a malformed line now raises an error
- `writeOBJ()` now writes "Ks" and "Ns" only for materials with a specular layer, instead of "Ks 0.0 0.0 0.0" for every material
- Added `include_normals` and `crease_angle_degrees` to `packGPUBuffers()`, which append the per-vertex normals the Visualizer shades with to the buffer
- Added `include_material_params` to `packGPUBuffers()`, which appends each group's per-material lighting parameters to the buffer

## Visualizer
- **Breaking change:** `setPhongMaterial()` and `getPhongMaterial()` now take and return `(ambient, diffuse, specular_roughness, specular_n)` for the new GGX highlight, instead of the Blinn-Phong `specular` and `shininess`
- Per-material highlights are now set with the material data "specular_roughness" and "specular_n"; "phong_specular" and "phong_shininess" raise an error when the geometry is built

## LiDAR
- Added `gapfillMissesStreamed()` and `triangulateHitPointsStreamed()`, which read a scan's returns through a `ScanReturnSource` callback instead of storing them in the cloud
- Added a chunked leaf-area inversion (`beginLeafArea()`, `addLeafAreaChunk()`, `endLeafAreaScan()`, `finishLeafArea()`, `cancelLeafArea()`) that gives the results of `calculateLeafArea()` without storing the returns
- Added `getVirtualMisses()` and `setVirtualMisses()`, which save and restore a scan's gap-filled misses as a compact `VirtualMissData` record
- Added `getVirtualMissRange()`, returning the positions, times, raster cells and origins of a range of a scan's gap-filled misses
- `getVirtualMissCount()` now also takes a scan ID
- Added `enableLeafAreaChannels()` and the `getLeafAreaChannel*()` readers, which gather first-return and subset inversions in the same pass as the leaf-area inversion
- Added `setMaxTriangulationMemory()`, `getMaxTriangulationMemory()` and `estimateTriangulationMemory()`
- Triangulation now raises an error before it would exceed the memory limit, instead of exhausting the machine's memory
- `calculateLeafArea()` now reads dense voxels at their Beer's-law value instead of a linear approximation that read them low
- `calculateLeafArea()` now subtracts the finite-sample bias of the Beer's-law inversion, so leaf area results change slightly
- Fixed `gapfillMisses()` and `calculateLeafArea()` rejecting real multi-return scans with exact per-pulse timestamps as if their timestamps had been rounded
- Fixed `calculateLeafArea()` reading too little leaf area in voxels entered by more than 16.8 million beams of one scan
- Fixed `triangulateHitPoints()` building a wrong mesh for multi-return data with returns in exactly the same direction
- Fixed `triangulateHitPoints()` leaving a scan out of the triangulation, with no error, when one of its returns lay at the scan origin

## EnergyBalance
- Added `setCanopyAirspaceGroundHeight()`, giving the ground height for the canopy airspace model when there are no ground primitives
- The canopy airspace model now reads primitive data "represented_leaf_area", so a primitive can stand in for many leaves
- Fixed the canopy airspace model measuring within-canopy wind speed and layer heights from the lowest leaf instead of the ground, which under-predicted boundary-layer conductance for tree canopies

## BoundaryLayerConductance
- Added `getLeafEllipse()`, returning the equivalent leaf ellipse the "Graefe" model takes for a set of primitives
- Fixed `setBoundaryLayerModel()` rejecting the "Graefe" model

## PlantArchitecture
- Added `ShootParameters.terminal_inflorescence_follows_phenology`, which lets a grass's terminal inflorescence wait for the phenological thresholds instead of appearing with the last phytomer
- Fixed `inflorescence_maturity_period` having no effect on axillary floral buds
- Fixed the "apple", "pistachio" and "walnut" trunks bending over when built tall
- Fixed flowers and fruit running past the base of their peduncle for shoot types with many flowers per peduncle, such as the "pistachio" model

## Photosynthesis
- Added `FarquharModelCoefficients.setTPU()` and `getTPUTempResponse()`, which set and read the TPU rate and its temperature response and turn the TPU limitation on
- The Farquhar coefficient array now carries TPU, so a library species read with `getSpeciesCoefficients()` or `getFarquharModelCoefficients()` and written back keeps its TPU instead of falling to the default of 2 umol/m²/s
- Fixed the one-argument `FarquharModelCoefficients` setters (`setVcmax()`, `setJmax()`, `setRd()`, `setQuantumEfficiency_alpha()`, `setLightResponseCurvature_theta()`) giving the rate an Arrhenius response with dHa = 60 kJ/mol instead of a constant
- The two- and three-argument `FarquharModelCoefficients` setters now report dHd = 10·dHa, the deactivation energy Helios uses for them
- `FarquharModelCoefficients` setters now raise an error for an optimum temperature outside 0-100 °C, or for `dhd` given without `topt`, instead of passing it on or ignoring it

## RadiationModel
- Fixed the Vulkan backend returning wrong results, or crashing, on GPUs without float atomic add, such as Intel integrated graphics on Windows
- The Vulkan backend now raises an error naming the device when it supports too few descriptor sets, instead of crashing

# [v0.1.43] 2026-11-26

- Updated helios-core to v1.3.99

## Context
- Added `getPrimitiveDataRevision(label)`, a counter that advances only when primitive data with that label is set, changed or removed
- Added `getSpectralTextureRevision()`, a counter that advances when a primitive's spectral texture or palette changes
- Seeded random sequences now match on every platform, and differ once from earlier versions for the same seed
- Fixed `writeXML()` losing precision on float and double values, and string data with spaces or XML markup not surviving a round trip
- `setPrimitiveData*()` for a list of UUIDs now raises an error naming a UUID that does not exist, before any data is set

## Global
- PyHelios no longer changes the process working directory during PlantArchitecture, RadiationModel, SolarPosition, LeafOptics, Visualizer and WeberPennTree calls
- Importing PyHelios now raises an error naming both libraries when it would load a second OpenMP runtime into the process, instead of the process later aborting with "OMP: Error #15" (GitHub issue #23)

## Build
- Source builds on macOS now link the OpenMP runtime of the active Python environment (e.g. conda's libomp) when it has one, instead of always using Homebrew's (GitHub issue #23)
- The build now prints which OpenMP runtime the library was linked against

## RadiationModel
- Fixed radiation camera images on macOS showing zero radiance for every other primitive (e.g. two black quadrants of a 2x2-subdivided tile) (GitHub issue #23)
- Fixed surfaces near the corners of an `"xy"` periodic domain receiving too little radiation on the Vulkan and OptiX 6 backends
- Large radiation cameras are now rendered in smaller tiles on the Vulkan and OptiX 8 backends, so they no longer trip the display driver's watchdog

## SolarPosition
- Fixed the sun azimuth being mirrored east-west when the local solar time fell outside 0-24 h (e.g. UTC times far from the prime meridian)

## StomatalConductance
- Added the Buckley et al. (2026) model: `Buckley2026Coefficients` and `setBuckley2026Coefficients()`, for all primitives, a list of UUIDs or a material
- Added the Buckley et al. (2026) species library: `setBuckley2026CoefficientsFromLibrary()` and `getBuckley2026CoefficientsFromLibrary()`
- `run()` now raises an error when a primitive's assigned coefficients cannot be read, instead of silently using the defaults

## Photosynthesis
- Added the optional Farquhar outputs "electron_transport_rate" and "dark_respiration", also written automatically when the Buckley et al. (2026) stomatal model is selected
- Fixed the empirical model returning NaN below 273 K, and 0 instead of the dark respiration rate for a dark leaf with closed stomata
- `run()` now raises an error when a primitive's assigned coefficients cannot be read, instead of silently using the defaults

## PlantHydraulics
- Added `outputPlantConductancePrimitiveData()`, which writes the whole-plant conductance "plant_hydraulic_conductance" and the plant's "soil_water_potential"
- Fixed time-stepped `run()` simulating a different length of time than `timespan`; `timestep` is now the first step of an adaptive run that ends exactly at `timespan`
- `run()` now raises an error for a negative or NaN hydraulic conductance instead of computing with it

## PlantArchitecture
- Added re-posing of grown plants at their joints: `getPlantJoints()`, `getPlantJointFrame()`, `setPlantJointPose()`, `setPlantJointPoses()`, `getPlantJointPose()`, `isPlantPosed()`, `resetPlantPose()` and `bakePlantPose()`, with the `PlantJointType`, `PlantJointID`, `PlantJointPose` and `PlantJointFrame` types
- Added `setPlantJointLength()`, which sets the length of a grown internode or petiole in meters
- Added `setShootNodePositions()`, which re-poses a grown shoot so its nodes lie at given positions
- Added `getPlantArticulation()`, which returns the links and joints written by `writePlantStructureUSD()` as Python objects
- `setPetioleNodePositions()` now carries the petiole's leaves to the new centerline instead of leaving them detached
- The "bougainvillea" and "cherrytomato" library models now branch far less, and the "olive" trunk thickens with age
- Fixed lateral shoots widening after their first phytomer (GitHub issue #110)
- Fixed a plant read with `readPlantStructureXML()` breaking dormancy again on its first `advanceTime()`
- Added `setPlantPhenologicalSpread()`, which spreads budbreak, flowering and fruit maturity of a plant over windows of days
- Added `setLeafDroop()` and `doesLeafDroop()`, which turn the self-weight droop of one leaf on or off
- Added `setLeafMidrib()`, `getLeafMidrib()`, `clearLeafMidrib()` and `hasLeafMidrib()`, which lay a leaf blade along a prescribed midrib polyline, with the `LeafMidrib` type
- Added the `PlantJointPose` fields `bend_degrees` and `bend_lateral_degrees`, which bend a petiole smoothly along its length
- Added `setPetioleTipPosition()`, which bends and lengthens a petiole so its tip reaches a given point
- Added `setGeometryUpdateScheduling()`, which sets how often the Context geometry is updated during growth with collision detection on
- The calibrated tomato example now converts its fitted leaf curvature to the 1.3.99 meaning, so its blades keep the curl they were fitted with
- `LeafPrototype.longitudinal_curvature` is now the angle in radians the blade bends through from base to tip; multiply older values by `longitudinal_curvature_exponent` + 1 to keep their look
- A leaf prototype with a non-finite blade shape value now raises an error instead of building a blade of NaN vertices
- The almond, apple and grapevine library models now spread their bloom or fruit set over 8 to 15 days instead of a single day
- Fixed `ShootParameters.vegetative_bud_break_time` being counted from the age of the bud's node instead of from when the bud became active
- `ShootParameters.vegetative_bud_break_time` now also delays a shoot tip's first new node after dormancy, so the walnut and redbud models leaf out later
- Fixed `duplicatePlantInstance()` not copying the source plant's seasonal state, flowers, fruit and girth
- Fixed the carbohydrate model slowing carbon-limited shoots as if every shoot type had a 3-day minimum phyllochron
- Fixed peduncles drawing black in models that did not set a peduncle color, including almond, apple and walnut
- Fixed the olive trunk bending over as it was built taller

## EnergyBalance
- `run()` now raises an error for an out-of-range air temperature, humidity or pressure instead of silently substituting defaults
- Fixed the GPU solver printing one "did not converge" line per primitive, even with messages disabled

## LiDAR
- `syntheticScan()` with `scan_grid_only=True` and no grid now raises an error instead of scanning against an inverted bounding box
- `syntheticScan()` now warns when a `RETURN_MODE_MULTI` scan has a `max_returns` other than 1, which that mode ignores

## Visualizer
- Fixed the background, colorbar, `displayImage()` and other window-space overlays being drawn too dark; they now appear in the colors of their source images
- Fixed headless `printWindow()` producing skewed images, or crashing, when the window width was not a multiple of 4

## SolarPosition
- Fixed `calibrateTurbidityFromTimeseries()` overwriting the atmospheric conditions set with `setAtmosphericConditions()`

# [v0.1.42] 2026-11-14

- Updated helios-core to v1.3.97

## Context
- Added normal and bump maps for materials: `setMaterialNormalMap()`, `setMaterialBumpMap()`, `setMaterialNormalMapStrength()`, `clearMaterialNormalMap()` and their getters
- Added per-primitive normal and bump maps: `setPrimitiveNormalMap()`, `setPrimitiveBumpMap()`, `clearPrimitiveNormalMap()`, their getters and `getPrimitiveNormalMapUV()`
- Added `getMaterialNormalMapTexels()`, `getNormalMapTexels()` and `clearNormalMapCache()`, which return decoded maps as the new `NormalMapTexels` class
- Added the `NormalMapKind` enum
- Added `getDeletedUUIDs(mark)`, which returns the primitives deleted since a mark from `getModifiedUUIDs()` and is not emptied by `markGeometryClean()`
- `loadOBJ()` now reads normal and bump maps from material files, and raises an error for a material whose bump image cannot be used
- `appendTubeSegment()` gives a segment appended with the texture or color of the tube's named material that material, instead of an automatic one
- Added `addTriangleSoup()`, which adds N triangles from an (N, 3, 3) vertex array, with optional UVs and per-triangle textures, in one native call
- Added `setTriangleVerticesBatch()`, which replaces the vertices of N existing triangles in one native call
- `addTrianglesFromArrays()` now adds the whole mesh in one native call instead of one call per triangle
- Fixed `addTrianglesFromArraysTextured()` returning UUIDs grouped by material instead of in face order when material IDs interleave
- Fixed `addTrianglesFromArraysTextured()` on Windows, which fell back to a slow per-triangle loop because the native function was not exported
- `addTrianglesFromArraysTextured()` now raises an error if the native function is missing, instead of silently falling back to a per-triangle loop
- Fixed `addTrianglesFromArraysTextured()` leaving some triangles behind when it failed partway
- Fixed `setTriangleVertices()` crashing on a UUID that is not a triangle; it now raises an error

## Global
- Added `Global.decodeNormalMapImage()`, `Global.classifyBumpImage()`, `Global.computeTangentFrame()` and `Global.applyTangentSpaceNormal()`
- Fixed overlapping PlantArchitecture, RadiationModel, SolarPosition, LeafOptics, Visualizer and WeberPennTree calls from different threads failing to find asset files and leaving the process's working directory changed

## PlantArchitecture
- Added `setFruitPrototypeFunction()` and `setFlowerPrototypeFunction()`, which let a Python function build a shoot type's fruit or flower geometry instead of a library prototype
- Added `appendShootFromNodePositions()`, which adds a measured shoot that continues its parent's axis from the parent's tip
- Added `canReshapeLeafInPlace()`, which tells whether reshaping a leaf would keep its primitive UUIDs
- Added `enableNitrogenModel()`, `disableNitrogenModel()` and `isNitrogenModelEnabled()`, so the nitrogen model can be run from Python
- Added `initializeNitrogenPools()` and `initializePlantNitrogenPools()`, which start every leaf at a given nitrogen content per unit leaf area
- Added `addPlantNitrogen()`, which applies nitrogen to a plant or to each plant in a list
- `setPetioleLeafGeometry()` takes optional `leaf_stalk_lengths` and `leaf_stalk_bases` to give placed leaflets measured stalks
- Added the "cucumber" (high-wire greenhouse) library plant
- `setPetioleLeafShape()` now accepts a `midrib_fold_fraction` from -1 to 1, where negative values fold the leaf halves down
- `setPetioleLeaflets()` now accepts `intercalary_leaflet_scale=None`, the default, which keeps the phytomer's own value as a negative value does
- Fixed `makePlantDormant()` documentation, which said non-dormant buds become dormant; they are killed
- Fixed `getCurrentShootParameters()` returning no fruit, flower, creation or callback function for the cucumber and apple fruiting-wall library shoot types, which a parameter round trip then dropped
- Library trees now complete their dormancy cycle in 365 days instead of 366, so a tree built at an age of 365 days is dormant and leafless
- Recalibrated the bean, soybean and capsicum library models (bean and soybean are smaller; capsicum no longer grows without limit)
- The olive library model takes a `trunk_height` build parameter, and apple_fruitingwall's `trunk_height` range is now 0.1-1.0 m

## Radiation
- `enforcePeriodicBoundary()` takes optional `excluded_uuids`, primitives that are not repeated, and `max_repeats`, which limits how many times the scene repeats
- `enforcePeriodicBoundary("none")` and `enforcePeriodicBoundary("")` now remove a periodic boundary, and an unknown boundary string raises `ValueError`
- The radiation model now applies material normal and bump maps
- Spectral textures can now be combined with specular surface layers
- Radiation camera metadata now records longitude and UTC offset positive East; both had the wrong sign

## Photosynthesis
- Fixed `setFarquharCoefficientsFromLibrary()` and `setSpeciesCoefficients()` giving species aliases and other spellings (e.g. `"APPLE"`, `"BigLeafMaple"`) the Almond coefficients; an unknown species now raises an error

## Energy Balance
- `run()` now raises an error for a negative or non-finite `moisture_conductance`

## Visualizer
- Added `enableNormalMaps()`, `disableNormalMaps()` and `areNormalMapsEnabled()`
- Added `getPixelUUIDsAndDepth()`, which returns the pixel UUID map and depth image from one render
- `getPixelUUIDs()`, `getDepthImage()` and `getPixelUUIDsAndDepth()` take an optional `region=(x0, y0, width, height)` to read back a rectangle of the image
- `getWindowPixelsRGB()` now raises an error when no frame has been rendered or the scene changed since the last render, instead of returning a stale image
- Fixed rendering with more than one Visualizer in a process, where read-backs failed or returned the other Visualizer's image
- Fixed hidden primitives never being drawn again after `showPrimitive()`, and deleted primitives remaining on screen

## Packaging
- Linux wheels are now built on manylinux_2_28 and require glibc 2.28 or newer (Ubuntu 20.04+, RHEL 8+); older distributions must build from source

# [v0.1.41] 2026-11-09

- Updated helios-core to v1.3.96

## Context
- Added `getMaterialRevision()`, a counter that advances whenever a material or its data changes
- Added `getModifiedUUIDs(mark)`, which returns the primitives created or modified since the caller's previous call, independent of the shared dirty flags
- Added `replacePolymeshObjectPrimitives()`, which swaps some of a polymesh object's primitives for new ones while keeping the object's ID, object data and transform

## Global
- Added `Global.classMapAreaFractions()`, giving the fraction of a primitive's (u,v) area in each class of a class map

## Collision
- Added the `pyhelios.collision` module with `closestPointsOnSegments()`, `closestPointOnTriangle()` and `closestPointsSegmentTriangle()`

## PlantArchitecture
- Added leaf rolling: `LeafPrototype.roll_fraction`, and `setPetioleLeafRoll()` and `setPlantLeafRoll()` to roll the leaves of an existing plant in place
- Added `getLeafShape()` and `reshapeLeaf()`, with the `LeafShapeValues` dataclass, to read and change one leaf's blade shape in place
- Added `enableFruitBranchCollisionAvoidance()`, `disableFruitBranchCollisionAvoidance()` and `setFruitBranchCollisionParameters()`, which keep growing fruit out of their own plant's branches
- Added `getPlantFruitNitrogen()` and `getPlantRootNitrogen()`, returning a plant's fruit and root nitrogen pools
- `enableLeafElevationAngleDistributionTracking()` now accepts a list of plants
- Added the optional `intercalary_leaflet_scale` argument to `setPetioleLeaflets()`
- Added `LeafPrototype.leaf_class_map_file`, a class map of the leaf texture that LeafOptics uses to give leaf tissues their own spectra
- Added `InternodeParameters.image_class_map_file` and `InflorescenceParameters.fruit_class_map_file`, class maps of bark and fruit textures used by `RadiationModel.applySpectralClassMaps()`
- **Behavior change:** `setPetioleLeafShape()` now reshapes leaves in place, keeping their object IDs and object data, instead of replacing them
- **Behavior change:** `LeafPrototype.lateral_curvature` no longer stretches the blade, which changes the leaf area of sorghum, wheat, maize and rice
- **Behavior change:** the per-phytomer leaflet setters now let a leaf that is still expanding keep growing instead of freezing it at full size
- **Behavior change:** the "apple_fruitingwall" model is now a tall-spindle fruiting wall trained from a feathered nursery tree, with new build parameters and shoot types
- **Behavior change:** "sorghum" plants now vary from plant to plant in lean, head angle and internode length
- **Behavior change:** replacing the leaf texture of the "sorghum", "maize" or "wheat" models with an image of another size or outline now raises an error unless `leaf_class_map_file` is cleared or replaced
- The "apple" and "apple_fruitingwall" fruit now carry a default reflectivity spectrum and specular surface layer

## RadiationModel
- Added `CameraProperties.color_correction`: RGB cameras with spectral responses now convert their images to linear sRGB with a matrix derived from those responses (set `"off"` to keep the camera's own RGB)
- Added `CameraProperties.tone_curve`: `writeCameraImage()` now applies the typical in-camera tone curve to RGB images (set `"off"` for sRGB encoding only)
- Added `getCameraColorCorrectionMatrix()`, returning the colour correction matrix a camera applies
- Added `getCameraPixelBrightnessTemperature()`, converting a thermal camera's pixels in an emission band to brightness temperatures
- Added `applySpectralClassMaps()`, which gives bark and fruit carrying a surface class map a spectral texture
- **Behavior change:** `"auto"` exposure of RGB cameras now meters a centre-weighted mean luminance, and `CameraProperties.exposure_target` defaults to 0.235 instead of 0.18
- **Behavior change:** a camera whose bands are all thermal emission bands keeps radiance pixel values under `"auto"` exposure
- **Behavior change:** `applyCameraColorCorrectionMatrix()` raises an error for a camera already colour corrected automatically
- Fixed `autoCalibrateCameraImage()` fitting unusable colour correction matrices
- Fixed camera images being re-exposed on every `runBand()` call, and cameras not rendering bands with a scattering depth of 0
- Fixed absorbed radiation of layered scenes (e.g. a leaf over soil) in strongly scattering bands, which was over- or underestimated depending on the scattering depth
- Fixed camera images of strongly scattering bands being too dark, and a black strip between a finite ground and the horizon

## SolarPosition
- Added `getDirectSolarFlux()`, `getDirectSolarFluxPAR()` and `getDirectSolarFluxNIR()`, the direct-beam flux perpendicular to the sun for `RadiationModel.setSourceFlux()`
- Added `getDiffuseSolarFlux()`, `getDiffuseSolarFluxPAR()` and `getDiffuseSolarFluxNIR()`, the diffuse flux on a horizontal surface for `RadiationModel.setDiffuseRadiationFlux()`
- Fixed the documented direct/diffuse split (`R*(1-f)` and `R*f`), which overestimated the diffuse flux; the docs and examples now use the new functions
- **Behavior change:** `getSolarFlux()`, `getSolarFluxPAR()` and `getSolarFluxNIR()` now include the diffuse flux, as documented, so they are larger than before
- Fixed the PAR/NIR split under cloud calibration underestimating PAR at low sun
- Fixed the `SolarPosition` docstring examples for Davis, CA, which used east-positive coordinates

## Visualizer
- `setCameraFieldOfView()` is now documented as setting the vertical field of view
- Added `setCameraUpDirection()`, `clearCameraUpDirection()` and `setCameraPrincipalPoint()`, so the Visualizer can reproduce a real pinhole camera
- **Behavior change:** `getPixelUUIDs()` and `getDepthImage()` now return flat NumPy arrays instead of lists, which is several times faster for a full-size image
- Fixed a camera set to the default position being moved to a view fitted to the scene

## PlantHydraulics
- Added `getPrimitivesByPlantIDs()`, which finds the primitives of many plants in one pass

## SoilTransport
- Added the `SoilTransportModel` plugin, which solves variably saturated soil water flow (the Richards equation) in 1D, quasi-3D or full 3D, with optional GPU acceleration of the 3D solver
- Added pressure, flux and free-drainage boundary conditions and drip emitters for irrigation
- Added supply-limited surface evaporation for the 3D solver
- Added root water uptake from Vrugt or Weibull root distributions, limited by soil water stress
- Added point sensors that record water content or pressure head over time and write them to CSV
- Added `addSoilVisualization()` and `updateSoilVisualization()`, which render the soil domain (whole, cut, sliced or cut away) colored by water content or pressure head
- Added the USDA soil texture library: `getSoilPropertiesFromTexture()`, `getAvailableSoilTextures()`, `isSoilTextureAvailable()` and `toModifiedVanGenuchten()`

## Photosynthesis
- **Behavior change:** the C4 model no longer applies leaf absorptance to already-absorbed PAR
- **Behavior change:** the C4 coefficient array now has 42 elements without `absorptance`, and a 43-element array is rejected
- Added the "Cowpea" and "CommonBean" (or "Bean") Farquhar library entries and the "Sorghum_GEMINI2026" (or "Sorghum") C4 library entry

## StomatalConductance
- Added the "Cowpea", "CommonBean" (or "Bean") and "Sorghum" BMF library entries
- The Ball-Woodrow-Berry, Ball-Berry-Leuning and Medlyn models no longer give a negative conductance under strong respiration

## LeafOptics
- Leaves carrying a leaf class map (such as the sorghum, maize, wheat and apple library models) now get a spectral texture from `run()`, giving them a pale midrib
- **Behavior change:** the default `LeafOpticsProperties.drymass` is now 0.006 g/cm² instead of 0.09
- **Behavior change:** `getPropertiesFromLibrary()` now raises an error for an unknown species instead of returning the default leaf

# [v0.1.40] 2026-11-05

- Updated helios-core to v1.3.95

## Context
- Added `setPrimitiveColorTexture()` and `getPrimitiveColorTextureFile()`, which give a textured primitive a different color image while its texture keeps giving its shape
- Added `validateColorTexture()`, which checks that a color image has the same resolution and transparency as a shape texture
- Added spectral textures: `setPrimitiveSpectralTexture()` lays a grayscale class map over a primitive, and a palette registered with `addSpectralPalette()` names each class's reflectivity and transmissivity spectra
- Added the `SpectralTextureClass` dataclass, and `doesSpectralPaletteExist()` and `getSpectralPalette()` to query registered palettes
- Added `setPrimitiveSpectralPalette()`, which switches a primitive's palette without changing its class map or shape
- Added `clearPrimitiveSpectralTexture()`, `primitiveHasSpectralTexture()`, `getPrimitiveSpectralTextureFile()` and `getPrimitiveSpectralPalette()`
- Added `getSpectralTextureClassMap()`, returning a class map's classes as a `uint16` array with its resolution
- Color textures and spectral textures are now written by `writeXML()` and read by `loadXML()`
- **Behavior change:** `renameMaterial()` no longer makes a renamed automatic material the material of primitives created later with the same color or texture
- `getObjectTextureFile()` and `objectHasTexture()` now report the texture of the object's first primitive, instead of the texture the object was created with
- Fixed `setPrimitiveColor()`, `setPrimitiveTextureFile()`, `overridePrimitiveTextureColor()` and `usePrimitiveTextureColor()` editing a shared automatic material, which changed the appearance of primitives created later
- Fixed `setTileObjectSubdivisionCount()` replacing a material assigned to the tile's sub-patches with an automatic one

## Global
- Added `Global.readPNGSingleChannel()` and `Global.writePNGSingleChannel()`, which read and write 8-bit and 16-bit grayscale PNGs as integers without scaling
- Fixed pip-installed PyHelios looking up native asset files relative to the current working directory instead of the installed package

## Annotation
- Added `annotation.writeClassMapSegmentationMasks()`, which writes COCO segmentation masks for chosen classes of a per-pixel class map

## PlantArchitecture
- Added `setPetioleShape()`, which regenerates one petiole from its own pitch, curvature, length and lean and rebuilds its leaves on it
- Added `setPetioleLeaflets()`, which rebuilds one petiole's leaflets with their own count, spacing and sizes
- Added `setPetioleLeafletAngles()` and `setPetioleLeafShape()`, which rebuild one petiole's leaflets with their own angles and blade shape
- Added `setPetioleLeafletAngleOffsets()`, which turns each leaflet of a petiole by its own offset, so a pair's members need not mirror each other
- Renamed the rice fruit prototype `RiceSpikePrototype` to `RicePaniclePrototype` and added the `RiceFloweringPaniclePrototype` flower prototype, following helios-core
- Added `LeafPrototype.leaf_texture_series` and `LeafPrototype.leaf_texture_stage_ages`, which give leaves several texture variants and images that change as each leaf ages
- Added `setPlantMinimumLeafTextureStage()` and `getPlantMinimumLeafTextureStage()`, which move every leaf of a plant to at least a given texture stage
- Added the static `generateLeafTextureStages()` and the `LeafTextureStageOptions` class, which generate aging leaf images from an image of the young leaf
- Added the `"leaf_texture_stage"` optional output object data
- The "rice" and "maize" library models now accept build parameters (`tiller_count`, `panicle_type` and panicle keys for rice; `tassel_type` and tassel keys for maize)
- **Behavior change:** the "rice" model was rebuilt as a tillering hill about 0.97 m tall with a procedural panicle, and the "maize" tassel is now one procedural object

## RadiationModel
- Added `enableLightModelVisualization()` and `disableLightModelVisualization()`, which add and remove 3D models of sphere, sun-sphere, disk and rectangle sources in the Context so they show in the Visualizer and in OBJ exports
- Added `enableCameraModelVisualization()` and `disableCameraModelVisualization()`, which do the same for radiation cameras
- Wheels now ship the radiation plugin's light and camera model files
- Added `writeImageSegmentationMasksBySpectralClass()`, which writes COCO segmentation masks for each spectral-texture class a camera sees

## LeafOptics
- Added `runFromObjectData()`, which gives each leaf the spectra for the value of an integer object data such as "leaf_texture_stage", using one `LeafOpticsProperties` per value

## ParameterOptimization
- Added the `TPE` (Tree-structured Parzen Estimator) algorithm, which supports FLOAT, INTEGER and CATEGORICAL parameters
- **Behavior change:** `run()` now defaults to `TPE` instead of `GeneticAlgorithm` when no algorithm is set and there are 50 or fewer parameters including an INTEGER or CATEGORICAL one; call `setAlgorithm(GeneticAlgorithm())` to keep the previous behavior
- `run()` now raises if a FLOAT or INTEGER parameter has an infinite `min` or `max`

# [v0.1.39] 2026-11-01

- Updated helios-core to v1.3.94

## Context
- `setPrimitiveTextureFile()` now loads the texture and updates the primitive's solid fraction and area, and raises if the file does not exist
- Fixed `assignMaterialToPrimitive()` and `assignMaterialToObject()` leaving the primitive's old appearance, transparency mask and area in place when the material's texture differs
- Fixed `setMaterialColor()`, `setMaterialTexture()`, `setMaterialTextureColorOverride()`, `deleteMaterial()` and overwriting a material with `addMaterial()` not updating the primitives that use the material
- Fixed `loadXML()` counting the transparent parts of a material's texture in the area of primitives that use it
- Fixed `queryTimeseriesData()` returning a tiny non-zero value in place of a stored 0 for some sampling intervals, which made `SolarPosition` flux methods raise at sunset under cloud calibration

## PlantArchitecture
- **Behavior change:** recalibrated the "wheat" model against field measurements, giving it much smaller leaves and development about three times slower
- The "wheat" model can now tiller, set by the `tiller_count` build parameter (0-4)
- **Behavior change:** flexible leaves, including those of the "maize", "sorghum" and "wheat" models, now droop along true gravity and can arch over and hang
- Fixed `readPlantStructureXML()` occasionally rebuilding a shoot along a slightly different path than the plant that was written

## BoundaryLayerConductance
- **Behavior change:** fixed the "InclinedPlate" model giving two-sided leaves roughly half the conductance they should have
- The "InclinedPlate" model now gives each leaf face its own conductance and accounts for buoyancy opposing the wind given by the optional `wind_direction` primitive data
- `run()` now also writes the per-face `boundarylayer_conductance_front`, `boundarylayer_conductance_vapor_front` and `boundarylayer_conductance_CO2_front` primitive data, and the matching `_back` labels

## EnergyBalance
- The latent heat flux now uses each leaf face's own boundary-layer conductance to water vapor when per-face data are present, with `stomatal_sidedness` the fraction of stomata on the front face

## Photosynthesis
- The CO2 supply conductance now uses each leaf face's own boundary-layer conductance to CO2 when per-face data are present

## StomatalConductance
- Leaf-surface humidity and CO2 concentration now use each leaf face's own boundary-layer conductances when per-face data are present
- `run()` now raises when one leaf face has stomata but a boundary-layer conductance that is not positive

## Radiation
- **Behavior change:** the default scattering depth of a band is now 3 instead of 0, so reflective and transmissive surfaces scatter without calling `setScatteringDepth()`; `setScatteringDepth(band, 0)` restores the previous behavior
- Added specular surface layers, set with the primitive or material data `specular_roughness`, `specular_n` and `specular_n_<band>`, which make a surface's reflection, transmission and emission depend on angle
- **Behavior change:** `runBand()` now raises if a primitive or its material has `specular_exponent` or `specular_scale`, which are no longer supported; use `specular_roughness` instead
- **Behavior change:** a `reflectivity_spectrum`, `transmissivity_spectrum` or camera spectral response label missing from the Context is now loaded from the plugin's spectral libraries or raises, instead of silently using a value of 0 or a flat response
- **Behavior change:** without the Prague sky model, cameras now see the diffuse sky that lights the scene, where the sky was previously black or a fixed approximate blue
- Fixed the sky seen by cameras under the Prague sky model being at least π times too bright and weighted by the wrong camera's spectral response
- Fixed the circumsolar brightening seen by cameras surrounding the zenith instead of the sun when the Prague sky model is used with no direct source that has a flux in the bands being run
- `runBand()` now raises when `prague_sky_valid` global data is set but `prague_sky_spectral_params` does not exist, instead of a camera seeing a black sky
- Fixed the reflectivity of a band without wavelength bounds being scaled by a camera's spectral response when primitives use `reflectivity_spectrum`, which made surfaces absorb too much
- Fixed direct and diffuse radiation passing through a surface where it meets another, which let radiation into closed volumes

## Visualizer
- `LIGHTING_PHONG_SHADOWED` now renders soft-edged cascaded shadows that are no longer blocky or speckled, do not shimmer as the camera moves, and reach the farthest geometry in view

## ParameterOptimization
- Fixed the error for an unavailable `LBFGS` recommending a CMake flag that the build script overrides; it now names the setting to change

## Documentation
- Fixed the `BMFCoefficients` example in the StomatalConductance docs, which assigned to the fields of an immutable tuple and raised
- Fixed the `pyhelios_visualizer_demo.py` lighting comparison, which was never run and lit the scene from below
- Corrected the documentation of `make_AxisRotation()`: its angles are in radians, not degrees
- Corrected the cross-platform guide, which said radiation on macOS requires CUDA and pointed to a setup script and example files that do not exist
- Corrected the plugin build guide, which claimed 21 plugins and listed several that PyHelios does not integrate

# [v0.1.38] 2026-10-25

- Updated helios-core to v1.3.93

## PlantArchitecture
- Added `PlantArchitecture.getPlantModelBuildParameterNames()`, listing the build parameters a library plant model accepts
- Added `PlantArchitecture.getPlantBuildParameters()`, returning the build parameters a plant was built with
- Added `PlantArchitecture.getSeasonPeakLightExposureAtPoint()`, the light exposure at a point under the plant's most recent seasonal peak canopy, which persists through dormancy
- Build parameters can now set the berry size and count of "grapevine_VSP" and "grapevine_Wye" clusters and the panicle form of "sorghum"
- The "sorghum" library model can now tiller, set by the `tiller_count` build parameter
- Replaced the "sorghum" panicle with a procedural model that resolves every grain and its glumes
- Rebuilt the grapevine fruit cluster to match a mature Cabernet Sauvignon cluster
- The "apple" and "apple_fruitingwall" models now bear flowers and fruit on spurs and older wood, forming flower buds according to the light each node received the previous summer
- The "apple" and "apple_fruitingwall" models now have smaller leaves and fruit, recalibrated wood diameters, and fruit that hangs closer to vertical
- A leaf can now have no petiole by setting `petiole.length` to exactly 0, with `leaf.pitch` then giving its angle off the internode
- **Behavior change:** leaves of the "maize", "rice", "sorghum" and "wheat" models now have no petiole and leave the culm at the node
- **Behavior change:** the lowest internodes of the "sorghum" model now form a short crown at the soil surface
- A peduncle continuing a herbaceous culm now blends from the internode color to `peduncle.color` instead of changing color abruptly
- **Behavior change:** `setPlantBasePosition()` now moves a plant that already has shoots; previously it only changed the reported base position
- `getPlantBasePosition()` now returns the stored position of a plant with no shoots instead of raising
- Build parameter names are now checked against the list the native library declares, replacing a hand-maintained table that had fallen out of date
- Fractional values for counting build parameters (e.g. `num_scaffolds`, which was truncated) and NaN values now raise `PlantArchitectureError`
- Fixed spent terminal flower clusters of tree models flowering again every spring
- Fixed leaves on the uphill side of a tilted stem being turned upside down
- Fixed `fruit_gravity_factor_fraction` being undone for fruit on a peduncle far from vertical
- Fixed the `shoot_node_index` passed to a `setPhytomerCreationFunction()` callback being the shoot's final node count for the phytomers a shoot is created with
- `writePlantStructureUSD()` and `writePlantGrowthUSD()` now raise when a texture the plant uses does not exist, instead of writing a broken path

## EnergyBalance
- Added `EnergyBalanceModel.enableCanopyAirspaceStabilityCorrection()` and `disableCanopyAirspaceStabilityCorrection()`
- **Behavior change:** the canopy airspace model now corrects turbulent transport for atmospheric stability by default and reports `friction_velocity` and `canopy_stability_parameter` global data
- Fixed thermal emission being the full broadband εσT⁴ for an emitting radiation band with wavelength bounds, rather than the in-band share the radiation model emits
- Fixed emission using the primitives' emissivity for an emitting band with scattering depth 0, which the radiation model treats as black, overstating temperature
- **Behavior change:** `run()` now raises when the emitting radiation bands overlap or do not account for the blackbody spectrum once

## Radiation
- `runBand()` now records each band's scattering depth and wavelength bounds as `scattering_depth_<band>` and `wavelength_bounds_<band>` global data

## StomatalConductance
- **Behavior change:** `getBMFCoefficientsFromLibrary()` and `setBMFCoefficientsFromLibrary()` now raise for an unknown species, listing the valid names; previously they silently used Almond coefficients

## WeberPennTree
- Fixed the `<LeafShape>` tag in tree XML files being ignored, leaving the leaf shape uninitialized

# [v0.1.37] 2026-10-21

- Updated helios-core to v1.3.92

## Context
- Added `Context.getGeometryRevision()`, a counter that advances whenever a primitive is modified or deleted
- Added `Context.getShapeRevision()`, a counter that advances only when a primitive is moved, reshaped, re-textured or deleted
- Fixed `writeOBJ()` writing `primitive_dat_fields` rows out of order with the faces when primitives carry `object_label` data, as plants from PlantArchitecture do
- `writeOBJ()` now raises before writing anything when a primitive lacks a requested `primitive_dat_fields` label or that data is not a scalar
- Fixed `writeOBJ()` silently writing a truncated `.obj` file in builds without OpenMP or with a limited thread count
- `writePrimitiveData()` now raises when the output file cannot be opened

## Annotation
- Added the `pyhelios.annotation` module, writing YOLO bounding boxes and COCO segmentation masks from any pixel-to-primitive map: `labelBoundingBoxes()`, `writeLabelBoundingBoxes()`, `labelMasks()` and `writeLabelSegmentationMasks()`

## Visualizer
- Added `Visualizer.writeImageBoundingBoxes()` and `writeImageSegmentationMasks()`, writing YOLO boxes and COCO masks for the current view from primitive or object data labels
- Added `Visualizer.getDepthImage()`, the distance from the camera to the visible surface in each pixel
- Added `Visualizer.writeDepthImageData()`, `writeDepthImageDataEXR()` and `writeNormDepthImage()`, writing that depth image to a text, EXR or grayscale JPEG file
- Added `Visualizer.getPixelUUIDs()`, the primitive visible in each pixel of the current view
- Fixed `getDepthMap()` returning only part of the depth map on a high-DPI display
- Fixed Context voxels being drawn as a single rectangle instead of a box
- Corrected the documentation of `setLightDirection()`: the vector points from the scene toward the light

## Radiation
- Added `RadiationModel.enableBelowHorizonDiffuseRadiation()` and `disableBelowHorizonDiffuseRadiation()`
- **Behavior change:** diffuse sky radiation now fills only the upper hemisphere, so isolated objects and the edges of finite domains receive less diffuse flux; `enableBelowHorizonDiffuseRadiation()` restores the previous behavior
- Added `RadiationModel.enableScatteringRayReduction()` and `disableScatteringRayReduction()`; later scattering iterations now launch fewer rays by default
- Fixed `runBand()` overestimating absorption in scattering bands by absorbing the energy left after the last iteration in place
- `setMinScatterEnergy()` now takes effect (it previously did nothing) and accepts a threshold of 0, the default
- `getSkyEnergy()` is deprecated and now raises; it always returned 0
- `runBand()` now rebuilds the geometry automatically when primitives have been moved, rotated, scaled or reshaped since the last run
- Added the `invisibility_flag` primitive data, which hides a primitive from the radiation model
- Seeding the Context with `seedRandomGenerator()` now makes `runBand()` fluxes and camera images reproducible
- **Behavior change:** rays now wrap through periodic boundaries up to 999 times, so low-sun-angle fluxes in narrow periodic domains are no longer too low
- **Behavior change:** the period of a periodic domain is now exactly the width of the geometry's bounding box, closing a 20 µm gap between neighbouring copies
- Fixed a radiation camera placed laterally outside a periodic domain disabling periodicity for the whole model
- Fixed a radiation camera above or below a periodic domain changing the radiation fluxes
- `updateGeometry()` now raises for scenes containing voxels on every backend
- `updateGeometry()` now raises for a triangle with a transparency-channel texture but no texture (u,v) coordinates
- `runBand()` now raises when a band's scattered energy does not decrease between its last two iterations
- Fixed one-sided primitives emitting twice the direct radiation they scattered
- Fixed repeated `runBand()` calls on the Vulkan backend giving increasing fluxes for diffuse-only or emission-only scattering bands
- Fixed sparsely texture-masked primitives absorbing far too little radiation on the Vulkan backend
- Fixed primitives with `twosided_flag` 3 still blocking rays on the OptiX 8 and Vulkan backends
- Fixed bounding boxes and segmentation mask `bbox` values from camera annotation methods ending one pixel short of the object
- Fixed `writeImageSegmentationMasks()` attaching another object's attribute values to masks when the image held very small labeled regions
- Sped up diffuse, emission and scattering calculations on the Vulkan backend by about 2x
- Added `RadiationModel.applyCameraImageCorrections()`, adjusting a camera image's brightness, contrast and saturation
- Added `RadiationModel.applyCameraColorCorrectionMatrix()`, applying a color correction matrix file such as the one written by `autoCalibrateCameraImage()`

## LiDAR
- Added `LiDARCloud.getScanRecordPartialMisses()` and `setScanRecordPartialMisses()`, controlling whether a partly intercepted multi-return pulse also records a miss point
- The default synthetic-scan detection threshold is now 0.001 instead of 0.05

## Leaf Optics
- Added nitrogen-based automatic leaf spectra: `LeafOptics.run()` with `LeafOpticsProperties_Nauto` derives each leaf's pigments from its `leaf_nitrogen_gN_m2` object data
- Added `LeafOptics.updateNitrogenBasedSpectra()`, updating nitrogen-based spectra after leaf nitrogen changes

## Energy Balance
- Fixed transpiration of two-sided primitives being overestimated, giving leaf temperatures that were too low
- **Behavior change:** `EnergyBalanceModel.run()` now raises when the same UUID appears more than once

## Photosynthesis
- Fixed `net_photosynthesis` and `Ci` being overestimated for two-sided leaves
- **Behavior change:** the CO₂ conductance now uses the conventional ratios of 1.6 (stomatal) and 1.37 (boundary layer), lowering light-saturated assimilation by about 5%
- Stomatal sidedness now falls back to the `evaporating_faces` primitive data when `stomatal_sidedness` is not set

## Stomatal Conductance
- Fixed leaf-surface humidity and CO₂ of two-sided primitives using the boundary-layer conductance of both faces
- **Behavior change:** the default boundary-layer conductance when none is set was raised from 0.1 to 1.0 mol/m²-s
- Added a `material_label` argument to the `StomatalConductanceModel` coefficient setters and `setBMFCoefficientsFromLibrary()`, assigning coefficients to every primitive with that material
- `setBMFCoefficients()` now accepts a list of coefficients, one per UUID
- Added `StomatalConductanceModel.getBMFCoefficientsFromLibrary(species)`
- `setBMFCoefficients()` now accepts `b = 0`, as used by some library species

## Plant Architecture
- Fixed `buildPlantCanopyFromLibrary()` ignoring its `build_parameters`
- Fixed shoots growing through large obstacles such as the ground or a wall when obstacle avoidance was enabled
- Fixed the lateral leaflets of the bean and cowpea models being mirrored about their midrib
- Petioles of emerging leaves are no longer thinner than three tenths of their full radius
- Redrew the cowpea embryonic leaf image as symmetric about its midrib
- Added `PlantArchitecture.determinePhenologyStage()`, returning a plant's current phenological stage
- Added `PlantArchitecture.getPlantInternodeObjectIDs()`, optionally limited to one shoot type
- Added `PlantArchitecture.getPlantLeafInclinationAngleDistribution()` and `getPlantLeafAzimuthAngleDistribution()`, histograms of a plant's leaf angles
- Added `PlantArchitecture.getPlantBasePosition()` and `setPlantBasePosition()`; setting the position affects only shoots added afterward
- Added `PlantArchitecture.getPlantStemHeight()`, `getPlantName()` and `getShootNodeCount()`

## Weber-Penn Tree
- Added `WeberPennTree.getTreeParameters()` and `setTreeParameters()` with the `WeberPennTreeParameters` class, allowing species parameters to be read, modified, or defined under a new name
- Added `WeberPennTree.seedRandomGenerator()`, making generated trees reproducible

# [v0.1.36] 2026-10-05

- Updated helios-core to v1.3.90

## Global
- Added `Global.blackbodyBandFraction(wavelength_min_nm, wavelength_max_nm, temperature_K)`, the fraction of blackbody emissive power emitted between two wavelengths
- Added `Global.blackbodySpectralRadiance(wavelength_nm, temperature_K)`, the Planck spectral radiance in W/m²/sr/nm

## Solar Position
- Added `SolarPosition.setOzoneColumn()` and `getOzoneColumn()`, setting and reading the total column ozone used by the solar flux and spectral models
- The ozone column now defaults to a monthly zonal-mean climatology in place of an empirical formula that was wrong in the Southern Hemisphere
- Added `SolarPosition.setGroundAlbedo()` and `getGroundAlbedo()`, the ground albedo used by the spectral solar model (default 0.2)
- Added `SolarPosition.calculateSensorAtmosphereSpectra(label, direction_to_sensor, resolution_nm=1.0)`, storing the path radiance, transmittances and ground irradiance needed to simulate imagery from a sensor above the atmosphere
- Added `SolarPosition.calculateSensorThermalAtmosphere(label, direction_to_sensor)`, storing the thermal infrared (5.5-15.3 um) transmittance and atmospheric radiance between the scene and such a sensor
- Added `SolarPosition.getThermalSkyFlux(wavelength_min_nm, wavelength_max_nm)`, the clear-sky longwave irradiance within a thermal band
- The spectral solar model (`calculateGlobalSolarSpectrum()`, `calculateDirectSolarSpectrum()`, `calculateDiffuseSolarSpectrum()`) was reimplemented and its spectra differ from previous versions
- Fixed the spectral solar model returning NaN spectra when relative humidity was zero; it now raises
- `getSolarFlux()` and related methods now raise poleward of 80 degrees and in high-latitude winter, where the ozone climatology has no data, unless `setOzoneColumn()` is called
- The Prague sky model now reads turbidity as Ångström's β like the other models, changing its visibility by up to about 6.5%
- Corrected the documentation of `turbidity`: it is Ångström's β, the aerosol optical depth at 1 um, not at 500 nm
- Fixed the spectral solar model failing when the working directory was not the build directory
- Fixed wheels omitting the solar spectrum, ozone climatology and atmosphere look-up tables that SolarPosition loads at runtime

## Radiation
- Added `RadiationModel.enableCameraAtmosphere(camera_label, atmosphere_label)` and `disableCameraAtmosphere(camera_label)`, converting a camera's images to the radiance at a sensor above the atmosphere
- An emission band added with wavelength bounds now emits only the in-band part of the Planck spectrum rather than the full broadband flux
- Radiation cameras now see through translucent covers (`glass_n_<band>`) instead of treating them as opaque
- Fixed translucent covers recording all the radiation striking them as absorbed
- A `reflectivity_<band>` or `transmissivity_<band>` value of 0 now overrides a spectrum instead of being ignored
- `runBand()` now raises when a reflectivity or transmissivity spectrum does not overlap the band
- `runBand()` now raises when a source has flux in a band where its spectrum has no energy
- Diffuse, scattered and emitted radiation now use surface properties weighted by the band's combined incident spectrum rather than by source 0's
- The source- and camera-weighted `integrateSpectrum()` forms now raise instead of returning NaN when there is nothing to weight by
- The maximum number of radiation sources is now 255
- Fixed `addRadiationBand()` and `copyRadiationBand()` rejecting a lower wavelength bound of 0 nm and any bound below 100 nm
- Fixed `copyRadiationBand()` rejecting bounds of `(0, 0)`, which create a band without wavelength bounds

## Plant Hydraulics
- Added the `PlantHydraulicsModel` class, binding the Helios plant hydraulics plug-in for soil, root, stem and leaf water potentials, turgor pressure, osmotic potential and relative water content
- Added `PlantHydraulicsModelCoefficients`, `HydraulicConductance` and `HydraulicCapacitance` for setting leaf, stem and root conductance and capacitance, including leaf capacitance from the species library
- Added `PlantHydraulicsModel.computeWaterPotential()`, `computeTurgorPressure()`, `computeOsmoticPotential()`, `computeConductance()` and `computeCapacitance()` for evaluating pressure-volume and vulnerability curves
- Added `PlantHydraulicsModel.getModelCoefficients(UUID)`, reading back the coefficients set for an individual primitive
- Added `PlantHydraulicsModel.getModelCoefficientsFromLibrary(species)`, reading a species' coefficients from the library
- Added `docs/examples/planthydraulics_wilting_movie.py`, a movie of a tomato plant wilting and recovering over a day as its leaf angles and petiole droop follow the computed turgor pressure

## Plant Architecture
- Added `PlantArchitecture.setLeafAngleDistribution(plant_ids, beta_mu, beta_nu, eccentricity=None, ellipse_rotation_degrees=0)`, re-aiming the leaves of a finished plant onto a Beta inclination distribution and, optionally, an ellipsoidal azimuth distribution
- Added `PlantArchitecture.getPetioleFlexibility()` and `setPetioleFlexibility()`, reading and replacing the petiole flexibility of an existing phytomer
- Added `include_posed_leaves` to `bendPetioleUnderLeafWeight()`, bending a petiole whose leaves have been posed
- Added `peduncle.yaw` to the phytomer parameters, turning a peduncle about its parent internode away from the leaf axil
- `writePlantStructureUSD()` replaces `damping_ratio` with `damping_time_constant`; passing `damping_ratio` raises, and parameters after `wood_density` are now keyword-only
- Added `armature_stability_ratio` and `physics_steps_per_second` to `writePlantStructureUSD()`
- Fixed plants exported with `writePlantStructureUSD()` collapsing when simulated in IsaacSim
- `setPhytomerCreationFunction()` and `setPhytomerCallbackFunction()` now accept the name of a library function, such as `"AlmondSpurPhytomerCallbackFunction"` or `"GrapevinePhytomerCallbackFunction"`
- Added `PlantArchitecture.getPhytomerCreationFunctionName()` and `getPhytomerCallbackFunctionName()`, naming the library function a shoot type carries
- Added `PlantArchitecture.getLibraryPhytomerCreationFunctionNames()` and `getLibraryPhytomerCallbackFunctionNames()`, listing the library functions that can be installed by name
- `pruneBranch()` can now be called from a phytomer callback; the cut is applied at the end of the time step
- `advanceTime()`, `deletePlantInstance()` and `loadPlantModelFromLibrary()` now raise when called from a phytomer callback, as do the methods that add shoots or plants
- Fixed `buildPlantInstanceFromLibrary()` rejecting every build parameter of the `grapevine_Wye` model
- The `grapevine_Wye` build parameter `trunk_height` is now the height of the cordon wires (default 1.4 m) rather than the trunk length
- `grapevine_Wye` rows now run along the y-axis instead of x, so existing Wye layouts need turning by 90 degrees
- The `pistachio` model was recalibrated against LiDAR-measured trees and grows differently from previous versions
- The `pistachio` model now trains itself by heading its scaffolds and their secondaries
- Fixed the `pistachio` model building only 4 scaffolds for a `num_scaffolds` of 5 to 8
- The `almond` model now grows spurs, and carries more leaf area
- Fixed the `grapevine_VSP` model never bearing fruit
- The `grapevine_VSP` and `grapevine_Wye` models now pull their fruit-zone leaves at fruit set
- Corrected the leaf arrangement (`phyllotactic_angle`) of the `tomato`, `cherrytomato`, `walnut`, `strawberry` and `wheat` models
- The `puncturevine` model now bears its leaves in opposite pairs
- Fixed lateral shoots sharing one draw of `internode_length_max`, `base_roll` and `insertion_angle_tip` when these are distributions; models that use one grow differently
- Shade-driven branch shedding now judges a branch by the mean light on all the foliage it supports
- Fixed `readPlantStructureXML()` rebuilding curved stems along a different path than the plant that was written

# [v0.1.35] 2026-09-27

- Updated helios-core to v1.3.89

## Context
- Added static `Context.getColormapNames()` and `Context.getColormapControlPoints(name)`, returning the predefined colormap names and the colors and positions that define each one
- Added the "algae" and "lines" colormaps to `generateColormap()` and `colorPrimitiveByDataPseudocolor()`
- `generateColormap()` now raises for fewer than 2 colors
- Fixed `getJulianDate()` returning a day one too high for August dates in leap years, and treating century years such as 2100 as leap years

## Visualizer
- Added `Visualizer.COLORMAP_ALGAE` and `COLORMAP_GREEN`, and made the existing native `COLORMAP_LINES` settable through `setColormap()`

## LiDAR
- Added `LiDARCloud.deleteHitData(label)`, removing a per-hit data column from every hit
- Added `LiDARCloud.getNominalScanGridCell(scanID, point)`, returning the static-raster (row, column) cell a point lies in
- `gapfillMisses()` now gap-fills static raster scans whose returns carry neither timestamps nor row/column data, and raises on timestamps rounded more coarsely than the pulse rate

## Plant Architecture
- Added `PlantArchitecture.getLeafBladeArea(leaf_object_id)`, returning a leaf's blade area without its petiolule
- Added `PlantArchitecture.getShadowLightExposureAtPoint(plant_id, position)`, reading the shadow grid that drives the new shade-driven branch shedding
- Added `PlantArchitecture.resamplePhytomerParameters(params)`, drawing one realization of a set of phytomer parameters
- Added `LeafPrototype.petiolule_length` and `ShootParameters.tortuosity_persistence_length`
- Added the `almond_independence` library plant model
- `ShootParameters.tortuosity` is now in degrees per metre; convert old values as tortuosity × `internode.length_segments` / `internode_length_max`
- Leaf-area results now exclude petiolules
- `plantarch_tomato_calibrated_sample.py` now converts the per-segment `tortuosity` of a fitted theta file to degrees per metre, keeping the fitted shoot shape
- Fixed `buildPlantInstanceFromLibrary()` accepting build parameters for `almond_aldrich` and `almond_wood_colony`, which ignore them

## Photosynthesis
- The `electron_transport_ratio` output is now the relative light saturation Ja/Je (1 in the dark) rather than J/Jmax, and the C4 model now writes it

## Radiation
- SIF emission is now much lower in absolute terms and follows the van der Tol et al. (2014) fluorescence yield; `runBand()` raises when a SIF leaf lacks `electron_transport_ratio`
- `integrateSpectrum()` over a wavelength range now clips at the bounds instead of including whole segments beyond them

## Energy Balance
- Fixed the canopy airspace model not conserving energy and water at the soil surface

# [v0.1.34] 2026-09-24

- Updated helios-core to v1.3.88

## Packaging
- Corrected the package license metadata, which declared GPLv2: PyHelios is MIT and the bundled Helios native library is LGPL-2.1-or-later, whose license text now ships in the wheel

## Plant Architecture
- Added `PlantArchitecture.setPhytomerCreationFunction(shoot_type_label, callback)`, installing a Python function the plugin calls for every new phytomer of a shoot type; `None` removes any creation function, including a library one
- Added `PlantArchitecture.setInternodeMaxLength()` and `scaleInternodeMaxLength()`, setting the fully-elongated length of one existing internode
- Added `PlantArchitecture.scaleLeafPrototypeScale(plant_id, shoot_id, node_index, scale_factor, petiole_index=None)`, rescaling a phytomer's leaves immediately along with the size they grow toward
- Added `PlantArchitecture.setShootPhyllotacticAngle(plant_id, shoot_id, mean_deg, sd_deg=None)`, setting the phyllotactic angle a shoot's next phytomers are created with
- Added the per-phytomer readouts `getPhytomerAge()`, `getInternodeLength()`, `getInternodeRadius()`, `getInternodeNodePositions()`, `getInternodeAxisVector()`, `getPetioleAxisVector()`, `getPetioleVertices()`, `getPetioleRadii()`, `getPhytomerLeafObjectIDs()` and `getLeafBasePosition()`
- Added `PlantArchitecture.getPlantModelLeafInclinationDistribution()`, `setPlantModelLeafInclinationDistribution()` and `doesPlantModelDeclareLeafInclinationDistribution()`, the leaf inclination distribution a library plant model steers its plants toward
- The `cowpea` and `easternredbud` library models now steer their plants toward a measured leaf inclination distribution, so their leaf angles differ from earlier releases; `setPlantModelLeafInclinationDistribution(name, 0, 0)` restores the previous behavior
- Fixed leaf angle distribution tracking drifting away from the requested distribution on species with curved blades, such as cowpea
- `writePlantStructureXML()` now records the leaf inclination distribution a plant is tracking and `readPlantStructureXML()` restores it; previously a reloaded plant silently stopped tracking
- Fixed leaves placed by `setPetioleLeafGeometry()` snapping to procedural positions as soon as they started expanding
- Added `PlantArchitecture.getPlantAvailableNitrogen(plant_id)`, returning the nitrogen in a plant's available pool
- Fixed the nitrogen model creating nitrogen as leaves expanded, which let a starved canopy green up with no supply
- Fixed the nitrogen model giving a limited supply to the oldest leaves and none to new ones; new nitrogen now goes to expanding leaves first
- Nitrogen remobilization now responds to a supply shortfall rather than leaf age; previously it never began on library plants
- Added leaf senescence to the nitrogen model: over the end of `max_leaf_lifespan` a leaf returns nitrogen and yellows before being shed, starting earlier under nitrogen stress
- Added the `NitrogenParameters` fields `leaf_remobilization_rate`, `leaf_senescence_duration_fraction` and `stress_senescence_advance_fraction`, and removed `remobilization_age_threshold`
- `setPlantNitrogenParameters()` now rejects a dict key that is not a nitrogen parameter instead of silently ignoring it
- Added `docs/examples/plantarch_tomato_calibrated_sample.py`, growing a calibrated tomato from seed with a rank-dependent creation function and node-by-node phyllotaxy, and measuring every leaf

# [v0.1.33] 2026-09-19

- Updated helios-core to v1.3.87

## Plant Architecture
- Added `PlantArchitecture.enableLeafAngleDistributionTracking(plant_ids, ...)`, steering leaf inclination and azimuth toward a prescribed distribution as the plant grows; accepts one plant ID or a sequence to realize the distribution over a canopy
- Added `PlantArchitecture.enableLeafElevationAngleDistributionTracking()` and `enableLeafAzimuthAngleDistributionTracking()`, steering one of the two angles and leaving the other to the procedural model
- Added `PlantArchitecture.disableLeafAngleDistributionTracking()` and `isLeafAngleDistributionTrackingEnabled()`
- Added `PlantArchitecture.getPetioleLength(plant_id, shoot_id, node_index, petiole_index=None)`, returning one petiole's current centerline arclength or the phytomer mean
- Added `PlantArchitecture.scalePetioleMaxLength()` and `scaleLeafSizeMax()`, scaling the fully-elongated petiole length and mature leaf size an organ grows toward while leaving its present size alone
- Added `PlantArchitecture.setPetioleScaleFraction()` and `setPetioleAndLeafScaleFraction()`, advancing a petiole's length and its leaves' size as independent fractions of fully elongated
- Added `PlantArchitecture.setLeafNormal(plant_id, shoot_id, node_index, petiole_index, leaf_index, target_normal)`, re-aiming one leaf's blade and recording the angles so the orientation survives an XML round trip
- Added `PlantArchitecture.bendPetioleUnderLeafWeight()` and `recordPetioleRestShape()`, re-bending one petiole under its leaflets' weight and recording the rest shape the bend starts from
- Added the `PetioleParameters` parameters `flexibility` and `flexibility_aging`, bending the petiole toward the ground under its leaflets' weight as the leaf grows and the petiole ages
- Added the `LeafParameters` parameter `intercalary_leaflet_scale`, sizing the intercalary leaflets of an interruptedly pinnate compound leaf
- Added the `ShootParameters` parameter `leaf_expansion_rate_max` and the sentinel `LEAF_EXPANSION_RATE_UNSET`, decoupling leaf and petiole expansion from internode elongation
- Added `PlantArchitecture.terminateApicalBud(plant_id, shoot_id)`, stopping a shoot's apex from adding further phytomers while leaving its vegetative buds untouched
- Added `PlantArchitecture.getShootVegetativeBudCount(plant_id, shoot_id, state=None)`, counting a shoot's axillary vegetative buds, optionally filtered by state
- Added `PlantArchitecture.getPlantLeafCount(plant_id)`, returning the number of leaf objects on a plant without materializing the object-ID list
- Added `BudState`, the state of a vegetative or floral bud
- Corrected the documentation of `removeShootVegetativeBuds()`, which marks a shoot's vegetative buds `BudState.DEAD` rather than removing them; the bud entries stay in place and remain countable

## Radiation
- Camera `white_balance="auto"` now balances against the light reaching the surfaces in view rather than the camera's integrated spectral response, so a scene lit by a spectrally flat source is left unchanged where it was previously tinted; the image is also left unbalanced, with a warning, when the camera sees no light in one of its first three bands

## Core
- Added `Global.evaluateBetaDistributionCDF()` and `invertBetaDistributionCDF()`, the CDF of the Beta leaf-inclination distribution and its inverse
- Added `Global.evaluateEllipsoidalAzimuthCDF()` and `invertEllipsoidalAzimuthCDF()`, the CDF of the ellipsoidal leaf-azimuth distribution and its inverse

# [v0.1.32] 2026-09-11

- Updated helios-core to v1.3.86

## Global
- Added `Global.seedRandomGenerator(seed)`, seeding the process-wide generator behind the native free function `randu()` (used by LiDAR leaf-area draws and grape berry placement) so those draws can be reproduced; it is distinct from `Context.seedRandomGenerator()`
- Added `Global.randu()` and `Global.randu(imin, imax)`, drawing from that same process-wide generator; the integer form is uniform over the inclusive range
- Removed `Global.set_build_plugin_root_directory()` and `Global.get_build_plugin_root_directory()`, which called native bindings that were never implemented and so raised a bare `AttributeError`; the plug-in build root is a per-model constructor argument

## Context
- Meshes loaded by `loadOBJ()` and `loadPLY()` from a file that supplies no vertex normals now have them generated from the mesh connectivity and report `VertexNormalSource.COMPUTED` rather than `NONE`, so a curved imported surface shades smoothly without calling `computePolymeshObjectVertexNormals()`
- Added `Context.calculateAreaIndex(leaf_uuids, wood_uuids=None, ground_area=None)`, returning the one-sided leaf or plant area index on a ground-area basis -- the quantity `L` in Beer's law; woody primitives count as half their summed one-sided area
- Fixed `addTile()` producing untextured black geometry when given a texture file
- Fixed the textured `addTile()`, `addTileObject()` and `addAdaptiveTileObject()` overloads leaving their sub-patches out of `getAllUUIDs()` until some other operation invalidated the cache

## Radiation
- Fixed `runBand()` rebuilding surface radiative properties through an uncached code path on every call after the first, so absorbed fluxes differed between the first and subsequent identical calls
- Fixed a spectrum overriding a per-band `reflectivity_<band>`/`transmissivity_<band>` value on the second and later calls to `runBand()`
- Fixed `runBand()` throwing "Band has no wavelength bounds" on a camera-only band that had rendered correctly on the first call
- Fixed every radiation camera after the first rendering scattered radiance weighted by the first camera's spectral response
- Fixed `runBand()` failing on a band whose direct ray count is zero, as an emission-only longwave band set up with `setDirectRayCount(band, 0)` is
- Added `CameraProperties.exposure_target`, the target median scene luminance for `"auto"` exposure (default 0.18, the middle-grey convention); a nadir canopy view is darker than a grey card and may need a lower value
- `CameraProperties.to_array()` now returns 11 values; list-form camera properties passed to the wrapper layer must carry the new trailing `exposure_target`

## LiDAR
- Added `addHitPointsBulk()`, appending many hits from double-precision position and value arrays in one call; beam directions are derived from the positions when not supplied
- Added `deleteHitPoints(first, count)`, removing a run of hits while preserving the order of the rest, unlike the swap-and-pop single-hit delete
- Added `createHitDataColumn()` and `getHitDataType()`, fixing a per-hit data column's storage type explicitly instead of inferring it from the label, and reporting the current type
- Added `HitDataType`, the storage type of a per-hit scalar-data column (`FLOAT64`, `FLOAT32`, `INT32`)
- Added `getHitDataColumnFloat32()` and `getHitDataColumnInt32()`, reading a data column at its own width instead of widening every value to a double
- Added `setTriangulationSink()`, handing each scan's triangles to a callback instead of retaining the mesh, so a large cloud triangulates in bounded memory
- Added `setSyntheticScanHitSink()`, reporting each traced chunk of `syntheticScan()` as soon as it is stored so the caller can write it out and release it
- Added `getScanHitCount()`, `getScanHitIndices()`, `getScanHitXYZColumn()` and `getScanHitDataColumn()` (with `Float32` and `Int32` variants), reading one scan's hits at a cost proportional to that scan rather than to the whole cloud
- Added `calculateLeafAreaBlock()`, inverting only an inclusive block of the voxel lattice so a large grid can be processed a tile at a time
- Added `getCellGlobalIJK()` and `getGridGlobalCount()`, exposing the lattice coordinate of a grid cell and the lattice dimensions
- Added `getHitPointCapacity()`, reporting the allocated hit-point capacity that `reserveHitPoints()` sets
- Fixed `lastHitFilter()` doing the opposite of what it documents: it deleted the last return of every pulse and kept all earlier returns, so a cloud filtered to "last hits only" contained everything except the last hits
- Fixed the leaf-area inversion counting beams intercepted in front of a voxel as beams that entered it, which inflated `getCellBeamCount()` for occluded voxels and made the reported confidence intervals far too narrow
- Added `isMultiReturnData()`, reporting whether any hit has `target_count` greater than 1, which is the switch `triangulateHitPoints()` branches on
- `calculateLeafArea()` now accepts a per-grid-cell sequence for `Gtheta`, one value per cell in grid-cell order, for a leaf-angle distribution that varies with height; like the scalar form it needs no triangulation
- Fixed `calculateLeafArea()` returning wrong leaf area for a terrain-following grid built with per-column z offsets, whose beams were attributed to the wrong voxels
- Fixed `getHitDataColumn()` and `getHitScanIDColumn()` overflowing on Windows for clouds of more than about 2.1 billion entries
- `calculateLeafArea()` now recovers returns that were removed from a cloud from the surviving `target_index` / `target_count` values: a return removed from beyond the last surviving return of its pulse is counted as transmitted through every voxel the beam pierces, so a cloud cropped to the voxel grid inverts to the same leaf area density as the full record; a return removed from between two surviving returns cannot be placed and is left out
- Added `getCroppedReturnStats()`, reporting what that inference did in the last inversion -- how many returns were placed before the grid, beyond it, or could not be placed

## Plant Architecture
- Fixed the documentation of `AxisRotation` and of the `base_rotation` arguments of `addBaseStemShoot()`, `appendShoot()` and `addChildShoot()`, which claimed the angles were in degrees when the native code treats them as radians; no behavior changed, but an example rotation of `45` was a rotation of 45 radians
- Added `addShootFromNodePositions()`, building one continuous shoot through caller-supplied internode node positions and radii (a QSM, a digitized skeleton, photogrammetry) instead of generating its path; an optional `growth_shoot_type_label` lets a different shoot type govern how the shoot grows afterwards
- Added `setPetioleNodePositions()` and `setPetioleLeafGeometry()`, prescribing a petiole's path and the base position, orientation and size of the leaves on it from measured geometry; prescribed organs are left alone by `advanceTime()`
- Added `setPetioleLeafCount()`, changing the number of leaves (leaflets) on one petiole of an existing phytomer by rebuilding them procedurally
- Added `setShootInternodeLengthMax()`, setting the target length of internodes grown at the apex of an existing shoot; the value is not saved by `writePlantStructureXML()` and must be set again after `readPlantStructureXML()`
- **`setPetioleLeafGeometry()` now poses leaves differently**: roll, pitch and yaw are applied as intrinsic rotations in the leaf's rest frame, the same way for every leaf, so angles fitted against the previous release must be re-derived
- `writePlantStructureXML()` and `readPlantStructureXML()` now preserve petiole paths set by `setPetioleNodePositions()` and leaf poses set by `setPetioleLeafGeometry()`, which were previously lost on a round trip
- Fixed `writePlantStructureXML()` recording a shoot built by `addShootFromNodePositions()` with one node per internode segment rather than one per phytomer, which multiplied the phytomer count on reload
- `readPlantStructureXML()` now accepts files written before `<leaf_prototype>` was recorded, and files containing a leaf rebuilt by `setPetioleLeafGeometry()` or `setPetioleLeafCount()`, which it previously rejected outright
- Fixed the carbohydrate model being applied once per plant in the model on every sub-step of `advanceTime()`, which starved and pruned shoots far too early in multi-plant simulations
- `advanceTime()` results change for plants whose child shoots have a shorter phyllochron than their parent (bindweed, grapevine) and for any plant using `enableEpicormicChildShoots()`
- Added `isShootGeometryPrescribed()`, reporting whether a shoot was built from prescribed node positions
- Added `getPlantLeafAreas()`, `getPlantInternodeLengths()` and `getPlantLeafInclinations()`, reporting the leaf area, internode length and leaf inclination the model actually built, one entry per organ
- Added `InflorescenceParameters.inflorescence_maturity_period`, letting an inflorescence expand on its own schedule instead of the plant-level fruit-maturity threshold (maize sets its tassel to 6 days)
- `writePlantStructureXML()` and `readPlantStructureXML()` now preserve the shape of a shoot built by `addShootFromNodePositions()`, which previously came back standing vertical; the phytomer count is still not preserved and a prescribed child shoot still fails to reload, which is pinned as an expected failure until helios-core writes per-phytomer rather than per-segment nodes
- Setting `vegetative_bud_break_probability_*`, petiole, leaf or inflorescence parameters on an individual shoot now takes effect; they were previously read from the plant's stored shoot type
- Fixed a child shoot dropping onto its parent's axis, and an appended shoot floating sideways off the shoot it continues, as soon as the plant grew
- Fixed `appendShoot()` segfaulting when the parent shoot had no phytomers, as after `pruneBranch()` with a node index of 0
- Fixed `readPlantStructureXML()` failing outright on a plant whose shoot type sets `petioles_per_internode = 0`, and restoring petioles up to 6 degrees off their grown angle
- Fixed flowers and fruit being aimed at the mirror image of their peduncle's azimuth, which visibly changes species with a non-zero inflorescence pitch (rice, maize, olive, bean, soybean, cowpea, tomato)
- The `grapevine_VSP` model's `trunk_height` now defaults to 0.8 m instead of 0.1 m, which left the cordons on the ground
- Maize gained a field-sized tassel, a flag leaf clear of it, and a corrected upper-canopy leaf-size taper (about 12% less total leaf area); cowpea pods now sit above the foliage; bindweed leaves face the sky again

## Energy Balance
- Added `EnergyBalanceModel.enableCanopyAirspaceModel()`, resolving within-canopy air temperature and humidity from a vertically layered resistance network so the canopy feeds back on the air driving its own transpiration; it cannot be combined with `enableAirEnergyBalance()` or with the timestep form of `run()`
- Added `EnergyBalanceModel.disableCanopyAirspaceModel()` and `EnergyBalanceModel.setCanopyAirspaceConvergence()`, the latter setting the temperature tolerance and iteration cap of the airspace solution (default 0.01 K and 50 iterations)

## Visualizer
- Fixed `plotUpdate()` and `printWindow()` never showing changes made to a primitive after it was first displayed, so moving, recoloring or retexturing existing geometry -- or changing the colormap -- had no visible effect until the geometry was rebuilt
- Fixed textured Context voxels being drawn with their texture and color override reversed
- Fixed point culling scaling quadratically with the number of points added by `addPoint()`, and hiding an arbitrary subset of the cloud rather than the points it selected
- `printWindow()` now renders the frame itself when the one on the GPU is stale, so calling `plotUpdate()` first is no longer necessary
- Headless rendering on Linux can now create its OpenGL context through EGL with no display server at all; Linux wheels therefore need `libegl1` installed alongside `libgl1`
- `plotInteractive()` now raises when the Visualizer was constructed in headless mode
- **Rendered images are darker than before**: the ACES tone curve was brightening scenes instead of tone-mapping them; `disableLinearPipeline()` and `enableExactColorMode()` output is unaffected
- Fixed deep shadows taking on a maroon or purple cast, a nadir camera rendering an empty frame, rendering slowing without bound as the colorbar re-registered a texture per character every frame, and stale GPU buffers after geometry compaction

## Build System
- Fixed Windows builds selecting a Visual Studio generator for a version that was not installed, which failed CMake configure with "could not find any instance of Visual Studio"; the installed version is now queried with `vswhere`, adding support for Visual Studio 2026
- Fixed the build failing after the helios-core 1.3.85 merge, whose `Visualizer.h` now includes `GL/glew.h`, by adding the bundled GLEW include directory to the interface targets
- Linux wheels no longer bundle `libEGL.so.1`, for the same reason as `libGL.so.1`; the wheel test jobs install `libegl1`

# [v0.1.31] 2026-08-04

- Updated helios-core to v1.3.84

## Context
- Added the shared vertex topology accessors `doesObjectHaveSharedVertexTopology()`, `getObjectSharedVertexCount()`, `getObjectPrimitiveSharedVertexIndices()`, `getObjectPrimitiveSharedVertexIndicesMulti()`, and `getPrimitiveSharedVertexIndices()`, reporting which member primitives of a compound object meet at each mesh vertex
- Added the `VertexWeldMode` enum (`WELD_FULL`, `WELD_CROSS_SECTION_ONLY`), selecting whether coincident vertices on different segments of a tube or sphere are welded together
- Added `setPolymeshObjectVertices()`, moving every shared vertex of a polymesh in one call so a mesh can be deformed without tearing
- `getPolymeshObjectVolume()` now separates a mesh into its connected pieces and sums the volume of those that are closed, so a solid shape modelled with an open stalk reports the shape's volume instead of raising; a mesh carrying no face table now has its closure checked by matching facets on coincident corners
- Fixed `loadOBJ()`, `loadXML()`, and the `loadPLY()` variants calling into the native library when their own prototypes had failed to register, which crashed or produced wrong geometry instead of raising `NotImplementedError`
- `addTrianglesFromArrays()` now averages per-vertex colors for the whole mesh in one array operation instead of once per triangle, roughly halving the time to import a colored mesh

## Solar Position
- Added value-correctness tests checking sun angles and ambient longwave against the reference values in helios-core's own `selfTest.cpp`, alongside physical invariants, atmospheric input validation, and the unit contract
- Fixed the documentation of `getSunElevation()`, `getSunZenith()`, and `getSunAzimuth()`, which claimed the returned angle was in degrees when all three return radians as helios-core does; no behavior changed, but code trusting the old docstrings was reading an angle roughly 57x too small

## Radiation
- Added `enableCameraFluxSmoothing()`, `disableCameraFluxSmoothing()`, `isCameraFluxSmoothingEnabled()`, and `getCameraFluxSmoothingCreaseAngle()`, reconstructing camera images by interpolating outgoing flux across each facet so a coarsely tessellated curved surface renders as a curve

## LiDAR
- Added `gapfillMissesCount()`, gap-filling and returning only the number of points added rather than every filled position
- Added `getVirtualMissCount()`, `hasVirtualMisses()`, and `materializeMisses()`, reporting and collapsing the gap-filled misses that are stored implicitly rather than as hit points
- Added the one-pass columnar readers `getHitXYZColumn()` and `getHitScanIDColumn()`
- Added `reserveHitPoints()`, `estimateHitPointMemory()`, `setMaxHitPoints()`, `getMaxHitPoints()`, and `getDefaultMaxHitPoints()` for budgeting the memory of a large cloud
- Added `setExactPathLengths()` and `getExactPathLengths()`, keeping every leaf-area inversion path-length sample instead of binning them
- Added `getScanGridDirection()`, returning a scan-grid cell's beam direction from the angular model fitted during gap-filling
- Fixed `getHitsXYZRGB()`, `getHitScanIDArray()`, `getHitMissArray()`, and `getHitDataAll()` becoming quadratic after `gapfillMisses()`, which made extracting a gap-filled cloud far slower than the per-index getters they were introduced to replace
- Fixed `gapfillMisses()` never returning for a scan acquired top-down (zenith angle decreasing over the sweep)
- Fixed `coordinateShift()` and `coordinateRotation()` leaving gap-filled miss points behind, so a transformed cloud's misses stayed at their original positions
- `gapfillMisses()` is substantially faster and uses far less memory on a scan whose declared grid is much finer than its returns populate, and now reconstructs miss directions from a scan-wide angular model rather than a per-row one
- `gapfillMisses()` now raises an error when a scan's returns do not form a consistent angular raster about the stated scan origin, instead of silently reconstructing miss directions from a wrong one
- The `gapfillMisses_code` hit data value 4 ("extrapolated row") is retired; every gap-filled cell is now reported as 1
- Misses synthesized by `gapfillMisses()` now carry a reconstructed `timestamp`
- `calculateLeafArea()` now raises an error when more returns share a timestamp than the pulse's target count allows, instead of treating them as one beam
- `calculateHitGridCell()` now rejects a hit outside the bounding box of every grid cell before testing cells individually, which speeds up a gap-filled cloud considerably
- Loading an ASCII scan file now reserves capacity up front, removing the reallocation transient on a large cloud

## Photosynthesis
- Fixed `setLightResponseCurvature()` silently discarding its argument, so the light response curvature theta kept its default and A-Q curves were wrong at intermediate light
- Added `getLightResponseCurvature()` and `getLightResponseCurvatureTempResponse()`, reading back the theta a primitive is actually using

## Plant Architecture
- Added the `LeafPrototype` parameters `flexibility`, `flexibility_taper`, `flexibility_aging`, `flexibility_aging_max`, and `longitudinal_curvature_exponent`, which droop a leaf blade under its own weight as it grows
- Deprecated `LeafPrototype.leaf_buckle_length` and `leaf_buckle_angle`, superseded by `flexibility`; setting either now raises a `DeprecationWarning`
- Fixed `getCurrentShootParameters()` omitting a shoot type's child shoot types, so a read-modify-write through `defineShootType()` silently erased its branching topology
- Fixed `readPlantStructureXML()` not restoring the mature leaf size, so repeatedly saving and reloading a plant inflated its leaves without bound
- Fixed `readPlantStructureXML()` not restoring the scalar peduncle parameters (length, radius, pitch, curvature, roll), so a reloaded inflorescence was redrawn from fresh random values
- Fixed fruit growing by the square of their growth fraction on every save/load cycle
- Fixed `readPlantStructureXML()` discarding the internode curvature and yaw perturbations it parsed, so a saved plant's branch tortuosity was lost on reload
- Fixed `readPlantStructureXML()` re-drawing the number of leaflets per petiole instead of using the count in the file, which mispositioned compound leaves
- Fixed the leaves of a plant restored by `readPlantStructureXML()` being pointed in the wrong directions
- Fixed `readPlantStructureXML()` integrating petiole curvature at the petiole's current rather than mature size, rebuilding every unexpanded petiole straighter than it grew
- Fixed `writePlantStructureXML()` throwing when writing a petiole carrying exactly two leaflets
- Fixed `writePlantStructureXML()` emitting pruned shoots as empty elements that the reader rebuilt as live shoots
- Fixed `enableGroundClipping()` leaving a plant's geometry and structure out of step, so leaf area and carbohydrate transfer still counted organs whose geometry had been deleted
- `readPlantStructureXML()` now clears floral buds a phytomer inherited from its shoot type when the file records none, and rejects a fruit scale factor outside zero to one instead of silently collapsing the fruit
- `writePlantStructureXML()` now records which interchangeable leaf prototype each blade came from and the age of each phytomer, so a reloaded plant keeps its blade shapes and its self-weight droop
- `writePlantStructureXML()` now records the peduncle roll actually used to orient each inflorescence rather than a fresh random draw
- Leaves generated by `GenericLeafPrototype()` now carry an indexed face set describing their connectivity, so mesh topology queries work on them
- Fixed generated leaves losing their petiolule, and the petiolule's `object_label` primitive data being overwritten with "leaf"
- Fixed leaf blades being aimed at the mirror image of their petiole's azimuth
- Fixed leaf expansion being measured against the shoot type's `prototype_scale` rather than each leaf's own maximum size
- Fixed setting a phytomer's mature leaf size also moving its growth fraction, so a leaf resized mid-simulation jumped in rendered size
- Internode girth now counts the area of a terminal inflorescence alongside the leaves it supports, and a terminal peduncle now continues the culm's taper instead of meeting it in a visible step
- Midrib folding of a generated leaf now tapers along the blade instead of being applied uniformly
- The `CowpeaPod` asset is now watertight, so it encloses a volume for the carbohydrate model
- The maize, sorghum, wheat and rice models have been recalibrated: leaf shapes are rebuilt around the new compliance model, maize leaves above the ear are stiffer, sorghum leaf size peaks below the flag leaf and gains its elongated flag-leaf internode, and wheat now builds to a realistic height — geometry for these species differs from previous versions

## Build System
- Fixed the radiation plugin's `camera_library.xml` not being packaged into the wheel, so `setCameraSpectralResponseFromLibrary()` failed at runtime in an installed wheel
- Fixed a native library that exists but cannot load (a missing system library, for example) being reported as "no plugins available" with a rebuild suggestion that could not fix it; the loader's diagnosis is now surfaced instead

# [v0.1.30] 2026-08-28

- Updated helios-core to v1.3.83

## Context
- Added polymesh mesh topology accessors: `getPolymeshObjectVertices()`, `getPolymeshObjectFaces()`, `getPolymeshObjectVertexNormals()`, `getPolymeshObjectVertexUV()`, `getPolymeshObjectVertexCount()`, `getPolymeshObjectFaceCount()`, `getPolymeshObjectFaceIndexForPrimitive()`, and `getPolymeshObjectPrimitiveUUIDForFace()`
- Added `setPolymeshObjectTopology()`, attaching an indexed face set to a polymesh built with `addPolymeshObject()`
- Added `computePolymeshObjectVertexNormals()`, computing per-vertex normals by area-weighted averaging and splitting vertices across edges that exceed a given crease angle
- Added `doesPolymeshObjectHaveVertexNormals()` and `getPolymeshObjectVertexNormalSource()`, reporting whether a mesh carries vertex normals and whether they were authored in the source file or computed
- Added the topological queries `isPolymeshObjectClosed()`, `getPolymeshObjectBoundaryEdges()`, `getPolymeshObjectConnectedComponents()`, and `getPolymeshObjectSurfaceArea()`
- Added `doesObjectHaveAnalyticVertexNormals()` and `getObjectPrimitiveVertexNormals()`, returning the true surface normal of the curved shape a `Sphere`, `Tube`, or `Cone` object approximates
- Added the `VertexNormalSource` enum (`NONE`, `AUTHORED`, `COMPUTED`)
- `loadOBJ()` now reads `vn` vertex normal records and all four face vertex reference forms including negative indices; `loadPLY()` now reads `nx`, `ny`, and `nz` vertex properties
- `loadOBJ()` and `loadPLY()` now group the triangles they create into a polymesh object that retains the connectivity of the source file
- `getPolymeshObjectVolume()` now raises an error identifying the number of boundary edges for an open mesh carrying a face table, instead of returning a meaningless number
- `getConeObjectNodeRadii()` and `getConeObjectNodeRadius()` now apply the object's transformation, so a scaled cone reports its scaled radii
- `copyPrimitive()` now returns a standalone primitive with no parent object; the copy previously claimed a membership the object did not list
- Individual member primitives of a polymesh object can now be translated, rotated, and scaled, which previously warned and did nothing
- Fixed `loadXML()` corrupting compound object ownership when object IDs in the file collide with ones already assigned during the same load, which made objects claim each other's primitives and silently dropped the rightful owners (GitHub issues #18 and #19)
- `loadXML()` now fails fast, naming the ID, when two object blocks claim the same object ID or when a primitive names an object ID no block declares
- Fixed `writeXML()` recording `Tube` and `Cone` nodes and radii with the object transformation already applied, so a transformed tube or cone reloaded with the transformation applied twice
- Fixed `writeXML()`/`loadXML()` restoring object member primitive data onto the wrong sub-primitives
- `writeXML()` and `loadXML()` now round-trip polymesh mesh topology and the object transformation matrix
- Fixed `uint` primitive, object, and global data values above 2147483647 being written by `writeXML()` but failing to load with a raw `stoi: out of range` error
- Fixed `renamePrimitiveData()` and `duplicatePrimitiveData()` leaving the new label unregistered, which made `writeXML()` fail with "Primitive data does not exist"

## Visualizer
- Rendering now uses a physically-based linear-light pipeline with ACES filmic tone mapping by default, so rendered images differ from previous versions; `disableLinearPipeline()` restores the previous appearance and `isLinearPipelineEnabled()` reports the current state
- Added `setExposure()` and `getExposure()`, controlling the linear exposure multiplier applied before tone mapping
- Added `setPhongMaterial()` and `getPhongMaterial()`, controlling the ambient, diffuse, and specular weights and the specular exponent; the Blinn-Phong highlight was previously absent entirely
- Added `setAmbientColors()`, `getAmbientSkyColor()`, and `getAmbientGroundColor()`, replacing the single constant ambient term with a hemispheric sky and ground-bounce blend
- Added `enableSmoothShading()`, `disableSmoothShading()`, and `isSmoothShadingEnabled()`; smooth per-vertex-normal shading is now the default, removing the faceted appearance of tessellated stems, trunks, and fruit
- Added `isHeadlessMultisamplingActive()`, reporting whether headless rendering obtained multisampled framebuffer attachments
- `enableExactColorMode()` and `disableExactColorMode()` now also toggle the linear-light pipeline, since tone mapping would alter values read back out of the framebuffer
- Phong material parameters can now be overridden per material by attaching `phong_ambient`, `phong_diffuse`, `phong_specular`, or `phong_shininess` material data with `setMaterialDataFloat()`
- Rendering a scene no longer rebuilds and re-uploads every primitive on every frame, so frame cost is now proportional to what actually changed rather than to scene size
- Fixed 14 visualizer functions, including `printWindow()`, `plotUpdate()`, and `buildContextGeometry()`, crashing the interpreter instead of raising when passed a destroyed visualizer or when the underlying C++ call failed
- Fixed every visualizer call silently discarding native error reports, so failures returned zero-valued or empty results instead of raising
- Fixed `getTextboxSize()`, `setBackgroundTransparent()`, `setBackgroundSkyTexture()`, `hideNavigationGizmo()`, and `showNavigationGizmo()` failing to find their packaged assets unless the process happened to be running from the asset directory
- Fixed `setBackgroundSkyTexture()` with no argument failing instead of using the default sky texture

## Solar Position
- Fixed `getSolarFluxPAR()` and `getSolarFluxNIR()` returning the same value under cloud calibration, which inflated each to the full broadband flux and made them sum to twice `getSolarFlux()`
- Fixed `getDiffuseFraction()` saturating at 1 for every real cloud condition under cloud calibration; it is now estimated from the clearness index using the correlation of Erbs et al. (1982)
- `calculateDirectSolarSpectrum()`, `calculateDiffuseSolarSpectrum()`, and `calculateGlobalSolarSpectrum()` now apply cloud calibration, which they previously ignored while silently returning clear-sky spectra

## Radiation
- Fixed the Vulkan backend delivering zero flux from every radiation source after the first
- Fixed the Vulkan backend sampling the diffuse sky around the wrong peak direction for every band after the first when a directional sky model is used
- Fixed the Vulkan backend applying the first radiation source's reflectivity and transmissivity to every source
- Fixed the Vulkan backend building camera images from band-weighted rather than camera-weighted scattered radiance
- Fixed the Vulkan backend dropping geometry from the acceleration structure when a BVH leaf held more than 255 primitives
- The Vulkan backend now raises an error when the scene contains voxel primitives, which it silently ignored; voxel ray tracing remains available on the OptiX backends
- Non-finite radiation, scatter, and camera pixel results now raise an error naming the buffer, primitive, and band instead of surfacing as a uniformly black image

## Plant Architecture
- Petioles are now built as a single `Tube` object rather than a chain of `Cone` objects, removing the visible crease at each joint of a multi-segment petiole
- Added `listShootTypeLabels()`, listing the shoot type labels of the loaded model, a named model, or a plant instance
- Added the scene-wide queries `getAllUUIDs()`, `getAllLeafUUIDs()`, `getAllInternodeUUIDs()`, `getAllPetioleUUIDs()`, `getAllPeduncleUUIDs()`, `getAllFlowerUUIDs()`, `getAllFruitUUIDs()`, `getAllObjectIDs()` and `getAllPlantIDs()`, which span every plant rather than one
- Added attraction points, which steer shoot growth toward target locations: `enableAttractionPoints()`, `disableAttractionPoints()`, `updateAttractionPoints()`, `appendAttractionPoints()` and `setAttractionParameters()`, each applying globally or to a single plant
- `advanceTime()` now accepts `plant_id`, `plant_ids` or `years`, so plants can be grown individually or in subsets instead of all together
- `buildPlantInstanceFromLibrary()` and `buildPlantCanopyFromLibrary()` now raise `ValueError` for a build parameter the loaded model does not read, which the native library silently ignored
- `getCurrentShootParameters()` now names the valid shoot types when given an unknown label
- Fixed `defineShootType()` discarding the child shoot types of the shoot type it replaces, which silently removed the branching topology of a shoot type that was read back and rewritten
- Added `plantarch_collision_sample.py`, which the collision documentation referenced but was missing

# [v0.1.29] 2026-08-24

- Updated helios-core to v1.3.82

## Solar Position
- Added `SolarPosition.setSunDirection(SphericalCoord)`, which overrides the date/time-based solar position calculation with a prescribed sun direction
- Fixed `calibrateTurbidityFromTimeseries()` discarding the calibrated turbidity computed by the native library and returning `None`

## Plant Architecture
- Added `PlantArchitecture.makePlantDormant(plant_id)`, which forces a plant into dormancy immediately rather than waiting on a phenological threshold
- Added `PlantArchitecture.breakPlantDormancy(plant_id)`, which returns a dormant plant to an active state
- Added `PlantArchitecture.isPlantDormant(plant_id)`, returning whether all shoots on a plant are dormant
- Added `PlantArchitecture.pruneBranch(plant_id, shoot_id, node_index)`, which cuts a shoot at a node and removes everything distal to it, including every child shoot attached at or above that node
- Added `PlantArchitecture.harvestPlant(plant_id)`, which removes a plant's flowers and fruit; leaves are left in place
- Added `PlantArchitecture.removePlantLeaves(plant_id)` and `removeShootLeaves(plant_id, shoot_id)`, which defoliate a whole plant or a single shoot
- Added `PlantArchitecture.removeShootVegetativeBuds()` and `removeShootFloralBuds()`, which kill a shoot's buds so it produces no further laterals or flowers
- Added `PlantArchitecture.getShootIDsByRank()`, `getAllDescendantShootIDs()`, `getTerminalShootIDs()`, `getShootHierarchyMap()`, `getChildShootIDs()`, `getParentShootID()`, `getShootRank()`, `getShootDepth()`, `getPathToRoot()` and `isShootPruned()` for walking a plant's branching hierarchy
- Added `PlantArchitecture.pruneShootsByRank()`, `pruneShootSubtree()` and `pruneTerminalShoots()`, which apply `pruneBranch()` across a branch system and return the shoot IDs cut
- Added `PlantArchitecture.setPlantMaxAge()` and `getPlantMaxAge()`, controlling the age in days beyond which `advanceTime()` stops growing a plant
- Fixed `defineShootType()` discarding a species' built-in phytomer creation, callback, and leaf, flower and fruit prototype functions when redefining an existing library shoot type, which for maize replaced the ears with a tassel on nearly every node

## Visualizer
- Added `Visualizer.enableExactColorMode()` and `disableExactColorMode()`, which disable the default 1.5x color brightening so a primitive's color survives a render round trip unchanged
- Added `Visualizer.getTextboxSize()`, returning the window-normalized extent a text string would occupy without adding it to the scene
- Added `Visualizer.displayImageWithBoundingBoxes()` and `displayImageWithSegmentationMasks()`, which display an image with YOLO bounding boxes or COCO segmentation masks drawn over it
- Fixed `Visualizer(width, height)` rendering at 4 antialiasing samples regardless of the `antialiasing_samples` argument, which also made it impossible to disable antialiasing; the default is now stated as 4 and 0 disables it

## Photosynthesis
- Corrected the documented units of the empirical model's `theta` coefficient from W/m² to µmol/m²·s PPFD

## Performance
- Sped up `addPatch()`, `addTriangle()`, `addSphere()`, `addTube()` and `addBox()` by about 3x by resolving the argument signature once when the validation decorator is applied instead of rebuilding it on every call
- Sped up bulk float primitive-data reads by converting the native result buffer with NumPy rather than one Python float per primitive
- Changed `RadiationModel.getAbsorbedFlux()` to return a `float32` NumPy array (or a dict of them) instead of `List[float]`, so per-primitive arithmetic vectorizes instead of looping in Python
- Sped up `Context.getPrimitiveDataArray()` for every data type, which previously read one primitive per native call and swept every UUID a second time to check the label existed; measured 3x for int and double, 14x for the vec/int 2-4 types and 1.6x for strings
- Added `Context.getObjectDataArray(objids, label)`, reading one object-data label across many objects in a single native call (about 6x faster than reading them one at a time)
- Added bulk string data reads for primitives and objects, the last type that still required one native call per element
- Fixed `setPrimitiveDataVec2/3/4` and `setPrimitiveDataInt2/3/4` rejecting NumPy array rows, which broke reading vector data with `getPrimitiveDataArray()` and writing it back

## Build System
- Fixed the build failing after the helios-core 1.3.82 merge, which moved `json.hpp` from the radiation plug-in to core
- Fixed `PYHELIOS_DEV_MODE=1` failing to enable mock mode when no native library was present, which made the fix suggested by the "library not found" error impossible to follow
- Linux wheels now report the OpenGL and X11 libraries as system requirements rather than bundling them; minimal images need `libgl1 libsm6 libice6 libx11-6 libxext6` installed, which the README now documents (GitHub issue #17)

# [v0.1.28] 2026-08-13

🚨++ New Plug-in Integrated ++ 🚨
- Parameter optimization plug-in integrated

- Updated helios-core to v1.3.81

## Context
- Added `Context.addAdaptiveTileObject()`, a tile whose sub-patches are refined by quadtree subdivision so they are finest at a target point and coarser away from it, in plain, color, texture and texture-with-repeat forms
- Added the `AdaptiveTileRefinement` type (`target`, `subpatch_size_min`, `subpatch_size_max`, `transition_exponent`) for specifying that refinement
- Added `Context.predictAdaptiveTileObjectSubpatchCount()`, which reports how many sub-patches a refinement would generate without building any geometry
- Added `getAdaptiveTileObjectCenter()`, `getAdaptiveTileObjectSize()`, `getAdaptiveTileObjectNormal()`, `getAdaptiveTileObjectVertices()`, `getAdaptiveTileObjectRefinement()`, `getAdaptiveTileObjectBaseSubdivisionCount()`, `getAdaptiveTileObjectMaxRefinementLevel()`, `getAdaptiveTileObjectSubpatchSizeRange()` and `getAdaptiveTileObjectTextureRepeat()`
- Added `Context.getTileObjectTextureRepeat()` and `Context.getTileObjectEffectiveTextureRepeat()`, returning the requested and the actually-applied texture repeat counts of a tile object
- `getObjectType()` now also returns `7` for an adaptive tile object
- Fixed `setTileObjectSubdivisionCount()` resetting a tile object's texture repeat to 1x1, so a ground tile built with `texture_repeat=int2(5,5)` rendered as one stretched copy of the image after any subdivision change

## Visualizer
- `getWindowPixelsRGB()` can now be called with no argument, returning `(pixels, width, height)` with the buffer sized from the framebuffer; a caller-supplied buffer that is not `3*width*height` for the current framebuffer is now rejected instead of being overflowed by the native call
- Fixed `plotOnce()` crashing with a segmentation fault on a freshly constructed `Visualizer`, which previously required calling `setBackgroundColor()` first as a workaround
- Fixed `Visualizer` failing to construct on macOS with a misleading OpenGL error, caused by GLFW changing the process working directory during initialization so that the visualizer's runtime assets could no longer be found
- `setColorbarRange()` now accepts a degenerate range such as `(0, 0)`, which helios treats as an explicit range, and rejects only an inverted one
- Fixed text and the watermark rendering grainy and jagged on high-DPI (Retina) displays, and reduced visualizer texture memory by roughly 24x
- Fixed several colorbar defects: an auto-ranged colorbar frequently showing only one tick label, tick labels stating values different from the ticks they marked, and colorbar geometry accumulating on every refresh

## Parameter Optimization
- Integrated the `parameteroptimization` plugin: `ParameterOptimization`, `Parameter`, `OptimizationResult`, and settings dataclasses for `GeneticAlgorithm`, `BayesianOptimization`, `CMAES`, `Adam`, `BOBYQA` and `SLSQP`
- Objectives and gradients are ordinary Python callables receiving `{name: value}`; gradients may instead be estimated by the plugin with `finite_difference=True`
- Exceptions and `KeyboardInterrupt` raised inside an objective or gradient now propagate to the caller with their original type, message and traceback instead of being swallowed by ctypes and returned as `0.0`
- Non-finite objective and gradient values, and gradients omitting or inventing a parameter, are now rejected per evaluation instead of silently corrupting the optimizer
- Added `ParameterOptimization.runConstrained()` for nonlinear inequality constraints, returning a `ConstrainedResult` (requires `SLSQP` and all-FLOAT parameters, both checked before the run starts)
- Added `make_constrained_simulation()` to compose separate objective and constraint callables into the single-pass combined simulation form
- `explore()`/`exploit()` presets are read from the native library rather than transcribed into Python, so they cannot drift from helios-core
- Passing an `INTEGER` or `CATEGORICAL` parameter to any algorithm other than `GeneticAlgorithm` now raises `ValueError`; `CMAES` and `BayesianOptimization` previously optimized categoricals to `0.0` with no diagnostic
- `ParameterOptimization.availableAlgorithms()` reports what the build supports, and selecting an unavailable algorithm raises at `setAlgorithm()` time; NLopt is built without its LGPL-2.1 Luksan sources (`HELIOS_NLOPT_LUKSAN=OFF`) to keep the distributed library MIT-licensed, which excludes L-BFGS

## Photosynthesis
- Fixed `getSpeciesCoefficients()` returning `-1` for Vcmax, Jmax, alpha and Rd for every species, after helios-core 1.3.80 made the deprecated scalar coefficient fields sentinel-valued
- Extended the flat Farquhar coefficient array from 22 to 38 floats so peaked Arrhenius responses survive a read/write round trip instead of collapsing to a bare 25 °C rate (18- and 22-float buffers still accepted)
- `setVcmax()`, `setJmax()`, `setDarkRespiration()` and `setQuantumEfficiency()` now call their dedicated native entry points, so their `dha`/`topt`/`dhd` arguments take effect
- Fixed transposed arguments in the 3- and 4-argument temperature-response forms of `FarquharModelCoefficients.setVcmax()`/`setJmax()`/`setRd()`/`setQuantumEfficiency_alpha()`, and converted `Topt` from Celsius to Kelvin
- `PhotosyntheticTemperatureResponseParameters` now rejects `dHd <= dHa` when `dHa > 0`, which previously produced NaN assimilation
- `EmpiricalModelCoefficients` now rejects `Tref <= Tmin` and coefficients where `(1+q)*Topt - Tmin - q*Tref` is zero, both of which zero the temperature-response denominator that 1.3.80 made active

## Plant Architecture
- Added `enableGroundClipping(ground_height=0.0)`, which removes plant organs falling below the ground plane as geometry is built
- Added `disableMessages()`/`enableMessages()` to suppress the plugin's stdout, including the "BVH not cached" warning emitted while a collision-enabled canopy is still empty
- Added `disablePlantPhenology(plant_id)`, which stops a plant from entering dormancy or scheduling flower and fruit stages
- Fixed `advanceTime()` stripping every leaf and petiole from a manually-built plant (one created with `addPlantInstance()` and `addBaseStemShoot()`/`appendShoot()`/`addChildShoot()` without calling `setPlantPhenologicalThresholds()`), which shrank the plant instead of growing it with no error or warning
- `writePlantStructureXML()` now records the plant's phenological thresholds and `readPlantStructureXML()` restores them, so a reloaded plant no longer silently falls back to the defaults

## Radiation
- Fixed the `CameraProperties` string fields (`manufacturer`, `model`, `lens_make`, `lens_model`, `lens_specification`, `white_balance`) being replaced by hard-coded C++ defaults; they now reach the camera in `addRadiationCamera()`, `addSIFCamera()` and `updateCameraParameters()`, affecting both rendering and written EXIF metadata
- Attaching a camera spectral response to a band created with explicit wavelength bounds now logs a warning; camera pixels and scattered flux are then integrated over different wavelength weightings, which skews rendered colors (brown surfaces render pink)

## Solar Position
- Fixed `enablePragueSkyModel()` and `updatePragueSkyModel()` only working when the process was run from the Helios build directory, which is where the C++ code looks for the Prague sky model dataset

## Stomatal Conductance
- `setDynamicTimeConstants()` now rejects non-finite time constants in addition to non-positive ones

# [v0.1.27] 2026-07-30

- Updated helios-core to v1.3.79

## Core
- `TestObjectBoundingBox` is no longer marked `xfail`. Its eight tests cover a native seeding bug in `Context::getObjectBoundingBox()` — the box was seeded from the first primitive's first vertex and then `continue`d to the next primitive, so a single-primitive object reported `min == max == ` that vertex, and in a list only the first object was affected, silently losing its extent if it held a unique extreme. The fix shipped in helios-core `7ec2f1d64` (v1.3.79) and the submodule pin has since advanced to v1.3.80, so all eight began XPASSing. They now assert the corrected behavior as ordinary tests: a failure means the core fix was lost, rather than that the pin is stale.
- Added `Location` field validation mirroring the new `helios::Location::validate()`. Both native parameterized constructors now validate, and `Context::setLocation()` re-validates on the way in (leaving the Context's location unchanged when a field is out of range). PyHelios checks the same bounds in `Location.__init__`, so the failure arrives as a `ValueError` naming the offending value at the point of construction, and behaves identically in mock mode instead of only where a native library is loaded. Ranges: latitude -90 to 90, longitude -180 to 180, UTC offset **-14 to 12**, altitude any finite value. The UTC range is asymmetric because Helios counts the offset positive moving West, which inverts the real-world UTC-12..UTC+14 span (Kiribati keeps the latter) to +12..-14 — so `-14` is legal and `+14` is not. The previous code comment asserting that "the C++ `Helios::Location` accepts any latitude" and that bounds were enforced "at the call site" was wrong on both counts and is gone; no bound was enforced anywhere.
- Fixed `SolarPosition(context, utc_offset=...)` rejecting legitimate UTC offsets of -13 and -14. Both the Python guard and the C wrapper hard-coded a symmetric -12..+12 bound, which disagrees with the -14..+12 range helios-core now states explicitly. Offsets of -13/-14 (real-world UTC+13/UTC+14) were refused with "UTC offset must be between -12 and +12 hours" even though the native library accepts them. Both layers now use -14..+12. Offsets beyond either end are still rejected, and `+13`/`+14` remain invalid.
- Added `Global.gpuRequiredByEnvironment()` and `Global.requireGPUOrFail(context_message)`, wrapping the new `core/global.h` functions. `gpuRequiredByEnvironment()` reports whether `HELIOS_REQUIRE_GPU` is set to anything other than `"0"`, re-reading the environment on every call so a change made through `os.environ` is observed immediately. `requireGPUOrFail()` is the counterpart to the `HELIOS_NO_GPU` veto: called where code would otherwise skip for want of a GPU, it turns that skip into a failure, so a CI runner whose whole purpose is exercising GPU code cannot report success after silently skipping every GPU test. It does not itself probe for hardware — reaching it is taken as proof the caller already found none — so it always raises when `HELIOS_REQUIRE_GPU` is set, and reports the contradictory `HELIOS_REQUIRE_GPU` + `HELIOS_NO_GPU` combination rather than letting one silently win. Both live in the unconditionally-compiled common wrapper, so they are available in any native build regardless of which plugins were selected.
- Added tests that reach the native `Context::setLocation()` re-validation by calling the ctypes wrapper directly. `Context.setLocation()` constructs a `Location` first, so its Python-side bounds check fires before anything reaches C++ — meaning the native re-validation, and its "leaves the location unchanged on error" contract, would otherwise have had no coverage at all and could have been deleted upstream without breaking a single PyHelios test.
- Added a `skip_or_fail_without_gpu()` helper to `tests/conftest.py` for PyHelios's own GPU test gating. It reports to pytest directly (`pytest.skip` normally, `pytest.fail` when `HELIOS_REQUIRE_GPU` is set) rather than raising a Helios error a test's own `try`/`except` could swallow, and needs no native library, so it works in mock mode. `skip_without_radiation_backend()` now routes through it, meaning an environment that cannot construct a ray-tracing backend at all can no longer pass the radiation suite by skipping all of it. Default behavior is unchanged: without `HELIOS_REQUIRE_GPU` set, tests skip exactly as before.
- Added a bulk float primitive-data getter to the C interface, `getPrimitiveDataFloatArray(context, uuids, count, label, out_count)`, which reads one float label across many primitives in a single native call and returns the values in the order the UUIDs were supplied. Reading N primitives previously meant N ctypes round-trips, which dominates the cost on canopy-sized scenes once the O(N²) validation below is out of the way: at 20,000 primitives a per-UUID loop takes 18.3 ms against 3.8 ms for the single bulk call. `Context.getPrimitiveDataArray()` routes its float path through it, as does `RadiationModel.getAbsorbedFlux()`. A missing label names the offending primitive and its index rather than reporting that one of N reads failed. There is deliberately **no** Python fallback for libraries predating the symbol: it raises `NotImplementedError` telling the caller to rebuild, so a slow path cannot be reached by accident.
- `Context.getAllPrimitiveInfo()` and `getPrimitivesInfoForObject()` no longer make native calls per primitive. Each was `N ×  getPrimitiveInfo()`, and that makes eight native calls (type, area, normal, vertices, color, texture file, texture UV, solid fraction) — 96 round-trips to describe 12 primitives. All eight fields have list-accepting getters backed by native `getBatch*` calls, so a new `Context._batchPrimitiveInfo()` fetches each field once for the whole list: 323 ms → 195 ms for 20,000 primitives (1.7×), output field-for-field identical. The remaining cost is Python object construction, not native calls — building ~5 `vec3` per primitive plus the dataclass — so it is bounded by the shape of `PrimitiveInfo` rather than by round-trips. New tests assert no per-primitive getter call is made and that the batched result matches the per-primitive one exactly, including the derived centroid and the optional texture/solid-fraction fields.
- The per-UUID existence check in `Context.getPrimitiveDataArray()` now runs only on the paths that still read one primitive at a time. The float path checks the first UUID (needed to determine the data type), then reads optimistically and falls back to the per-UUID scan only to name the primitive if the bulk read fails — so the error message is unchanged while the success path costs one native call instead of two per primitive.
- Fixed quadratic UUID validation on every entry point that accepts a UUID list. `_validate_uuid()` checks existence by calling `getAllUUIDs()` and scanning the returned list, and five call sites applied it one element at a time — so validating N UUIDs meant N native round-trips and N linear scans, O(N²) overall. `Context.getPrimitiveDataArray()` took **14,597 ms** for 20,000 primitives, almost all of it validation; hoisting the lookup brought that to **37 ms** (~390× faster), with validation itself down to 2.3 ms, and the bulk getter above takes it to **6.3 ms**. `writePLY()`, `writeOBJ()` (both branches) and `writePrimitiveData()` were affected identically whenever a `UUIDs` list was passed. A new `Context._validate_uuids()` fetches the UUID list once per call and tests set membership, and the five loops now call it. Per-element check order is unchanged — type first, then existence — so the error raised for any given list is the same one as before, and the lookup is lazy so a leading type error still preempts it. New tests pin the complexity by counting `getAllUUIDs()` calls rather than timing anything, and assert the error messages are unchanged.
- Corrected the claim that `Global.gpuRequiredByEnvironment()` observes an `os.environ` change immediately — **on Windows it never observes one at all.** `libhelios.dll` links the MSVC C runtime statically (`MSVC_RUNTIME_LIBRARY "MultiThreaded"`), so it holds a private copy of the environment snapshotted at DLL load, while `os.environ` writes go through Python's own runtime. `HELIOS_REQUIRE_GPU` (and `HELIOS_NO_GPU`) must therefore be set before the interpreter starts on Windows; setting it from Python has no effect on the native function. The `conftest.py` helper `skip_or_fail_without_gpu()` reads the environment from Python and so is unaffected. The tests for these bindings were themselves relying on `monkeypatch.setenv` and would have failed on Windows for that reason, hiding a genuine binding error behind an environment quirk; they now set the variable in a child process's environment, which exercises the bindings identically on every platform and matches what users must actually do. The one case a child process cannot express — that the native function re-reads the environment rather than latching its first answer, the property distinguishing it from the deliberately-cached `gpuBackendsDisabledByEnvironment()` — keeps its in-process flip and is skipped on Windows.

## Radiation
- Fixed camera pixel values reading roughly double the correct radiance. `runBand()` uploaded the host camera-scatter accumulator — which already holds each primitive's emitted flux σεT⁴ — into the device camera-scatter buffer, but that buffer is a write-only `atomicFloatAdd` target that nothing reads back during a launch. The download afterwards therefore returned base + new, and `runBand()` added it on top of the base the host already held, counting the emission twice. What the cameras actually read is `radiation_out`, uploaded separately, so nothing depended on the camera-scatter buffer holding the base; it is now zeroed (which also allocates it) instead of uploaded. On OptiX 8 the first render of an emission-only scene was accidentally correct — with no sources the buffers are never allocated, making the upload a silent no-op — so only the second and later renders of a camera doubled, and that same accident dropped the diffuse camera-scatter contribution from the first render. On OptiX 6.5 the buffers are allocated eagerly so every render doubled, compounded by a second defect: `radiation_in_camera_RTbuffer` is zeroed only when the camera ID or launch band count changes and nothing ever reset that latch, so a repeat render of the same camera traced on top of the previous image — combined, ~2× on the first `runBand()` growing linearly after (~2×, ~4×, ~6×). The Vulkan compute backend was never affected. Present since helios-core v1.3.64. Surfaced as `test_update_camera_parameters_honors_exposure` reading 541.7 against an expected 270.9 on the GPU CI runner — it was the only PyHelios test that rendered the same camera twice. The new `test_repeated_run_band_is_idempotent` renders an isolated blackbody patch three times with nothing changed in between and checks **every** run against the analytic σT⁴/π ≈ 270.9 W/m²/sr rather than against run 1, so a backend that doubled on every run cannot pass by being consistently wrong; manual exposure is used so the comparison is against raw radiance with no auto-exposure gain in between, and the property is asserted directly rather than through `updateCameraParameters()`, which is not involved.
- Fixed `test_writeNormCameraImage` writing an image from a camera it never rendered, in a Context holding no geometry at all. The unrendered-camera preflight added in v0.1.26 refuses exactly that, so the test failed on any GPU runner. It now adds a patch and calls `updateGeometry()` and `runBand()` before the write.
- Added `RadiationModel.getAbsorbedFlux(band)`, which returns a **single band's** absorbed flux density (W/m², direct + diffuse + scattered) keyed by UUID. `runBand()` already stores this as `radiation_flux_<band>` primitive data; this reads it back, so element `i` always belongs to `uuids[i]`. Accepts a list of bands (returning a dict keyed by band label) and an optional `uuids` argument to select and order the primitives queried. Retrieval is linear in the primitive count, pinned by a test that counts `getAllUUIDs()` calls rather than timing anything. Reported as GitHub issue #10.
- Documented two traps in `getTotalAbsorbedFlux()` that made the previous per-primitive examples wrong, and reworked those examples onto `getAbsorbedFlux()`. First, **its ordering is not `context.getAllUUIDs()`**: the values follow the radiation model's internal primitive ordering (built during `updateGeometry()`, grouped by parent object), while `getAllUUIDs()` iterates a `std::unordered_map` and returns a hash order — two patches come back as `[1, 0]`. Pairing the two by index, as the documentation showed, silently attributed each primitive's flux to a different primitive. Second, **it sums over every band registered in the model**, so a PAR/NIR/SW setup gets PAR + NIR + SW per primitive, which double-counts because SW already spans the other two. Neither applies to `getAbsorbedFlux()`. No behavior changed in `getTotalAbsorbedFlux()` itself.
- Documented that `getDiffuseFlux(band)` reports the band's *configured* diffuse source flux — a scalar input — rather than per-primitive absorbed diffuse radiation, which it is easily mistaken for.
- Reworked the `plugin_radiation.md` examples off two per-primitive habits they were teaching. `getPrimitiveArea()` and `setPrimitiveDataFloat()` both accept a UUID list and cost one native call, but the examples called them per primitive inside loops and generator expressions (3× slower at 20,000 primitives). The area-weighted totals now also accumulate with `sum(dtype=np.float64)`: areas come back as `float32`, and a plain `sum()` over them accumulates in `float32` and drifts — visibly so on canopy-sized scenes (4.999959783861414 correct vs 5.000024318695068 naive over 2,000 primitives). Per-element values were never affected, only the accumulation.
- Fixed two lines in the growth-simulation example in `plugin_radiation.md` that could never have run: `context.getAllUUIDs("patch")` (the method takes no arguments) and subscripting its scalar return with `context.getPrimitiveData(patch_id, "age")[0]` (a `float` is not subscriptable). Both now use the working forms.
- Added `RadiationModel.gpuBackendsDisabledByEnvironment()`, wrapping the new `helios::gpuBackendsDisabledByEnvironment()`. It reports whether `HELIOS_NO_GPU` is set to anything other than `"0"`, which distinguishes an intentional environment veto from genuinely absent hardware — previously the two were indistinguishable from Python, since both simply made `probeAnyGPUBackend()` return False. The veto makes a GPU-equipped machine behave exactly like one with no compatible hardware; requesting a backend by name bypasses it. The environment is read once and cached for the process lifetime, so changing `HELIOS_NO_GPU` after the first call has no effect.
- **Behavior change inherited from helios-core 1.3.79:** `updateGeometry()` is no longer required before `runBand()`. `runBand()` now builds the geometry itself before tracing and rebuilds it whenever primitives have been added to or deleted from the Context since the last build. `plugin_radiation.md` previously stated this was "REQUIRED before `runBand()` — without it the ray trace sees no geometry and every result is 0", which is now false; that and the four-step "correct order" block have been corrected. Calling `updateGeometry()` explicitly remains supported and is still useful for controlling when the cost of the build is paid.
- **The two `updateGeometry()` overloads are no longer interchangeable.** A subset passed to `updateGeometry(uuids)` is never rebuilt automatically, because an automatic rebuild would discard the subset the caller selected — so after modifying Context geometry you must call `updateGeometry(uuids)` again yourself. Calling `updateGeometry()` with no argument clears the subset and returns the model to tracking the full Context. This was previously documented as a single "update all vs. update some" knob with no mention of the differing rebuild semantics. PyHelios now tracks subset state and `calculateGtheta()` refuses to auto-build over a subset, raising instead of silently widening the model back to the full Context — the auto-update path would otherwise have done exactly that, since `updateGeometry()` clears the native subset latch. `runBand()` also now records that geometry is loaded, so `calculateGtheta()` no longer emits a spurious "called before `updateGeometry()`" warning and a redundant full rebuild after a successful `runBand()`.
- **Behavior change inherited from helios-core 1.3.79:** `writeCameraImage()` and `writeNormCameraImage()` signal a failed write by returning an **empty filename** rather than raising, and set no error code. PyHelios converts an empty return into a `RadiationModelError` naming the camera, the bands, and the output path. Without this, a failed write logged `Camera image written to: ` and returned `""` to the caller — reporting success for a file that was never created, which the fail-fast policy forbids. The pre-existing unrendered-camera preflight is therefore now load-bearing rather than a message-improver over an upstream exception, and its docstring says so: removing it on the grounds that 1.3.79 "fixed it upstream" would convert a loud error back into a silent no-op. The remaining native failure mode the preflight cannot see is an unwritable or nonexistent `image_path`, which the new check covers.
- **Behavior change inherited from helios-core 1.3.79:** `updateCameraParameters()` **discards the camera's rendered image data when the resolution changes.** The per-pixel buffers are sized to the resolution the camera was rendered at, so they are cleared rather than reinterpreted at the new size, and the camera must be re-rendered with `runBand()` before its image can be written again. Changing any other parameter leaves image data intact. This was undocumented at every layer, and the method's own docstring example changed the resolution to 1920x1080 — exactly the case that triggers the discard — without mentioning that a re-render was then required. Documented in the Python API, the ctypes wrapper, the C header, and `plugin_radiation.md`, with a new test asserting that a same-resolution update preserves pixel data while a resolution change invalidates it and a fresh `runBand()` restores it at the new size.
- Documented that `probeAnyGPUBackend()` probes at most **once per process** and caches the result (helios-core 1.3.79), so repeated calls are cheap and never re-enter the GPU driver, but a driver that becomes usable after the first probe is not picked up until the process restarts. Also documented that it returns False when `HELIOS_NO_GPU` is set regardless of the hardware present, and that it is the PyHelios equivalent of the native `RadiationModel::isGPUBackendAvailable()` — which 1.3.79 reduced to a pure delegate to the same probe, so no separate binding is warranted.
- Corrected the `updateCameraParameters()` C header, which documented its `camera_properties` argument as "9 floats" while every layer passes and reads 10 (resolution x, resolution y, focal_plane_distance, lens_diameter, HFOV, FOV_aspect_ratio, lens_focal_length, sensor_width_mm, shutter_speed, camera_zoom). The count is now correct and the fields are named. A documentation error only — the code was always consistent at 10.

## Plant Architecture
- Added `getPlantLeafObjectIDs(plantID)` and `getPlantLeafBases(plantID)`, wrapping native getters that had no PyHelios binding. The first returns the object ID of every leaf on a plant (a subset of `getAllPlantObjectIDs()`, so usable with any Context object query); the second returns each leaf's attachment base position — where it joins its petiole, not the leaf centroid — as a list of `vec3`. **The two results must not be paired positionally**: they are built by independent traversals of the shoot tree, so element *i* of one is not guaranteed to describe the same leaf as element *i* of the other. helios-core 1.3.79 added a protected `getPlantLeafObjectIDsAndBases()` that gathers both in a single traversal for exactly this reason, but it is not public and so cannot be wrapped; the caveat is documented on both methods and in `plugin_plantarchitecture.md`.
- Added the four remaining organ-level object ID getters — `getPlantFruitObjectIDs(plantID)`, `getPlantPetioleObjectIDs(plantID)`, `getPlantPeduncleObjectIDs(plantID)` and `getPlantFlowerObjectIDs(plantID)` — completing the native family alongside the existing `getPlantLeafObjectIDs()`. Each returns object IDs that are a subset of `getAllPlantObjectIDs()`, and the five sets are mutually disjoint, so they partition a plant by organ type and work with any Context object query. **An empty list is a normal result, not a failure**: the reproductive organs exist only once a plant reaches the corresponding growth stage, so a plant built at a young age returns `[]` for them, and flowers additionally disappear as they set fruit — maize at age 40 reports 10 fruit and 0 flowers. Callers must not treat an empty result as an error. Reported as GitHub issue #6, which named `getPlantLeafObjectIDs()` and `getPlantFruitObjectIDs()` as the documented C++ organ-level queries missing from the Python bindings.
- The five organ getters share one ctypes body (`_getPlantOrganObjectIDs()`), differing only in the native symbol they call, so their availability guard, plant ID validation and buffer unpacking cannot drift apart. Because they are otherwise identical, a copy-paste leaving the wrong symbol in place would be invisible to a per-getter test — the new `test_organ_object_ids_are_mutually_disjoint` compares all five against each other to catch exactly that, and asserts the leaf/petiole/fruit sets are non-empty first so the comparisons cannot pass vacuously against two empty sets. Verified by mis-wiring the petiole getter to the leaf symbol and confirming the test fails.
- `Shoot::internode_tube_objID`'s sentinel value for "no internode tube object exists" is now the named constant `Shoot::no_internode_tube_objID` (4294967294) in helios-core 1.3.79, and is reset on deletion so a freed object ID is not handed back to callers. No PyHelios change is required: `Shoot` is not exposed and no wrapped API returns an internode tube object ID, so the sentinel cannot reach Python. Noted here because any future wrapper that does return one must translate it (ideally to `None`) rather than pass it through as a valid object ID.

## Build System
- Fixed `build_helios --clean` reporting `Build directory exists, skipping cleanup`, which read as though the requested clean had silently done nothing. The clean was in fact performed: `clean_build_artifacts()` removes the build directory, but generating `plugin_config.cmake` recreates it before `setup_build_directory()` runs, and that function inferred "a clean was skipped" from mere directory existence. It now tracks whether a clean actually ran and reports `Build directory cleaned, rebuilding from scratch`, or `Reusing existing build directory (pass --clean to wipe it)` when none was requested. Messaging only — no change to what is removed. This matters because CLAUDE.md requires a full clean rebuild before declaring any native-interface change verified, and the old message gave positive evidence that the requirement had not been met.

# [v0.1.26] 2026-07-28

- Updated helios-core to v1.3.78

## Core
- Fixed use-after-free crashes when a plugin model outlives its Context. Every plugin model (`RadiationModel`, `EnergyBalanceModel`, `PhotosynthesisModel`, `StomatalConductanceModel`, `BoundaryLayerConductanceModel`, `LeafOptics`, `SolarPosition`, `PlantArchitecture`, `WeberPennTree`, `Visualizer`, and `LiDARCloud`'s collision detection) passes the raw native `Context*` to a C++ constructor that stores it for the model's lifetime. Destroying the Context first — by leaving its `with` block, or by letting a temporary Context (e.g. `visualizer.buildContextGeometry(make_scene())`) be garbage collected — freed that memory while the model still held the pointer, so the next call segfaulted the interpreter. Models now retain a Python reference to the owning Context and check liveness before every native call, raising an actionable `RuntimeError` instead of crashing. `LiDARCloud` additionally rejects `enableCollisionDetection()` with a second, different Context, which the native side silently ignored (it keeps whichever Context it was first given).
- Vector and color validators now check the concrete type rather than relying on attribute presence. A `vec4` satisfied a `vec3` attribute check and reached C++ as a wrong-length buffer (`to_list()` returns 4 elements), and an `RGBAcolor` satisfied an `RGBcolor` check with its alpha channel silently discarded. Both now raise `ValidationError`.
- `Context.getPrimitiveInfo()` no longer swallows every exception from the texture and solid-fraction getters. Only `NotImplementedError` (the getter absent from an older library build) leaves those fields as `None`; genuine native errors propagate, and each getter is attempted independently so one failure cannot suppress the others.
- **Behavior change inherited from helios-core 1.3.78:** `Context.rotateObject(objID, angle, "z")` now rotates in the opposite direction than it did previously. The native `CompoundObject::rotate()` "z" string-axis branch alone negated the rotation angle, disagreeing with `rotatePrimitive()` and with the `vec3`-axis `rotateObject()` overload; the negation is removed so all three rotation paths share one handedness. PyHelios passes the angle through unchanged at every layer, so this lands directly in the Python API. Any code that compensated for the old flipped azimuth by negating its angle is now rotating the wrong way and must drop the compensation.
- Added coverage for `getObjectBoundingBox()` returning a degenerate box for a single-primitive object. The native implementation seeds the box from the first primitive's first vertex and then `continue`s to the next primitive, so the remaining vertices of that primitive are never compared against the seed. An object made of one primitive — a `1x1` tile, for example — therefore reports `min == max` equal to its first vertex, and any object list whose *first* object holds a unique extreme loses that extreme. `getObjectBoundingBox([])` likewise returns a plausible-looking `(0,0,0)` to `(0,0,0)` box rather than failing, because the Python wrapper zero-initializes its output buffers; once fixed, a request covering no primitives raises instead. **The fix belongs to the Helios repository, not to PyHelios** (PyHelios must never patch the vendored `helios-core` submodule); it is applied there in `core/src/Context.cpp` with three accompanying core self-tests, and lands in PyHelios when the submodule pointer advances past v1.3.78. The new PyHelios tests assert the fixed behavior and are marked `xfail` until then. The pre-existing bounding-box tests — in both repos — passed only because they used a box object, whose six faces cover each other's extremes, masking the skipped face.
- Added test coverage for `rotatePrimitive()` and `rotateObject()`, which previously had none across their 14 wrapped entry points — the reason the z-axis handedness change above would have passed the suite unnoticed. The new tests pin the rotation convention (a +90° z-rotation maps (x,y) → (y,−x)) and assert that the string-axis, `vec3`-axis, primitive, and object paths all agree, so a future divergence in any one of them fails loudly. Verified by re-introducing the old negation and confirming only the `z` case goes red.
- Corrected the documented meaning of `about_origin=True` on `rotateObject()` and `scaleObject()`. Both docstrings claimed the operation was about the **global** origin (0,0,0); the native `rotateObjectAboutOrigin()`/`scaleObjectAboutOrigin()` actually use the object's own stored `object_origin`, so an object built away from the world origin spins or scales in place rather than orbiting (0,0,0). Only the documentation was wrong — no behavior changed. To rotate about a specific point, pass it as `origin`.
- Two latent bugs reachable from the PyHelios API are fixed upstream with no PyHelios change: multi-ring colored `addDisk()`/`addDiskObject()` (`ndivs=int2(nr, ntheta)` with `ntheta >= 2`) no longer leaves the first triangle of each outer ring stranded at the world origin, and `getDomainBoundingBox(uuids=[...])` no longer returns an under-sized upper bound when the same vertex also set a new lower bound on that axis.
- Fixed `Context.__del__` printing a spurious traceback at interpreter exit. A `Context` still alive when the interpreter shuts down is finalized after module globals and the import machinery have been torn down, so `context_wrapper.destroyContext` could already be gone. The destructor called it unguarded and then ran `import warnings` inside its `except` handler — but importing is no longer possible at that point, so the handler itself raised and CPython printed `Exception ignored in: <function Context.__del__>` with a traceback pointing at the *import* line, hiding the original error. `warnings` is now imported at module scope and the handler cannot raise. This was cosmetic teardown noise rather than a leak (the OS reclaims the allocation at process exit either way), but it produced an alarming and misleading traceback. Reported as GitHub issue #4.

## Radiation
- Fixed `writeCameraImage()` reporting `invalid map<K, T> key` for an unrendered camera. Camera pixel data is populated only by `runBand()`, and only for the bands passed to that call and for cameras that already existed when it ran. Writing an image for a camera/band outside that set reached `std::map::at` in the native library and surfaced as a bare STL message with no indication of the cause. `writeCameraImage()` and `writeNormCameraImage()` now check the precondition first and raise a `RadiationModelError` naming the camera, the band, and the missing `runBand()` call. The underlying library guard lands in helios-core v1.3.79, but as an empty-string return rather than an exception (see v0.1.27), so this check remains necessary there too, not merely useful for earlier cores. Reported as GitHub issue #4.
- Documented the camera rendering order that this implies (add camera → `updateGeometry()` → `runBand()` → write) and corrected two examples in `plugin_radiation.md` that would fail if copied: the time-series capture loop never called `runBand()`, and the complete-pipeline example wrote images from two cameras it never created.
- Fixed `addSunSphereRadiationSource()` placing the sun in the wrong position. The Python API documents `zenith`/`azimuth` in degrees, but the C interface passed them unconverted into `SphericalCoord(radius, elevation_radians, azimuth_radians)` — wrong units *and* wrong angle convention. An overhead sun (`zenith=0`) yielded 0 W/m² absorbed instead of the source flux. Degrees are now converted to radians and zenith to elevation; absorbed flux follows the cosine law.
- Corrected the documented units of the `wavelength_min`/`wavelength_max` arguments to `addRadiationBand()` and `copyRadiationBand()`: nanometers, not micrometers (the values were always passed through unscaled, so no behavior changed).
- Documented that `getTotalAbsorbedFlux()` returns flux **density** in W/m² per primitive, not power in watts — so `sum()` over the result is not physically meaningful; weight by `getPrimitiveArea()` to obtain watts.
- Documented the new `emission_enabled_<band>` global data that helios-core 1.3.78's `runBand()` writes for every band (`uint`, 1/0). It records which band governs longwave emission, which the energy balance model reads to select the emitting band's emissivity. It needs no new wrapper — the existing `Context.getGlobalData()` uint path returns it.

## Energy Balance
- Documented the `emissivity_[*]` input primitive data, which was missing from the PyHelios input-data table entirely. helios-core 1.3.78 also defined which emissivity is used when the energy balance runs over multiple bands: the emissivity of the single band for which emission is enabled, falling back to the first emission-enabled band (with a warning) if several emit, and to the first band that defines an emissivity when no emission information is available — the case a script hits when it sets radiation fluxes manually without running the `RadiationModel`.

## LiDAR
- Added terrain-following voxel grids mirroring helios-core 1.3.78: `addGrid()` accepts an optional `column_z_offsets` argument that shifts each vertical column of voxels in z by a per-column amount, so a grid can track an external terrain surface such as a DEM. The offsets are row-major as `[j*ndiv[0] + i]`, one value per (x,y) column, and are validated to have length `ndiv[0]*ndiv[1]`. Omitting the argument (or passing all zeros) builds the axis-regular grid exactly as before.
- Added `getCellRotation()`, which reports a grid cell's azimuthal rotation about the z-axis in **degrees**. This getter was previously unwrapped in PyHelios; helios-core 1.3.78 also changed its native units from radians to degrees, so it now matches the units expected by `addGrid()`.
- `getCellCenter()` now returns the **true world-space center** of a grid cell. For a grid built with a non-zero `rotation`, the native library previously returned the raw un-rotated lattice center, which did not lie in the same frame as the hit points, scan origins, or grid bounding box; it is now rotated about the grid anchor to match. Un-rotated grids are unaffected. Code that consumed `getCellCenter()` for a rotated grid and compensated for the missing rotation must drop that compensation.
- Corrected the documented units of the `addGrid()` `rotation` argument: **degrees**, not radians. The native `addGrid()` converts degrees internally, so a caller who followed the previous documentation and passed radians got a grid rotated by roughly 1/57th of the intended angle. No behavior changed — the value was always passed through unscaled — but the documentation was wrong. Note that `addGridCell()` genuinely does take radians (it stores the angle directly), so the two entry points differ; this asymmetry is inherited from the native API and is now documented on both methods.

## Plant Architecture
- `getPlantAge()`, `getPlantHeight()`, and `sumPlantLeafArea()` now raise on failure instead of returning `-1.0`, which was indistinguishable from a real measurement.

## Solar Position
- Fixed SolarPosition's SSolar-GOA spectral tables (`wehrli.dat`, `abscoef.dat`) being omitted from wheels, which made `calculateSpectralIrradiance()` fail on installed packages. The assets are now packaged, with the source path `assets/ssolar_goa` flattened to the `plugins/solarposition/ssolar_goa` location the C++ runtime opens.

# [v0.1.25] 2026-06-25

- Updated helios-core to v1.3.77

## Context
- `setTileObjectSubdivisionByAreaRatio()` now validates that `area_ratio >= 1` (raising `ValueError` otherwise) and its documentation is corrected: `area_ratio` is the ratio of the whole tile's area to an individual sub-patch's area (i.e. the approximate sub-patch count), not the sub-patch-to-tile fraction.

## LiDAR
- Added rotating-Risley-prism (Livox-style rosette) scans mirroring helios-core 1.3.77: `addScanRisley()` registers a non-repetitive rosette scan from a stack of rotating wedge prisms (the new `RisleyPrism` type — `wedge_angle`, `refractive_index`, `rotor_rate`, `phase`), a refractive index of air, a pulse repetition rate, and a 6-DOF trajectory (quaternion or Euler). The per-pulse beam direction is computed by full Snell's-law refraction through the prisms; the scan is stored as a single-row table with `ScanMode.RISLEY_PRISM` / `ScanPattern.RISLEY_PRISM` (new enum values). Query it with `getScanRisleyPrisms()` and `getScanRisleyRefractiveIndexAir()`.
- Added GPU-capability introspection: `isGPUAvailable()` (compiled with CUDA, a device present, and `HELIOS_NO_GPU` unset) and `isGPUAccelerationEnabled()` (whether GPU acceleration is currently toggled on).
- Added per-scan progress reporting for `syntheticScan()`: `setSyntheticScanProgressPointer(ctypes.c_int)` writes the 0-based index of the scan currently being ray-traced (set to `getScanCount()` when finished), and `setProgressCallback(fn)` invokes a Python callback with `(progress_fraction, message)` during the scan.
- Added `setSyntheticScanMemoryBudget(bytes)` to cap the transient ray-tracing scratch buffers `syntheticScan()` allocates when fanning each pulse into sub-rays, so a high-resolution scan is traced in chunks sized to the budget instead of one OOM-prone batch, plus `getSyntheticScanMemoryBudget()` to read it back (0 = automatic, path-dependent: 8 GiB on a GPU build, 4 GiB otherwise). The budget bounds only the live trace buffers, not the output cloud.
- Added `getHitDataColumnIndex(label)` to resolve a hit-data label to its internal column slot (−1 if never set), for repeated bulk access without re-resolving the label by string.
- The synthetic-scan return detection threshold now defaults to a realistic ~5% noise floor (helios-core 1.3.77), pairing with the recommended ~40 rays/pulse to suppress single-sub-ray phantom returns; set it per scan with `setScanDetectionThreshold()` (0 disables suppression, reproducing the previous "report every return" behavior).

## Plant Architecture
- Added `optionalOutputObjectData(labels)` to enable additional per-object output fields to be written onto the Context's compound objects after building (e.g. `age`, `rank`, `plantID`, `plant_height`, `phenology_stage`, `leafID`, `fruitID`, `carbohydrate_concentration`, or `"all"`); accepts a single label or a list.
- Consolidated the random-parameter helpers onto the typed model: `RandomParameter` (now an alias for `RandomParameterFloat`) and `RandomParameterInt` are the typed classes from `pyhelios.plant_architecture_params` and now return `RandomParameterFloat`/`RandomParameterInt` objects (round-trippable via `to_dict()`) rather than the previous plain dicts, with their factory methods (`constant`/`uniform`/`normal`/`weibull` and `constant`/`uniform`/`discrete`) now validating their arguments. `defineShootType()` accepts these objects embedded directly in a raw parameter dict.

# [v0.1.24] 2026-06-21

- Updated helios-core to v1.3.76

## LiDAR
- Added physical-parameter spinning and moving-platform raster scans mirroring helios-core 1.3.76: `addScanSpinning()` registers a continuously-rotating multibeam sensor (Velodyne/Ouster/Hesai) from per-channel **elevation** angles, an azimuth resolution, a pulse repetition rate (PRF), and a 6-DOF trajectory — deriving the azimuth grid, rotation rate, and revolution count internally — and `addScanMovingRaster()` sweeps a fixed angular fan along a quaternion trajectory. Both set a self-describing acquisition mode.
- **Removed `addScanMultibeam()` (breaking change).** In helios-core 1.3.76 a spinning scan must be created through the physical-parameter path; the legacy grid constructor that `addScanMultibeam()` wrapped produces a non-self-describing `STATIC_RASTER`-mode scan that no longer round-trips through XML as a spinning scan. Use `addScanSpinning()` instead (pass per-channel **elevation** angles, an `azimuth_step`, a `pulse_rate_hz`, and a trajectory in place of zenith angles, `Nphi`, and `phi_range`).
- Added scan acquisition-mode introspection: `getScanMode()` (new `ScanMode` enum: `STATIC_RASTER`/`MOVING_RASTER`/`SPINNING`), `getScanStepsPerRev()`, `getScanRotationRate()`, and `getScanRevolutions()`.
- Added analytic-waveform N-return configuration: `setScanReturnMode()`/`getScanReturnMode()` (new `ReturnMode` enum: `MULTI`/`SINGLE`), `setScanSingleReturnSelection()`/`getScanSingleReturnSelection()` (new `SingleReturnSelection` enum: `STRONGEST`/`FIRST`/`LAST`/`STRONGEST_PLUS_LAST`), `setScanMaxReturns()`/`getScanMaxReturns()`, `setScanPulseWidth()`/`getScanPulseWidth()`, `setScanDetectionThreshold()`/`getScanDetectionThreshold()`, and a `return_mode` argument on `syntheticScan()` that overrides the stored mode for one call. The new `echo_width` per-hit data field (return range spread) is now available.
- Added the columnar fast-path bulk reads `getHitDataColumn(label)` / `getHitDataColumnArray(label)`, which use the native cache-linear column storage and return full float64 precision (with an `absent_value` placeholder), versus the float32 of `getHitDataAll`/`getHitDataArray`.
- Added `setExternalTriangulation(vertices, scan_ids)` to drive leaf-area inversion from an externally-supplied mesh (a re-used Helios triangulation or a per-scan open3d Ball-Pivot mesh) instead of the internal Delaunay triangulation, accepting the `(T,9)`/`(T,3,3)`/flat layouts `getTriangleVerticesAll()` exports plus a per-triangle source scan ID (required for the G(theta) ray direction); `calculateLeafArea()` then runs unchanged.
- `syntheticScan()` gained a `cancel_flag` argument (a caller-owned `ctypes.c_int`) that aborts a long scan between pulses when set non-zero from another thread, returning whatever was scanned so far.

## Plant Architecture
- Added a typed, discoverable parameter model (`pyhelios.plant_architecture_params`) mirroring the nested C++ `ShootParameters`/`PhytomerParameters`/`LeafPrototype` structures (plus flat `CarbohydrateParameters`/`NitrogenParameters`), with `RandomParameterFloat`/`RandomParameterInt` distribution specs and `from_dict()`/`to_dict()` round-tripping to the plain-dict JSON transport. `getCurrentShootParameters()` gained a `return_typed` keyword to return a `ShootParameters` object, and `defineShootType()` now accepts either a nested dict or a `ShootParameters`. `getCurrentShootParameters()` now also surfaces the full `phytomer_parameters` sub-structure (internode/petiole/leaf/peduncle/inflorescence and the leaf prototype).
- Added carbohydrate- and nitrogen-model parameter access: `getDefaultCarbohydrateParameters()`/`setPlantCarbohydrateParameters()` and `getDefaultNitrogenParameters()`/`setPlantNitrogenParameters()`. The native API has no per-plant getter for these, so the get methods return the C++ default-constructed template (flat dict or typed object via `return_typed`) to modify and apply to a plant instance.
- `setPlantPhenologicalThresholds()` gained an `is_evergreen` keyword (default `False`) that retains leaves through dormancy instead of shedding them at senescence, matching the helios-core 1.3.76 signature.
- Added `setCancelFlag(cancel_flag)` to register a caller-owned `ctypes.c_int` that, when set non-zero from another thread, stops the canopy-build and `advanceTime()` growth loops between plants/timesteps (returning whatever was built so far) — so a long generation can be aborted mid-build.

# [v0.1.23] 2026-06-16

- Updated helios-core to v1.3.75

## Radiation
- Camera exposure mode is now plumbed through to the native camera: `addRadiationCamera()` and `updateCameraParameters()` read the `exposure` field (`"auto"`/`"manual"`/`"ISOXXX"`) from `CameraProperties` and pass it to helios-core, rather than always forcing `"auto"`.
- Added per-pixel data label map export: `writePrimitiveDataLabelMap()` and `writeObjectDataLabelMap()` write a camera's per-pixel primitive/object data values (float/double/uint/int) to a row-major ASCII text file (background pixels get a configurable `padvalue`, default NaN), plus `getPrimitiveDataLabelMap()`/`getObjectDataLabelMap()` convenience wrappers that return the map directly as a 2D `(height, width)` NumPy array (written to a temp file and loaded, no file left on disk).
- `calculateGtheta()` now calls `updateGeometry()` automatically (with a warning) if the scene geometry hasn't been pushed to the radiation model yet, and raises an explicit `RuntimeError` when the G-function is undefined (no geometry / zero leaf area) instead of silently returning NaN.

## LiDAR
- Added bulk NumPy exports that pull a whole hit cloud across a single FFI call instead of per-hit getters (which dominated synthetic-scan extraction time for million-point clouds): `getHitsXYZRGBArrays()` (returns `(N,3)` float32 coordinates and colors), `getHitDataArray(label)` (`(N,)` float32, NaN where the label is absent), `getHitScanIDArray()` (`(N,)` int32), and `getHitMissArray()` (`(N,)` int32, 1 = miss).
- Added moving-platform (mobile/airborne) raster scans: `addScanMoving()` registers a scan driven by a timestamped 6-DOF pose trajectory (per-sample position plus orientation as quaternions or roll/pitch/yaw Euler angles), a sensor lever arm and boresight misalignment, and a pulse rate. The synthetic-scan generator emits a per-pulse origin and direction interpolated along the trajectory; every hit/miss records its own origin, timestamp, and firing index.
- Added `getHitOrigin(index)` returning the per-pulse beam-emission origin of a hit (the moving-platform origin, or the static scan origin as a fallback).
- Added a global scanner azimuth (heading) offset for synthetic scans: `addScan()`/`addScanMultibeam()` gained a `scan_azimuth_offset` keyword (radians; default 0 = no offset), queryable via `getScanAzimuthOffset()`. It applies a right-hand rotation about the world +z axis on top of the azimuth sweep.
- `calculateLeafArea()` gained an optional `Gtheta` argument: when supplied (with `min_voxel_hits` and `element_width`), leaf area is computed via a triangulation-free, beam-origin-aware inversion using the caller-supplied G(theta). This is the supported leaf-area path for moving-platform scans, whose pulses cannot be triangulated.

# [v0.1.22] 2026-06-10

- Updated helios-core to v1.3.74

## Context
- `setPrimitiveData*()`/`setObjectData*()` now accept a *list* of values (one per UUID/objID) to assign a distinct value to each element in a single bulk call, complementing the existing scalar-broadcast behavior (a scalar still applies the same value to every ID). Covers all 11 data types (`int`, `uint`, `float`, `double`, `string`, `vec2`, `vec3`, `vec4`, `int2`, `int3`, `int4`).
- `overridePrimitiveTextureColor()` and `usePrimitiveTextureColor()` now accept a list of UUIDs, applying the override/restore to all of them in one bulk call (previously single-UUID only).
- `incrementPrimitiveData()` gained an optional `data_type` keyword (`'int'`/`'uint'`/`'float'`/`'double'`) to target a specific field type, and now supports unsigned-int and double fields in addition to the existing int/float overloads.

## LiDAR
- Added `LiDARCloud.addHitPointsWithData()` for bulk in-memory hit ingestion carrying a per-hit data map: like `addHitPoints()` but populates each hit's named-scalar data map (the in-memory equivalent of what the ASCII loader does for non-standard columns), so values like `timestamp`/`target_index`/`target_count` land in the map for multi-return grouping. Uses the full `SphericalCoord` (radius retained for Beer's-law path length).
- Added `LiDARCloud.getTriangleVerticesAll()` to bulk-export every triangulated triangle's three vertices (and source scan ID) in a single call as flat numpy arrays, reading directly off the LiDARcloud and bypassing the Context round-trip and per-triangle vertex loop.
- Added `LiDARCloud.getTriangulationStats()` returning the filter diagnostics from the most recent `triangulateHitPoints()` call as a dict (`candidates`, `dropped_lmax`, `dropped_aspect`, `dropped_degenerate`); each dropped triangle is attributed to one primary reason so `candidates == getTriangleCount() + dropped_lmax + dropped_aspect + dropped_degenerate`, distinguishing a data-limited mesh (few candidates) from a filter-limited one (many candidates dropped by Lmax/aspect).
- **Leaf-area inversion now requires misses (behavior change from helios-core 1.3.74).** `calculateLeafArea()` fails fast with an explicit error if the point cloud contains no misses (fired pulses that returned nothing), rather than silently producing biased leaf area density. `LiDARCloud.syntheticScan()` now records misses by default for **discrete-return** scans as well as full-waveform (the discrete path is routed through a new miss-aware native overload honoring `scan_grid_only`/`record_misses`); import workflows can synthesize misses with `gapfillMisses()`. Added `hasMisses()`, `isHitMiss(index)`, and the static `getMissDistance()` (the `LIDAR_MISS_DISTANCE` constant) to inspect misses.
- Added a global scanner-tilt option for synthetic scans: `addScan()` gained `scan_tilt_roll`/`scan_tilt_pitch` keyword arguments (radians; default 0 = level), queryable via `getScanTiltRoll()`/`getScanTiltPitch()`. Models the residual tilt of the scanner spin axis away from plumb.
- Added a spinning multibeam scan pattern (e.g. Velodyne/Ouster/Hesai): `addScanMultibeam()` registers a rotating multi-channel scan from a list of per-channel zenith angles, and `getScanPattern()` (returning the new `ScanPattern` enum: `RASTER`/`SPINNING_MULTIBEAM`) and `getScanBeamZenithAngles()` query the pattern.
- Added per-voxel leaf-area sampling uncertainty (Pimont et al. 2018): `calculateLeafArea()` gained an optional `element_width` argument that, alongside the leaf-area estimate, computes the sampling variance, exposed through `getCellLADVariance()`, `getCellBeamCount()`, `getCellRelativeDensityIndex()`, `getCellMeanPathLength()`, single-voxel `getCellLeafAreaConfidenceInterval()`, group-scale `getGroupLADConfidenceInterval()` (recommended), and the `exportLeafAreaUncertainty()` file export.
- `exportPointCloud()` gained a `write_header` argument (default True): exports now prepend a `#`-prefixed column-name header line (CloudCompare convention) that round-trips through `loadXML()`.

## Plant Architecture
- Added read-only shoot-topology inspection mirroring helios-core 1.3.74's `getAllShootIDs()`/`getPlantShoot()`: `PlantArchitecture.getAllShootIDs()` returns the contiguous 0-based shoot IDs for a plant (shoot 0 is the base stem), `getShoot()` returns a shoot's topology dict (`rank`, `parent_shoot_id` (-1 for the base stem), `parent_node_index`, `node_count`), `getShootChildIDs()` returns its child shoot IDs, and `getShootInternodeVertices()`/`getShootInternodeRadii()` return its woody internode polyline geometry.

# [v0.1.21] 2026-06-07

- Updated helios-core to v1.3.73

## Context
- Added `clearAllPrimitiveData(label)` and `clearAllObjectData(label)` to remove a named data field from *every* primitive/compound object in the Context (including hidden ones) and release the registered data type for that label, complementing the existing per-UUID/per-objID `clearPrimitiveData()`/`clearObjectData()`.
- Added `deleteTimeseriesDataPoint(date, time, label=None)` to delete a single timeseries data point at a given date/time — for one variable when `label` is given, or across all variables when `label` is `None`.
- `Location` gained an `altitude` field (meters above sea level, default 0.0); `setLocation()` accepts an optional `altitude` in its float form, `getLocation()` now returns it, and `make_Location()` accepts an optional 4th argument. Existing 3-argument usage is unchanged. Note Helios's non-standard longitude convention (+W / −E), which is auto-flipped to the standard +E convention when written into camera EXIF metadata.

## Radiation
- `CameraProperties` gained a `manufacturer` field (helios-core v1.3.73 maps it to the EXIF camera *Make* tag; empty ⇒ "Helios"). Like the other `CameraProperties` string fields, it is exposed on the Python class for forward compatibility but is not yet plumbed through to the native camera. Camera images written via `writeCameraImage()` embed EXIF/XMP metadata (camera intrinsics, orientation, and GPS derived from the Context `Location`) automatically on the native side.

## LiDAR
- `LiDARCloud.addScan()` gained optional `range_noise_stddev` (meters) and `angle_noise_stddev` (radians) arguments that drive realistic anisotropic positional error during `syntheticScan()` (along-beam range noise and across-beam beam-pointing jitter). Both default to 0.0 (disabled), preserving prior behavior. Query them with `getScanRangeNoiseStdDev(scanID)` / `getScanAngleNoiseStdDev(scanID)`.
- Added `exportScans(filename)` to write all scans as an XML metadata file plus one ASCII data file per scan (auto-named `<base>_<scanID>.xyz`), re-loadable with `loadXML()`.

# [v0.1.20] 2026-05-08

- Updated helios-core to v1.3.72

## Context
- Added scalar existence and metadata queries: `doesObjectExist()`, `doesObjectContainPrimitive()`, `doesMaterialDataExist()`, `objectHasTexture()`, `isPrimitiveDirty()`, `areObjectPrimitivesComplete()`, `getJulianDate()`, `getMaterialCount()`, `getObjectArea()`, `getObjectPrimitiveCount()`, `getPolymeshObjectVolume()`, `getMaterialIDFromLabel()`, `getPrimitiveMaterialID()`, `getGlobalDataVersion()`, `getPrimitiveParentObjectID()`, `getObjectTextureFile()`, `listAllPrimitiveDataLabels()`, `getLoadedXMLFiles()`, `printObjectInfo()`, `printPrimitiveInfo()`, `setObjectDataFromPrimitiveDataMean()`, `renameMaterial()`, `renamePrimitiveData()`, `clearMaterialData()`, plus `enable/disablePrimitiveDataValueCaching()` and `enable/disableObjectDataValueCaching()`
- Added vector-return queries and geometry mutators: `getDeletedUUIDs()`, `getDirtyUUIDs()`, `getUniquePrimitiveParentObjectIDs()`, `getObjectAverageNormal()`, plus `setObjectAverageNormal()`, `setObjectOrigin()`, `setPrimitiveAzimuth()`, `setPrimitiveElevation()`, `setTriangleVertices()`, `setPrimitiveNormal()` (single/batch), and `setPrimitiveParentObjectID()` (single/batch)
- Added a complete material-data API spanning all 11 Helios data types (`int`, `uint`, `float`, `double`, `string`, `vec2`, `vec3`, `vec4`, `int2`, `int3`, `int4`): per-type explicit `setMaterialData<Type>()` and `getMaterialData<Type>()` methods, a unified `setMaterialData()`/`getMaterialData()` dispatcher with auto-detection via `getMaterialDataType()`, and `getUniquePrimitiveDataValues()`/`getUniqueObjectDataValues()` (`int`/`uint`/`str`)
- Added 4×4 transformation matrix accessors as numpy `(4,4) float32` ndarrays (also accepting nested lists or flat 16-float lists): `get/setObjectTransformationMatrix()` and `get/setPrimitiveTransformationMatrix()` with single/batch dispatch, plus domain-level `getDomainBoundingBox()` and `getDomainBoundingSphere()` with optional UUID filtering
- Added tube/polymesh/object mutators: `setTubeNodes()`, `setTubeRadii()`, `scaleTubeGirth()`, `scaleTubeLength()`, `pruneTubeNodes()`, `appendTubeSegment()` (color or texture+uv kwargs), `addPolymeshObject()`, `setObjectColor()` (RGB/RGBA, single/batch), `overrideObjectTextureColor()`/`useObjectTextureColor()`, `markPrimitiveDirty()`/`markPrimitiveClean()`, `setTileObjectSubdivisionCount()`, and `setTileObjectSubdivisionByAreaRatio()`
- Added `cleanDeletedUUIDs()` and `cleanDeletedObjectIDs()` (returning new lists, not mutating input), `writeXML()`/`writeXML_byobject()` for XML export with optional UUID filtering, `randu()`/`randn()` random-number draws (uniform with optional float or int range; normal with optional mean/stddev), and geographic `setLocation()`/`getLocation()` returning the new `Location` dataclass (latitude, longitude, UTC offset)
- Added colormap and texture-transparency helpers: `generateColormap(name, n_colors)` returning an `RGBcolor` list, `generateTexturesFromColormap()` returning generated file paths, and `getPrimitiveTextureTransparencyData()` returning an `Optional[np.ndarray]` 2D bool mask
- Added `deleteTimeseriesVariable(label)` to remove a single timeseries variable and all of its data points (complements the existing `clearTimeseriesData()` and `updateTimeseriesData()`).

## LeafOptics
- Extended `LeafOpticsProperties` with two optional Fluspect-B SIF parameters: `V2Z` (violaxanthin↔zeaxanthin de-epoxidation state, default 0.0) and `fqe` (intrinsic fluorescence quantum-efficiency scalar, default 1.0). They are ignored by the pure PROSPECT reflectance/transmittance calculation; the radiation plugin's SIF pipeline reads them when active. The flat float-array layout grew from 9 to 11 entries; `LeafOpticsProperties.from_list()` still accepts both lengths for backward compatibility with serialized data.

## Photosynthesis
- Added `setModelTypeC4()` and the von Caemmerer (2021) steady-state C4 model — `setC4CoefficientsFromLibrary()` / `getC4CoefficientsFromLibrary()` (species: `SetariaViridis_vC2021`, `GenericC4_vC2000`, `Maize_Massad2007`), `setC4ModelCoefficients()` / `getC4ModelCoefficients()` over a 43-float coefficient array (5 temperature-responsive rates × 4 floats: Vpmax/Vcmax/Jmax/Rd/gm; 5 K-25 + 5 dH kinetic constants; 13 user-tunable scalars), and `setCm()` for direct mesophyll CO₂ prescription (testing/validation). Both `setC4CoefficientsFromLibrary()` and `setC4ModelCoefficients()` accept a `material_label` keyword to apply coefficients per-material rather than per-UUID.
- Added `setFarquharMesophyllConductance()` to configure C3 mesophyll conductance `gm` (mol CO₂ / m² / s / bar) with optional temperature response. Default behaviour unchanged: `gm = +∞` reduces `Cc` to `Ci` (legacy Farquhar).
- `FarquharModelCoefficients` flat array round-trip (`to_array()` / `from_array()` and the corresponding `getFarquharModelCoefficients` / `setFarquharModelCoefficients` C wrappers) grew from 18 to 22 floats: slots 18–21 carry `(gm_at_25C, dHa, Topt_C, dHd)` for the gm temperature response. `from_array` still accepts the legacy 18-float layout for back-compat (gm defaults to `+∞`); the C wrapper still accepts 18-float buffers and only consumes the gm slots when the buffer is at least 22 elements.
- C4 `limitation_state` uses the convention `1 = enzyme-limited`, `2 = electron-transport-limited` (vs. C3's `0/1`). New optional output primitive data labels for the C4 model: `Cm` (mesophyll cytosolic CO₂) and `Vp` (PEP carboxylation rate).

## Radiation
- Added `addSIFCamera()` (vec3 lookat and SphericalCoord overloads) plus the new `SIFCameraProperties` (extends `CameraProperties` with `excitation_bin_width_nm` and `excitation_scattering_depth`) and the `isSIFCamera()` query. SIF cameras source per-band emission from the Fluspect-B kernel rather than Stefan-Boltzmann; Helios auto-creates internal excitation bands covering 400–750 nm at the requested bin width.

## LiDAR
- Exposed per-hit scalar data and metadata that `syntheticScan()` already computes: `LiDARCloud.getHitData(index, label)`, `doesHitDataExist(index, label)`, and `getHitScanID(index)`, reaching `intensity`, `distance`, `timestamp`, `target_index`, `target_count`, `deviation`, `nRaysHit`, and any column-format fields. Added bulk single-call exports `getHitDataAll(label)` and `getHitsXYZRGB()` for large clouds.
- Generalized the synthetic scan's primitive-data → hit-data transfer to be driven by the scan's column format: any non-standard label in a scan's `column_format` is now sampled from the struck primitive (FLOAT/DOUBLE/INT/UINT) onto each hit, replacing the previously hardcoded `object_label`/`reflectivity_lidar` pair (`reflectivity_lidar` retains its intensity-modulation behavior). `LiDARCloud.addScan()` gained an optional `column_format` argument (default keeps prior behavior); the previously auto-copied `object_label` must now be listed in `column_format` to transfer.

# [v0.1.19] 2026-04-16

- Updated helios-core to v1.3.71

## Plant Architecture
- Added `writePlantStructureUSD()` to export a plant as a USD articulated rigid body for NVIDIA IsaacSim physics (capsule links, spherical joints with E*I/L spring/damper drives, organ mass bodies)
- Added growth animation export via `registerGrowthFrame()`, `writePlantGrowthUSD()`, `clearGrowthFrames()`, and `getGrowthFrameCount()` for time-sampled USD animations importable into Blender

## Context
- Added `updateTimeseriesData()` method to replace the value of an existing timeseries data point at a specified (date, time)
- Added compound-object geometry queries: `getObjectType()`, `getObjectCenter()`, `getObjectBoundingBox()`, `getObjectPrimitiveUUIDs()` (single/list/nested), plus per-type getters for tile, sphere, box, disk, tube, and cone objects (center, size, subdivision count, normal, vertices, radius, node/radius data, axis, length, volume)
- Added primitive geometry queries: `getPatchCenter()`, `getPatchSize()`, `getTriangleVertex()`, `getVoxelCenter()`, `getVoxelSize()`, `getPatchCount()`, `getTriangleCount()`, `getPrimitiveBoundingBox()` (single UUID or list)
- Added `setPrimitiveColor()` for mutating the color of one primitive or a list of primitives, accepting either `RGBcolor` or `RGBAcolor`
- Added `clearPrimitiveData()` and `listPrimitiveData()` for removing and inspecting per-primitive data fields
- Added domain cropping: `cropDomainX()`, `cropDomainY()`, `cropDomainZ()`, and `cropDomain()` to restrict all primitives (or a supplied UUID list) to given XYZ bounds

# [v0.1.18] 2026-03-18

- Updated helios-core to v1.3.70

## Plant Architecture
- Added optional `include_hidden` parameter to `getAllPlantUUIDs()` to allow querying hidden prototype primitives
- `deletePlantInstance()` now automatically cleans up hidden prototype primitives when all plant instances have been deleted

## Context
- Added `doesPrimitiveExist()` method to check whether primitives exist by single UUID or list of UUIDs
- Added `resolveMaterialTextures()` method for material-based texture suppression resolution (modifies colors in-place, returns resolved texture paths)
- Added `packGPUBuffers()` method to pack GPU-ready geometry buffers into a single binary blob for zero-copy Three.js BufferGeometry loading

# [v0.1.17] 2026-03-15

- Updated helios-core to v1.3.68

## Context
- Added `addPatchTextured()` method for creating textured patches with optional UV coordinates
- Added `clearTimeseriesData()` method to remove all timeseries variables and their associated date/time values from the Context

## Plant Architecture
- Added `germination_rate` parameter to `buildPlantCanopyFromLibrary()` to control the fraction of grid positions occupied by plants
- Added `setProgressCallback()` for receiving `(progress, message)` updates during long-running operations like `advanceTime()`

# [v0.1.16] 2026-03-12

- Updated helios-core to v1.3.67

## Context
- Added primitive texture management methods: `getPrimitiveTextureFile()`, `setPrimitiveTextureFile()`, `getPrimitiveTextureSize()`, `getPrimitiveTextureUV()`, `primitiveTextureHasTransparencyChannel()`, `getPrimitiveSolidFraction()`, `overridePrimitiveTextureColor()`, `usePrimitiveTextureColor()`, `isPrimitiveTextureColorOverridden()`
- Primitive getters now accept a list of UUIDs for efficient batch queries returning NumPy arrays (e.g., `getPrimitiveNormal([uuid1, uuid2])` returns an ndarray of shape (N, 3))
- Added `getAll*` convenience methods that query all primitives in the context (e.g., `getAllPrimitiveNormals()`)
- Extended `PrimitiveInfo` with `texture_file`, `texture_uv`, and `solid_fraction` fields
- Added timeseries data management: `addTimeseriesData()`, `setCurrentTimeseriesPoint()`, `queryTimeseriesData()`, `queryTimeseriesDate()`, `queryTimeseriesTime()`, `getTimeseriesLength()`, `doesTimeseriesVariableExist()`, `listTimeseriesVariables()`, `loadTabularTimeseriesData()`

## Radiation Model
- Added EXR image export methods: `writeCameraImageDataEXR()`, `writeDepthImageData()`, `writeDepthImageDataEXR()`, `writeNormDepthImage()`
- Added `getBackendName()` and `probeAnyGPUBackend()` for runtime GPU backend detection
- Updated error messages to reflect runtime backend auto-detection (OptiX 8 -> OptiX 6 -> Vulkan)

## Validation
- Added `isinstance()`-based type validation to PlantArchitecture and RadiationModel methods per argument type validation policy
- Added `validate_position_like()`, `validate_direction_like()`, and `validate_size_like()` validators for flexible parameter types

# [v0.1.15] 2026-03-06

- Updated helios-core to v1.3.65

## Radiation Model
- Added Vulkan compute backend, enabling GPU ray tracing on AMD, Intel, and Apple Silicon GPUs without CUDA/OptiX
- Radiation plugin now supported on macOS via Vulkan (MoltenVK)
- Build system updated to compile and package SPIR-V shaders alongside PTX files
- Wheel builds on macOS now include radiation and energybalance plugins with bundled MoltenVK runtime

## Build & Packaging
- Dropped Python 3.8 support; added Python 3.12 and 3.13
- CI Vulkan SDK installation step added for macOS wheel builds
- Library loader auto-configures `VK_ICD_FILENAMES` for bundled MoltenVK on macOS

## Testing
- Excluded `tests/manual/` directory from automatic pytest collection
- Fixed visualizer headless detection on macOS (skip unless `PYHELIOS_TEST_VISUALIZER` is set)

# [v0.1.14] 2026-01-30

🚨++ New Plug-in Integrated ++ 🚨
- Terrestrial LiDAR plug-in integrated

- Updated helios-core to v1.3.63

## Core
- Added `Context.seedRandomGenerator()` for reproducible stochastic simulations

## LiDAR
- Removed CollisionDetection as explicit Python API dependency (handled at C++ level)

## Energy Balance
- Energy balance tests now work without radiation plugin by setting radiation flux data manually

# [v0.1.13] 2025-12-25

- Updated helios-core to v1.3.61

## Energy Balance
- **CUDA is now optional**: Plugin uses three-tier execution - GPU (CUDA), OpenMP (parallel CPU), or serial CPU fallback
- Added GPU acceleration control methods: `enableGPUAcceleration()`, `disableGPUAcceleration()`, `isGPUAccelerationEnabled()`, and `isGPUAccelerationAvailable()`
- OpenMP CPU mode is recommended for most workloads without GPU

## Plant Architecture
- Added capability to modify parameters for library plants or build custom plants

# [v0.1.12] 2025-12-15

- Many updates to documentation, transitioning toward consistency with c++ docs
- `pytest-forked` was missing from standard pyhelios dependencies
- Updated helios-core to v1.3.60

## Radiation Model
- Added camera zoom parameter

# [v0.1.11] 2025-12-05

- Updated helios-core to v1.3.59

## Core
- Added `magnitude()` and `normalize()` methods to vec2 and vec3
- Added `scale()` method to RGBcolor and RGBAcolor for color intensity adjustment
- Added `JulianDay()`, `incrementDay()`, and `isLeapYear()` methods to Date
- Added `scaleConeObjectLength()` and `scaleConeObjectGirth()` methods for cone object manipulation

## Solar Position
- Added modern state-based API with `setAtmosphericConditions()`, `getAtmosphericConditions()`, and parameter-free flux methods
- Added `getAmbientLongwaveFlux()` for ambient longwave radiation calculation
- Added Prague Sky Model support with `enablePragueSkyModel()`, `updatePragueSkyModel()`, `isPragueSkyModelEnabled()`, and `pragueSkyModelNeedsUpdate()`

## Leaf Optics
- Added `optionalOutputPrimitiveData()` for selective biochemical property output (chlorophyll, carotenoid, water, etc.)
- CRITICAL BUG: leaf optics was not being built with default build

## WeberPennTree
- Added `loadXML()` method for loading custom tree species from XML files
- Extended `buildTree()` to accept custom species names (strings) in addition to `WPTType` enum

# [v0.1.10] 2025-12-02

🚨++ New Plug-in Integrated ++ 🚨
- Leaf Optics plug-in integrated

- Updated helios-core to v1.3.58

## Context
- Added complete materials system with `addMaterial()`, `setMaterialColor()`, `setMaterialTexture()`, and material assignment methods
- Materials enable efficient memory usage by sharing visual properties across multiple primitives

## Radiation Model
- Extended camera properties with lens focal length, sensor dimensions, shutter speed, and metadata fields
- Added camera library support with `addRadiationCameraFromLibrary()` for preconfigured camera models
- Added `updateCameraParameters()` and `enableCameraMetadata()` for camera management
- Camera properties array expanded from 6 to 9 floats (added lens_focal_length, sensor_width_mm, shutter_speed)

## Solar Position
- Integrated SSolar-GOA spectral solar model with `calculateDirectSolarSpectrum()`, `calculateDiffuseSolarSpectrum()`, and `calculateGlobalSolarSpectrum()`
- Added SolarPosition plugin asset management for SSolar-GOA data files

# [v0.1.9] 2025-11-27

- Updated helios-core to v1.3.57
- There was a memory leak issue in the core and all plug-ins due to missing `__del__` methods, which should be fixed now.

## Core
- Added overloaded `Context.setPrimitiveData[*]()` to accept a list of UUIDs
- Added `Context.deletePrimitive()` and `Context.deleteObject()` methods
- Added `Context.writePrimitiveData()` method to write primitive data to a file

## Radiation Model
- Added new radiation source types: `addRectangleRadiationSource()`, `addDiskRadiationSource()`
- Added source management: `setSourcePosition()`, `getSourcePosition()`, `deleteRadiationSource()`
- Added spectrum manipulation: `setSourceSpectrum()`, `integrateSpectrum()`, `scaleSpectrum()`, `blendSpectra()`
- Added diffuse radiation support: `setDiffuseRadiationExtinctionCoeff()`, `setDiffuseSpectrum()`, `getDiffuseFlux()`
- Added camera system: position, lookat, orientation, spectral response, and pixel data methods
- Added utility methods: `doesBandExist()`, `getSkyEnergy()`, `calculateGtheta()`, `enforcePeriodicBoundary()`
- Extended `copyRadiationBand()` to support optional wavelength range parameters

# [v0.1.8] 2025-10-15

- Updated helios-core to v1.3.55

## PlantArchitecture
- Added custom plant building API with `addPlantInstance()`, `addBaseStemShoot()`, and `addChildShoot()`
- Added collision detection support with `plantDoesCollide()`
- Added `AxisRotation` data type for shoot rotation control
- Expanded plant library to 28 models (added apple_fruitingwall, asparagus, tomato)
- Added `plantarch_custom_building_sample.py`, `plantarch_collision_sample.py`, `plantarch_file_io_sample.py`

# [v0.1.7] 2025-10-11

- Updated helios-core to v1.3.53, which includes a number of upgrades to the visualizer

# [v0.1.6] 2025-10-06

- Reconfigured wheel builds to keep all generated files in `pyhelios_build` directory
- Fixed README.md badge so wheel builds will show 'passing'
- Added missing files in `pyhelios/runtime/` directory to git control

# [v0.1.5] 2025-10-06

🚨++ New Plug-in Integrated ++ 🚨
- Boundary-layer conductance plug-in integrated

- Updated helios-core to v1.3.52

- Removed pre-built wheels for Intel Macs. Free-tier Intel MacOS runners are no longer available on GitHub. Intel Mac users will need to build from source.

# [v0.1.4] 2025-09-25

- Updated helios-core to v1.3.51

## Visualizer
- Fixed issue where font assets were not being copied to the build directory

# [v0.1.3] 2025-09-22

🚨++ New Plug-in Integrated ++ 🚨
- Initial phase of plant architecture plug-in integrated with PyHelios. This includes basic functionality for building plants from the library.

- Updated Helios native C++ library to v1.3.50

*Improved Error Handling, Build System Optimization, and Testing Infrastructure*
- **Context API**: Enhanced lifecycle state tracking with detailed error messages for better debugging
- **Build System**: Streamlined asset management by removing redundant asset copying code and optimizing build process
- **Testing**: Enhanced cross-platform test coverage with improved mock mode handling and context lifecycle testing
- **Documentation**: Major updates to plugin integration guide with critical implementation patterns and best practices
- **Visualizer**: Enhanced compatibility and error handling for cross-platform visualization workflows

## Build System
- Removed redundant asset copying for visualizer and weberpenntree plugins (using environment variable approach)
- Optimized build process with cleaner CMake integration
- Enhanced cross-platform library validation with fail-fast behavior

# [v0.1.2] 2025-09-18

🎉PyPI package distribution should now be working for all integrated plug-ins 🎉

*Enhanced Build System and GPU Runtime Detection*
- Added robust GPU runtime detection with fail-fast behavior and comprehensive error reporting
- Enhanced wheel building infrastructure with improved GitHub Actions workflows and timeout management
- **Build System**: Improved plugin dependency resolution with explicit user request tracking
- **Context API**: Enhanced error handling with consistent RuntimeError exceptions and better UUID validation
- **RadiationModel**: Expanded camera system integration with comprehensive GPU capability detection
- **Testing**: Added pytest markers for GPU-specific tests and enhanced cross-platform test coverage

# [v0.1.1] 2025-09-14

*PyPI Package Distribution Fixes*
- Fixed wheel building configuration with explicit plugin selection for cross-platform consistency
- **macOS wheels**: Include visualization support while excluding GPU plugins due to cross-compilation constraints
- **Windows/Linux wheels**: Include GPU plugins (radiation, energybalance) in addition to visualization for full feature support
- Improved CI/CD testing with comprehensive plugin validation and better error reporting

*Many documentation error fixes*

## Context
- Enhanced Context with new file export capabilities: `writePLY()`, `writeOBJ()` methods with comprehensive parameter support

# [v0.1.0] 2025-09-06

🎉++ PyPI Package Distribution ++ 🎉
- PyHelios now available on PyPI with `pip install pyhelios3d`

## Package Distribution
- Added comprehensive wheel building infrastructure with GitHub Actions CI/CD
- Cross-platform wheel support for Windows, macOS (x86_64 + ARM64), and Linux
- Automated CUDA toolkit installation and multi-architecture GPU support
- Smart platform detection for optimal plugin selection (macOS excludes GPU, Windows/Linux includes GPU when available)
- Added wheel preparation script for native library packaging
- Added MANIFEST.in for proper PyPI package structure

## Bug Fixes
- Fixed PluginMetadata constructor calls in build_helios.py
- Corrected plugin metadata parameter handling for GPU/visualization exclusions
- Enhanced build system robustness for different plugin configurations

# [v0.0.9] 2025-09-06

🚨++ New Plug-in Integrated ++ 🚨
- Photosynthesis model plug-in integrated with PyHelios

## Stomatal Conductance
- Fixed a few errors in the stomatal conductance model implementation
- Corrected a few errors in the stomatal conductance model documentation

## Radiation Model
- Corrected a few errors in the radiation model documentation

# [v0.0.8] 2025-09-05

🚨++ New Plug-in Integrated ++ 🚨
- Stomatal Conductance plug-in integrated with PyHelios

- Made some updates to testing infrastructure to avoid pytest state contamination

# [v0.0.7] 2025-09-04

- Updated Helios native C++ library to v1.3.47

## Radiation Model
- Finished radiation model integration with PyHelios
- Implemented radiation band management, source configuration, and simulation execution
- Added camera-based radiation modeling with flux data retrieval
- Enhanced with graceful degradation when radiation plugin unavailable

## Documentation
- Updated radiation plugin documentation with API reference and usage examples
- Added troubleshooting guide for OptiX and GPU requirements

# [v0.0.6] 2025-08-27

🚨++ New Plug-in Integrated ++ 🚨
- Solar Position plug-in integrated with PyHelios

## Bug Fixes
- Fixed CMake build system to only compile wrapper sources for selected plugins
- Fixed plugin registry detection for selective builds (`--plugins visualizer`)
- Fixed SolarPosition plugin metadata to correctly reflect optional status
- Fixed WeberPennTree constructor to properly handle unavailable plugin scenarios
- Updated error messages for plugin availability to match build configurations

## Testing
- Enhanced cross-platform tests for selective plugin builds
- Fixed test failures when building with limited plugin sets
- Improved error handling validation in plugin availability tests

# [v0.0.5] 2025-08-27

- Helios native C++ had several bugs that was causing errors in the last version. Merged in patched version of 1.3.46.

## Visualizer
- Fixed some issues that could cause the visualizer tests to crash in headless mode.

# [v0.0.4] 2025-08-25

🚨++ New Plug-in Integrated ++ 🚨
- Energy Balance plug-in integrated with PyHelios

- Updated Helios native C++ library to v1.3.46

## Visualizer
- Added `Visualizer.colorContextPrimitivesByData()`
- Fixed a number of issues where visualizer methods were using lists instead of Helios data types (e.g., vec2, vec3, etc.)

# [v0.0.3] 2025-08-23

## Context
- Added comprehensive file loading support with `Context.loadPLY()`, `Context.loadOBJ()`, and `Context.loadXML()` methods
- Enhanced `Context.loadPLY()` with 5 overloads supporting origin, height, rotation, color, and upaxis transformations
- Enhanced `Context.loadOBJ()` with 4 overloads including scale transformations and upaxis specification
- Added complete `Context.loadXML()` implementation for Helios XML geometry files
- Extended native C++ wrapper with 9 new file loading functions and proper error handling
- Added comprehensive parameter validation and security path checking
- Implemented `Context.addTriangleTextured()`
- Implemented `Context.addTrianglesFromArraysTextured()`

## Examples
- Added example geometry files: `suzanne.ply`, `suzanne.obj`, `suzanne.mtl`, and `leaf_cube.xml`
- Updated `external_geometry_sample.py` and `stanford_bunny_radiation.py` for demonstration

## Documentation
- Major README.md restructuring with simplified installation and quick start guide
- Streamlined documentation structure with consolidated user guide sections
- Updated Doxygen configuration for cleaner documentation generation
- Removed redundant documentation files and consolidated content

## Testing
- Enhanced existing tests with file loading functionality validation
- Added cross-platform API tests that work with and without native library

# [v0.0.2] 2025-08-22

## Context
- Added compound geometry support with `addTile()`, `addSphere()`, `addTube()`, `addBox()`, and `addCone()` methods (with color variants)
- Enhanced native C++ wrapper with thread-safe static vector management
- Fixed memory management issues with proper context cleanup to prevent segmentation faults
- Added comprehensive test coverage for compound geometry functionality

## Examples
- Added `primitive_data_array_example.py` demonstrating numpy array integration
- Enhanced `stanford_bunny_radiation.py` with improved visualization workflow
- Removed deprecated `simple_radiation_test.py`

## Documentation
- Updated plugin integration guide with memory management best practices
- Enhanced README.md with simplified installation instructions

# [v0.0.1] 2025-08-21

## Helios native C++
Fix helios-core submodule to point to correct remote commit  
- Reset submodule to match actual remote state (228a3d389)  
- Remove local divergent commits that don't exist on remote 
- This fixes the git history display showing non-existent commits

## Context
- Add primitive data operations for all types (float, int, string, vec2/3/4, int2/3/4)
- Add primitive data query functions (exists, type, size)
- Add auto-detection getter and pseudo-color visualization support
- Extend Context.py with comprehensive primitive data methods
- Add robust error handling and cross-platform ctypes wrappers
- Include comprehensive test coverage for all primitive data operations
- Added Context::getPrimitiveDataArray() to return a numpy array of primitive data

# [v0.0.0] 2025-08-20

🎉 Initial version! 🎉

## Currently implemented plug-ins
- `visualizer`
- `radiation`
- `weber-penn tree`