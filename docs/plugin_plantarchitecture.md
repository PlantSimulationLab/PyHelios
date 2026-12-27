# PlantArchitecture Documentation {#PlantArchitectureDoc}

## Overview

PlantArchitecture provides advanced plant structure and architecture modeling with a comprehensive library of procedural plant models. This plugin enables time-based plant growth simulation, procedural plant generation, and plant community modeling for scientific applications including agriculture, forestry, and ecological research.

The plugin includes pre-built models for major agricultural crops (bean, cowpea, maize, rice, soybean, wheat), fruit trees (almond, apple, olive, walnut), and other plant species with biologically-accurate growth parameters and morphological characteristics.

## System Requirements

- **Platforms**: Windows, Linux, macOS
- **Dependencies**: Extensive asset library (textures, OBJ models, configuration files)
- **GPU**: Not required
- **Memory**: Moderate memory usage scales with plant complexity and canopy size
- **Assets**: Large asset collection (~100MB) with textures, 3D models, and species parameters

## Installation

### Build with PlantArchitecture

PlantArchitecture is included in default PyHelios builds. To build explicitly:

```bash
# Using interactive selection
build_scripts/build_helios --interactive

# Explicit selection
build_scripts/build_helios --plugins plantarchitecture

# Clean build
build_scripts/build_helios --clean --plugins plantarchitecture

# Check if available
python -c "from pyhelios.plugins import print_plugin_status; print_plugin_status()"
```

### Verify Installation

```python
from pyhelios import PlantArchitecture
from pyhelios.PlantArchitecture import is_plantarchitecture_available

# Check availability
if is_plantarchitecture_available():
    print("PlantArchitecture is available")
else:
    print("PlantArchitecture not available - rebuild required")
```

## Quick Start

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

# Create context and plugin
with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Get available plant models
        models = plantarch.getAvailablePlantModels()
        print(f"Available models: {models}")

        # Load a plant model
        plantarch.loadPlantModelFromLibrary("bean")

        # Create a single plant
        position = vec3(0, 0, 0)
        age = 30.0  # days
        plant_id = plantarch.buildPlantInstanceFromLibrary(position, age)
        print(f"Created plant ID: {plant_id}")

        # Advance plant growth
        plantarch.advanceTime(10.0)  # Grow for 10 more days
```

## Available Plant Models

PlantArchitecture includes the following plant models (`getAvailablePlantModels()` returns the same list at runtime):

**Field Crops:**
- `"bean"` - Determinate bush bean: a main stem of 4-7 trifoliate nodes and a few branches, 0.35-0.5 m tall
- `"cowpea"` - Cowpea with determinate growth pattern
- `"maize"` - Corn with C4 photosynthetic characteristics
- `"rice"` - Semi-dwarf irrigated rice: a hill of tillered culms with procedural panicles
- `"sorghum"` - Sorghum grain crop
- `"soybean"` - Indeterminate field soybean: a main stem of 16-19 nodes with one to four short branches (shoot type `"branch"`), 0.85-1.0 m tall
- `"wheat"` - Wheat with tiller development

**Trees:**
- `"almond"` - Almond tree with seasonal growth patterns
- `"almond_aldrich"` - Almond, Aldrich cultivar
- `"almond_independence"` - Almond, Independence cultivar
- `"almond_wood_colony"` - Almond, wood colony training
- `"apple"` - Apple tree with standard varieties
- `"apple_fruitingwall"` - Fuji apple trained as a tall-spindle fruiting wall (see Apple fruiting wall below)
- `"easternredbud"` - Ornamental tree
- `"olive"` - Olive tree with Mediterranean characteristics
- `"pistachio"` - Pistachio with alternating bearing patterns
- `"walnut"` - Walnut tree with complex branching

**Vegetables:**
- `"asparagus"` - Asparagus perennial vegetable crop
- `"butterlettuce"` - Lettuce with rosette growth form
- `"capsicum"` - Bell pepper with bush growth habit
- `"cherrytomato"` - Cherry tomato variant: a single trained stem with occasional non-branching side shoots (shoot types `mainstem`, `lateral`)
- `"cucumber"` - Long greenhouse cucumber trained on a string in the high-wire system (see Cucumber below)
- `"strawberry"` - Strawberry with runner propagation
- `"sugarbeet"` - Sugar beet root crop
- `"tomato"` - Tomato with determinate/indeterminate growth

**Weeds:**
- `"bindweed"` - Invasive vine species
- `"cheeseweed"` - Common weed species
- `"groundcherryweed"` - Weed species related to tomato and tomatillo
- `"puncturevine"` - Prostrate weed species

**Vines and Ornamentals:**
- `"bougainvillea"` - Ornamental flowering vine with vibrant bracts
- `"grapevine_VSP"` - Grapevine with vertical shoot positioned trellis
- `"grapevine_Wye"` - Grapevine with Wye trellis (quadrilateral)

Library changes in helios-core 1.3.93 that affect code customizing these models:

- `apple` and `apple_fruitingwall` have a new `"spur"` shoot type, which grows from some of the
  lateral buds on year-old wood and ends each year in a flower cluster; most fruit is now borne on
  spurs. Flower buds form according to the light the node received the previous summer (see
  `getSeasonPeakLightExposureAtPoint()`), so fruit is concentrated in the outer and upper crown.
- The `grapevine_VSP` and `grapevine_Wye` fruit cluster was rebuilt as a conical Cabernet
  Sauvignon cluster built in meters, so their `inflorescence.fruit_prototype_scale` is now 1
  (previously 0.04).
- The `sorghum` panicle is now procedural (see Sorghum panicle below) and built in meters, so its
  `inflorescence.fruit_prototype_scale` is now 1 (previously 0.18).
- The leaves of `maize`, `rice`, `sorghum` and `wheat` have no petiole (see Leaves without a
  petiole below). Their leaf angle is now set by `leaf.pitch`, not `petiole.pitch`, so code that
  changed the leaf angle of these models through the petiole must change `leaf.pitch` instead.

Custom shoot parameters that set the old `fruit_prototype_scale` values must be updated.

Library changes in helios-core 1.3.95 that affect code customizing these models:

- `rice` was rebuilt to follow published measurements of modern semi-dwarf cultivars. A mature
  plant was a single 37 cm stem; it is now a hill of 13 culms about 0.97 m tall with leaves up to
  43 cm long and leaf textures that yellow and dry as leaves age (see Leaf texture series and
  aging below). It has a new `"tiller"` shoot type, its phyllochron is 6 days instead of 2 (panicles
  appear at about day 78 and begin ripening at about day 91), and a mature plant has about 150,000
  primitives instead of about 10,000.
- The `rice` panicle is now procedural (see Rice panicle below): a culm carries one fruit object
  instead of 300 grains, and the prototype function name `RiceSpikePrototype` is replaced by
  `RicePaniclePrototype` (fruit) and `RiceFloweringPaniclePrototype` (flower).
- The `maize` tassel is now procedural (see Maize tassel below): it is one fruit object instead of
  11, the maize `inflorescence.flowers_per_peduncle` and `inflorescence.fruit_prototype_scale` are
  now 1, and a mature plant is about 0.2 m taller at its tassel tip.
- `rice` and `maize` now accept build parameters (see Build Parameters below).
- Fruit are no longer two-sided surfaces. After a fruit prototype is built, each connected part
  that is a closed surface with outward-facing normals (a grape berry, an apple) is given a
  one-sided copy of its material labelled `<material>_closed`; open parts such as a calyx, stem
  or flat pod keep their two-sided material. A custom fruit prototype whose closed parts should be
  one-sided needs consistently outward-facing normals.
- Each shoot type's stem, petiole and peduncle now has its own named material, and library plants
  are named for their model while they are built, so materials are no longer shared between organ
  kinds that happen to have the same color.

Library changes in helios-core 1.3.96 that affect code customizing these models:

- `apple_fruitingwall` is now a tall-spindle fruiting wall grown from a feathered nursery tree and
  trained each winter (see Apple fruiting wall below). It was previously a dead 2.5 m leader with
  eight laterals steered toward trellis wires, no pruning and a maximum age of two years. Its shoot
  types are now `"leader"`, `"branch"`, `"renewal"`, `"proleptic"` and `"spur"`, it accepts the
  build parameters `tree_height`, `trunk_height`, `num_feathers`, `tree_spacing` and
  `row_spacing`, it no longer sets attraction points, and its maximum age is 3650 days.
- The fruit of `apple` and `apple_fruitingwall` now carries, as defaults for the radiation model,
  the primitive data `"reflectivity_spectrum"` (`apple_fruit_reflectivity_0000`, a red-apple
  stand-in added to the fruit spectral library), `"specular_roughness"` (0.15) and `"specular_n"`
  (1.5): a red skin under a waxy surface layer. Previously the fruit had no spectrum unless one was
  given. Override them by setting the same primitive data, or the fruit material's data, after the
  plant is built.
- The leaves of `apple` and `apple_fruitingwall` are tessellated with 6 subdivisions rather than 3,
  so that their curvature renders smoothly.
- `apple` and `apple_fruitingwall` carry class maps of their leaf and bark textures, and
  `sorghum`, `maize` and `wheat` of their leaf texture, which give leaf tissues and bark their own
  spectra (see Spectral class maps below). Replacing the leaf texture of these models with an image
  of another resolution or outline, or giving them a `leaf_texture_series`, now raises an error
  unless `leaf_class_map_file` is cleared or replaced.
- `sorghum` plants now vary from plant to plant in lean, head angle and height (see Sorghum
  plant-to-plant variation below), and the main-stem `gravitropic_curvature` is now 0.
- `LeafPrototype.lateral_curvature` now bends the blade across its width without stretching it, so
  the leaf area of species with a non-zero value changes: at the library's own values sorghum and
  wheat blades were about 10% too small, maize about 5% too small and rice about 5% too large
  (other library species within 4%). See Leaf droop and blade shape below.

Library changes in helios-core 1.3.97 that affect code customizing these models:

- New `cucumber` model (see Cucumber below).
- The dormancy cycle no longer runs one day longer than `time_to_dormancy_break +
  time_to_dormancy`. The library trees, whose cycle is 365 days, previously re-entered dormancy
  every 366 days. Phenology in multi-year runs now falls one day earlier per year than before, a
  tree built with `buildPlantInstanceFromLibrary()` at an age of 365 days is now dormant and
  leafless (build at 364 days or less for a tree at the end of its first season in leaf), and a
  mature apple fruiting wall is built at about 1825 days instead of 1830.
- `bean` was recalibrated to a determinate bush bean: 4-7 main-stem trifoliate nodes, about 15-30
  trifoliates, 0.35-0.5 m tall and about 10 pods per plant. It previously grew a 25-node main
  stem, 70-120 trifoliates and 0.7-0.9 m, and about 35 pods.
- `soybean` was recalibrated to an indeterminate field soybean: a 16-19 node main stem that keeps
  growing after flowering, one to four short branches of the new `"branch"` shoot type from the
  lowest nodes, about 20-40 trifoliates and 0.85-1.0 m tall (previously a 25-node main stem with
  branches as long as the main stem and up to 180 trifoliates).
- `capsicum` no longer grows without limit: its side shoots branch far less, so the plant stops
  growing within the season at about 0.5-1 m^2 of leaves (previously about 2.6 m^2 at 270 days
  and 6.3 m^2 at its 365-day maximum age).
- `olive` accepts a `trunk_height` build parameter (default 0.6 m). Its trunk was previously fixed
  at 0.19 m, so default olive trees now carry their scaffolds about 0.4 m higher.
- `apple`, `pistachio` and `walnut` now build over the whole 0.1-3 m `trunk_height` range; above
  0.8 m (apple, walnut) or 1.0 m (pistachio) the build previously failed with an internal
  node-count error. `almond`, `almond_independence`, `apple` and `walnut` raise an error naming
  `trunk_height` and `num_scaffolds` when the trunk is too short to carry every scaffold.
- The `trunk_height` range of `apple_fruitingwall` is now 0.1-1.0 m (was 0.1-3.0 m); larger
  values could fail inside the build depending on the leader height drawn.
- The fruit of `apple` and `apple_fruitingwall` now carries its class map
  (`AppleFruit_classes.png`), whose classes scale the body under the fruit's waxy surface layer,
  and the layer's `"specular_n"` is now 1.45 instead of 1.5.

### Build Parameters

Some features of a library plant are specific to its species and have no place in the generic
shoot and phytomer parameters: the dimensions of a grapevine trellis, the trunk height and
scaffold layout of an orchard tree, the size of grape berries and clusters, the number of tillers
of a sorghum or rice plant, or the form and color of a sorghum or rice panicle or a maize tassel. These are set per plant by passing
`build_parameters` (a `dict` of name to number) to `buildPlantInstanceFromLibrary()` or
`buildPlantCanopyFromLibrary()`, so plants of different genotypes can be built side by side.
`getPlantModelBuildParameterNames(plant_model)` lists the names a model accepts (the model need
not be loaded); models not listed below accept none.

**Tree species (almond, apple, walnut, pistachio, olive)**

| Model | Parameter | Default | Range | Meaning |
|---|---|---|---|---|
| `almond`, `almond_independence` | `trunk_height` | 0.78 | 0.1-3 m | Trunk height |
| | `num_scaffolds` | 4 | 2-8 | Number of scaffold branches |
| | `scaffold_angle` | 52 | 20-70° | Scaffold branch angle from vertical |
| `apple` | `trunk_height` | 0.8 | 0.1-3 m | Trunk height |
| | `num_scaffolds` | 4 | 2-8 | Number of scaffold branches |
| | `scaffold_angle` | 40 | 20-70° | Scaffold branch angle from vertical |
| `pistachio` | `trunk_height` | 1.0 | 0.1-3 m | Trunk height |
| | `num_scaffolds` | 4 | 2-8 | Number of scaffold branches, attached in opposite pairs down the top of the trunk |
| | `scaffold_angle` | 57 | 20-70° | Scaffold branch angle from vertical |
| `walnut` | `trunk_height` | 0.8 | 0.1-3 m | Trunk height |
| | `num_scaffolds` | 4 | 2-8 | Number of scaffold branches |
| | `scaffold_angle` | 40 | 25-60° | Scaffold branch angle from vertical |
| `olive` | `trunk_height` | 0.6 | 0.2-1.5 m | Trunk height, built from 3 cm internodes; 0.5-0.6 m is typical of super-high-density hedgerows and 0.8-1.2 m of traditional orchards (helios-core 1.3.97+). Olive always carries four scaffolds |

Each scaffold of almond, apple and walnut is attached to its own trunk node, so a short trunk
must have at least `num_scaffolds` nodes: at 4 cm internodes a 0.1 m trunk carries at most 3
scaffolds, and more raises `PlantArchitectureError` naming `trunk_height` and `num_scaffolds`.

**Apple fruiting wall (apple_fruitingwall)** (helios-core 1.3.96+)

| Parameter | Default | Range | Meaning |
|---|---|---|---|
| `tree_height` | 3.1 | 2.0-4.5 m | Height at which the leader is headed (the top wire) |
| `trunk_height` | 0.7 | 0.1-1.0 m | Height of the lowest feather on the nursery leader; the upper limit keeps it below the dormant buds at the top of the shortest (1.5 m) nursery leader (0.1-3.0 m before helios-core 1.3.97) |
| `num_feathers` | 10 | 6-15 | Number of feathers on the nursery tree |
| `tree_spacing` | 0.9 | 0.5-2.0 m | In-row tree spacing, to which the branches are hedged along the row |
| `row_spacing` | 3.3 | 2.0-5.0 m | Between-row spacing, which scales the wall's width (1.5 m at the base and 0.75 m at the top for a 3.3 m row) |

The apple fruiting wall is a tall spindle (Hoying, Robinson & Fargione, "The Tall Spindle Planting
System", Cornell Cooperative Extension): a single leader tied to a trellis, with no permanent
scaffolds, bearing pendant, spur-covered fruiting branches that are renewed as they age. The plant
starts as a feathered nursery tree, a whip 1.5-1.8 m tall and 1.6 cm in caliper with its feathers
tied below horizontal, and is trained year by year from the model's phytomer callback (see
Structural Edits from Creation Functions and Callbacks below). Each winter:

- the leader, once it reaches `tree_height`, is headed back to the highest fruiting branch just
  below it, which becomes the top of the tree;
- shoots competing with the leader at the top of last year's extension are pinched;
- any fruiting branch thicker than half the leader at its insertion, or older than six winters, is
  cut to a stub (two or three a winter at most) that regrows a replacement the next season;
- each branch is kept columnar by removing its upright and oversized side shoots;
- everything is hedged to the wall's width and to half of `tree_spacing` along the row.

The tree is a mature wall after about five seasons: about 3.1 m tall with a trunk about 5.4 cm in
diameter, 30 or so pendant fruiting branches and a leaf area index of 2-3 at the default spacing.
Build it at an age of about 1825 days (five 365-day seasons) for a mature tree. The wall runs along
the y-axis.

```python
plantarch.loadPlantModelFromLibrary("apple_fruitingwall")
tree_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0, 0, 0), 1825.0,
    build_parameters={"tree_height": 3.5, "tree_spacing": 1.0, "row_spacing": 3.6})
```

**Cucumber (cucumber)** (helios-core 1.3.97+)

The `cucumber` model is a long greenhouse cucumber: a single unbranched stem (shoot type
`"main"`) trained up a vertical string in the high-wire system. It takes no build parameters.
Once its head reaches the wire, 3.8 m above the plant base, the stem is lowered and leaned as
growers do: the older stem is laid along the row (+y) 0.3 m above the floor, and the head stays at
the wire while the stem as a whole keeps growing, to about 8 m by 120 days. The string moves along
the row with the head. Fruit are picked as they reach full size, so a plant carries only the few
still growing near its head. The crop is grown for about 165 days, as high-wire crops are replanted
about twice a year: the stem stops at 125 nodes, after which its remaining leaves age and fall.

The plant structure XML stores neither the string, which is a set of attraction points, nor the
lowered shape of the stem, so a cucumber read back with `readPlantStructureXML()` stands straight
up, and advancing it raises an error until its string is re-attached with
`enableAttractionPoints()`. The string is a column of points every 0.05 m from 0.05 m to 4.4 m
above the plant base:

```python
plant_id = plantarch.readPlantStructureXML("cucumber.xml")[0]
base = plantarch.getPlantBasePosition(plant_id)
string = [vec3(base.x, base.y, base.z + 0.05 * i) for i in range(1, 89)]
plantarch.enableAttractionPoints(string, plant_id=plant_id, view_half_angle_deg=80.0,
                                 look_ahead_distance=0.15, attraction_weight=0.8)
plantarch.advanceTime(1.0, plant_id=plant_id)  # the stem is lowered again on its first time steps
```

**Grapevines (grapevine_VSP, grapevine_Wye)**

| Model | Parameter | Default | Range | Meaning |
|---|---|---|---|---|
| `grapevine_VSP` | `trunk_height` | 0.8 | 0.05-1 m | Height of the fruiting wire |
| | `vine_spacing` | 2.4 | 0.5-5 m | Plant-to-plant spacing along the row |
| `grapevine_Wye` | `trunk_height` | 1.4 | 0.5-2 m | Height of the two cordon wires |
| | `cordon_spacing` | 0.6 | 0.2-2 m | Distance across the row between the two cordon wires |
| | `vine_spacing` | 1.8 | 0.5-5 m | Plant-to-plant spacing along the row; each cordon spans half of it |
| | `catch_wire_height` | `trunk_height` + 0.6 | 0.5-4 m | Height of the top gable wires; must exceed `trunk_height` |
| both | `berry_diameter` | 0.012 | 0.004-0.03 m | Berry diameter; berry size varies by about 7% between berries |
| | `cluster_berry_count` | 90 | 10-400 | Mean number of berries in a cluster; each cluster's count varies by up to 17% either side of it |

A grape cluster's size follows from its berries: it grows in proportion to berry diameter and with
the cube root of berry count, so the defaults give a cluster about 12 cm long (Cabernet Sauvignon).

**Sorghum (sorghum)**

| Parameter | Default | Range | Meaning |
|---|---|---|---|
| `tiller_count` | 0 | 0-6 | Number of tillers (see Sorghum tillering below) |
| `panicle_type` | 0.5 | 0-1 | Panicle preset: 0 compact, 0.5 semi-compact, 1 loose |

The sorghum model also accepts the panicle form, grain and glume keys listed under
Sorghum panicle below.

**Rice (rice)** (helios-core 1.3.95+)

| Parameter | Default | Range | Meaning |
|---|---|---|---|
| `tiller_count` | 12 | 0-18 | Number of tillers (see Rice tillering below) |
| `panicle_type` | 0.5 | 0-1 | Panicle preset: 0 erect, 0.5 the defaults, 1 lax |

The rice model also accepts the panicle size, branching, droop, spikelet, ripeness, hull and
anther keys listed under Rice panicle below.

**Maize (maize)** (helios-core 1.3.95+)

| Parameter | Default | Range | Meaning |
|---|---|---|---|
| `tassel_type` | (preset) | 0-1 | Tassel preset: 0 few-branched, 0.5 the defaults, 1 many-branched |

The maize model also accepts the tassel length, branch, spikelet, glume and anther keys listed
under Maize tassel below.

As of helios-core 1.3.90 the `grapevine_Wye` row runs along the y-axis, as for `grapevine_VSP`
(it previously ran along x), and its `trunk_height` is the height of the cordon wires rather than
the trunk length (previously 0.165 m by default, range 0.05-1 m). Existing Wye layouts need to be
turned by 90 degrees and their `trunk_height` revised. A pistachio `num_scaffolds` above 4 is now
honoured; earlier versions accepted 5-8 but built 4.

**Validation.** Build parameters are checked before any geometry is created:

- A name the loaded model does not accept, such as a misspelling or a parameter of another
  species, raises `ValueError` listing the names the model does accept.
- A value outside its range, or one that is not finite (e.g. NaN), raises `PlantArchitectureError`
  naming the parameter.
- Parameters that count something (`num_scaffolds`, `tiller_count`, `grain_count`, branch counts)
  must be whole numbers; a fractional value such as 3.9 raises `PlantArchitectureError` rather than
  being truncated. A parameter that is a mean, such as `cluster_berry_count`, may be fractional.

**Plants keep their build parameters.** Some parameters, such as the sorghum tiller count and the
panicle and grape cluster parameters, are read as the plant grows, so a plant keeps the parameters
it was built with for its whole life. `getPlantBuildParameters(plant_id)` returns them as a `dict`
(parameters that were not given are absent and take the model's default), and
`writePlantStructureXML()` / `readPlantStructureXML()` save and restore them with the plant.

Plants built with different parameters can share one `PlantArchitecture`. Flower and fruit
prototypes are cached per distinct set of the parameters that shape the flowers and fruit, so
plants that differ only in other parameters, such as trellis dimensions or tiller count, share
their prototypes.

```python
# Grapevine VSP with large-berried clusters
plantarch.loadPlantModelFromLibrary("grapevine_VSP")
vine_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0, 0, 0), 120.0,
    build_parameters={"berry_diameter": 0.018,        # 18 mm table-grape berries
                      "cluster_berry_count": 120})    # 120 berries per cluster on average

# Sorghum with a loose, red-grained panicle
plantarch.loadPlantModelFromLibrary("sorghum")
sorghum_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0.5, 0, 0), 120.0,
    build_parameters={"panicle_type": 1.0,            # loose, open head
                      "grain_color_r": 0.55,          # red-brown grain
                      "grain_color_g": 0.28,
                      "grain_color_b": 0.14})

print(plantarch.getPlantModelBuildParameterNames("grapevine_VSP"))
print(plantarch.getPlantBuildParameters(vine_id))     # berry_diameter and cluster_berry_count
```

### Sorghum panicle

The sorghum panicle is generated procedurally, with every grain resolved as its own small mesh
rather than suggested by a texture. A central rachis bears whorls of primary branches; the distal,
fertile part of each branch carries short racemes, and each raceme a row of grains, each partly
enclosed by a pair of glumes. The parameters span the range of grain sorghum genotypes, from
compact cylindrical heads with short, erect branches to loose, open heads with long, spreading
branches that expose the rachis.

Two quantities set most of what distinguishes one head from another. The *outline* comes from the
primary branches: their length at the base, middle and tip of the rachis (a conical head has long
basal branches, a cylindrical head roughly equal ones) and their insertion angle. The *density*
comes from the compactness, which draws the grains into a layer a few grains deep just inside the
branch envelope: at 0 each grain stays where its raceme places it, and at 1 the head is a closed
surface of grain with the branches hidden beneath it.

A default panicle is 25 cm long with 2000 grains and about 44,000 triangles, against about 12,000
for the rest of a mature library sorghum plant; the grain count is the main lever on cost. Lowering
`grain_subdivisions` to 3 or setting `glume_length_fraction` to 0 (no glumes) trims a further 20%;
raising `grain_subdivisions` to 5 gives rounder grains for close-range imaging at about 10% more
triangles. Panicles are copied from three prototypes per parameter set, so neighbouring plants
differ in branch layout and grain placement. All panicle primitives carry the object label
`"fruit"`.

The panicle is chosen per plant through build parameters. `panicle_type` is applied first: 0 gives
the compact preset, 0.5 the semi-compact defaults below, and 1 the loose preset, with values in
between blending linearly between neighbouring presets. Each other key then overrides one field of
that preset.

| Build parameter | Semi-compact default | Range | Meaning |
|---|---|---|---|
| `panicle_type` | 0.5 | 0-1 | Preset (compact, semi-compact, loose) |
| `panicle_length` | 0.25 | 0.05-0.6 m | Length from the lowest branch to the tip |
| `panicle_length_variation` | 0.08 | 0-0.3 | Coefficient of variation of panicle length; grain count varies in proportion |
| `panicle_rachis_length_fraction` | 0.85 | 0.3-1 | Fraction of the panicle length spanned by the rachis |
| `panicle_rachis_curvature` | 0 | 0-180° | Total bend of the rachis from base to tip |
| `panicle_compactness` | 0.8 | 0-1 | How strongly grains are drawn into a closed layer over the head |
| `panicle_branch_count` | 70 | 5-200 | Number of primary branches |
| `panicle_branch_length_base`, `_middle`, `_tip` | 0.2, 0.21, 0.12 | 0.02-0.6 | Primary branch length at the base, middle and tip of the rachis, as fractions of panicle length |
| `panicle_branch_length_variation` | 0.2 | 0-0.5 | Coefficient of variation of branch length |
| `panicle_branch_angle_base`, `panicle_branch_angle_tip` | 45, 25 | 0-90° | Branch insertion angle from the rachis at its base and tip |
| `panicle_branch_upcurve` | 15 | 0-90° | Angle through which each branch turns back toward the rachis direction |
| `panicle_branch_bare_fraction` | 0.15 | 0-0.9 | Fraction of each branch, from its base, that bears no racemes |
| `panicle_splayed_branch_fraction` | 0.04 | 0-1 | Fraction of branches that splay out of the head |
| `panicle_splayed_branch_angle` | 65 | 0-120° | Insertion angle of splayed branches |
| `panicle_branch_radius` | 0.0007 | 0.0002-0.003 m | Primary branch radius at its base |
| `panicle_grains_per_raceme` | 5 | 1-20 | Mean number of grains per raceme |
| `panicle_raceme_length_fraction` | 0.2 | 0.02-1 | Raceme length as a fraction of its branch length |
| `panicle_raceme_angle` | 35 | 0-90° | Angle between a raceme and its branch |
| `grain_count` | 2000 | 100-10000 | Mean grains on a panicle of the nominal length |
| `grain_length`, `grain_width`, `grain_thickness` | 0.0045, 0.004, 0.0034 | 0.001-0.01 m | Grain dimensions |
| `grain_size_variation` | 0.08 | 0-0.3 | Coefficient of variation of grain size |
| `grain_color_r`, `grain_color_g`, `grain_color_b` | 0.78, 0.62, 0.42 | 0-1 | Mean grain color |
| `grain_color_variation` | 0.08 | 0-0.5 | Coefficient of variation of grain brightness |
| `grain_subdivisions` | 4 | 3-12 | Number of facets around a grain |
| `glume_length_fraction` | 0.55 | 0-1.2 | Glume length as a fraction of grain length; 0 omits the glumes |
| `glume_spread` | 5 | 0-90° | Angle by which the glumes gape open from the grain |
| `glume_color_r`, `glume_color_g`, `glume_color_b` | 0.45, 0.30, 0.18 | 0-1 | Mean glume color |

Grain and glume color are independent of head type; white, cream, tan, red and brown grain with
straw to near-black glumes are all common. The rachis radius, branch color and tube subdivisions
are not build parameters, because they are matched to the library peduncle. The peduncle blends
from the culm color at its base to the rachis color at the head.

```python
plantarch.loadPlantModelFromLibrary("sorghum")
compact_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0, 0, 0), 120.0, build_parameters={"panicle_type": 0})
loose_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0.5, 0, 0), 120.0, build_parameters={"panicle_type": 1, "grain_count": 1500})
```

### Sorghum tillering

A library sorghum plant has no tillers by default. The `tiller_count` build parameter (0-6) gives
it tillers, which grow from axillary buds of the lowest main-stem leaves as the plant grows:

```python
plantarch.loadPlantModelFromLibrary("sorghum")
plant_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0, 0, 0), 90.0, build_parameters={"tiller_count": 2})
```

- **Position.** Tiller Tn grows from the axil of main-stem leaf n. Tillers are added in the order
  T3, T4, T2, T1, T5, T6, the hierarchy of emergence and fertility reported by Lafarge, Broad &
  Hammer (2002), so a `tiller_count` of 2 gives T3 and T4.
- **Timing.** A tiller emerges about 9 days (2.5 phyllochrons) after the leaf that subtends it.
- **Leaf number.** Each tiller has one leaf fewer than the main stem for each main-stem leaf below
  its own (on a 16-leaf main stem, T1 has 15 leaves and T6 has 10), so the final leaves of all
  tillers appear together. Every tiller ends in a panicle, so a plant has `tiller_count` + 1
  panicles.
- **Crown.** The lowest six main-stem internodes do not elongate (8 mm each), so the lowest leaves
  and all tillers emerge at the soil surface; the next two are transitional. As of helios-core
  1.3.93 this makes the main stem 0.98 m tall at maturity instead of 1.34 m.
- **Orientation.** A tiller leans out over its subtending leaf, within the main stem's leaf plane,
  leaving the main stem at 15-30 degrees and returning by gravitropism to 10-20 degrees from
  vertical by maturity; the lean of the plant (see Sorghum plant-to-plant variation below) adds to
  or takes from this. These angles are estimates; they are set by the `"tiller"` shoot type and
  can be changed with `getCurrentShootParameters("tiller")` / `defineShootType("tiller", ...)`.

### Sorghum plant-to-plant variation

As of helios-core 1.3.96, plants of a library sorghum plot do not stand identically, so their heads
are no longer all directly above their bases at the same height:

- **Lean.** Each plant is tipped 1-6 degrees from vertical at its base, toward a random direction.
  Its culm above is straight (the `"mainstem"` shoot type's `gravitropic_curvature` is now 0), and
  its tillers grow off the leaning crown and lean with it. The two leaf ranks stay opposite.
- **Head.** The peduncle is tipped 0-6 degrees off the culm in a random direction (peduncle pitch
  and yaw) and nods by up to 12 degrees over its length (a curvature of 0 to -40 degrees per
  meter). The panicle follows the tip of the peduncle.
- **Height.** The main-stem `internode_length_max` is drawn for each plant within +/-10% of
  0.075 m. It scales only the elongated internodes, so plant height varies by about +/-4%.

These are estimates from field plots, since no measurements were found for field sorghum. They are
set by the `"mainstem"` shoot type and its phytomer parameters, except the lean, which is set when
the plant is built.

### Rice panicle

As of helios-core 1.3.95 the rice panicle is generated procedurally, with every spikelet resolved
as its own small mesh. A rachis bears primary branches, the lowest close together at the panicle
base; a primary branch carries short secondary branches on its lower part and spikelets directly
on its upper part, and each spikelet stands on a short pedicel.

The panicle changes through three stages, each its own prototype. At heading it stands erect and
green with its branches held against the rachis. At anthesis it is green and upright with spread
branches, and anthers hang from a fraction of its spikelets (`RiceFloweringPaniclePrototype`). As
it ripens the rachis bends over under the weight of the grain, the branches hang, and the hulls
take their ripe color (`RicePaniclePrototype`). A panicle does not change after the ripening
prototype replaces the flowering one, so `ripeness` sets the color for the whole of grain fill.

The defaults describe a modern semi-dwarf irrigated cultivar: a 24 cm panicle with about 10
primary branches and 100-170 spikelets, and about 6,000 triangles when ripe. The insertion angles,
droop, pedicel and filament lengths and all colors are read from photographs rather than
measurements.

`panicle_type` is applied first: 0 gives an erect, short, dense panicle (as in the dep1 types), 0.5
the defaults below, and 1 a long, lax panicle with freely hanging branches, with values in between
blending linearly between neighbouring presets. Each other key then overrides one field.

| Build parameter | Default | Range | Meaning |
|---|---|---|---|
| `panicle_type` | 0.5 | 0-1 | Preset (erect, default, lax) |
| `panicle_length` | 0.24 | 0.05-0.6 m | Length from the panicle base to its tip |
| `panicle_length_variation` | 0.06 | 0-0.3 | Coefficient of variation of panicle length |
| `rachis_droop` | 75 | 0-180° | Angle through which the rachis of a ripe panicle turns from base to tip |
| `branch_count` | 10 | 1-40 | Mean number of primary branches |
| `branch_count_variation` | 0.12 | 0-0.5 | Coefficient of variation of the number of primary branches |
| `branch_length_base`, `branch_length_tip` | 0.115, 0.045 | 0.01-0.4, 0.005-0.4 m | Length of the lowest and uppermost primary branches |
| `branch_length_variation` | 0.12 | 0-0.5 | Coefficient of variation of primary branch length |
| `branch_angle_base`, `branch_angle_tip` | 24, 12 | 0-90° | Insertion angle of the lowest and uppermost primary branches on a ripe panicle |
| `branch_hang` | 0.85 | 0-1 | How far a primary branch of a ripe panicle turns toward hanging |
| `branch_bare_fraction` | 0.07 | 0-0.9 | Fraction of each primary branch, from its base, that bears nothing |
| `secondary_branches_per_primary` | 2.5 | 0-10 | Mean number of secondary branches on the longest primary branches |
| `secondary_zone_fraction` | 0.5 | 0.05-1 | Fraction of a primary branch, from its base, over which secondary branches arise |
| `secondary_branch_length` | 0.017 | 0.003-0.1 m | Length of a secondary branch |
| `spikelets_per_secondary` | 3 | 1-12 | Number of spikelets on a secondary branch |
| `spikelet_spacing` | 0.0055 | 0.002-0.03 m | Distance along a primary branch between successive spikelets |
| `spikelet_length`, `spikelet_width`, `spikelet_thickness` | 7.6, 2.8, 2 mm | 4-15, 1-6, 1-5 mm | Spikelet dimensions |
| `spikelet_size_variation` | 0.05 | 0-0.3 | Coefficient of variation of spikelet size |
| `spikelet_angle` | 12 | 0-60° | Angle of a spikelet from the branch bearing it |
| `spikelet_subdivisions` | 6 | 3-12 | Number of facets around a spikelet |
| `pedicel_length` | 0.0015 | 0-0.015 m | Length of the pedicel |
| `ripeness` | 0.85 | 0-1 | Ripeness of the hulls from 0 (green) to 1 (fully ripe); the top of a panicle ripens first |
| `hull_green_color_r`, `_g`, `_b` | 0.42, 0.54, 0.22 | 0-1 | Hull color of an unripe spikelet, and of all spikelets at heading and anthesis |
| `hull_ripe_color_r`, `_g`, `_b` | 0.72, 0.60, 0.36 | 0-1 | Hull color of a ripe spikelet |
| `hull_color_variation` | 0.08 | 0-0.5 | Coefficient of variation of hull brightness |
| `anther_fraction` | 0.3 | 0-1 | Fraction of spikelets open at anthesis, each hanging six anthers |
| `anther_length`, `anther_width` | 2.2, 0.5 mm | 0.5-6, 0.2-2 mm | Anther dimensions |
| `filament_length` | 4 mm | 0-15 mm | Length of the filament on which an anther hangs |
| `anther_color_r`, `_g`, `_b` | 0.85, 0.78, 0.42 | 0-1 | Anther color |
| `anther_color_variation` | 0.08 | 0-0.5 | Coefficient of variation of anther brightness |

```python
plantarch.loadPlantModelFromLibrary("rice")
plant_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0, 0, 0), 110.0, build_parameters={"panicle_type": 0.2, "panicle_length": 0.2})
```

### Rice tillering

A library rice plant has 12 tillers by default, giving 13 culms. The `tiller_count` build
parameter (0-18) sets the number. Tillers are added in the order they emerge: a tiller appears
from the axil of leaf n of its parent as leaf n+3 appears, starting from main-stem leaf 2, and
secondary tillers grow from the lowest four leaves of a primary tiller. All tillers come from a
crown at the soil surface, where the internodes stay short, and each tiller carries as many fewer
leaves than its parent as it was late in appearing, so the plant comes into head nearly together.
Tillers use the `"tiller"` shoot type. The model has no separate leaf sheath, so its internodes run
from collar to collar.

```python
plantarch.loadPlantModelFromLibrary("rice")
plant_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0, 0, 0), 110.0, build_parameters={"tiller_count": 6})
```

### Maize tassel

As of helios-core 1.3.95 the maize tassel is generated procedurally as a single object, with every
spikelet and anther resolved as its own small mesh. A central axis bears the primary branches over
its lower part and continues above them as the central spike; a few secondary branches leave the
lowest primary branches, and florets at anthesis hang their three anthers below the spikelets. The
tassel is built in meters along +x, so the library maize uses it with a `fruit_prototype_scale` of
1, and its primitives carry the object label `"fruit"`.

The defaults describe a commercial hybrid: 39 cm from the lowest branch to the tip, 10 primary
branches, about 1250 spikelets and 35,000 triangles (the few-branched preset about 20,000, the
many-branched about 63,000). `anther_fraction` is the main lever on cost, followed by the spikelet
densities. Anthesis is not simulated: set `anther_fraction` to 0 for a tassel before or well after
pollen shed.

`tassel_type` is applied first: 0 gives the few-branched preset (6 stiff, erect branches and a
long central spike), 0.5 the defaults, and 1 the many-branched preset (22 long, spreading
branches), with values in between blending linearly. These are points on a continuum, not
recognized tassel classes. Each other key then overrides one field.

| Build parameter | Default | Range | Meaning |
|---|---|---|---|
| `tassel_type` | (preset) | 0-1 | Preset (few-branched, default, many-branched) |
| `tassel_length` | 0.387 | 0.05-0.8 m | Length from the lowest branch to the tip, excluding the peduncle |
| `tassel_length_variation` | 0.06 | 0-0.3 | Coefficient of variation of length between tassels |
| `tassel_central_spike_fraction` | 0.69 | 0.1-1 | Fraction of the length spanned by the central spike |
| `tassel_axis_curvature` | 8 | 0-90° | Total bend of the axis |
| `tassel_branch_count` | 10 | 0-60 | Mean number of primary branches |
| `tassel_branch_count_variation` | 0.15 | 0-0.5 | Coefficient of variation of the number of primary branches |
| `tassel_secondary_branch_count` | 2 | 0-40 | Number of secondary branches |
| `tassel_branch_length` | 0.2 | 0.02-0.5 m | Length of the longest primary branches |
| `tassel_branch_length_tip_fraction` | 0.5 | 0.1-1 | Length of the uppermost primary branch as a fraction of the longest |
| `tassel_branch_length_variation` | 0.1 | 0-0.5 | Coefficient of variation of primary branch length |
| `tassel_branch_angle_base`, `tassel_branch_angle_tip` | 38, 20 | 0-100° | Insertion angle of the lowest and uppermost primary branches |
| `tassel_branch_droop_base`, `tassel_branch_droop_tip` | 30, 5 | 0-120° | Downward arch of the lowest and uppermost primary branches |
| `tassel_branch_bare_fraction` | 0.12 | 0-0.9 | Fraction of each branch, from its base, that bears no spikelets |
| `tassel_branch_radius` | 0.00095 | 0.0002-0.003 m | Primary branch radius at its base |
| `tassel_spike_spikelet_density` | 14.1 | 1-40 | Spikelets per cm of central spike |
| `tassel_branch_spikelet_density` | 5.2 | 1-20 | Spikelets per cm of branch |
| `spikelet_length`, `spikelet_width`, `spikelet_thickness` | 10.2, 3.2, 2.6 mm | 3-20, 1-8, 1-8 mm | Spikelet dimensions |
| `spikelet_size_variation` | 0.08 | 0-0.3 | Coefficient of variation of spikelet size |
| `spikelet_angle` | 16 | 0-60° | Angle of a spikelet from the axis or branch bearing it |
| `spikelet_subdivisions` | 4 | 3-12 | Number of facets around a spikelet |
| `glume_color_r`, `_g`, `_b` | 0.40, 0.46, 0.24 | 0-1 | Color of the body of the glumes |
| `glume_tip_color_r`, `_g`, `_b` | 0.50, 0.46, 0.27 | 0-1 | Color of the glume tips |
| `glume_color_variation` | 0.1 | 0-0.5 | Coefficient of variation of glume brightness |
| `anther_fraction` | 0.5 | 0-1 | Fraction of spikelets with a floret at anthesis, each hanging three anthers |
| `anther_length`, `anther_width` | 5.5, 1.3 mm | 1-12, 0.3-4 mm | Anther dimensions |
| `filament_length` | 4 mm | 0-20 mm | Length of the filament on which an anther hangs |
| `anther_color_r`, `_g`, `_b` | 0.76, 0.60, 0.30 | 0-1 | Mean anther color |
| `anther_color_variation` | 0.1 | 0-0.5 | Coefficient of variation of anther brightness |

The axis radius and color and the tube subdivisions are not build parameters, because they are
matched to the library peduncle. Tassels are copied from three prototypes per parameter set, so
neighbouring plants differ in branch number and layout.

```python
plantarch.loadPlantModelFromLibrary("maize")
few_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0, 0, 0), 75.0, build_parameters={"tassel_type": 0})
purple_id = plantarch.buildPlantInstanceFromLibrary(
    vec3(0.5, 0, 0), 75.0,
    build_parameters={"tassel_type": 1, "tassel_branch_count": 16,
                      "anther_color_r": 0.4, "anther_color_g": 0.15, "anther_color_b": 0.25})
```

## Shoot, Phenology, and Resource Parameters

Beyond loading a named library model, PyHelios exposes the underlying parameter
structures so shoot growth, phenology, and the carbohydrate/nitrogen resource
models can be inspected and customized.

### Typed parameter model

`pyhelios.plant_architecture_params` provides a typed, discoverable mirror of the
native nested `ShootParameters` / `PhytomerParameters` / `LeafPrototype` structures
(plus the flat `CarbohydrateParameters` and `NitrogenParameters`). Random
distributions are expressed with `RandomParameterFloat` / `RandomParameterInt`
(`.constant(...)`, `.uniform(...)`, etc.), and every object round-trips with
`from_dict()` / `to_dict()`.

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.plant_architecture_params import ShootParameters, RandomParameterFloat
from pyhelios.types import vec3

with Context() as context, PlantArchitecture(context) as plant:
    plant.loadPlantModelFromLibrary("almond")

    # Inspect the current shoot parameters as a typed object
    sp = plant.getCurrentShootParameters("trunk", return_typed=True)
    print(sp.max_nodes)
    print(sp.phytomer_parameters.leaf.pitch.to_dict())

    # Modify and re-register a shoot type (accepts a ShootParameters or a nested dict)
    sp.phytomer_parameters.internode.length_segments = 3
    plant.defineShootType("trunk", sp)
```

A shoot type's child shoot types — the labels it can branch into and their
probabilities — round-trip through `getCurrentShootParameters()` /
`defineShootType()` under the `child_shoot_types` key (helios-core 1.3.84+). One case cannot
be expressed: an explicitly empty list leaves whatever the shoot type being replaced already
carried.

`InflorescenceParameters.inflorescence_maturity_period` (helios-core 1.3.85) sets how many
days an inflorescence takes to expand from its initial quarter size to full size. Zero means it is
already full size when it forms (helios-core 1.3.95+; zero previously deferred like a negative
value, and the rice model now uses it). Its default of `-1` defers to the plant-level fruit-maturity threshold from `setPlantPhenologicalThresholds()`,
which is the right clock for a fruit but not for an inflorescence that finishes elongating long
before the fruit it subtends even sets: the maize library model gives its tassel 6 days, roughly
two months ahead of the ear's grain fill.

`ShootParameters.tortuosity` is the standard deviation, in degrees per metre, of a random
curvature that evolves along the shoot as an Ornstein-Uhlenbeck process in arc length, in
addition to the deterministic `gravitropic_curvature`. Each internode segment is turned by that
curvature times its length, so the shape of a shoot does not depend on how finely its internodes
are subdivided (`internode.length_segments`). Library values range from about 10 degrees/m for
trunks to about 200 degrees/m for very sinuous shoots. Before helios-core 1.3.89 tortuosity was an
angle applied to every internode segment; convert an old value as
tortuosity × `internode.length_segments` / `internode_length_max`.

`ShootParameters.tortuosity_persistence_length` (helios-core 1.3.89, default 0.5 m) is the arc
length over which that random curvature decorrelates: larger values give long, smooth meanders,
smaller values rapid, fine-scale wiggle. Values of zero or less fall back to 0.5 m.

`LeafPrototype.petiolule_length` (helios-core 1.3.89) sets the length of the petiolule -- the
stalk joining a leaflet to the rachis, built when `LeafPrototype.build_petiolule` is true -- as a
fraction of the leaflet's blade length. It is a `dict` keyed by compound-leaf index like
`leaf_texture_file` (0 is the terminal leaflet, negative and positive indices the lateral leaflets
on either side counted from the tip); a single entry applies to every leaflet, and the default is
`{0: 0.05}`. The petiolule's radius is not a parameter: it is taken from the petiole where the
leaflet attaches. Petiolule primitives are labelled `"petiolule"`, drawn with the petiole's
material, and not counted as leaf area.

`ShootParameters.girth_area_factor` is the internode cross-sectional area (cm²) per m² of
downstream leaf area. As of helios-core 1.3.89 the downstream leaf area is cumulative: it counts
every leaf ever produced above the internode and is not reduced when leaves drop or branches are
shed (the pipe model with disused pipes retained), so old basal wood is thicker than its current
canopy alone would require and a limb tapers as the square root of the leaf area it has supported.
Because the total grows every season, perennial species need a much smaller factor than a model
driven by the current canopy would.

Committing a shoot type with `defineShootType()` stores the
values it was given without re-drawing any random parameter, so reading a shoot type and writing it
straight back unchanged leaves the model, and the random stream, unchanged (helios-core 1.3.89+).
Phytomer parameters are instead re-drawn each time a phytomer is created, so that phytomers on the
same shoot vary.

`getCurrentShootParameters()` returns a plain nested `dict` by default; pass
`return_typed=True` to get a `ShootParameters` object. The returned structure
surfaces the full `phytomer_parameters` sub-structure (internode, petiole, leaf,
peduncle, inflorescence, and the leaf prototype). `defineShootType()` accepts
either a nested `dict` or a `ShootParameters`.

`phytomer_parameters.peduncle.yaw` (helios-core 1.3.90) is the angle in degrees by which a
peduncle is turned about its parent internode, away from the side of the node its leaf is on. At 0,
the default, the peduncle leaves the node from the leaf axil; at 180 it is opposite the leaf, as a
grapevine cluster is (the `grapevine_VSP` and `grapevine_Wye` models set 180).

`phytomer_parameters.peduncle.color` is, for a terminal inflorescence on a herbaceous stem whose
peduncle continues the culm, the color at the top of the peduncle: as of helios-core 1.3.93 the
color is blended along the peduncle from the internode color at its base, so it meets the culm
without a step. A lateral peduncle, or one on a woody stem, is this color throughout.

#### Spectral class maps

A class map is an image, matched to an organ's texture, that divides the texture into classes
(such as the midrib and lamina of a leaf, or the lighter and darker parts of bark), each of which
the radiation model can give its own spectrum. Three parameters (helios-core 1.3.96+) attach a
class map to an organ's texture. PlantArchitecture records the class map's path on each primitive
that covers a class, as the primitive data `"spectral_class_map"`:

| Parameter | Type | Used by |
|---|---|---|
| `LeafPrototype.leaf_class_map_file` | `dict` keyed by compound-leaf index, like `leaf_texture_file` | `LeafOptics.run()` / `LeafOptics.runFromObjectData()`, which give each class the leaf's PROSPECT properties scaled by that class's factors |
| `InternodeParameters.image_class_map_file` | `str` | `RadiationModel.applySpectralClassMaps()`, which scales the bark spectrum by each class's brightness |
| `InflorescenceParameters.fruit_class_map_file` | `str` | `RadiationModel.applySpectralClassMaps()`, for the fruit's texture; cannot be combined with a specular surface layer on the fruit |

The library models set the following:

- `sorghum`, `maize` and `wheat`: `leaf_class_map_file` = `SorghumLeaf_classes.png`, which picks out
  the pale midrib of their leaf photograph.
- `apple` and `apple_fruitingwall`: `leaf_class_map_file` = `AppleLeaf_classes.png` (16 classes) and
  `image_class_map_file` = `AppleBark_classes.png` (8 classes, relative to `bark_reflectivity_0000`).
  A fruit class map (`AppleFruit_classes.png`) is shipped but not set, because the apple fruit
  carries a specular surface layer instead.

Leaves are given their class spectra by LeafOptics (see the [LeafOptics documentation](plugin_leafoptics.md));
bark and fruit by one call to `RadiationModel.applySpectralClassMaps()` after the plants are built,
which leaves leaf primitives alone, so a whole plant can be passed (see
[Spectral Textures](plugin_radiation.md#RadSurfaceClassMap) in the radiation documentation):

```python
from pyhelios import Context, PlantArchitecture, RadiationModel, LeafOptics
from pyhelios.types import vec3

with Context() as context, PlantArchitecture(context) as plantarch:
    plantarch.loadPlantModelFromLibrary("apple")
    plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 1200)
    plant_uuids = plantarch.getAllPlantUUIDs(plant_id)

    with LeafOptics(context) as leafoptics:
        leafoptics.run(plant_uuids, leafoptics.getPropertiesFromLibrary("default"), "apple_leaf")  # class-mapped leaves get a spectral texture

    with RadiationModel(context) as radiation:
        radiation.applySpectralClassMaps(plant_uuids)   # bark
        radiation.updateGeometry()
```

A class map must match its texture. Replacing the leaf texture of a model that sets
`leaf_class_map_file` with an image of another resolution or outline, or giving it a
`leaf_texture_series` (which cannot be combined with a leaf class map), raises an error unless
`leaf_class_map_file` is cleared or replaced with a class map for the new texture. Likewise clear
`image_class_map_file` if a model's bark texture is replaced:

```python
plantarch.loadPlantModelFromLibrary("sorghum")
sp = plantarch.getCurrentShootParameters("mainstem", return_typed=True)
proto = sp.phytomer_parameters.leaf.prototype
proto.leaf_texture_file = {0: "MyLeaf.png"}
proto.leaf_class_map_file = {}           # the library class map no longer matches the texture
plantarch.defineShootType("mainstem", sp)
```

Class maps for other textures can be made with the scripts in `utilities/leaf_class_maps` in
helios-core (`fit_classes --surface` for anything that is not a leaf).

#### Leaf texture series and aging

A plant whose leaves all use one image can look artificially uniform. As of helios-core 1.3.95,
`LeafPrototype.leaf_texture_series` gives the prototype several images. It is keyed by
compound-leaf index like `leaf_texture_file` (a single entry applies to every leaflet), and each
value is a list of variants, each variant a list of images:

```python
sp = plantarch.getCurrentShootParameters("mainstem", return_typed=True)
proto = sp.phytomer_parameters.leaf.prototype
proto.leaf_texture_series = {0: [["LeafVariantA.png"], ["LeafVariantB.png"], ["LeafVariantC.png"]]}
proto.unique_prototypes = 6
plantarch.defineShootType("mainstem", sp)
```

Unique prototype k uses variant `k % len(variants)`, and each leaf keeps the variant of the
prototype it draws, so `unique_prototypes` must be at least the number of variants. When set,
`leaf_texture_file` is ignored. Variants may have different outlines. The series is not available
for leaves built from an OBJ model or a custom prototype function, or with `unique_prototypes` = 0,
which raise an error. The variants are not written to the plant structure XML, so set the same
series and `unique_prototypes` before `readPlantStructureXML()`.

A variant can also list the images a leaf passes through as it ages, such as green, yellow and
brown. `LeafPrototype.leaf_texture_stage_ages` gives the leaf age in days at which each image
begins (starting at 0 and strictly increasing), and every variant must have the same number of
images:

```python
proto.leaf_texture_series = {0: [["A_green.png", "A_yellow.png", "A_brown.png"],
                                 ["B_green.png", "B_yellow.png", "B_brown.png"]]}
proto.leaf_texture_stage_ages = [0.0, 40.0, 55.0]
proto.unique_prototypes = 4
```

The images of one variant must have the same resolution and exactly the same transparency, since
they change only the leaf's color; its material, area and shape do not change. The ages are in
the same days as `advanceTime()`. The `rice` library model uses a two-variant, three-stage series.

- `setPlantMinimumLeafTextureStage(plant_id, stage)` moves every leaf of a plant to at least the
  given image, for changes that do not follow leaf age, such as a canopy turning in autumn; 0
  returns each leaf to the image for its age. `getPlantMinimumLeafTextureStage(plant_id)` reads it.
- `optionalOutputObjectData("leaf_texture_stage")` writes the index of the image each leaf
  currently uses as object data (0 for a shoot type without stages), including to leaves that
  already exist.
- **The radiation model does not use image color, only transparency**, so these images change
  how leaves look in the visualizer and exported files but not the radiation they absorb. To give
  each stage its own optical properties, pass one `LeafOpticsProperties` per stage to
  `LeafOptics.runFromObjectData(leaf_uuids, "leaf_texture_stage", stage_properties, label)` after
  each time step.

`PlantArchitecture.generateLeafTextureStages(leaf_texture, output_directory, stage_count, options)`
is a static method (no Context or PlantArchitecture instance needed) that makes the images from
an image of the young leaf, returning the path of each stage starting with the leaf texture
itself. Each pixel changes at its own point in the aging, so color spreads across the leaf as a
front, and the images keep the leaf's transparency (PNG output for a transparent leaf texture,
JPEG otherwise). `LeafTextureStageOptions` controls what the leaf turns into
(`senescence_colors`, a list of `RGBcolor`, by default yellow then brown, or `senesced_textures`,
images to blend into), which parts turn first (by default from the margin inward with random
patches set by `patchiness` and `noise_seed`, or an `onset_map` image in which black turns first),
and how sharp the front is (`transition_width`). The defaults are for appearance and are not
calibrated to any species. Images of the same name in `output_directory` are overwritten.

```python
from pyhelios import LeafTextureStageOptions

variant_a = PlantArchitecture.generateLeafTextureStages("TomatoLeaf_blade.png", "stages_A", 6)
variant_b = PlantArchitecture.generateLeafTextureStages(
    "TomatoLeaf_blade.png", "stages_B", 6, LeafTextureStageOptions(noise_seed=1))

proto.leaf_texture_series = {0: [variant_a, variant_b]}
proto.leaf_texture_stage_ages = [0.0, 30.0, 36.0, 42.0, 48.0, 54.0]
proto.unique_prototypes = 4
plantarch.defineShootType("mainstem", sp)
```

#### Leaves without a petiole

A leaf with no petiole, such as a grass leaf, sits directly on the stem. It is defined by a
`petiole.length` of exactly 0 (helios-core 1.3.93+; previously 0 gave a minimal petiole posed like
any other). None of the other petiole parameters are then used, and:

- The leaf base is at the node.
- `leaf.pitch` is the angle between the base of the blade and the internode rather than relative
  to a petiole, and must be zero or negative: a pitch of -20 gives a blade leaving the stem at
  20 degrees. A positive pitch raises an error.
- The blade is posed in the frame of the stem, with its upper face toward the stem however the
  stem is tilted. A leaf on a petiole is instead turned to face the sky.
- `leaf.roll` turns the blade about its midrib, as for a leaf on a petiole.
- The leaf must be simple (`leaves_per_petiole` of 1); a compound leaf raises an error.

`writePlantStructureXML()` records which leaves have no petiole. A small positive petiole length
instead gives a short petiole, whose leaf is posed from the petiole as usual.

```python
from pyhelios.plant_architecture_params import RandomParameterFloat

# Maize leaves already have no petiole; change their angle off the culm through leaf.pitch
plantarch.loadPlantModelFromLibrary("maize")
sp = plantarch.getCurrentShootParameters("mainstem", return_typed=True)
sp.phytomer_parameters.petiole.length = RandomParameterFloat.constant(0.0)        # no petiole
sp.phytomer_parameters.leaf.pitch = RandomParameterFloat.uniform(-25.0, -12.0)    # 12-25 degrees off the culm
plantarch.defineShootType("mainstem", sp)
```

Shoot type labels are species-specific — bean defines `unifoliate`/`trifoliate`,
almond defines `trunk`/`scaffold`/`proleptic`/`sylleptic`/`spur`. There is no generic
`"stem"` type. Rather than guessing, list them:

```python
plantarch.listShootTypeLabels()                      # currently loaded model
plantarch.listShootTypeLabels(plant_model="bean")    # without loading it
plantarch.listShootTypeLabels(plant_id=plant_id)     # as built into a plant
```

`getAvailablePlantModels()` lists the species names those take.

### Leaf droop and blade shape

A leaf blade is treated as a cantilever loaded by its own weight: it points along the
shoot's growing direction while it is small and stiff, and bends over as it grows and
its self-weight moment increases. Five `LeafPrototype` parameters control this.

| Parameter | Default | Effect |
|---|---|---|
| `flexibility` | 0.0 | Dimensionless bending compliance. 0 is a rigid blade; larger values droop more for the same size. |
| `flexibility_taper` | 1.0 | How much more compliant the blade is at its tip than at its base. 1 is uniform stiffness; roughly 10-150 gives the straight-base/curved-tip shape of a grass blade. |
| `flexibility_aging` | 0.0 | Timescale in days over which a mature blade keeps softening after it has stopped growing. 0 disables ageing, so droop follows from leaf size alone. |
| `flexibility_aging_max` | 4.0 | Ceiling on the ageing multiplier, so an old leaf cannot hang straight down. |
| `longitudinal_curvature_exponent` | 4.0 | How the longitudinal curvature is distributed along the blade: the midrib has turned through `longitudinal_curvature * x**exponent` at a fraction `x` along it. Around 2 gives a continuously arcing blade; the angle at the tip is unchanged by this, but a blade that bends late rises less. |

```python
from pyhelios.plant_architecture_params import ShootParameters, RandomParameterFloat

sp = plant.getCurrentShootParameters("trunk", return_typed=True)
leaf = sp.phytomer_parameters.leaf.prototype
leaf.flexibility = RandomParameterFloat.uniform(1.2, 1.8)
leaf.flexibility_taper = RandomParameterFloat.constant(40.0)
plant.defineShootType("trunk_droopy", sp)
```

`longitudinal_curvature` is the angle in radians through which the blade bends along its length,
from base to tip (+ up, - down), and the midrib keeps the blade's length. Before helios-core 1.3.99
it stretched the blade instead of bending it; the same value now curls a blade about
`longitudinal_curvature_exponent + 1` times less, so multiply values set in your own code or saved
in a plant XML file by that factor to keep their look. The library models were rescaled this way.
A non-finite blade shape value in a leaf prototype raises an error.

A leaf placed with `setPetioleLeafGeometry()` or rebuilt by `setPetioleLeafCount()` keeps its
prototype's rest shape and does not droop. `setLeafDroop(plant_id, shoot_id, node_index,
petiole_index, leaf_index, True)` (helios-core 1.3.99+) turns the droop on for one such leaf, giving
it exactly the bend a grown leaf of the same size and orientation has, and it keeps bending as its
orientation changes and its phytomer ages. `False` gives any leaf, grown or placed, its rest shape,
and `doesLeafDroop()` reads the setting back. The leaf keeps its object and primitives, and the
setting is saved by `writePlantStructureXML()`. Turning droop on for a species whose `flexibility`
is zero, or for a blade following a prescribed midrib, raises an error.

```python
plant.setPetioleLeafGeometry(plant_id, shoot_id, node, 0, [leaf_base], [leaf_angles], [leaf_size])
plant.setLeafDroop(plant_id, shoot_id, node, 0, 0, True)   # bend the placed blade under its own weight
```

The blade shape terms are composed in a fixed order. The midrib fold (`midrib_fold_fraction`), the
lateral curvature (`lateral_curvature`) and the roll (`roll_fraction`, see Leaf rolling below)
together give the shape of each cross-section, which is laid out along its arc length from the
midrib so that it never stretches. That cross-section is then bent along the blade by the
longitudinal curvature, given its waves, and finally deflected under the blade's own weight.

`midrib_fold_fraction` is 0 for a flat blade and 1 for one folded shut along its midrib with its
halves raised. As of helios-core 1.3.97 a negative value folds the halves down by as much (-1:
folded shut downward), both in `LeafPrototype` and in `setPetioleLeafShape()`.

> **Note:** As of helios-core 1.3.96, `lateral_curvature` bends the blade across its width without
> stretching it, so the blade keeps its area. It was previously applied as a vertical displacement
> with the width unchanged, which changed blade area (a value of -1 on wheat nearly doubled it).
> Leaf area of species with a non-zero `lateral_curvature` changes accordingly; the blade shape at
> small values is nearly unchanged.

### Leaf rolling

Grasses such as wheat, maize, rice and sorghum roll their leaves under water stress, curling each
blade about its midrib toward its upper surface, and unroll them as the stress eases, over a day
as well as over a drought. A rolled canopy intercepts less light and exposes more soil than an
unrolled one of the same leaf area. Narrowing the blades with `leaf_aspect_ratio` is no
substitute, because it removes leaf area a rolled leaf still has.

`LeafPrototype.roll_fraction` (helios-core 1.3.96+, default 0) wraps each cross-section of the blade
onto a circular arc about the midrib with half-angle `roll_fraction` × π: 0 leaves the blade flat
and 1 brings its two edges together in a closed tube. Wrapping a strip onto a cylinder does not
stretch it, so the blade keeps its area and its texture (including the transparency that gives its
outline), while the area it presents on the plane facing its mean normal falls: to sin(θ)/θ of
the flat area for a strip of uniform width with half-angle θ, which is 2/π = 0.64 at a roll
fraction of 0.5. A blade that narrows toward its ends loses a little less.

```python
from pyhelios.plant_architecture_params import RandomParameterFloat

sp = plantarch.getCurrentShootParameters("mainstem", return_typed=True)
sp.phytomer_parameters.leaf.prototype.roll_fraction = RandomParameterFloat.constant(0.3)
plantarch.defineShootType("mainstem", sp)
```

To roll the leaves of a plant that already exists, the usual case since rolling responds to the
plant's water status as it grows, use `setPetioleLeafRoll()` for one petiole or
`setPlantLeafRoll()` for a whole plant:

```python
# Roll every leaf of the plant halfway toward a closed tube at midday...
plantarch.setPlantLeafRoll(plant_id, 0.5)
# ...and unroll them again in the evening.
plantarch.setPlantLeafRoll(plant_id, 0.0)

# One petiole only
plantarch.setPetioleLeafRoll(plant_id, shoot_id=0, node_index=3, petiole_index=0, roll_fraction=0.4)
```

| Method | Effect |
|---|---|
| `setPetioleLeafRoll(plant_id, shoot_id, node_index, petiole_index, roll_fraction)` | Roll the leaves of one petiole; the phytomer's own copy of the leaf prototype takes the value, so leaves it builds later are rolled too |
| `setPlantLeafRoll(plant_id, roll_fraction)` | Roll every leaf of a plant |

The leaves are reshaped in place: each keeps its object ID and object data (for example the
nitrogen model's `"leaf_nitrogen_gN_m2"`, `"age"` and `"leaf_texture_stage"`), its size,
orientation and position, and the rest of its shape. A drooping leaf is deflected again from its
rolled rest shape, and stays rolled as it continues to grow. A blade needs enough cells across its
width to form the arc, and many grass blades are built with only two; such a blade is re-meshed
finer the first time it is rolled. The leaf keeps its object and object data, but its blade
primitives are replaced, each new one taking the primitive data of the old facet whose part of
the texture it covers; later changes to the roll move the existing vertices only. The roll is
saved by `writePlantStructureXML()` and restored by `readPlantStructureXML()`. Only leaves built
by the procedural leaf prototype can be rolled; an OBJ-loaded leaf, or one built by a custom
prototype function, raises `PlantArchitectureError`.

#### Leaf sweep

`LeafPrototype.sweep_curvature` (helios-core 1.3.101+) is the angle in radians through which a blade
sweeps sideways within its own plane from base to tip, the way a grass blade sweeps like a sabre:
positive to its left seen from its upper side, negative to its right. The blade keeps its length and
area; a distribution centred on zero sweeps leaves to both sides, and the default of 0 leaves every
blade straight. A sweep sharp enough to fold the inner edge back over itself
(`abs(sweep_curvature) * leaf_aspect_ratio / 2 >= 1`) raises an error. `setPetioleLeafSweep(plant_id,
shoot_id, node_index, petiole_index, sweep_curvature)` sweeps the leaves of one petiole of an existing
plant in place, as `setPetioleLeafRoll()` rolls them.

```python
sp = plantarch.getCurrentShootParameters("mainstem", return_typed=True)
sp.phytomer_parameters.leaf.prototype.sweep_curvature = RandomParameterFloat.normal(0.0, 0.3)
plantarch.defineShootType("mainstem", sp)

plantarch.setPetioleLeafSweep(plant_id, shoot_id=0, node_index=3, petiole_index=0, sweep_curvature=0.4)
```

### Per-leaf blade shape

`getLeafShape()` returns the blade shape one existing leaf currently has, as a
`LeafShapeValues` (from `pyhelios.plant_architecture_params`), and `reshapeLeaf()` rebuilds that
leaf's blade to a new shape inside its existing object (helios-core 1.3.96+). `LeafShapeValues`
holds the values the `LeafPrototype` parameters took for that leaf: `aspect_ratio`,
`midrib_fold_fraction`, `longitudinal_curvature`, `longitudinal_curvature_exponent`,
`lateral_curvature`, `petiole_roll`, `wave_period`, `wave_amplitude`, `roll_fraction` and
`sweep_curvature` (helios-core 1.3.101+), plus the lattice fields `subdivisions_x`, `subdivisions_y` and
`lattice_offset`.

```python
shape = plantarch.getLeafShape(plant_id, shoot_id=0, node_index=3, petiole_index=0, leaf_index=0)
shape.roll_fraction = 0.3
shape.lateral_curvature = -0.2
plantarch.reshapeLeaf(plant_id, 0, 3, 0, 0, shape)
```

Start from `getLeafShape()` and change only the fields you want: `subdivisions_y` is the least
number of cells wanted across the blade, while `subdivisions_x` and `lattice_offset` must be the
leaf's own. As with rolling, the leaf keeps its object ID, object data, size, orientation and
position; when the blade already has enough cells across it only its vertices move, and otherwise
it is re-meshed finer. Both methods raise `PlantArchitectureError` for a leaf whose shape was not
recorded (one not built by the procedural leaf prototype).

`canReshapeLeafInPlace(plant_id, shoot_id, node_index, petiole_index, leaf_index, shape)`
(helios-core 1.3.97+) tells beforehand whether `reshapeLeaf()` would keep the leaf's primitives
(`True`) or re-mesh its blade and change their UUIDs (`False`), for a caller that tracks the
primitives. It raises `PlantArchitectureError` for a shape `reshapeLeaf()` would refuse.

```python
shape = plantarch.getLeafShape(plant_id, 0, 3, 0, 0)
shape.roll_fraction = 0.4
if plantarch.canReshapeLeafInPlace(plant_id, 0, 3, 0, 0, shape):
    plantarch.reshapeLeaf(plant_id, 0, 3, 0, 0, shape)
```

Before helios-core 1.3.97 a leaf was displaced the first time it was reshaped, by
`reshapeLeaf()`, `setPetioleLeafShape()`, `setPetioleLeafRoll()` or `setPlantLeafRoll()` (by
about a tenth of its length on library maize and a third on bean, even when reshaped to its own
shape), and leaves reloaded from XML with a recorded shape were placed with the same error. A leaf
reshaped to its own shape now stays where it is.

`setPetioleLeafShape()` (see Reconstruction from Measured Geometry below) also reshapes leaves in
place as of helios-core 1.3.96, and the shape a leaf was given by any of these methods is saved to
and restored from the plant structure XML.

### Laying a blade along a measured midrib

A blade's own shape terms and its droop describe a blade that bends in one plane with a curvature
that varies smoothly from base to tip. A measured blade often does not: a long maize or sorghum
blade rises, arches over and hangs, its curvature changes along it, and it twists.
`setLeafMidrib()` (helios-core 1.3.99+) lays an existing blade along a midrib traced from a scan:

```python
from pyhelios.types import vec3

# Midrib from the base of the blade to its tip, in world coordinates, as many points as the scan resolves
midrib = [vec3(0.0, 0.0, 0.30), vec3(0.05, 0.0, 0.38), vec3(0.12, 0.0, 0.41), vec3(0.18, 0.0, 0.37)]

# Either the blade's twist at each point, as a roll about the midrib in radians...
plant.setLeafMidrib(plant_id, shoot_id, node, 0, 0, midrib, rolls=[0.0, 0.1, 0.2, 0.3])

# ...or the normal of its upper surface at each point, as a point cloud gives it
plant.setLeafMidrib(plant_id, shoot_id, node, 0, 0, midrib, normals=[vec3(0, 0, 1)] * 4)

# Read the blade's midrib back (positions, normals, rolls), for any leaf built by the generic prototype
current = plant.getLeafMidrib(plant_id, shoot_id, node, 0, 0)

plant.hasLeafMidrib(plant_id, shoot_id, node, 0, 0)    # True
plant.clearLeafMidrib(plant_id, shoot_id, node, 0, 0)  # back to the blade's own shape
```

Each row of the blade's lattice across its width is carried rigidly with its station on the
midrib, so the blade keeps its outline (its texture) and cross-section and is bent without being
stretched. The blade takes the midrib's length: a longer or shorter midrib scales the blade, its
width with it.

- **The midrib starts at the base of the blade** (the end of its stalk, for a leaflet that has
  one). The first point is moved onto it, and the rest of the midrib with it; an error is raised if
  it is further than 1 mm or 2% of the midrib's length, whichever is larger.
- **Rolls and normals.** Give at most one. A roll is the twist about the midrib, right-handed about
  the direction from base to tip, measured from the untwisted blade; a normal is the direction of
  the blade's upper surface, ignoring its fold and lateral curvature, and must not be parallel to
  the midrib. Either is interpolated between points. With neither, the blade is untwisted.
- **Exact by any path.** `getLeafMidrib()` returns the midrib, normals and rolls that put the blade
  back as it is; a grown or drooped blade reads rolls of zero.
- **The midrib replaces the droop and the longitudinal curvature.** Droop is turned off while a
  midrib is prescribed, and `clearLeafMidrib()` restores the blade's rest shape, at the size it had
  before, drooping again if it drooped then. `reshapeLeaf()` lays a new cross-section along the
  prescribed midrib.
- **The midrib moves with the leaf.** A joint pose or `setPlantBasePosition()` carries the laid
  blade rigidly, and the petiole's growth is pinned so that `advanceTime()` does not rescale it.
- **Identity and persistence.** The leaf keeps its object and primitives.
  `setPetioleLeafGeometry()` and `setPetioleLeafCount()` rebuild the leaf and discard its midrib.
  The midrib is saved by `writePlantStructureXML()`.
- **Generic blades only.** An OBJ-loaded or custom-built leaf raises an error.

### Petiole droop

The petiole (including the rachis of a compound leaf) is bent as a tapered cantilever
clamped at its insertion, loaded by the weight of the leaflets attached along it. Two
`PetioleParameters` fields control it, and they are independent of the `LeafPrototype`
parameters above: those bend the blade under its own weight, these bend the stalk that
carries it.

| Parameter | Default | Effect |
|---|---|---|
| `flexibility` | 0.0 | Dimensionless bending compliance. 0 keeps the petiole at the shape it was created with; larger values arch it further toward the ground for the same leaflet load. Normalized so that a straight, horizontal, untapered petiole carrying its full-grown leaf weight at the tip turns through this many radians from base to tip, independent of its length. |
| `flexibility_aging` | 0.0 | Timescale in days over which the compliance grows with the phytomer's age: the effective compliance is `flexibility * (1 + age / flexibility_aging)`. A petiole therefore goes on lowering after its leaf has stopped growing, bounded only by the geometry of hanging straight down. 0 disables ageing. |

```python
from pyhelios.plant_architecture_params import ShootParameters, RandomParameterFloat

sp = plant.getCurrentShootParameters("trifoliate", return_typed=True)
sp.phytomer_parameters.petiole.flexibility = RandomParameterFloat.constant(1.5)
sp.phytomer_parameters.petiole.flexibility_aging = RandomParameterFloat.constant(20.0)
plant.defineShootType("trifoliate", sp)
```

The insertion stays clamped, so the petiole keeps leaving the stem at its generated pitch
and the droop appears beyond it as curvature along the length. Bending is inextensible: it
shortens the base-to-tip chord but leaves the centerline arclength alone, so
`getPetioleLength()` reports the same value for a drooping petiole as for a rigid one of
the same age.

Growth drives the bend automatically. Call it yourself only after changing a petiole's
geometry by hand:

| Method | Purpose |
|---|---|
| `bendPetioleUnderLeafWeight(plant_id, shoot_id, node_index, petiole_index)` | Re-bend one petiole for its leaves' current size and its own age |
| `recordPetioleRestShape(plant_id, shoot_id, node_index, petiole_index)` | Record the petiole's current centerline as the undeformed shape the bend starts from |
| `getPetioleFlexibility(plant_id, shoot_id, node_index)` | The flexibility a phytomer's petioles were created with |
| `setPetioleFlexibility(plant_id, shoot_id, node_index, flexibility)` | Replace that flexibility on an existing phytomer; call `bendPetioleUnderLeafWeight()` afterward to move the geometry |

Changing the flexibility of an existing petiole and re-bending it is reversible, so it can be
driven from a state variable such as turgor pressure. `bendPetioleUnderLeafWeight()` does nothing
at a flexibility of exactly zero, so return a bent petiole to its rest shape with a small positive
value. A petiole whose leaves have been posed (by `setLeafNormal()`, `setLeafAngleDistribution()`
or `setPetioleLeafGeometry()`) is not bent unless `include_posed_leaves=True` is passed.
`docs/examples/planthydraulics_wilting_movie.py` uses these to make a tomato plant wilt and
recover over a day.

The bend is always computed from the recorded rest shape rather than the current shape, so
repeated calls cannot accumulate and creep the petiole downward. A petiole whose centerline
was replaced wholesale — by `setPetioleNodePositions()`, for instance — therefore needs
`recordPetioleRestShape()` before it will droop from its new shape. Both are no-ops for a
rigid petiole, one whose centerline was prescribed, or one carrying a leaf posed by
`setPetioleLeafGeometry()`.

\note `leaf_buckle_length` and `leaf_buckle_angle` are **deprecated** as of
helios-core 1.3.84. They bent a leaf by a fixed angle at a fixed station along its
length to approximate the same self-weight droop that is now modelled directly.
Existing code keeps working — a buckle value is converted to an equivalent
`flexibility` — but only while `flexibility` is left at zero, so setting both means
the buckle pair is ignored. Setting either to a non-zero value raises a
`DeprecationWarning`. Set `flexibility` instead.

**A custom shoot type only affects plants you assemble yourself.**
`buildPlantInstanceFromLibrary()` calls a hard-coded builder for the species that
uses that species' own shoot types, so it ignores `defineShootType()` entirely —
including a redefinition of an existing label such as `"trunk"`. To build geometry
that actually uses your parameters, use `addPlantInstance()` followed by
`addBaseStemShoot()` with your shoot type label:

```python
plant.defineShootType("custom_stem", sp)

plant_id = plant.addPlantInstance(vec3(0, 0, 0), 0.0)
plant.addBaseStemShoot(
    plant_id=plant_id,
    current_node_number=5,
    base_rotation=AxisRotation(0, 0, 0),
    internode_radius=0.005,
    internode_length_max=0.05,
    internode_length_scale_factor_fraction=1.0,
    leaf_scale_factor_fraction=1.0,
    radius_taper=0.9,
    shoot_type_label="custom_stem",
)
```

> **Growing a custom-built plant destroys its geometry.** Calling `advanceTime()` on a
> plant assembled with `addBaseStemShoot()` deletes its leaves and petioles. Build the
> plant at the age you want and query it directly, rather than building young and
> growing it forward.

### Phenological thresholds

`setPlantPhenologicalThresholds()` controls the timing of the developmental
stages. Pass `is_evergreen=True` for species that retain leaves through dormancy
rather than shedding them at senescence:

```python
plant.setPlantPhenologicalThresholds(
    plant_id,
    time_to_dormancy_break=60,
    time_to_flower_initiation=90,
    time_to_flower_opening=105,
    time_to_fruit_set=120,
    time_to_fruit_maturity=200,
    time_to_dormancy=280,
    max_leaf_lifespan=180,   # deciduous: ~6 month leaf life
    is_evergreen=False,
)
```

Note that `max_leaf_lifespan` is the eighth parameter and `is_evergreen` the ninth; passing a
boolean positionally in the eighth slot silently sets the leaf lifespan instead.

A plant that never has `setPlantPhenologicalThresholds()` called on it — one built through the
manual API, or restored from a plant structure XML file written before phenology was recorded —
schedules no phenology at all. It grows without entering dormancy and without flower or fruit
stages, rather than being defoliated. `disablePlantPhenology(plant_id)` puts a plant back into
that state explicitly, which is useful for a plant that had thresholds set earlier:

```python
plant.disablePlantPhenology(plant_id)
```

Avoid calling it on a plant that already has fruiting buds: a later time step can compute a negative
fruit scale factor. A plant that never had thresholds set is already in the no-phenology state and
does not need this call.

### Spreading phenological events within a plant

By default every shoot of a plant breaks dormancy on the same day and every floral bud reaches each
stage on the same day, so an almond or apple tree blooms in a single day.
`setPlantPhenologicalSpread(plant_id, budbreak_duration, flowering_duration,
fruit_maturity_duration)` (helios-core 1.3.99+) spreads each event over a window of days. Each shoot
or bud draws its own delay from a normal distribution truncated to `[0, duration]` (mean
`duration/2`, standard deviation `duration/4`), and the thresholds then mark when the first shoot or
bud reaches the event. A duration of 0 restores the default.

| Duration | What is spread |
| -------- | -------------- |
| `budbreak_duration` | The day each shoot breaks vegetative dormancy. Floral buds still wake at the plant's dormancy break, so flowers can open before the leaves. Must be less than `time_to_dormancy`. |
| `flowering_duration` | The day each floral bud makes its first reproductive transition after it becomes active (flower initiation, opening or fruit set, whichever the thresholds enable first); the later stages follow at their usual intervals. |
| `fruit_maturity_duration` | How much longer than `time_to_fruit_maturity` each fruit may take to reach full size. |

```python
# Leaf-out over 10 days, flowers opening over 12, fruit taking up to 5 days longer to size
plant.setPlantPhenologicalSpread(plant_id, 10, 12, 5)
```

A delay is drawn when the shoot or bud reaches the point it applies to, so a spread affects only
events still to come. The library sets a flowering duration of 8 days for the almond models, 15 for
`"apple"` and `"apple_fruitingwall"`, and 8 for the grapevine models (which have no flower stage, so
the spread falls on fruit set); their mean bloom date is a few days later than before 1.3.99.

As of helios-core 1.3.99, `ShootParameters.vegetative_bud_break_time` is counted from when the bud
became active (created or woken by dormancy break) rather than from the age of its node, is drawn
separately for each bud when it is a distribution, and after a dormancy also delays the first new
node at a shoot's tip, so it sets the delay from the end of dormancy to leaf-out.

Phenological thresholds are written to and read back from plant structure XML by
`writePlantStructureXML()` and `readPlantStructureXML()`, so a restored plant keeps the timing it
was built with. The tags are optional on read, so files written before they existed still load and
fall back to scheduling no phenology.

### Maximum plant age

`setPlantMaxAge()` sets the age in days beyond which `advanceTime()` stops advancing a plant and
its geometry becomes static. `getPlantMaxAge()` reads it back.

```python
plantarch.setPlantMaxAge(plant_id, 1460.0)   # an apple tree's four-year window
print(plantarch.getPlantMaxAge(plant_id))
```

The default is 999 days. Every plant model in the library sets its own value as part of its
builder, but a plant assembled manually with `addPlantInstance()` keeps the default and so
silently stops growing after 999 days — a long simulation that appears to plateau for no reason
is usually this. Setting a maximum age below the plant's current age is permitted and freezes the
plant at its current form.

### Branch shedding and growth priority in perennials

As of helios-core 1.3.89, perennial plants that cycle through winter dormancy are shaped by two
processes applied once per season, at the dormancy boundary. Neither requires per-species
parameters.

- **Shade-driven branch shedding.** Each plant carries a coarse voxel grid into which every leaf
  deposits "shadow" (the shadow-propagation model of Palubicki et al. 2009, a cheap surrogate for
  light interception with no ray tracing), captured at the season's peak leaf area. A fine branch
  is judged by the mean light reaching all the foliage it supports, on its own leaves and those of
  the shoots it carries, relative to the mean over the whole plant; poorly lit branches are shed
  stochastically, less readily the larger their share of the plant's leaf area. A branch must
  survive at least one full season in leaf before it can be shed. (Before helios-core 1.3.90 a
  branch was judged by the light at its tip against a fixed level, and fine branches low in the
  crown were thinned separately; that thinning no longer runs.)
- **Growth priority.** The laterals of each parent are ranked by the light their tips receive; the
  best-lit are promoted, gaining node budget, internode length and bud-break probability over
  successive seasons, while the rest are demoted, so dominant laterals develop into limbs.

Both act only on shoots of type `"proleptic"` or `"sylleptic"`; every other shoot type is treated
as structural wood (trunk, scaffolds) and is exempt, so a model whose fine shoots use other shoot
type names is neither shed nor reprioritized. Pistachio scaffolds use a `"scaffold"` shoot type as
of helios-core 1.3.90 for this reason; they were previously `"proleptic"` and could be shed whole. In native Helios neither process runs when the
carbohydrate model is enabled (which prunes branches on carbon starvation instead); PyHelios does not
currently expose enabling the carbohydrate model, so they always apply. Together they reduce the leaf area of
the perennial tree models to roughly 55-60% of earlier versions; annuals, eastern redbud and
grapevines are unchanged.

`getShadowLightExposureAtPoint(plant_id, position)` reads a plant's current shadow grid at a
world position, returning the local light exposure from 0 (fully shaded) to 1 (unshaded) that
drives the shedding decision. It returns 1 before the plant has a canopy. It is intended for
inspecting and testing the shedding model, not as a radiation calculation.

`getSeasonPeakLightExposureAtPoint(plant_id, position)` (helios-core 1.3.93) reads instead the
shadow grid captured at the plant's most recent seasonal peak canopy. Through dormancy, when a
deciduous plant has no leaves and `getShadowLightExposureAtPoint()` is 1 everywhere, it still
gives the light each point stood in over the past summer. It returns 1 before the plant's first
season in leaf, or when the carbohydrate model is active. The `apple` and `apple_fruitingwall`
models use it to set flower-bud formation: a cluster in deep shade the previous summer forms no
flowers, one in partial shade a proportional share, and one in full light all of them.

```python
exposure = plantarch.getShadowLightExposureAtPoint(plant_id, vec3(0.2, 0.0, 1.5))
last_summer = plantarch.getSeasonPeakLightExposureAtPoint(plant_id, vec3(0.2, 0.0, 1.5))
```

### Carbohydrate and nitrogen model parameters

`getDefaultCarbohydrateParameters()` and `getDefaultNitrogenParameters()` return
the C++ default-constructed template (a flat `dict`, or a typed object with
`return_typed=True`) to modify and apply to a plant instance via
`setPlantCarbohydrateParameters()` / `setPlantNitrogenParameters()`. The native
API has no per-plant getter for these, so the get methods return the default
template rather than the values currently in effect on a specific plant.
`getPlantAvailableNitrogen(plant_id)` reports the nitrogen (g N) in a plant's available pool.

As of helios-core 1.3.96 the nitrogen a plant gives its fruit, from the available pool or
remobilized from its leaves, is tracked: `getPlantFruitNitrogen(plant_id)` returns it (g N, since
the plant's nitrogen pools were initialized, including fruit since removed), and
`getPlantRootNitrogen(plant_id)` returns the nitrogen allocated to the roots
(`NitrogenParameters.root_allocation_fraction` of what was given to the plant). Together with the
available pool and the nitrogen of the leaves (`"leaf_nitrogen_gN_m2"` object data times leaf
area), these account for all the nitrogen given to the plant, less what left with shed leaves.
Previously fruit nitrogen left the plant's budget untracked. Fruit demand that neither the pool
nor the leaves can meet goes unmet: the fruit simply receives less.

```python
fruit_N = plantarch.getPlantFruitNitrogen(plant_id)       # g N
root_N = plantarch.getPlantRootNitrogen(plant_id)         # g N
pool_N = plantarch.getPlantAvailableNitrogen(plant_id)    # g N
```

These getters read the pools of the native nitrogen model, which is driven by
`enableNitrogenModel()`, `addPlantNitrogen()` and `initializeNitrogenPools()` (see below).

Fruit nitrogen demand follows the growth of the fruit's mesh surface area, which has two
consequences. For a compound fruit such as a wheat ear, the mesh area is several times its
silhouette, so `fruit_N_area` is a calibration constant per unit mesh area rather than a
measurable nitrogen content. And demand arises only while the fruit grows in size, so a fruit that
reaches full size early and then fills, such as a cereal ear, demands its nitrogen while it expands
and none during grain fill.

The carbohydrate defaults are `carbon_conductance_down` 0.95, `carbon_conductance_up` 0.475 and
`carbohydrate_pruning_threshold` 0.025 g C/g DW (the native documentation gave 0.9, 0.18 and 0.01
before helios-core 1.3.95).

As of helios-core 1.3.95 the nitrogen model also remobilizes nitrogen from older leaves to younger
fully expanded leaves below `target_leaf_N_area`, after the demand of expanding leaves and fruit is
served. Previously a leaf that expanded while the plant had no nitrogen to give it stayed depleted,
so a nitrogen-limited plant could end with its youngest leaves lowest in nitrogen per area.

helios-core 1.3.88 reworked leaf senescence and remobilization: `remobilization_age_threshold` was
removed, and `leaf_remobilization_rate`, `leaf_senescence_duration_fraction` and
`stress_senescence_advance_fraction` were added. `setPlantNitrogenParameters()` rejects a dict with
a key that is not a nitrogen parameter, so a dict written for an earlier release fails instead of
silently losing the removed field.

```python
from pyhelios.plant_architecture_params import CarbohydrateParameters

carb = plant.getDefaultCarbohydrateParameters(return_typed=True)
carb.SLA = 0.025
plant.setPlantCarbohydrateParameters(plant_id, carb)
```

See `docs/examples/plantarch_phytomer_parameters_sample.py` for a complete,
runnable example.

### Running the nitrogen model

The nitrogen model is off until `enableNitrogenModel()`; it then runs inside every
`advanceTime()`. Start each plant's leaves at a nitrogen content per unit leaf area with
`initializeNitrogenPools(initial_leaf_N_area)` (all plants) or
`initializePlantNitrogenPools(plant_id, initial_leaf_N_area)`, in g N/m², and apply
fertilizer with `addPlantNitrogen(plant_id, amount_gN)`, which also takes a list of plant
IDs and adds the amount to each. Applied nitrogen is split between the plant's root pool
(`root_allocation_fraction`) and its available pool, from which expanding leaves and fruit
draw it.

The model's state is written as object data each time step: `leaf_nitrogen_gN_m2` on every
leaf object and `nitrogen_stress_factor` (0-1, area-weighted leaf N over its target) on each
of the plant's objects. To make photosynthesis follow leaf nitrogen, enable
`PhotosynthesisModel.enableLeafNitrogenScaling()` (helios-core 1.3.101+), which reads
`leaf_nitrogen_gN_m2`; do not also scale the coefficients by `nitrogen_stress_factor`, which would
count the leaf nitrogen twice. No plugin reads the stress factor itself.

Leaves still expanding are not limited by `max_N_accumulation_rate`, which applies to mature leaves
only (helios-core 1.3.101+): an expanding leaf draws all the nitrogen it needs to reach its target on
its current area, from the available pool and then by remobilization from mature leaves.

#### Light-dependent leaf nitrogen

With `NitrogenParameters(light_dependent_leaf_N=True)` (helios-core 1.3.101+), each leaf's nitrogen
follows the light it absorbs, which builds the decline of nitrogen down a canopy. A leaf's target is
`minimum_leaf_N_area + (target_leaf_N_area - minimum_leaf_N_area) * Q/(Q + leaf_N_light_half_saturation)`,
where Q is a running mean (time constant `leaf_light_history_time_constant`, days) of the PAR it absorbs
per day (mol/m²/day), and its uptake rate is scaled by the same function of its recent light. A leaf
that becomes shaded returns the nitrogen above its target to the plant at `leaf_N_shade_export_rate`
(1/day). Under shortage, remobilization draws on the most shaded leaves first.

Leaf light is collected with `accumulateLeafPAR(duration_hours)`, which reads `"radiation_flux_PAR"`
primitive data (W/m², as the radiation model writes it for a band labelled `"PAR"`, or as your own code
sets it). Call it once per radiation interval, then advance the plants by whole days. The leaves then
carry the object data `leaf_nitrogen_target_gN_m2` and `leaf_mean_daily_PAR_mol_m2_d`.

```python
from pyhelios.plant_architecture_params import NitrogenParameters

plantarch.enableNitrogenModel()
plantarch.setPlantNitrogenParameters(plant_id, NitrogenParameters(light_dependent_leaf_N=True))
plantarch.initializePlantNitrogenPools(plant_id, 1.5)
for day in range(10):
    for hour in range(24):
        # ... set the sun for this hour and run the radiation model's "PAR" band ...
        plantarch.accumulateLeafPAR(1.0)
    plantarch.advanceTime(1.0)
```

```python
plantarch.enableNitrogenModel()
plantarch.initializeNitrogenPools(1.5)          # g N/m2 in every existing leaf
plantarch.addPlantNitrogen(plant_ids, 0.2)      # g N to each plant
plantarch.advanceTime(10.0)

leaf = plantarch.getPlantLeafObjectIDs(plant_ids[0])[0]
leaf_N = context.getObjectDataFloat(leaf, "leaf_nitrogen_gN_m2")
stress = context.getObjectDataFloat(leaf, "nitrogen_stress_factor")
```

## Examples

### Basic Plant Creation

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Load bean model
        plantarch.loadPlantModelFromLibrary("bean")

        # Create plant at origin with 20-day age
        position = vec3(0, 0, 0)
        age = 20.0
        plant_id = plantarch.buildPlantInstanceFromLibrary(position, age)

        print(f"Created bean plant {plant_id} at age {age} days")
```

### Plant Canopy Generation

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Load crop model
        plantarch.loadPlantModelFromLibrary("maize")

        # Create 5x5 canopy
        canopy_center = vec3(0, 0, 0)
        plant_spacing = vec2(0.75, 0.75)  # 75cm spacing
        plant_count = int2(5, 5)          # 5x5 grid
        age = 45.0                        # 45-day-old plants

        plant_ids = plantarch.buildPlantCanopyFromLibrary(
            canopy_center, plant_spacing, plant_count, age
        )

        print(f"Created canopy with {len(plant_ids)} maize plants")
        print(f"Plant IDs: {plant_ids}")
```

> **Reproductive organs appear later than you may expect.** Maize sets its ears at day 58,
> so a 45-day canopy like the one above is vegetative and `getPlantFruitObjectIDs()`
> returns an empty list. Build at 60 days or later to get fruit. Other species have their
> own thresholds — check `setPlantPhenologicalThresholds()` for the model you are using.

### Time-Based Growth Simulation

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Load and create young plant
        plantarch.loadPlantModelFromLibrary("soybean")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 15.0)

        # Simulate growth over time
        growth_days = [5, 10, 5, 8]  # Growth increments

        for days in growth_days:
            print(f"Advancing {days} days...")
            plantarch.advanceTime(days)

            # Get plant components after growth
            object_ids = plantarch.getAllPlantObjectIDs(plant_id)
            uuids = plantarch.getAllPlantUUIDs(plant_id)

            print(f"  Plant now has {len(object_ids)} objects, {len(uuids)} primitives")
```

### Querying Organs

`getPlantLeafObjectIDs()` returns the object ID of every leaf on a plant, and `getPlantLeafBases()` returns each leaf's attachment base position (where it joins its petiole, not the leaf centroid).

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import vec3

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("soybean")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 20.0)

        leaf_ids = plantarch.getPlantLeafObjectIDs(plant_id)   # list of object IDs
        bases = plantarch.getPlantLeafBases(plant_id)          # list of vec3

        print(f"{len(leaf_ids)} leaves; first attaches at {bases[0]}")

        # Leaf object IDs are a subset of the plant's object IDs, so they can be
        # used with any Context object query.
        for leaf_id in leaf_ids[:5]:
            print(context.getObjectPrimitiveUUIDs(leaf_id))
```

> **Do not pair the two results positionally.** `getPlantLeafObjectIDs()` and `getPlantLeafBases()` are built by independent traversals of the shoot tree, so element *i* of one is not guaranteed to describe the same leaf as element *i* of the other. If you need the correspondence, derive the position from the object ID instead — e.g. via `context.getObjectPrimitiveUUIDs(leaf_id)` and the primitive vertices.

Four further getters cover the remaining organ types, all with the same signature and return type:

| Method | Organ |
|---|---|
| `getPlantLeafObjectIDs(plant_id)` | Leaves |
| `getPlantPetioleObjectIDs(plant_id)` | Petioles (stalks attaching leaves to the stem) |
| `getPlantPeduncleObjectIDs(plant_id)` | Peduncles (stalks bearing flowers and fruit) |
| `getPlantFlowerObjectIDs(plant_id)` | Flowers / inflorescences |
| `getPlantFruitObjectIDs(plant_id)` | Fruit |

Each returns object IDs that are a subset of `getAllPlantObjectIDs()`, and the five sets are mutually disjoint — no object is both a leaf and a fruit — so they can be used to partition a plant by organ type.

```python
import numpy as np

fruit_ids = plantarch.getPlantFruitObjectIDs(plant_id)

for fruit_id in fruit_ids:
    uuids = context.getObjectPrimitiveUUIDs(fruit_id)
    # Areas come back as float32; accumulate in float64 to avoid drift.
    area = context.getPrimitiveArea(uuids).sum(dtype=np.float64)
    print(f"fruit {fruit_id}: {area:.4f} m²")

# Partition a plant by organ type
for name in ("Leaf", "Petiole", "Peduncle", "Flower", "Fruit"):
    ids = getattr(plantarch, f"getPlant{name}ObjectIDs")(plant_id)
    print(f"{name}: {len(ids)}")
```

`getPlantInternodeObjectIDs(plant_id, shoot_type_label=None)` returns the stem counterpart: one tube object per shoot that has geometry, optionally only for shoots of one type (it raises if the plant has no shoot of that type). These are disjoint from the leaf, petiole, peduncle, flower and fruit IDs.

> **An empty list is a normal result, not a failure.** The reproductive organs — peduncles, flowers and fruit — exist only once a plant reaches the corresponding growth stage, so a plant built at a young age returns `[]` for them. Flowers additionally disappear as they set fruit, so a mature plant can legitimately report many fruit and no flowers. If you expect an organ and get none, advance the plant further with `advanceTime()` rather than treating the empty list as an error.

### Plant-Level Queries

| Method | Returns |
|---|---|
| `getPlantName(plant_id)` | Plant model label the plant was built from, e.g. `"bean"` |
| `determinePhenologyStage(plant_id)` | `"dormant"`, `"vegetative"`, `"reproductive"` (has flowers or fruit) or `"senescent"` (past 90% of the way to dormancy) |
| `getShootNodeCount(plant_id, shoot_id)` | Current number of nodes on one shoot |
| `getPlantStemHeight(plant_id)` | Vertical extent (m) of the main stem only; `getPlantHeight()` includes everything above it |
| `getPlantBasePosition(plant_ids)` | `vec3` for one plant ID, or a list of `vec3` for a sequence of IDs |
| `setPlantBasePosition(plant_id, base_position)` | Sets where the stem is rooted, moving an already-built plant (see note) |
| `getPlantLeafInclinationAngleDistribution(plant_ids, num_bins, normalize=True)` | Leaf-area-weighted histogram of blade inclination, `num_bins` bins over 0–90° |
| `getPlantLeafAzimuthAngleDistribution(plant_ids, num_bins, normalize=True)` | Leaf-area-weighted histogram of blade azimuth, `num_bins` bins over 0–360° |

The two distributions accept one plant ID or a sequence of IDs pooled into one histogram. With `normalize=True` the bins sum to 1; with `False` they hold leaf area (m²). A plant without leaves gives all-zero bins.

```python
plantarch.loadPlantModelFromLibrary("bean")
plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 30.0)

print(plantarch.getPlantName(plant_id), plantarch.determinePhenologyStage(plant_id))
print(f"stem {plantarch.getPlantStemHeight(plant_id):.2f} m, "
      f"{plantarch.getShootNodeCount(plant_id, 0)} nodes on the main stem")
incl = plantarch.getPlantLeafInclinationAngleDistribution(plant_id, 9)   # 10-degree bins
```

> **`setPlantBasePosition()` moves an already-built plant (helios-core 1.3.93+).** On a plant with no shoots yet (e.g. one from `addPlantInstance()`) it only stores the position, and the first shoot added with `addBaseStemShoot()` is placed there; `getPlantBasePosition()` returns that stored position. On a plant that has been built or grown, it translates the whole plant by the difference between the new and old base positions -- its geometry in the Context, the organ positions stored by the model, its per-plant attraction points, and its cached shading state -- and later growth continues from the new position. Because the Context objects are moved by this call, do not also translate them with `context.translateObject()`, or the plant moves twice. It cannot be called from inside a phytomer creation or callback function. (Earlier versions changed only the reported position and left the geometry where it was built.)

### Multi-Species Simulation

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Create mixed species simulation
        species_positions = [
            ("bean", vec3(-1, 0, 0), 25.0),
            ("maize", vec3(0, 0, 0), 30.0),
            ("soybean", vec3(1, 0, 0), 20.0)
        ]

        plant_ids = []
        for species, position, age in species_positions:
            plantarch.loadPlantModelFromLibrary(species)
            plant_id = plantarch.buildPlantInstanceFromLibrary(position, age)
            plant_ids.append((species, plant_id))
            print(f"Created {species} plant (ID: {plant_id}) at age {age} days")

        # Simulate synchronized growth
        plantarch.advanceTime(21.0)  # Three weeks of growth

        # Analyze final state
        for species, plant_id in plant_ids:
            primitives = plantarch.getAllPlantUUIDs(plant_id)
            print(f"{species} plant {plant_id}: {len(primitives)} primitives")
```

### Error Handling

```python
from pyhelios import Context, PlantArchitecture, PlantArchitectureError
from pyhelios.types import *

with Context() as context:
    try:
        with PlantArchitecture(context) as plantarch:
            # Attempt to load invalid model
            try:
                plantarch.loadPlantModelFromLibrary("nonexistent_plant")
            except PlantArchitectureError as e:
                print(f"Model loading error: {e}")

            # Load valid model
            plantarch.loadPlantModelFromLibrary("bean")

            # Test parameter validation
            try:
                # Invalid age (negative)
                plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), -5.0)
            except ValueError as e:
                print(f"Parameter validation error: {e}")

            # Valid plant creation
            plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 30.0)
            print(f"Successfully created plant {plant_id}")

    except PlantArchitectureError as e:
        print(f"Plugin error: {e}")
        # Error messages include rebuild instructions
```

### Species-Specific Characteristics

Different plant models have unique biological characteristics:

- **Annual crops** (bean, maize, wheat): Complete lifecycle in one growing season
- **Perennial trees** (almond, olive, walnut): Multi-year growth patterns with seasonal cycles
- **Determinant growth** (some beans, tomatoes): Defined growth endpoint
- **Indeterminant growth** (some tomatoes, vines): Continuous growth under favorable conditions

## Pruning and Organ Removal

PlantArchitecture can cut plants after they have been built: removing branches, stripping
leaves, harvesting fruit, and killing buds so an axis stops producing new growth. These are
the same operations the Helios plant library uses internally to shape trained architectures
such as VSP grapevine and espalier apple. Pruned plants keep growing normally when
`advanceTime()` is called afterwards.

### Method Summary

| Method | Effect |
|---|---|
| `pruneBranch(plant_id, shoot_id, node_index)` | Cut a shoot at a node, removing that node, everything distal to it, and every child shoot attached at or above it |
| `pruneSelfIntersectingShoots(plant_id, clearance=0.0)` | Cut the branches whose internodes pass through other internodes of the same plant, removing as little wood as possible; returns the number of cuts (helios-core 1.3.101+) |
| `harvestPlant(plant_id)` | Remove all flowers and fruit from a plant. Leaves are **not** removed |
| `removePlantLeaves(plant_id)` | Remove all leaves from every shoot on a plant |
| `removeShootLeaves(plant_id, shoot_id)` | Remove all leaves from one shoot |
| `removeShootVegetativeBuds(plant_id, shoot_id)` | Mark a shoot's vegetative buds dead, so it can no longer throw new laterals. Despite the name nothing is removed -- the buds stay in place with `BudState.DEAD` |
| `removeShootFloralBuds(plant_id, shoot_id)` | Kill a shoot's floral buds, deleting its flower and fruit geometry |
| `terminateApicalBud(plant_id, shoot_id)` | Stop a shoot's apex adding phytomers. Its vegetative buds are unaffected |
| `getShootVegetativeBudCount(plant_id, shoot_id, state=None)` | Count a shoot's vegetative buds, optionally filtered by `BudState` |

### Cutting a Branch

`pruneBranch()` cuts at a node index within a shoot. Node 0 removes the whole shoot; a higher
index heads the shoot back and keeps the nodes below the cut.

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import vec3

with Context() as context:
    plantarch = PlantArchitecture(context)
    plantarch.loadPlantModelFromLibrary('apple')
    plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 365)

    # Remove a branch and everything growing off it
    plantarch.pruneBranch(plant_id, shoot_id=3, node_index=0)

    # Head back the leader, keeping its lowest 5 nodes
    plantarch.pruneBranch(plant_id, shoot_id=0, node_index=5)

    # The plant continues to grow from what is left
    plantarch.advanceTime(60, plant_id=plant_id)
```

The cut is recursive: pruning a shoot also removes every shoot descended from it, so there is
no need to walk the branch system yourself.

### Removing Self-Intersecting Branches

`pruneSelfIntersectingShoots(plant_id, clearance=0.0)` (helios-core 1.3.101+) removes the
non-physical crossings of a plant's branches, for applications where one part of a plant must not
lie inside another. Only internodes are tested -- not leaves, flowers, fruit or other plants -- and
the overlap a plant is built with (internodes meeting, a shoot emerging inside the stem that bears
it) is not counted. Each crossing is removed by a `pruneBranch()` cut, choosing cuts that remove as
little internode wood as possible; main stems are never cut. It returns the number of cuts.
`clearance` (m) is a gap internode surfaces must keep to not count as intersecting.

```python
cuts = plantarch.pruneSelfIntersectingShoots(plant_id)
```

> **Note:** A pruned shoot currently keeps its ID in `getAllShootIDs()` with a `node_count` of
> 0 rather than disappearing. Traverse with `getShoot()` and treat `node_count == 0` as
> "nothing left here" rather than relying on either behavior.

### Harvesting and Defoliation

`harvestPlant()` removes reproductive organs only; it does not remove leaves.

```python
fruit_before = len(plantarch.getPlantFruitObjectIDs(plant_id))
plantarch.harvestPlant(plant_id)
print(f"Harvested {fruit_before - len(plantarch.getPlantFruitObjectIDs(plant_id))} fruit")

# Leaves survive a harvest -- defoliate explicitly if you want them gone
plantarch.removePlantLeaves(plant_id)
assert plantarch.getPlantLeafObjectIDs(plant_id) == []
```

### Shaping a Trained Architecture

Stripping leaves and killing buds on a shoot is how the plant library builds trunks, cordons
and canes that stay bare:

```python
# Make shoot 0 a clean trunk that will not throw new shoots or fruit
plantarch.removeShootLeaves(plant_id, 0)
plantarch.removeShootVegetativeBuds(plant_id, 0)
plantarch.removeShootFloralBuds(plant_id, 0)
```

### Freezing Old Wood Before Growing Forward

A plant rebuilt from measured geometry -- a QSM, a digitized skeleton -- carries buds on every
node of every branch. Growing it forward without intervention breaks all of them at once, so a
fresh flush appears along the whole interior of the tree instead of only at last year's growth.

Two independent operations control this, and both are needed:

```python
from pyhelios import BudState

terminal = set(plantarch.getTerminalShootIDs(plant_id))
for shoot_id in plantarch.getAllShootIDs(plant_id):
    if shoot_id in terminal:
        continue                                          # last year's growth: leave it alone
    plantarch.terminateApicalBud(plant_id, shoot_id)      # stop the apex extending
    plantarch.removeShootVegetativeBuds(plant_id, shoot_id)  # stop it throwing laterals

plantarch.advanceTime(365.0, plant_id=plant_id)
```

`terminateApicalBud()` kills only the apical meristem, so the shoot stops adding nodes at its tip
but its axillary buds are untouched. `removeShootVegetativeBuds()` does the reverse: it marks
every vegetative bud `BudState.DEAD` -- dead buds are skipped when dormancy breaks -- while
leaving the apex free to extend. Neither implies the other.

Before relying on the result, check that some live buds survived, or the plant cannot grow at all:

```python
live = sum(plantarch.getShootVegetativeBudCount(plant_id, s)
           - plantarch.getShootVegetativeBudCount(plant_id, s, BudState.DEAD)
           for s in plantarch.getAllShootIDs(plant_id))
if live == 0:
    raise RuntimeError("no live vegetative buds remain, so the plant cannot grow")
```

**Count live buds, not dead ones.** `BudState.DEAD` marks both buds that were killed and buds
that have *already broken into a child shoot*, so a dead-bud count is not a count of what you
killed. Buds are never erased from a shoot -- only their state changes -- so the unfiltered
count stays constant and makes a stable denominator.

### Shoot Hierarchy Queries

These queries walk a plant's branching structure. All of them omit shoots that have been
pruned away.

| Method | Returns |
|---|---|
| `getParentShootID(plant_id, shoot_id)` | ID of the shoot this one grew from, or `-1` for the base stem |
| `getShootRank(plant_id, shoot_id)` | Botanical branching order (base stem is 0) |
| `getShootDepth(plant_id, shoot_id)` | Number of steps through the shoot tree to the base stem |
| `getPathToRoot(plant_id, shoot_id)` | Shoot IDs from this shoot to the base stem, inclusive |
| `getChildShootIDs(plant_id, shoot_id)` | Direct children, ordered by the node they attach to |
| `getAllDescendantShootIDs(plant_id, shoot_id)` | Every shoot descended from a shoot, depth-first, excluding the shoot itself |
| `getShootIDsByRank(plant_id)` | Dict mapping branching rank to the shoot IDs at that rank |
| `getShootHierarchyMap(plant_id)` | Dict mapping each shoot with children to those children |
| `getTerminalShootIDs(plant_id)` | Shoots carrying no child shoots |
| `isShootPruned(plant_id, shoot_id)` | Whether a shoot was pruned away entirely |

```python
by_rank = plantarch.getShootIDsByRank(plant_id)
print(f"{len(by_rank.get(1, []))} primary branches, "
      f"{len(by_rank.get(2, []))} secondary")
print(f"{len(plantarch.getTerminalShootIDs(plant_id))} growing tips")
```

**Rank is not depth.** A shoot created by `appendShoot()` continues its parent's axis rather
than branching from it, so it keeps the parent's rank while its depth increases. Use
`getShootRank()` for botanical branching order and `getShootDepth()` for distance through the
shoot tree.

**Pruned shoots keep their IDs.** `pruneBranch()` with `node_index=0` empties a shoot but
leaves it in the plant's tree so that shoot IDs stay stable. Such a shoot is still returned by
`getAllShootIDs()` but has no geometry and cannot be queried for taper, so filter it out when
iterating:

```python
live = [s for s in plantarch.getAllShootIDs(plant_id)
        if not plantarch.isShootPruned(plant_id, s)]
```

### Reconstruction from Measured Geometry

A shoot built with `addBaseStemShoot()`, `appendShoot()` or `addChildShoot()` is extrapolated from
its base rotation and the shoot type's curvature and tortuosity, so it cannot follow a measured
path. helios-core 1.3.85 adds three methods that build organs from caller-supplied geometry
instead, for reconstructing a plant from a QSM, a digitized skeleton, photogrammetry, or a
segmented point cloud.

| Method | Effect |
|---|---|
| `addShootFromNodePositions(plant_id, parent_shoot_id, parent_node_index, node_positions, node_radii, shoot_type_label, growth_shoot_type_label=None, petiole_index=0)` | Build one continuous shoot through the supplied internode node positions; `parent_shoot_id=-1` starts a base stem |
| `setPetioleNodePositions(plant_id, shoot_id, node_index, petiole_index, node_positions, node_radii)` | Prescribe the centerline of one petiole on an existing phytomer |
| `appendShootFromNodePositions(plant_id, parent_shoot_id, node_positions, node_radii, shoot_type_label, growth_shoot_type_label=None)` | Build a measured shoot that continues the axis of its parent shoot from the tip of its last node (1.3.97+) |
| `setPetioleLeafGeometry(plant_id, shoot_id, node_index, petiole_index, leaf_bases, leaf_rotations, leaf_sizes, leaf_stalk_lengths=None, leaf_stalk_bases=None)` | Prescribe the base position, orientation and size of every leaf on a petiole, and optionally each leaflet's stalk length and where its stalk leaves the petiole (1.3.97+) |
| `setPetioleLeafCount(plant_id, shoot_id, node_index, petiole_index, leaf_count)` | Change the number of leaves (leaflets) on one petiole, rebuilding them procedurally |
| `setPetioleShape(plant_id, shoot_id, node_index, petiole_index, outward_direction, pitch_degrees, curvature, length)` | Regenerate one petiole from its own pitch, curvature (degrees per meter) and length, leaning toward `outward_direction`, and rebuild its leaves on it (1.3.95+) |
| `setPetioleLeaflets(plant_id, shoot_id, node_index, petiole_index, leaf_count, leaflet_offset, leaflet_scale, prototype_scale, intercalary_leaflet_scale=-1.0)` | Rebuild one petiole's leaflets with their own count, spacing, size ratio and terminal size; a spacing too large for the count is refused (1.3.95+). `intercalary_leaflet_scale` (1.3.96+) gives the leaf intercalary leaflets of its own size, or none with 0; the default of -1 inherits the shoot type's |
| `setPetioleLeafletAngles(plant_id, shoot_id, node_index, petiole_index, pitch_degrees, yaw_degrees, roll_degrees)` | Rebuild one petiole's leaflets turned by their own pitch, yaw and roll (1.3.95+) |
| `setPetioleLeafletAngleOffsets(plant_id, shoot_id, node_index, petiole_index, pitch_offsets_degrees, yaw_offsets_degrees, roll_offsets_degrees)` | Turn each leaflet of one petiole by its own offset, so the members of a pair need not mirror each other (1.3.95+); the terminal leaflet's yaw offset is honored and the offsets are saved to the plant structure XML as of 1.3.97 |
| `setPetioleLeafShape(plant_id, shoot_id, node_index, petiole_index, aspect_ratio, longitudinal_curvature, lateral_curvature, midrib_fold_fraction)` | Reshape one petiole's leaflets in place with their own blade aspect ratio, curvatures and midrib fold (1.3.95+); `midrib_fold_fraction` runs from -1 (halves folded down) to 1 (halves folded up), negative values as of 1.3.97 |
| `setLeafDroop(plant_id, shoot_id, node_index, petiole_index, leaf_index, droops)` / `doesLeafDroop(...)` | Turn the self-weight droop of one leaf on or off, so a placed leaf can droop as a grown one does (1.3.99+) |
| `setLeafMidrib(plant_id, shoot_id, node_index, petiole_index, leaf_index, midrib, rolls=None, normals=None)` | Lay one blade along a measured midrib polyline, twisted by rolls or normals (1.3.99+); see [Laying a blade along a measured midrib](#laying-a-blade-along-a-measured-midrib) |
| `getLeafMidrib(...)` / `clearLeafMidrib(...)` / `hasLeafMidrib(...)` | Read a blade's midrib back as a `LeafMidrib`, return it to its own shape, or ask whether it follows a prescribed midrib (1.3.99+) |
| `setPetioleTipPosition(plant_id, shoot_id, node_index, petiole_index, tip_position)` | Bend and lengthen a petiole of a grown plant so its tip reaches a point, keeping its joint angles (1.3.99+) |
| `setShootInternodeLengthMax(plant_id, shoot_id, internode_length_max)` | Target length of internodes grown at the apex of an existing shoot |
| `isShootGeometryPrescribed(plant_id, shoot_id)` | Whether a shoot was built from prescribed node positions |

helios-core 1.3.87 adds per-phytomer control over what an organ is growing *toward*, which is
what hands an organ built from measured geometry back to the growth model at the size it was
measured.

| Method | Effect |
|---|---|
| `getPetioleLength(plant_id, shoot_id, node_index, petiole_index=None)` | Current petiole arclength (m); the phytomer mean when `petiole_index` is omitted |
| `scalePetioleMaxLength(plant_id, shoot_id, node_index, scale_factor)` | Scale the fully-elongated length every petiole on the phytomer grows toward, leaving present lengths alone |
| `setPetioleScaleFraction(plant_id, shoot_id, node_index, petiole_index, fraction)` | Set one petiole's length as a fraction of fully elongated, leaving its leaves' size alone |
| `setPetioleAndLeafScaleFraction(plant_id, shoot_id, node_index, petiole_index, petiole_fraction, leaf_fraction)` | Set petiole length and leaf size together, each as its own fraction, in one pass |
| `scaleLeafSizeMax(plant_id, shoot_id, node_index, scale_factor)` | Scale the size every leaf on the phytomer is expanding toward, leaving the blades where they are |
| `setLeafNormal(plant_id, shoot_id, node_index, petiole_index, leaf_index, target_normal)` | Re-aim one leaf's blade at a world-space direction |

`getPetioleLength()` reports the length **right now**, not the mature length the petiole is
growing toward, so it rises as the petiole elongates — the opposite convention to the leaf
readers, which report the size a leaf is expanding toward. It is an arclength rather than a
base-to-tip distance. Petioles at one node are parallel structures rather than segments in
series, so their lengths are not additive and the no-index form returns their mean; a phytomer
with no petiole reports `0.0`.

A petiole elongates on its shoot's internode rate rather than the leaf expansion rate, which is
why `setPetioleScaleFraction()` and the leaf scale fraction are separate knobs. Use
`setPetioleAndLeafScaleFraction()` when advancing both, so the leaves are scaled, re-seated
along the rescaled petiole and re-bent once rather than twice.

`scaleLeafSizeMax()` moves the target and leaves the blade alone, so the expansion fraction
moves the other way: a fully-expanded leaf given a larger target becomes a partly-expanded leaf
of the same size and goes on growing on the next `advanceTime()`. It differs from
`scaleLeafPrototypeScale()`, which rescales the blade itself and leaves the fraction alone.

\note A factor small enough to put the target **below** a leaf's present size is the one case in
which `scaleLeafSizeMax()` does move the blade: the leaf is taken down to the new target, and a
compound leaf's leaflets are then re-seated along the petiole, discarding a placement prescribed
by `setPetioleLeafGeometry()`. Raising the target — the case the method exists for — never
re-seats anything.

`setLeafNormal()` records the roll and pitch it solved for on the phytomer, which is what makes
the new orientation survive a `writePlantStructureXML()` / `readPlantStructureXML()` round trip.
Rotating the leaf object directly through the Context changes the geometry without changing that
record, and is silently lost on reload.

```python
from pyhelios.types import vec3

# Hand a measured leaf back to the growth model still the size it was measured
plantarch.scaleLeafSizeMax(plant_id, shoot_id, node_index=0, scale_factor=2.0)
plantarch.setLeafNormal(plant_id, shoot_id, 0, 0, 0, vec3(0, 0, 1))
plantarch.advanceTime(10.0, plant_id=plant_id)
```

`setPetioleLeafCount()` exists because the leaflet count is otherwise fixed by the shoot type's
`leaf.leaves_per_petiole` for every phytomer, so a measured compound leaf with a different number
of leaflets could not be prescribed. Call it **before** `setPetioleLeafGeometry()` for the same
petiole, whose `leaf_count` must match the number of leaves on the petiole.

**Expanding leaves keep growing (helios-core 1.3.96).** The per-phytomer leaflet setters
(`setPetioleLeaflets()`, `setPetioleLeafCount()`, `setPetioleLeafletAngles()`,
`setPetioleLeafShape()` and `setPetioleLeafletAngleOffsets()`) now leave a leaf that is still
expanding, and was not prescribed, to keep growing: its leaflets are rebuilt at their mature size
times how far it has expanded, and its petiole keeps elongating. Previously they pinned every leaf
as a prescribed one is pinned, so a phytomer creation function that gave each new leaf its own
leaflets froze the leaf at full size on the day it appeared and its petiole at its length then.
Prescribed and fully expanded leaves are pinned as before.

**Intercalary leaflets.** A leaf rebuilt by `setPetioleLeaflets()` otherwise inherits its shoot
type's intercalary leaflets, which fill the gaps between its primary pairs. Pass
`intercalary_leaflet_scale=0.0` for a measured leaf that has none, or a positive value for
intercalary leaflets of its own size:

```python
plantarch.setPetioleLeaflets(plant_id, shoot_id, node_index=2, petiole_index=0,
                             leaf_count=5, leaflet_offset=0.3, leaflet_scale=0.8,
                             prototype_scale=0.06, intercalary_leaflet_scale=0.0)
```

**`setPetioleLeafShape()` reshapes in place (helios-core 1.3.96).** The petiole's existing leaves
keep their object IDs, object data (e.g. the nitrogen model's `"leaf_nitrogen_gN_m2"`), pose, and
any other shape term such as their roll, and the shape is saved to and restored from the plant
structure XML. Previously the leaves were replaced by new objects, which changed their IDs and
discarded their object data and pose, and the shape was lost on reload.

**Continuing an axis (helios-core 1.3.97).** `appendShootFromNodePositions()` is to
`appendShoot()` what `addShootFromNodePositions()` is to `addChildShoot()`: the new shoot is
seated on the tip of the parent's last node, on its axis, and the parent stops producing phytomers
at its apex. Use it where one axis is built as two shoots of different types, such as a hypocotyl
and the stem above its cotyledons; built with `addShootFromNodePositions()` the upper shoot is a
lateral standing nearly a parent radius beside the axis. The path is translated so its first
position lies on the parent's tip, and a first position too far from that tip raises an error.

```python
hypocotyl = plantarch.addShootFromNodePositions(
    plant_id, -1, 0, [vec3(0, 0, 0), vec3(0, 0, 0.05)], [0.003, 0.003], "unifoliate")
stem = plantarch.appendShootFromNodePositions(
    plant_id, hypocotyl, [vec3(0, 0, 0.05), vec3(0, 0, 0.12), vec3(0.01, 0, 0.2)],
    [0.003, 0.0025, 0.002], "trifoliate")
```

**Measured leaflet stalks (helios-core 1.3.97).** For a leaf prototype that builds a stalk
(petiolule), `setPetioleLeafGeometry()` accepts `leaf_stalk_lengths`, one stalk length per leaf
in meters (the distance from the leaf's base to where its blade begins), and `leaf_stalk_bases`,
one `vec3` per leaf giving where its stalk leaves the petiole. A stalk is otherwise built back
along its blade's own line, which a measured stalk seldom follows; with a stalk base it runs
straight from that point to the start of the blade, and the blade stays where its base, angles and
size put it. A placed leaflet's stalk is as thick as the petiole where it leaves it. A stalk
longer than its blade, or one reaching the blade from ahead of its base, raises
`PlantArchitectureError` (and leaves no stray blade behind). Stalk bases are saved to and restored
from the plant structure XML. Before 1.3.97 a placed leaflet's stalk was scaled from the shoot
type's own leaflet at that position, so a large leaflet placed where the type has a small one had
a stalk several times the petiole's thickness.

`setShootInternodeLengthMax()` governs how a shoot grows *after* its prescribed portion: a shoot
built by `addShootFromNodePositions()` otherwise grows toward the mean of its prescribed internode
lengths, which is wrong for a measured seedling whose stem is mostly hypocotyl. Note that this
value is **not saved by `writePlantStructureXML()`**, so it must be set again after
`readPlantStructureXML()`.

\note **Leaf rotations changed in helios-core 1.3.86.** `setPetioleLeafGeometry()` now applies
roll, pitch and yaw as intrinsic rotations in the leaf's rest frame on its petiole, the same way
for every leaf. Previously they went through the procedural placement chain, so a single leaf's
roll flipped sign on alternate nodes, a lateral leaflet's roll was mirrored by side, a terminal
leaflet ignored its roll and yaw, and yaw turned about the world vertical. Angles fitted or tuned
against an earlier release must be re-derived.

N+1 node positions define N phytomers, rendered as a single tube, with the usual buds, petioles
and leaves. Prescribed geometry is created fully elongated and is left alone by `advanceTime()`:
measured internodes are not re-scaled or re-curved, prescribed petioles are not stretched, and
prescribed leaves are exempt from expansion and from self-weight droop. Growth continues normally
from the tip of the last measured internode, and prescribed radii act as a lower bound that the
pipe model may thicken but never thins.

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import vec3
from pyhelios.wrappers.DataTypes import AxisRotation

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")
        # Age 10, not 0: see the note on phytomer-creation hooks below.
        plant_id = plantarch.addPlantInstance(vec3(0, 0, 0), 10.0)

        # A measured stem: four nodes, three internodes, base first.
        path = [vec3(0, 0, 0), vec3(0, 0, 0.1), vec3(0.02, 0, 0.198), vec3(0.05, 0.01, 0.293)]
        radii = [0.006, 0.005, 0.004, 0.003]
        stem = plantarch.addShootFromNodePositions(plant_id, -1, 0, path, radii, "trifoliate")

        # A measured branch off node 1, translated onto the parent's surface.
        branch = plantarch.addShootFromNodePositions(
            plant_id, stem, 1,
            [vec3(0.02, 0, 0.198), vec3(0.08, 0, 0.22), vec3(0.14, 0, 0.25)],
            [0.003, 0.0025, 0.002], "trifoliate")

        # Petiole path first, then the leaves on it (leaf placement reads the petiole axis).
        tip = path[1]
        plantarch.setPetioleNodePositions(plant_id, stem, 0, 0,
            [tip, vec3(tip.x + 0.03, tip.y, tip.z + 0.01), vec3(tip.x + 0.06, tip.y, tip.z + 0.015)],
            [0.0012, 0.0011, 0.001])
        plantarch.setPetioleLeafGeometry(plant_id, stem, 0, 0,
            leaf_bases=[vec3(0.08, 0.0, 0.12), vec3(0.09, 0.01, 0.12), vec3(0.09, -0.01, 0.12)],
            leaf_rotations=[AxisRotation(0.2, 0.0, 0.0)] * 3,   # radians, petiole/internode frame
            leaf_sizes=[0.08, 0.07, 0.07])

        assert plantarch.isShootGeometryPrescribed(plant_id, stem)
        plantarch.breakPlantDormancy(plant_id)   # manually added shoots start dormant
        plantarch.advanceTime(10)
```

**Separate growth type.** Building measured wood calls for zero curvature and tortuosity, a node
cap at least as large as the longest measured branch, and often a girth area factor of zero so the
measured radii are kept. None of those describe how the plant should grow afterwards: a shoot
inheriting them extends perfectly straight and never reaches its node cap. Pass
`growth_shoot_type_label` to take the node caps, the gravitropic curvature of new phytomers, and
the type of the shoots the buds produce from a different shoot type. `girth_area_factor` and
bud-break probability are deliberately still read from the build type, which also remains the label
the shoot reports. The XML round trip carries the growth type across.

**Library species scale young phytomers.** The prescribed geometry is protected from the growth
model, not from the shoot type's phytomer-creation hook, which runs on every phytomer after it is
built. Bean's hook, for example, scales each new internode by `min(1, 0.2 + 0.8 * age / 10)`, so
a reconstruction on a plant created at age 0 comes out at a fifth of its measured size. Create
the plant instance at an age where the hook's scale is 1 (10 days for bean), build on a shoot
type of your own defined with `defineShootType()`, which carries no hook, or replace the hook with
a Python one through `setPhytomerCreationFunction()` (see Phytomer Creation Functions below).

**XML round trip (helios-core 1.3.85).** `writePlantStructureXML()` records the prescribed node
positions and radii, and `readPlantStructureXML()` rebuilds the shoot from them, so the measured
*shape* is reproduced exactly. The phytomer *count* is not: a reloaded shoot has
`internode.length_segments` times as many phytomers, each correspondingly shorter, and a prescribed
child shoot fails to reload because its saved `parent_node_index` no longer names the node it was
attached to. Neither happens when `length_segments` is 1.

**Units and frames.** `leaf_rotations` are `AxisRotation(pitch, yaw, roll)` in **radians**,
relative to the petiole and internode axes rather than to world axes. The chain that places a
leaf includes the petiole's own azimuth and a size-dependent correction and is not invertible, so
there is no exact conversion from a world-frame blade orientation; fit by forward evaluation,
reading the built geometry back from the Context. The number of leaves on a petiole is fixed when
the phytomer is created (`leaves_per_petiole` on the shoot type); supplying a different number
raises an error rather than adding or removing leaves. Rebuilding a leaf discards primitive data
attached to it, except the object label and material.

### Phytomer Creation Functions

A C++ shoot type can carry a *phytomer creation function*, which the plugin calls once for every
new phytomer; library species use one to make the organs of young plants smaller. helios-core
1.3.88 lets a Python function play that role, which is how a model varies a phytomer's growth
targets with its rank on the plant.

```python
def rank_scaling(plant_id, shoot_id, node_index, shoot_node_index,
                 parent_shoot_node_index, shoot_max_nodes, plant_age):
    scale = min(1.0, 0.85 + 0.15 * node_index)       # the first leaf is smaller
    plantarch.scaleLeafPrototypeScale(plant_id, shoot_id, node_index, scale)
    plantarch.scalePetioleMaxLength(plant_id, shoot_id, node_index, scale)

plantarch.setPhytomerCreationFunction("my_stem", rank_scaling)
```

The function runs after the phytomer is attached to its shoot, so `(plant_id, shoot_id,
node_index)` addresses it through every per-phytomer method. It runs for phytomers built by
`addBaseStemShoot()`, `appendShoot()` and `addChildShoot()` as well as during `advanceTime()`.
`shoot_node_index` is the value a C++ creation function receives, kept for porting C++ models:
during growth it equals `node_index`, but while a shoot's initial phytomers are built it is the
shoot's initial node count.

- An exception raised in the function propagates out of the call that created the phytomer, with
  its original type; no further callbacks run in that call, and the plant is left partly grown.
- A Python function replaces any library one. The library `tomato` model's `mainstem`, for
  example, rescales every new phytomer by plant age, overriding sizes set through the shoot
  parameters. `None` restores the function the shoot type had before a Python function was first
  installed; to build without the library function, define a new shoot type (last point below).
- Each shoot copies its type's parameters when it is created, so shoots created before the call
  keep whatever function they had. Shoots created with a Python function installed look it up by
  label each time, so replacing or clearing it also takes effect for them.
- Redefining an existing label with `defineShootType()` keeps its creation function. A **new**
  label defined from another type's parameters starts with none, because the parameter dict
  carries no functions. Give it a library function by name (next section).

### Library Creation and Callback Functions by Name

The creation and callback functions the library models use can be installed on any shoot type by
passing their name in place of a Python function. This is how a shoot type cloned from a library
model keeps the model's behavior:

```python
plantarch.loadPlantModelFromLibrary("almond")
plantarch.defineShootType("my_shoot", plantarch.getCurrentShootParameters("proleptic"))

# The new label carries no functions; copy them over from the type it was cloned from
plantarch.setPhytomerCreationFunction("my_shoot", plantarch.getPhytomerCreationFunctionName("proleptic"))
plantarch.setPhytomerCallbackFunction("my_shoot", "AlmondSpurPhytomerCallbackFunction")
```

| Method | Effect |
|---|---|
| `setPhytomerCreationFunction(label, name)` / `setPhytomerCallbackFunction(label, name)` | Install the named library function, replacing whatever the type had (including a Python function) |
| `getPhytomerCreationFunctionName(label)` / `getPhytomerCallbackFunctionName(label)` | Name of the library function the type carries; `None` if it has none or has a Python function |
| `PlantArchitecture.getLibraryPhytomerCreationFunctionNames()` / `getLibraryPhytomerCallbackFunctionNames()` | The names accepted |

Names follow the native functions, e.g. `"TomatoPhytomerCreationFunction"`,
`"AlmondSpurPhytomerCallbackFunction"` (grows spurs; needs a `spur` shoot type in the model) and
`"GrapevinePhytomerCallbackFunction"` (pulls fruit-zone leaves at fruit set). A library function
runs natively, so it costs nothing to cross into Python. Many are written for their own model's
shoot types and organ layout, and installing one on an unrelated model may do nothing or raise.

### Per-Timestep Phytomer Callbacks

A C++ shoot type can also carry a *phytomer callback function*, which the plugin calls for every
phytomer on every `advanceTime()` sub-step. `setPhytomerCallbackFunction()` lets a Python function
play that role:

```python
def age_response(plant_id, shoot_id, node_index, phytomer_age):
    if phytomer_age > 30.0:
        plantarch.scaleInternodeMaxLength(plant_id, shoot_id, node_index, 1.0)

for label in plantarch.listShootTypeLabels():
    plantarch.setPhytomerCallbackFunction(label, age_response)
plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=20)
```

- The function is copied into each phytomer when it is created, so **install it before building
  the plant**; phytomers that already exist do not call a newly installed function.
- It runs once per sub-step, after the phytomer's age is advanced. `advanceTime()` splits its
  interval into sub-steps of at most the shortest phyllochron, so the number of calls is not the
  number of days.
- `None`, exceptions, and which shoots are affected behave as for creation functions above.
- Cost: for a growing plant this is a small fraction of `advanceTime()`; for a dormant tree,
  whose own per-step work is small, it can be several times the run time.

### Python Fruit and Flower Prototype Functions

A shoot type's fruit and flowers are built by its *prototype functions*, C++ functions that add an
organ's geometry to the Context once and let the plugin copy, scale and place it.
`setFruitPrototypeFunction()` and `setFlowerPrototypeFunction()` let a Python function build them
from Context geometry instead, so a new organ can be modelled procedurally without a C++ build:

```python
def pod(context, subdivisions, build_parameters):
    """A tapered tube along +x, unit length: the shape of a library fruit prototype."""
    nodes = [vec3(x, 0, 0) for x in (0.0, 0.1, 0.5, 0.9, 1.0)]
    radii = [0.02, 0.08, 0.1, 0.06, 0.01]
    return context.addTube(nodes, radii, ndivs=12)

plantarch.setFruitPrototypeFunction("mainstem", pod)
plantarch.setFlowerPrototypeFunction("mainstem",
                                     lambda context, subdivisions, is_open, params: ...)
```

- The function adds the organ's primitives to `context` and returns their UUIDs; the plugin
  gathers them into one object, scales it by `fruit_prototype_scale` (`flower_prototype_scale`)
  and places it on the peduncle. Like a library prototype, it has unit size, its base at the
  origin and its axis along +x. The primitives must not already belong to an object.
- `build_parameters` is a dict of the plant's sampled organ build parameters (empty for a plant
  built by hand). A flower function also receives `is_open`, and is called for closed and open
  prototypes separately.
- The plugin calls the function once for each of the type's `unique_prototypes` and copies the
  results (or for every organ when `unique_prototypes` is 0), so draw any organ-to-organ variation
  inside the function.
- An exception propagates out of the call that was building the plant, as for creation functions.
- Each call that installs a function binds it to one of 32 native slots, kept until the
  PlantArchitecture is destroyed, so shoots created earlier and prototypes already built keep the
  function they were made with. `getCurrentShootParameters()` names it
  `"PythonFruitPrototype_<slot>"` (`"PythonFlowerPrototype_<slot>"`), and a **new** shoot type
  defined from those parameters shares it; redefining an existing type keeps its own function.
  `None` restores the function the type had before a Python function was installed.

### Structural Edits from Creation Functions and Callbacks

Both kinds of function run while the plugin is part-way through walking the plant, so what they
may change is limited (helios-core 1.3.90):

- **Reading the plant and per-phytomer edits** (growth targets, scale factors, leaf removal and
  the other per-phytomer methods) take effect immediately.
- **`pruneBranch()` is deferred.** Its arguments are checked at once, so an invalid plant, shoot
  or node raises inside the function, but the cut is applied at the end of the current time step
  of `advanceTime()`, or before the build call that ran the function returns. Until then the shoot
  still reports its uncut node count, including to the functions of phytomers visited later in the
  same step. Cuts are applied in the order requested; one whose shoot or node an earlier cut
  already removed does nothing. If the enclosing call ends in an error, the cuts it queued are
  discarded. Before 1.3.90, pruning from one of these functions could crash or corrupt the plant.
- **`advanceTime()`, `deletePlantInstance()` and `loadPlantModelFromLibrary()` raise
  `PlantArchitectureError`.**
- **Operations that add structure raise `PlantArchitectureError`:** `addBaseStemShoot()`,
  `appendShoot()`, `addChildShoot()`, `addShootFromNodePositions()`,
  `buildPlantInstanceFromLibrary()`, `buildPlantCanopyFromLibrary()` and
  `readPlantStructureXML()`. To add structure in response to something a function observed, record
  it there and make the call between calls to `advanceTime()`.
- **`setPlantBasePosition()` raises `PlantArchitectureError`** (helios-core 1.3.93), because the
  shoot being grown holds positions that would not be moved with the plant.

As with any exception raised in one of these functions, the error propagates out of the
`advanceTime()` or build call that ran it.

```python
def head_back(plant_id, shoot_id, node_index, phytomer_age):
    # Head any shoot of this type back to 8 nodes once it reaches 12
    if node_index == 11:
        plantarch.pruneBranch(plant_id, shoot_id, 8)

plantarch.setPhytomerCallbackFunction("my_branch", head_back)
```

Several library models rely on their own callback: `pistachio` trains its scaffolds and their
secondaries from it, `grapevine_VSP` and `grapevine_Wye` pull their fruit-zone leaves, `almond`
grows its spurs, and `apple_fruitingwall` (helios-core 1.3.96+) heads, renews and hedges its tall
spindle each winter. Installing a Python function on one of their shoot types replaces that behaviour
for shoots created afterwards.

### Per-Phytomer Growth Targets, Phyllotaxy and Readouts

helios-core 1.3.88 exposes the phytomer-level state a C++ model reads and writes while it grows a
plant, addressed like the petiole methods above by `(plant_id, shoot_id, node_index[,
petiole_index[, leaf_index]])`. An index past the end of its range raises `ValueError` naming the
valid range.

| Method | Effect / returns |
|---|---|
| `setInternodeMaxLength(plant_id, shoot_id, node_index, length)` | Fully-elongated length (m) of one existing internode; `setShootInternodeLengthMax()` instead sets it for internodes not yet grown |
| `scaleInternodeMaxLength(plant_id, shoot_id, node_index, scale_factor)` | Scale that target |
| `scaleLeafPrototypeScale(plant_id, shoot_id, node_index, scale_factor, petiole_index=None)` | Rescale the phytomer's leaves now, both blades and target, keeping their expansion fraction |
| `setShootPhyllotacticAngle(plant_id, shoot_id, mean_deg, sd_deg=None)` | Phyllotactic angle the shoot's next phytomers are created with |
| `getPhytomerAge(plant_id, shoot_id, node_index)` | Age (days) since the phytomer was created |
| `getInternodeLength(...)`, `getInternodeRadius(...)` | Present internode length (m) and base radius (m) |
| `getInternodeNodePositions(...)` | Internode node positions, base to tip |
| `getInternodeAxisVector(..., stem_fraction)` | Unit internode direction at a fraction of its length |
| `getPetioleAxisVector(..., stem_fraction, petiole_index)` | Unit petiole direction at a fraction of its length |
| `getPetioleVertices(..., petiole_index)`, `getPetioleRadii(..., petiole_index)` | Petiole centerline and its radius at each vertex |
| `getPhytomerLeafObjectIDs(...)` | Leaf object IDs, one list per petiole |
| `getLeafBasePosition(..., petiole_index, leaf_index)` | Where a leaf (leaflet) attaches to its petiole |

A shrinking target takes effect at once and a growing one on later `advanceTime()` calls:
`setInternodeMaxLength()` below an internode's present length shortens it immediately, while a
larger target leaves it where it is to grow toward. `scaleLeafPrototypeScale()` is the leaf
counterpart that moves the blades immediately; `scaleLeafSizeMax()` moves only the target.

Each new phytomer draws its phyllotactic angle from its shoot's own copy of the shoot parameters,
so `setShootPhyllotacticAngle()` before a time step sets the angle of the phytomers created in that
step, touching no existing phytomer, other shoot or shoot type. Calling it before every short step
drives a node-by-node angle sequence the shoot parameters cannot express. With `sd_deg` given the
angle is drawn from a normal distribution, which consumes a draw from the Context random generator
for every new phytomer even when `sd_deg` is 0, as C++ `normalDistribution(mean, 0)` does; omit it
for a constant angle.

```python
main_stem = plantarch.appendShoot(plant_id, cotyledon_shoot, 1, AxisRotation(0, 0, math.pi / 2),
                                  0.001, 0.04, 0.01, 0.01, 0.0, "my_stem")
plantarch.setInternodeMaxLength(plant_id, main_stem, 0, 0.02)     # first internode
for step in range(40):
    next_node = plantarch.getShoot(plant_id, main_stem)["node_count"]
    plantarch.setShootPhyllotacticAngle(plant_id, main_stem, 154.0 if next_node == 1 else 137.5)
    plantarch.advanceTime(0.5, plant_id=plant_id)
```

`docs/examples/plantarch_tomato_calibrated_sample.py` uses all of these to grow a calibrated tomato
from seed and measure every leaf, porting a C++ calibration program.

\note As of helios-core 1.3.89, neither defining a shoot type from a parameter dict nor copying
C++ parameter structs draws from the Context random generator; each phytomer draws its own values
once, when it is created. Before 1.3.89 the two paths consumed different numbers of draws, so a
Python port of a C++ model grew statistically equivalent plants rather than the same plant for the
same seed. A port still draws the same stream only if it makes the same random-consuming calls in
the same order as the C++ program.

### Built-Geometry Organ Queries

`getCurrentShootParameters()` reports a shoot *type*: the distributions a parameter is drawn
from. These queries report what the plant was actually built with, one entry per organ, measured
from the geometry in the Context. The distinction matters for calibration because what a plant is
built with is one finite sample of those distributions: each phytomer draws its own phytomer
parameters once, when it is created (helios-core 1.3.89+), and a few phytomers can sit far from
the spread their parameters describe. `resamplePhytomerParameters()` draws such a sample directly
from a set of phytomer parameters, without building geometry.

| Method | Returns |
|---|---|
| `getPlantLeafAreas(plant_id)` | Present one-sided blade area (m²) of each leaf, shoot by shoot then phytomer by phytomer (the order of `getPlantLeafObjectIDs()`); leaves without geometry are omitted. A leaflet's petiolule is not counted (helios-core 1.3.89+), as in every leaf-area result |
| `getLeafBladeArea(leaf_object_id)` | One-sided blade area (m²) of a single leaf object, excluding any petiolule; `Context.getObjectArea()` on the same object includes it (helios-core 1.3.89+) |
| `getPlantInternodeLengths(plant_id)` | Length (m) of each internode along its built node positions, one per phytomer |
| `getPlantLeafInclinations(plant_id)` | Angle (degrees) between each blade and the horizontal from its area-weighted normal, folded to [0, 90]; blades whose facet normals cancel are omitted |

```python
areas = plantarch.getPlantLeafAreas(plant_id)
inclinations = plantarch.getPlantLeafInclinations(plant_id)
print(f"mean leaf area {sum(areas)/len(areas):.4f} m2, "
      f"mean inclination {sum(inclinations)/len(inclinations):.1f} deg")
```

### Leaf Angle Distribution Tracking

helios-core 1.3.87 steers a plant's leaf angles toward a prescribed distribution *as it grows*.
Each leaf is given a target as it emerges and turns onto it while it expands, so a fully grown
leaf never moves again: the plant matches the distribution at every stage without the leaves
shifting about from one timestep to the next.

| Method | Effect |
|---|---|
| `enableLeafAngleDistributionTracking(plant_ids, beta_mu, beta_nu, eccentricity, ellipse_rotation_degrees, lambda_degrees)` | Steer both inclination and azimuth; accepts one plant ID or a sequence |
| `enableLeafElevationAngleDistributionTracking(plant_id, beta_mu, beta_nu, lambda_degrees)` | Steer inclination only, leaving azimuth to the model; accepts one plant ID or, as of helios-core 1.3.96, a list |
| `enableLeafAzimuthAngleDistributionTracking(plant_id, eccentricity, ellipse_rotation_degrees, lambda_degrees)` | Steer azimuth only, leaving inclination to the model |
| `disableLeafAngleDistributionTracking(plant_id)` | Stop steering |
| `isLeafAngleDistributionTrackingEnabled(plant_id)` | Whether a plant is being steered |
| `setLeafAngleDistribution(plant_ids, beta_mu, beta_nu, eccentricity=None, ellipse_rotation_degrees=0)` | Re-aim the leaves of a finished plant in one shot; azimuth is left alone unless `eccentricity` is given |

`setLeafAngleDistribution()` moves leaves that already exist rather than steering new ones. Each
leaf takes the angle at its own rank in the target distribution, so it can be called repeatedly
with changing parameters without scrambling the canopy.

Inclination follows a Beta distribution whose mean is `(pi/2) * beta_nu / (beta_mu + beta_nu)`,
so a large `beta_nu` gives an erectophile canopy and a large `beta_mu` a planophile one. Azimuth
follows an ellipsoidal distribution set by `eccentricity` (0 is uniform) and the ellipse's
rotation.

`lambda_degrees` trades filling the distribution against keeping each leaf near the angle the
procedural model gave it. Targets are deliberately **not** drawn independently per leaf, which
would reproduce the distribution while destroying the arrangement the model generated: each
emerging leaf takes the bin that minimizes its angular distance from the model's angle, minus
`lambda_degrees` times how far that bin sits below its share of the plant's leaf area. Zero
leaves the plant unchanged; values of order 180 match the distribution as closely as the growing
plant allows.

```python
plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 5.0)

# Erectophile canopy: nu > mu puts the mass near vertical
plantarch.enableLeafElevationAngleDistributionTracking(
    plant_id, beta_mu_inclination=1.0, beta_nu_inclination=5.0, lambda_degrees=180.0)
plantarch.advanceTime(15.0, plant_id=plant_id)
```

Several plants can be given in one call:

```python
plantarch.enableLeafAngleDistributionTracking(
    plant_ids, 2.0, 1.5, 0.5, 0.0, 180.0)
plantarch.enableLeafElevationAngleDistributionTracking(
    plant_ids, beta_mu_inclination=1.0, beta_nu_inclination=5.0, lambda_degrees=180.0)
```

**The distribution is realized within each plant.** Every tracking mode steers each plant's leaves
toward the distribution using that plant's own leaves, including when several plants are given in
one call. A plant with few leaves can only approximate it: on a wheat culm of 7-14 blades each
blade fills a large share of the distribution, neighbouring blades can be steered to very
different angles, and the mean angle stays between the target and the angles the model gave the
leaves. To realize a distribution over a canopy as a whole, apply `setLeafAngleDistribution()` to
the list of plants once they have grown; it pools the leaves of all of them.

\note Tracking follows the distribution through growth, where `setLeafAngleDistribution()`
re-aims every leaf of a finished plant in one shot. Enabling tracking on a plant already being
tracked **replaces** the target, so the target may be varied over the plant's life. Disabling it
leaves already-steered leaves at the orientation they reached; leaves emerging afterward are left
where the procedural model puts them.

**Library distributions (helios-core 1.3.88).** A library plant model may declare a leaf
inclination distribution, and plants built from it are then steered toward it automatically:
`cowpea` (mu 1.398, nu 1.574) and `easternredbud` (mu 1.00, nu 2.20) do, so their leaf angles
differ from earlier releases.

| Method | Effect |
|---|---|
| `getPlantModelLeafInclinationDistribution(plant_model_name)` | `(mu, nu)` the model declares, `(0.0, 0.0)` if none |
| `setPlantModelLeafInclinationDistribution(plant_model_name, beta_mu, beta_nu)` | Set it for plants built afterwards; `(0, 0)` clears it, restoring the unsteered angles |
| `doesPlantModelDeclareLeafInclinationDistribution(plant_model_name)` | Whether the model declares one |

The matching CDFs are available from `pyhelios.Global` for laying out a prescribed distribution
yourself, or for checking one a canopy actually realized:

| Function | Returns |
|---|---|
| `Global.evaluateBetaDistributionCDF(theta, mu, nu)` | Probability that a Beta-distributed inclination is at most `theta` (radians from vertical) |
| `Global.invertBetaDistributionCDF(probability, mu, nu)` | Inclination (radians, in `[0, pi/2]`) at a given cumulative probability |
| `Global.evaluateEllipsoidalAzimuthCDF(phi, e, phi0_degrees)` | Probability that an ellipsoidal azimuth is at most `phi` |
| `Global.invertEllipsoidalAzimuthCDF(probability, e, phi0_degrees)` | Azimuth (radians, in `[0, 2*pi)`) at a given cumulative probability |

```python
import math
from pyhelios import Global

# Inclinations that split a spherical-ish distribution into 10 equal-area classes
edges = [Global.invertBetaDistributionCDF(i / 10, 2.0, 3.0) for i in range(11)]
print([round(math.degrees(e), 1) for e in edges])
```

`theta` saturates outside `[0, pi/2]` rather than erroring, while `mu`/`nu` must be positive and
`probability`/`e` must lie in `[0, 1]`.

### Bulk Pruning

Three convenience methods apply `pruneBranch()` across a branch system. Each returns the list
of shoot IDs it actually cut, and each cuts only the shallowest shoot on every pruned axis --
`pruneBranch()` recursion removes the rest, so no shoot is cut twice.

| Method | Effect |
|---|---|
| `pruneShootsByRank(plant_id, min_rank)` | Remove every shoot at or above a branching rank. `min_rank` must be at least 1 |
| `pruneShootSubtree(plant_id, shoot_id, include_self=True)` | Remove a branch system; with `include_self=False` the shoot is kept and only its children are cut |
| `pruneTerminalShoots(plant_id, stride=2)` | Thin the canopy by cutting every *stride*-th tip |

```python
# Remove all third-order and finer branching
pruned = plantarch.pruneShootsByRank(plant_id, min_rank=3)
print(f"Cut {len(pruned)} higher-order branches")

# Thin roughly half the growing tips
plantarch.pruneTerminalShoots(plant_id, stride=2)

# Keep a cane but strip everything growing off it
plantarch.pruneShootSubtree(plant_id, shoot_id=2, include_self=False)

plantarch.advanceTime(60, plant_id=plant_id)
```

`min_rank=0` is rejected, because cutting rank 0 destroys the plant. To remove a whole plant
use `deletePlantInstance()`; to cut the base stem deliberately, call `pruneBranch()` directly.

### Automatic Pruning

Pruning also happens on its own during `advanceTime()` when it is configured:

- `enableGroundClipping(ground_height)` removes organs that grow below the ground plane
- `enableSolidObstacleAvoidance(uuids, ..., enable_obstacle_pruning=True)` removes organs that penetrate solid obstacles
- The carbohydrate model aborts flowers and fruit, and eventually prunes whole shoots, under prolonged carbon stress

## Re-posing a Grown Plant {#PlantArchPose}

A grown plant can be moved at its joints without being rebuilt (helios-core 1.3.98): a whole plant turned about its base, a branch turned where it is attached, a stem bent at a node, a petiole or a peduncle swung about the node it grows from, a single flower or fruit turned on its peduncle, an internode, a petiole or a peduncle made longer or shorter. This is what fitting a plant to a photograph or a scan needs, and it is also how a shoot is tied to a trellis wire part-way through a simulation and then left to grow on from there.

Do not rotate a plant's objects in the Context instead. The model keeps its own record of where every node, petiole, leaf base and bud is, and every later call -- and all later growth -- works from that record, so a plant turned only in the Context is, as far as the model is concerned, still where it grew.

### The Skeleton

`getPlantJoints(plant_id)` lists a plant's joints from the base outward, each named by a `PlantJointID` holding the joint type and the shoot, node, petiole and floral bud indices used throughout the rest of the interface, plus `flower_index` for a pedicel joint (helios-core 1.3.101+; indices a type does not use are 0):

| `PlantJointType` | Where it is | What it carries |
| ---------------- | ----------- | --------------- |
| `ROOT` | The base of the plant | The whole plant |
| `SHOOT` | Where a shoot is attached to its parent shoot | The shoot and everything on it |
| `INTERNODE` | The base of one phytomer's internode | That internode, the organs at its node, and everything further out along the shoot |
| `PETIOLE` | The base of a petiole | The petiole and its leaves |
| `PEDUNCLE` | The base of a floral bud's peduncle | The peduncle and its flowers or fruit |
| `PEDICEL` | Where one flower or fruit is attached to its peduncle (helios-core 1.3.101+) | That flower or fruit |

The base shoot has no `SHOOT` joint, because `ROOT` already turns it. A sessile leaf has no petiole joint, and only a bud that is flowering or fruiting has a peduncle joint, followed by one pedicel joint for each of its flowers or fruit. `getPlantJointFrame(plant_id, joint)` returns a `PlantJointFrame` with the joint's pivot point, its three axes (`parent_axis`, `organ_axis`, `pitch_axis`) and the organ's length, as the plant currently stands.

### Setting a Pose

A pose is a `PlantJointPose` of three angles in degrees, a length scale and two bends:

- **`pitch_degrees`** tilts the organ away from what it grows from (negative values tilt it toward its parent),
- **`yaw_degrees`** carries it around what it grows from,
- **`roll_degrees`** twists it about its own axis,
- **`length_scale`** makes an internode, a petiole or (helios-core 1.3.101+) a peduncle a multiple of the length it grew to; what it carries moves with its point of attachment. `setPlantJointLength(plant_id, joint, length)` sets the same thing as a length in meters, keeping the angles the joint already has.
- **`bend_degrees`** and **`bend_lateral_degrees`** (helios-core 1.3.99+ for petioles, 1.3.101+ for peduncles) bend a petiole or peduncle smoothly along its length; see [Bending a Petiole](#bending-a-petiole).

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.PlantArchitecture import PlantJointID, PlantJointPose, PlantJointType
from pyhelios.types import vec3

with Context() as context, PlantArchitecture(context) as plantarch:
    plantarch.loadPlantModelFromLibrary("bean")
    plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 25.0)

    joints = plantarch.getPlantJoints(plant_id)
    petiole = next(j for j in joints if j.type == PlantJointType.PETIOLE)

    # 20 degrees further from the stem than it grew, and 35 degrees around it
    plantarch.setPlantJointPose(plant_id, petiole, PlantJointPose(pitch_degrees=20, yaw_degrees=-35))
    assert plantarch.isPlantPosed(plant_id)

    plantarch.resetPlantPose(plant_id)   # back exactly to the grown plant
```

Everything the joint carries moves as one rigid body about the joint, and nothing else moves. No organ is rebuilt, so object IDs and primitive UUIDs are unchanged.

**A pose is an offset from the plant as it grew, not a step from where the plant is now.** Setting a joint to 20 degrees twice leaves it at 20 degrees, not 40. The same set of poses gives exactly the same plant whatever order they were set in, and setting every joint back to zero -- or calling `resetPlantPose()` -- restores the grown plant exactly. `getPlantJointPose()` reads a joint's pose back.

When many joints are to be set, as in a search over poses, pass them together to `setPlantJointPoses(plant_id, {joint: pose, ...})` (a dict or a list of `(joint, pose)` pairs). The plant is then moved once for the whole set rather than once per joint.

Points worth knowing:

- **The axes are those of the plant as it grew.** A joint's pitch is always about the pitch axis it had before any pose was applied, so a pose does not depend on the poses of other joints.
- **Leaves that bend under their own weight settle again.** A flexible petiole or blade (see [Leaf droop](#leaf-droop-and-blade-shape) and [Petiole droop](#petiole-droop)) is bent afresh in its new orientation, so it is not carried perfectly rigidly.
- **Other changes to a posed plant are kept.** Reshaping a leaf, or moving the plant with `setPlantBasePosition()`, while the plant is posed changes what the pose is measured from. A change of structure -- adding or removing an organ, or giving a petiole a different number of nodes with `setPetioleNodePositions()` -- makes the pose permanent the next time a pose is set, after which `resetPlantPose()` raises an error.
- **A pose that cannot be applied changes nothing.** If an internode has no length to turn about, a `PlantArchitectureError` is raised and the plant keeps the poses it had.
- **A posed peduncle, flower or fruit is kept when its bud changes state** (helios-core 1.3.101+), from closed flower to open and from flower to fruit. Before 1.3.101 it was rebuilt where the model builds it, so the pose was lost at the next phenological stage.
- **A petiole or stem almost in line with its parent has a nearly arbitrary pitch axis.** Read the axis from `getPlantJointFrame()` rather than assuming which way a pitch tilts the organ.

### Bending a Petiole

The angles of a petiole joint turn the petiole rigidly about its base. To push or pull a petiole into a new shape without a kink, a `PETIOLE` joint can also be bent along its length (helios-core 1.3.99+): `bend_degrees` bends it in the plane of its pitch (positive curls it further from the stem, as a positive pitch tilts it), and `bend_lateral_degrees` bends it sideways (positive turns it the way a positive yaw does). A bend is the change, from the way the petiole grew, in the angle between its direction at its base and at its tip: the first segment keeps its direction and the turn grows evenly along it. The two bends together are one bend of the size of their vector sum. Leaves are carried with the centerline. A bend is part of an ordinary pose -- an offset, read back with `getPlantJointPose()` and undone with `resetPlantPose()` -- and setting a bend on any joint type other than a petiole or peduncle, or on one whose centerline has a single segment, raises an error. A `PEDUNCLE` joint bends the same way (helios-core 1.3.101+), each flower or fruit carried rigidly with the point of the peduncle it is attached to.

When what is known is where the petiole's tip should be, `setPetioleTipPosition(plant_id, shoot_id, node_index, petiole_index, tip_position)` works out the bend and `length_scale` that put the tip of its centerline there, keeping the pitch, yaw and roll already set for the joint:

```python
plantarch.setPlantJointPose(plant_id, petiole, PlantJointPose(pitch_degrees=8, yaw_degrees=-12))
plantarch.setPetioleTipPosition(plant_id, petiole.shootID, petiole.node_index, petiole.petiole_index,
                                vec3(0.05, 0.02, 0.10))
pose = plantarch.getPlantJointPose(plant_id, petiole)   # pitch and yaw kept, bends filled in
```

`setPeduncleTipPosition(plant_id, shoot_id, node_index, petiole_index, bud_index, tip_position)` does the same for a peduncle (helios-core 1.3.101+). A floral bud is addressed by the indices of its `PEDUNCLE` joint:

```python
peduncle = next(j for j in plantarch.getPlantJoints(plant_id) if j.type == PlantJointType.PEDUNCLE)
plantarch.setPeduncleTipPosition(plant_id, peduncle.shootID, peduncle.node_index, peduncle.petiole_index,
                                 peduncle.bud_index, vec3(0.03, 0.01, 0.25))
```

### Prescribing Flowers and Fruit from Measurements

For reconstructions from measurements, a floral bud can be prescribed as petioles and leaves can (helios-core 1.3.101+):

- `setPeduncleNodePositions(plant_id, shoot_id, node_index, petiole_index, bud_index, node_positions, node_radii)` puts the peduncle on a measured centerline; its flowers or fruit are carried along.
- `setPeduncleFlowerCount(..., bud_index, flower_count)` rebuilds the bud with a given number of flowers or fruit.
- `setPeduncleFlowerGeometry(..., bud_index, flower_bases, flower_rotations, flower_sizes)` places each flower or fruit: its attachment point on the peduncle (world coordinates), its `AxisRotation(pitch, yaw, roll)` in **radians** in its rest frame on the peduncle (with all zero, its long axis points along the peduncle; a fruit hanging straight down from a horizontal peduncle has a pitch of `-pi/2`), and its size as a scale of its prototype.

The angles the model used for a grown flower or fruit do not reproduce its orientation when given here; read a grown organ's orientation from its pedicel joint (`getPlantJointFrame()` on its `PEDICEL` joint) instead. Each prescribed flower or fruit can then be posed at its own pedicel joint.

Prescribed geometry is held as the plant grows and through changes of the bud's state, is left alone by fruit collision avoidance and the solid-obstacle fruit adjustment, and is saved and restored by `writePlantStructureXML()` and `readPlantStructureXML()`. Call them in the order centerline, count, geometry.

A target is out of reach, and a `PlantArchitectureError` is raised with the plant left as it was, when no bend brings the tip to it, when it would bend the petiole more than 180 degrees, or when it would scale the petiole's length below 0.25 or above 4. A target behind the petiole's base is usually the first of these; turning the joint toward it first brings it within reach.

### Reading and Moving Single Flowers or Fruit

`getFloralBudState(plant_id, shoot_id, node_index, petiole_index, bud_index)` (helios-core 1.3.101+) reads how a bud's geometry came to be where it is, as a `FloralBudState`: `peduncle_placement` and each organ's `placement` are a `FloralPlacement` (`GROWN` by the model, `KEPT` after being posed and baked, or `PRESCRIBED` from measurements; only grown geometry is rebuilt when the bud changes state), `prescribed_flower_count`, `flower_sizes_prescribed`, and for each flower or fruit its long axis and normal in world coordinates and the combined turn collision avoidance has given it. `pedicelHasJoint(...)` tells whether one flower or fruit has a pedicel joint.

Three low-level functions place geometry without marking it prescribed, so the model rebuilds it when the bud next changes state. Prefer the functions above, or a pose of the peduncle or pedicel joint, unless you need exactly this:

| Method | Effect |
|---|---|
| `moveFloralOrganToFrame(..., flower_index, organ_base, organ_axis, organ_normal, scale_change=1.0)` | Move one flower or fruit rigidly to an attachment point and orientation, and scale it there |
| `replacePeduncleCenterline(..., node_positions, node_radii)` | Put the peduncle on a new centerline, carrying its flowers or fruit |
| `recordFloralOrganCollisionTurn(..., flower_index, axis, angle)` | Record, as a collision turn, a turn (radians) you have already given the organ with `Context.rotateObject()`; the organ itself is not turned |

### Growing On from a Pose

A pose lasts until the plant next grows. `advanceTime()` first makes the pose a permanent part of the plant, as `bakePlantPose()` does, and then grows the plant from where it stands. An internode or petiole whose length was posed keeps it, and the length it is growing toward is scaled by the same factor. After that every joint reads zero and later poses are measured from the posed plant.

```python
# Lay a cane down toward a trellis wire, then let the vine grow on from there
cane = PlantJointID(PlantJointType.SHOOT, shootID=cane_id)
plantarch.setPlantJointPose(plant_id, cane, PlantJointPose(pitch_degrees=60))
plantarch.advanceTime(30, plant_id=plant_id)
```

### Posing a Shoot by the Positions of its Nodes

When what is known is where a shoot should run -- along a wire, or along a centerline measured from a scan -- `setShootNodePositions(plant_id, shoot_id, positions)` works the joint poses out. It takes the position of the shoot's base followed by the tip of each of its internodes, so a shoot with N nodes takes N+1 positions:

```python
# Run a four-node cane out along a wire at a height of 1 m
along_wire = [cane_base, vec3(0.1, 0, 1), vec3(0.2, 0, 1), vec3(0.3, 0, 1), vec3(0.4, 0, 1)]
plantarch.setShootNodePositions(plant_id, cane_id, along_wire)
```

The shoot stays attached where it is, so the first position must be its base. Each internode keeps its own shape and is turned and scaled about its base until its tip is at its position, carrying its leaves, fruit and child shoots with it. The result is an ordinary pose: it can be read back with `getPlantJointPose()` and undone with `resetPlantPose()`. Positions say where each internode points but not how it is twisted about its own length.

**Note:** A plant that is posed, or whose pose has been made permanent, cannot yet be written with `writePlantStructureXML()` or copied with `duplicatePlantInstance()`, which raise an error rather than write a plant that would be read back in a different shape.

## Collision Detection

> **Build the plant first, then enable collision.** Collision hooks run while each
> phytomer is constructed, so enabling avoidance before `buildPlantInstanceFromLibrary()`
> changes how the initial geometry is assembled. Only growth that happens after the call
> is steered.


PlantArchitecture integrates advanced collision detection capabilities to enable realistic plant growth that responds to obstacles and other plants. The collision detection system uses cone-based ray tracing to guide plant growth away from obstacles while maintaining natural plant architecture.

### Overview

The collision detection system provides two primary modes:

1. **Soft Collision Avoidance**: Guides plant growth to naturally minimize collisions with itself and other plants while tending to fill open space (space colonization)
2. **Hard Obstacle Avoidance**: Strictly prevents plant growth through solid boundaries like ground, walls, or buildings

Both modes use a "perception cone" at the shoot apex to detect obstacles and guide growth direction. Ray-tracing calculations determine objects within the cone's field of view, allowing the plant to react appropriately.

### Perception Cone Parameters

The perception cone is the fundamental mechanism for collision detection. Key parameters control its behavior:

- **View Half-Angle** (degrees, 0-180): Field of view of the detection cone. Default: 80°
  - Wider angles detect more obstacles but increase computational cost
  - Narrower angles focus detection but may miss nearby obstacles

- **Look-Ahead Distance** (meters): How far ahead the plant "looks" for obstacles. Default: 0.1m
  - Longer distances detect distant obstacles earlier
  - Shorter distances are suitable for dense canopies

- **Sample Count** (rays): Number of rays launched within the cone. Default: 256
  - More samples provide better accuracy but reduce performance
  - Fewer samples improve speed but may miss small obstacles

- **Inertia Weight** (0-1): How strongly growth maintains previous direction. Default: 0.4
  - Lower values (e.g., 0.2) make growth more responsive to obstacles
  - Higher values (e.g., 0.6) make growth smoother and more gradual

### Soft Collision Avoidance

Soft collision avoidance guides plant growth to minimize collisions while maintaining natural architecture. Growth direction is adjusted toward the largest gap detected within the perception cone.

**Basic Usage:**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")

        # Enable soft collision avoidance with default parameters
        plantarch.enableSoftCollisionAvoidance()

        # Build canopy - plants will avoid each other during growth
        plant_ids = plantarch.buildPlantCanopyFromLibrary(
            canopy_center=vec3(0, 0, 0),
            plant_spacing=vec2(0.3, 0.3),
            plant_count=int2(3, 3),
            age=10.0
        )

        # Grow plants with collision avoidance active
        plantarch.advanceTime(30.0)
```

**Customized Parameters:**

```python
# Configure for dense canopy with close spacing
plantarch.setSoftCollisionAvoidanceParameters(
    view_half_angle_deg=60.0,    # Narrower cone for focused detection
    look_ahead_distance=0.05,     # Shorter distance for close obstacles
    sample_count=512,             # More samples for better accuracy
    inertia_weight=0.3            # More responsive to obstacles
)

plantarch.enableSoftCollisionAvoidance()
```

**Target-Specific Collision Detection:**

```python
# Create obstacles (e.g., support structures)
pole_uuids = [context.addPatch(vec3(0, 0, 0.5), size=(0.1, 1))]

# Enable collision avoidance only for specific obstacles
plantarch.enableSoftCollisionAvoidance(
    target_object_UUIDs=pole_uuids,
    enable_petiole_collision=True,  # Include petioles in detection
    enable_fruit_collision=False     # Exclude fruit (performance)
)
```

### Hard Obstacle Avoidance

Hard obstacle avoidance strictly prevents plant growth through solid boundaries. When an obstacle is detected within the avoidance distance, growth is redirected perpendicular to the obstacle surface.

**Basic Usage:**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Create ground plane
        ground_uuid = context.addPatch(
            center=vec3(0, 0, 0),
            size=(5, 5),
            color=RGBcolor(0.6, 0.4, 0.2)
        )

        # Create vertical wall
        wall_uuid = context.addPatch(
            center=vec3(1.5, 0, 0.5),
            size=(0.1, 3)
        )

        plantarch.loadPlantModelFromLibrary("tomato")

        # Enable solid obstacle avoidance
        plantarch.enableSolidObstacleAvoidance(
            obstacle_UUIDs=[ground_uuid, wall_uuid],
            avoidance_distance=0.3  # Stay 30cm away from obstacles
        )

        # Build plant near obstacles
        plant_id = plantarch.buildPlantInstanceFromLibrary(
            base_position=vec3(0.5, 0, 0),
            age=10.0
        )

        # Grow - plant will strictly avoid obstacles
        plantarch.advanceTime(25.0)
```

**With Fruit Adjustment:**

```python
# Create obstacles
ground = context.addPatch(vec3(0, 0, 0), size=(5, 5))
wall = context.addPatch(vec3(1.5, 0, 0.5), size=(0.1, 3))

# Enable fruit adjustment for large fruit near obstacles
plantarch.enableSolidObstacleAvoidance(
    obstacle_UUIDs=[ground, wall],
    avoidance_distance=0.4,
    enable_fruit_adjustment=True,    # Rotate fruit away from obstacles
    enable_obstacle_pruning=False    # Don't remove intersecting organs
)
```

### Fruit-Branch Collision Avoidance

Nothing in the growth model otherwise keeps a fruit out of the branches of its own plant: an
apple hanging from a 4 cm pedicel is wider than the pedicel is long and swings back into the spur
it grows from, and a grape cluster reaches the cordon or a neighbouring shoot.
`enableFruitBranchCollisionAvoidance()` (helios-core 1.3.96+) switches on a check that runs on every
time step of `advanceTime()` for every fruiting floral bud. It is off by default, independent of
the soft and hard collision avoidance above, and does not build a collision BVH.

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import vec3

with Context() as context, PlantArchitecture(context) as plantarch:
    plantarch.loadPlantModelFromLibrary("grapevine_VSP")
    plantarch.enableFruitBranchCollisionAvoidance()
    # Optional; these are the defaults
    plantarch.setFruitBranchCollisionParameters(max_swing_deg=90.0, candidate_refresh_days=10.0,
                                                clearance=0.0, settle_rate_deg_per_day=10.0)
    plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 300.0)
    plantarch.advanceTime(120.0)
```

**What it does.** A fruit found inside an internode is moved out at one of two hinges: the
peduncle swings rigidly about the node it grows from, with everything it carries, or the fruit
tilts about its own attachment point on the peduncle, the way a pedicel bends and a fruit leans
when it comes to rest against a limb. At each step the hinge that moves the deepest contact out
with the smaller rotation is used (a grape cluster on an 8 cm peduncle mostly swings; an apple on a
4 cm pedicel resting against its shoot mostly tilts). Rotations accumulate as the fruit grows, so
a fruit that is already clear is not moved again. A fruit that cannot be cleared within the allowed
rotation at either hinge, for example one wedged between spurs, is left at the least-penetrating
pose reached and is not retried until it has grown.

**Settling back.** On every time step, a swung peduncle or tilted fruit that is clear of every
branch is turned back toward its grown, hanging pose by up to `settle_rate_deg_per_day`, and only
as far as it stays clear. A fruit resting against a limb therefore stays resting against it, while
one whose branch has grown away swings back over a few days. Only the internodes of the fruit's
own plant are considered; leaves, petioles, flowers, other plants and user obstacles are not (the
latter are handled by the hard obstacle fruit adjustment above).

**How fruit are tested.** Fruit meshes are never used as collision primitives. Each fruit is given
an analytic proxy built from its mesh (an enclosing sphere, a chain of spheres along its axis and,
for meshes of at most 1000 primitives, the triangles themselves), tested against capsules of the
plant's internode skeleton. Each bud keeps a list of the internode segments within reach of its
node, rebuilt every `candidate_refresh_days` or when the plant gains or loses shoots, so a shoot
that appears between refreshes is only seen at the next one. The per-step cost is a small fraction
of a growth step.

| Method | Effect |
|---|---|
| `enableFruitBranchCollisionAvoidance()` | Start testing fruit against the internodes of their own plant on every time step |
| `disableFruitBranchCollisionAvoidance()` | Stop testing; peduncles and fruit already moved keep their pose |
| `setFruitBranchCollisionParameters(max_swing_deg=90, candidate_refresh_days=10, clearance=0, settle_rate_deg_per_day=10)` | Largest swing or tilt (degrees, at most 180), days between rebuilds of each bud's candidate list, gap to leave between fruit and branch surface (m), and settling rate (degrees/day, 0 disables settling) |

The swing of each peduncle and the tilt of each fruit are saved by `writePlantStructureXML()` and
reapplied by `readPlantStructureXML()`. A bud whose peduncle is rebuilt (a new flowering, a
harvest) starts unswung again.

A floral bud whose peduncle, flowers or fruit were prescribed from measurements (see [Prescribing Flowers and Fruit from Measurements](#prescribing-flowers-and-fruit-from-measurements), helios-core 1.3.101+) is left where it was put: it is neither swung nor tilted.

### Performance Optimization

Collision detection can be computationally expensive. Several optimization techniques improve performance:

#### Static Obstacle Marking

Mark non-moving geometry as static to enable BVH (Bounding Volume Hierarchy) optimization:

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Create static environment
        ground = context.addPatch(vec3(0, 0, 0), size=(10, 10))
        building = context.addPatch(vec3(3, 3, 1), size=(2, 2))

        static_uuids = [ground, building]

        plantarch.loadPlantModelFromLibrary("soybean")

        # IMPORTANT: Enable collision detection FIRST
        plantarch.enableSoftCollisionAvoidance()

        # THEN mark static obstacles (builds optimized BVH)
        plantarch.setStaticObstacles(static_uuids)

        # Build plants with optimized collision detection
        plant_ids = plantarch.buildPlantCanopyFromLibrary(
            canopy_center=vec3(0, 0, 0),
            plant_spacing=vec2(0.5, 0.5),
            plant_count=int2(5, 5),
            age=15.0
        )

        plantarch.advanceTime(30.0)
```

**Key Points:**
- Static obstacles should not move during simulation
- BVH is built once and reused for all ray queries
- Significantly improves performance in complex scenes
- Must call `setStaticObstacles()` AFTER `enableSoftCollisionAvoidance()`

#### Organ Filtering

Selectively include organ types in collision detection to balance accuracy and performance:

```python
# Configure which organs participate in collision detection
plantarch.setCollisionRelevantOrgans(
    include_internodes=True,   # Include stems
    include_leaves=True,       # Include leaf blades
    include_petioles=False,    # Exclude petioles (performance)
    include_flowers=False,     # Exclude flowers
    include_fruit=False        # Exclude fruit
)

plantarch.enableSoftCollisionAvoidance()
```

**Default Configuration:**
- Only leaves are included by default (best performance)
- Internodes, petioles, flowers, and fruit are excluded

**Recommendations:**
- For most crops: leaves only (default)
- For woody plants: leaves + internodes
- For dense canopies: leaves + internodes + petioles
- Always benchmark performance impact when adding organ types

#### Geometry Update Scheduling

While collision detection is on, `advanceTime()` pushes the plant geometry to the Context only every few growth
steps, so collision queries run against geometry up to that many steps old. `setGeometryUpdateScheduling()` sets the
interval (default 3) and whether a step in which collision avoidance redirected growth also updates the Context:

```python
plantarch.enableSoftCollisionAvoidance()
plantarch.setGeometryUpdateScheduling(update_frequency=1, force_update_on_collision=True)   # most accurate
plantarch.setGeometryUpdateScheduling(update_frequency=10, force_update_on_collision=False) # fastest
```

The setting changes how plants grow around each other, not only how fast. With collision detection on, the Context is
not refreshed at the end of `advanceTime()`, so it can lag the plant by up to `update_frequency` steps; use 1 when the
Context must be current after every call. With collision detection off the setting has no effect, since the geometry
is updated once at the end of every `advanceTime()`. Before helios-core 1.3.99 `force_update_on_collision` was
ignored and the Context was always updated when collision avoidance acted.

### Querying Collision-Relevant Geometry

Retrieve which objects are participating in collision detection for visualization or debugging:

```python
# Get collision-relevant object IDs for a specific plant
collision_obj_ids = plantarch.getPlantCollisionRelevantObjectIDs(plant_id)

print(f"Plant {plant_id} has {len(collision_obj_ids)} collision-relevant objects")

# Highlight collision geometry in visualization
for obj_id in collision_obj_ids:
    context.setObjectColor(obj_id, RGBcolor(1, 0, 0))  # Red highlight
```

### Disabling Collision Detection

Turn off collision detection when not needed:

```python
# Disable collision detection
plantarch.disableCollisionDetection()

# Plant growth will no longer check for collisions
plantarch.advanceTime(10.0)
```

### Complete Workflow Example

Realistic scenario combining all collision detection features:

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # 1. Create environment
        ground = context.addPatch(vec3(0, 0, 0), size=(8, 8))
        building = context.addPatch(vec3(2, 2, 1), size=(2, 2))
        fence_uuids = [
            context.addPatch(vec3(-3, y, 0.5), size=(0.1, 1))
            for y in range(-3, 4)
        ]

        static_uuids = [ground, building] + fence_uuids

        # 2. Load plant model
        plantarch.loadPlantModelFromLibrary("cowpea")

        # 3. Configure collision parameters
        plantarch.setSoftCollisionAvoidanceParameters(
            view_half_angle_deg=80.0,
            look_ahead_distance=0.1,
            sample_count=256,
            inertia_weight=0.4
        )

        # 4. Set organ filtering
        plantarch.setCollisionRelevantOrgans(
            include_internodes=True,
            include_leaves=True,
            include_petioles=False,
            include_flowers=False,
            include_fruit=False
        )

        # 5. Build the canopy BEFORE enabling collision. Collision hooks run while
        #    each phytomer is constructed, so enabling them first changes how the
        #    initial plants are assembled and makes otherwise identical runs diverge
        #    from day zero.
        plant_ids = plantarch.buildPlantCanopyFromLibrary(
            canopy_center=vec3(-1, -1, 0),
            plant_spacing=vec2(0.5, 0.5),
            plant_count=int2(4, 4),
            age=8.0
        )

        # 6. Enable soft collision avoidance
        plantarch.enableSoftCollisionAvoidance()

        # 7. Mark static obstacles for optimization (after enabling avoidance)
        plantarch.setStaticObstacles(static_uuids)

        # 8. Enable hard obstacle avoidance
        plantarch.enableSolidObstacleAvoidance(
            obstacle_UUIDs=[building] + fence_uuids,
            avoidance_distance=0.4,
            enable_fruit_adjustment=True
        )

        # 9. Grow plants with all collision features active
        plantarch.advanceTime(35.0)

        # 10. Save results
        context.writeOBJ("collision_example.obj")
```

### Performance Considerations

Collision detection computational cost scales with:
- **Scene complexity**: Number of primitives in the scene
- **Perception cone size**: Larger cones require more ray queries
- **Sample count**: More rays = more intersection tests
- **Plant density**: More plants = more collision checks
- **Organ inclusion**: More organ types = larger BVH

**Performance Tips:**

1. **Use static obstacles** for non-moving geometry (ground, buildings)
2. **Filter organs** - include only necessary organ types (default: leaves only)
3. **Tune cone parameters** - smaller cones and fewer samples for dense canopies
4. **Enable selectively** - only activate collision detection when needed
5. **Batch growth** - use larger time steps (e.g., 5-10 days) rather than daily increments

**Example Performance Settings:**

```python
# High accuracy (slower, for publication-quality results)
plantarch.setSoftCollisionAvoidanceParameters(
    view_half_angle_deg=90.0,
    look_ahead_distance=0.15,
    sample_count=512,
    inertia_weight=0.4
)

# Balanced (recommended for most applications)
plantarch.setSoftCollisionAvoidanceParameters(
    view_half_angle_deg=80.0,
    look_ahead_distance=0.1,
    sample_count=256,
    inertia_weight=0.4
)

# Fast (for rapid prototyping or large-scale simulations)
plantarch.setSoftCollisionAvoidanceParameters(
    view_half_angle_deg=60.0,
    look_ahead_distance=0.08,
    sample_count=128,
    inertia_weight=0.5
)
```

### Common Patterns

**Pattern 1: Dense Canopy with Self-Avoidance**

```python
# Plants avoid themselves and neighbors
plantarch.setSoftCollisionAvoidanceParameters(
    view_half_angle_deg=70.0,
    look_ahead_distance=0.08,
    sample_count=256,
    inertia_weight=0.3
)
plantarch.setCollisionRelevantOrgans(
    include_internodes=True,
    include_leaves=True,
    include_petioles=False,
    include_flowers=False,
    include_fruit=False
)
plantarch.enableSoftCollisionAvoidance()
```

**Pattern 2: Greenhouse with Infrastructure**

```python
# Create greenhouse structure
posts = []
for x in [-2, 2]:
    for y in [-2, 2]:
        posts.append(context.addPatch(vec3(x, y, 1), size=(0.1, 2)))

# Configure collision detection
plantarch.enableSoftCollisionAvoidance()
plantarch.setStaticObstacles(posts)  # Optimize for static posts
plantarch.enableSolidObstacleAvoidance(
    obstacle_UUIDs=posts,
    avoidance_distance=0.3
)
```

**Pattern 3: Field with Ground Clipping**

```python
# Prevent growth below ground
ground = context.addPatch(vec3(0, 0, 0), size=(20, 20))

plantarch.enableSolidObstacleAvoidance(
    obstacle_UUIDs=[ground],
    avoidance_distance=0.05,  # Very close to ground
    enable_fruit_adjustment=True  # Adjust fruit on ground
)
```

### Troubleshooting

**Problem: Plants still collide despite collision detection**

- Check that `enableSoftCollisionAvoidance()` was called before `advanceTime()`
- Increase `sample_count` for better detection accuracy
- Reduce `inertia_weight` for more responsive avoidance
- Verify collision-relevant organs are correctly configured

**Problem: Poor performance with collision detection**

- Mark static geometry with `setStaticObstacles()`
- Reduce `sample_count` (try 128 or 64)
- Reduce `view_half_angle_deg` (try 60° or 50°)
- Filter organs to leaves only
- Use larger time steps in `advanceTime()`

**Problem: `setStaticObstacles()` fails**

- Ensure `enableSoftCollisionAvoidance()` is called FIRST
- Static obstacles require collision detection to be active
- C++ library enforces this requirement

**Problem: Unnatural plant growth patterns**

- Increase `inertia_weight` for smoother growth (try 0.5-0.6)
- Reduce `look_ahead_distance` to react to closer obstacles only
- Check that obstacle geometry is correctly positioned

### Example Scripts

Complete working examples are available in `docs/examples/`:

- **`plantarch_collision_sample.py`**: Comprehensive collision detection examples including:
  - Basic soft collision avoidance
  - Parameter tuning for different scenarios
  - Hard obstacle avoidance with solid boundaries
  - Performance optimization with static obstacles
  - Organ-specific collision filtering
  - Complete realistic workflow

Run the examples:

```bash
python docs/examples/plantarch_collision_sample.py
```

## File I/O and Persistence

PlantArchitecture provides comprehensive file I/O capabilities to save and load plant structures, export geometry for external processing, and integrate with biomechanical analysis tools. These features enable plant structure persistence, library creation, and interoperability with other software.

### Overview

The following file I/O methods are available:

1. **`writePlantStructureXML()`**: Save complete plant structure to XML for later loading
2. **`readPlantStructureXML()`**: Load saved plant structures from XML files
3. **`writePlantMeshVertices()`**: Export all mesh vertices for external processing
4. **`writeQSMCylinderFile()`**: Export to TreeQSM format for biomechanical analysis
5. **`writePlantStructureUSD()`**: Export plant structure as a USD articulated rigid body for NVIDIA IsaacSim physics simulation
6. **`getPlantLeafObjectIDsNearFruit()`**: Get the leaves close to fruit, for dividing only those into bending segments (helios-core 1.3.102)
7. **`getPlantArticulation()`**: Return the same links and joints as `writePlantStructureUSD()` as Python objects, without writing a file (helios-core 1.3.98)
8. **`registerGrowthFrame()`** / **`writePlantGrowthUSD()`** / **`clearGrowthFrames()`** / **`getGrowthFrameCount()`**: Capture and export per-step growth snapshots as a time-sampled USD animation file (importable into Blender)

All methods work with both string paths and `pathlib.Path` objects, and correctly handle relative/absolute paths.

### Save and Load Plant Structures (XML)

XML format preserves complete plant architecture including shoot structure, organ properties, and growth state. This enables:
- Saving plant growth stages for later analysis
- Creating reusable plant libraries
- Sharing plant structures between simulations
- Checkpointing long-running simulations

**Basic Usage:**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

# Save plant to XML
with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=30.0)

        # Grow plant
        plantarch.advanceTime(15.0)

        # Save to XML
        plantarch.writePlantStructureXML(plant_id, "bean_day45.xml")
        print("Plant saved successfully")

# Load plant from XML (in new context)
with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Must load model before reading XML
        plantarch.loadPlantModelFromLibrary("bean")

        # Load saved plant(s)
        plant_ids = plantarch.readPlantStructureXML("bean_day45.xml")
        print(f"Loaded {len(plant_ids)} plant(s)")
```

**Important Notes:**
- Plant model must be loaded (`loadPlantModelFromLibrary()`) before calling `readPlantStructureXML()`
- XML files can contain multiple plants (returns list of plant IDs)
- Use `quiet=True` parameter to suppress console output during loading
- XML format is Helios-native and preserves all plant structure details
- The build parameters a plant was built with are saved with it, together with its model name,
  and are validated and restored on reading (see `getPlantBuildParameters()`)

**Quiet Mode:**

```python
# Load without console output
plant_ids = plantarch.readPlantStructureXML("bean_day45.xml", quiet=True)
```

### Export Mesh Vertices

Export all vertex coordinates from plant geometry for external processing such as:
- Convex hull calculation
- Bounding volume computation
- Custom geometric analysis
- Integration with external modeling tools

**Basic Usage:**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Create plant
        plantarch.loadPlantModelFromLibrary("tomato")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=25.0)

        # Export vertices
        plantarch.writePlantMeshVertices(plant_id, "tomato_vertices.txt")
        print("Vertices exported successfully")

# Read and analyze exported vertices
with open("tomato_vertices.txt", 'r') as f:
    for i, line in enumerate(f.readlines()[:5]):
        x, y, z = line.strip().split()
        print(f"Vertex {i+1}: ({x}, {y}, {z})")
```

**Output Format:**
- Plain text file with one vertex per line
- Three space-separated floating-point values per line: `x y z`
- All vertices from all primitive meshes in the plant
- Coordinates in global coordinate system

**Example Applications:**

```python
import numpy as np

# Load vertices for analysis
vertices = np.loadtxt("tomato_vertices.txt")

# Calculate bounding box
min_coords = vertices.min(axis=0)
max_coords = vertices.max(axis=0)
print(f"Bounding box: {min_coords} to {max_coords}")

# Calculate plant volume (approximate with convex hull)
from scipy.spatial import ConvexHull
hull = ConvexHull(vertices)
volume = hull.volume
print(f"Convex hull volume: {volume:.3f} m³")
```

### Export TreeQSM Cylinder Format

Export plant structure in TreeQSM (Quantitative Structure Model) format for biomechanical analysis and structural modeling. TreeQSM is widely used in forestry and biomechanics research.

**Basic Usage:**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        # Create tree
        plantarch.loadPlantModelFromLibrary("almond")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=50.0)

        # Export to TreeQSM format
        plantarch.writeQSMCylinderFile(plant_id, "almond_qsm.txt")
        print("TreeQSM file exported successfully")
```

**TreeQSM Format Details:**

The exported file contains tab-separated values with the following information for each cylinder:
- Cylinder dimensions (radius, length)
- Spatial position and orientation
- Branch topology (parent, extension, branch IDs)
- Branch hierarchy (order, position in branch)
- Quality metrics (distance, coverage)

**Reference:** Raumonen et al. (2013) "Fast Automatic Precision Tree Models from Terrestrial Laser Scanner Data" *Remote Sensing* 5(2):491-520

**Use Cases:**
- Biomechanical modeling and structural analysis
- Wind resistance calculations
- Carbon storage estimation
- Tree architecture studies
- Integration with TreeQSM analysis tools

### Export USD Articulated Rigid Body (IsaacSim Physics)

Export the plant structure as a PhysX articulation in USDA (ASCII USD) format for NVIDIA IsaacSim physics simulation. Each tube segment becomes a capsule-shaped rigid link connected to its parent by a joint whose local frames encode the rest-pose orientation. Every joint locks translation, limits bending to ±60 degrees and carries a spring on each rotation axis, with stiffness derived from beam bending stiffness (`K = E*I/L`) and damping proportional to it (`damping_time_constant`). Leaves, fruits, and flowers are represented as mass bodies attached by spring links.

As of helios-core 1.3.97 a material's normal or bump map is written as a tangent-space normal map
connected to the `UsdPreviewSurface` normal input, named organ materials keep the normal map of
the material they are made from, and a patch without (u,v) coordinates is written with the
coordinates of the whole image.

**Basic Usage:**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("almond")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=50.0)

        # Default physics parameters
        plantarch.writePlantStructureUSD(plant_id, "almond.usda")

        # Custom physics parameters
        plantarch.writePlantStructureUSD(
            plant_id, "almond_custom.usda",
            elastic_modulus=8e9,         # Young's modulus (Pa)
            wood_density=750.0,          # kg/m^3
            damping_time_constant=0.03,  # s; joint damping = time constant * stiffness
            leaf_mass_per_area=0.04,     # kg/m^2
            fruit_mass=0.005,            # kg
        )
```

### Leaves That Bend in a Physics Simulation {#PlantArchBendingLeaves}

By default each leaf is one rigid piece on a stiff joint. When leaves are pushed aside, such as by a robot reaching for fruit behind them, their blades can be made to bend by dividing them into segments with hinges between them (helios-core 1.3.102). `writePlantStructureUSD()`, `getPlantArticulation()` and `USDExportParameters` (for `PhysicsEngine.addPlant()`) take the same settings:

```python
leaves = plantarch.getPlantLeafObjectIDsNearFruit(plant_id, 0.05)  # only the leaves within 5 cm of a fruit

plantarch.writePlantStructureUSD(
    plant_id, "strawberry.usda",
    leaf_segments=3,
    leaf_bending_stiffness=2e-4,      # N m; bending stiffness of the blade per unit width, measured as described below
    segmented_leaf_objIDs=leaves,
    petiole_elastic_modulus=1e8,      # Pa; green petioles are much softer than wood
    gravity_preload=True,             # the plant keeps the shape it was grown in
    damping_ratio=0.5,                # leaves settle soon after they are let go
)
```

The stiffnesses above are placeholders that show the units, not measurements for any species.

- **Stiffness.** To measure `leaf_bending_stiffness`, clamp a leaf level at the base of its blade and record how far its tip droops, `d`, over its length `L`. If the droop is small compared with the length, the stiffness is `leaf_mass_per_area * 9.81 * L**4 / (8 * d)`.
- **Number of segments.** The droop of a uniform blade under its own weight does not depend on the number of segments; three are usually enough for a leaf that is pushed by something.
- **Which leaves.** Each segment adds a joint, so divide only the leaves that matter. `segmented_leaf_objIDs=None` (the default) divides every leaf, and an empty list divides none. Leaves left in one piece get the same stiffness at their base.
- **Weight.** A leaf already has the shape it takes under its own weight, so its joints are preloaded to carry that weight and gravity does not bend it a second time. `gravity_preload` does the same for the rest of the plant, and is worth setting whenever petioles are soft.
- **Damping.** Soft petioles that carry much weight can sway for several seconds after they are let go. `damping_ratio` damps each joint for the weight beyond it: 0.5 settles a leaf within a swing or two.
- **Limits.** The blade bends along its length but does not fold about its midrib. Only leaves built by the default leaf prototype can be divided; leaves read from an OBJ file or built by a custom prototype function stay in one piece, and a warning gives their number.

### Plants in a PhysX Scene of Your Own {#PlantArchPushedPlants}

The solver settings in the file were chosen for plants that a robot pushes (helios-core 1.3.102). Some of them belong to the physics scene, and a stage that references the plant has its own, so set these there:

- **Solver.** Set `physxScene:solverType` to `PGS`. With TGS, a push can throw a plant apart within a single step, whether or not its leaves bend, and leaves sag by about a centimeter.
- **Iterations.** PhysX runs every articulation in the scene at the highest position iteration count of any of them, and one without a count at 32. Give the robot the plant's count (`solver_position_iterations`, 8 by default), or the scene runs at the robot's. At 8, steps took 2.6 to 2.9 times less time than at 32. If the scene has to use TGS, use at least 32 for the plants: at 8 they droop by centimeters.
- **Step rate.** Use 120 steps per second, and set `physics_steps_per_second=120` to match. 60 is not enough for plants that are pushed.

In IsaacSim 6.1, strawberry and cherry tomato plants were pushed along varied paths at 120 steps per second, with this many blowing up (a link passing 20 m/s, or a position that is not finite):

| Settings | Plants that blew up |
|---|---|
| TGS, 32 iterations, rigid contact, no joint speed cap | 193 of 1968 |
| PGS, 32 iterations, and the default contact and joint speed cap | 15 of 1968 |
| PGS, 8 iterations, and the default contact and joint speed cap | 0 of 608 |

Leaves sagged by at most 5 mm with PGS at 8 iterations, and by less at 32. A plant can still blow up now and then, so reset a simulation in which any link moves faster than about 20 m/s.

### Articulation Without a File

`getPlantArticulation(plant_id, ...)` (helios-core 1.3.98) builds the same links and joints that `writePlantStructureUSD()` exports and returns them as a `PlantArticulation`, so a physics engine can be driven directly from Python. It takes the same physical parameters as `writePlantStructureUSD()`. Each `PlantArticulationLink` has a name, type (internode, petiole, peduncle, leaf, fruit or flower), parent link index (every parent precedes its children), center-of-mass position, orientation quaternion `(qw, qx, qy, qz)`, capsule radius and half length, mass, principal inertia, source object ID, and the `PlantJointID` of the skeleton joint that carries it (see [Re-posing a Grown Plant](#PlantArchPose)); a flower or fruit link names its own `PEDICEL` joint (helios-core 1.3.101+; before, its peduncle joint). Each `PlantArticulationJoint` gives the parent and child link indices, the anchor in each link's frame, and the stiffness, damping and armature.

With `leaf_segments`, each segment of a divided leaf is a link of its own: `leaf_segment` counts from the base of the blade, `leaf_segment_count` gives the number of segments, and `segment_triangles` and `segment_vertices` give the part of the leaf's mesh that moves with it. The joint between two segments has `is_hinge` set and turns about `hinge_axis`; `spring_preload` is the moment a joint's spring exerts in the rest pose.

```python
articulation = plantarch.getPlantArticulation(plant_id, wood_density=700.0)
total_mass = sum(link.mass for link in articulation.links)
```

### Growth Animation Export (USD for Blender)

Capture per-step plant geometry snapshots during a growth simulation and export them as a time-sampled USDA animation that imports directly into Blender. Organs that appear during growth are toggled visible at the appropriate frame.

**Basic Usage:**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=5.0)

        # Capture a frame after each growth step
        for _ in range(10):
            plantarch.advanceTime(2.0)
            plantarch.registerGrowthFrame(plant_id)

        print(f"Captured {plantarch.getGrowthFrameCount(plant_id)} frames")

        # Export as a 1-second-per-frame animation
        plantarch.writePlantGrowthUSD(plant_id, "bean_growth.usda", seconds_per_frame=1.0)

        # Reset frame storage when done
        plantarch.clearGrowthFrames(plant_id)
```

This export is visual-only — no physics prims, joints, or collision shapes are written. For physics simulation, use `writePlantStructureUSD()` instead.

### Path Handling

All file I/O methods accept both string paths and `pathlib.Path` objects, and correctly handle relative/absolute paths while preserving the user's working directory.

**Using pathlib.Path:**

```python
from pathlib import Path
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=20.0)

        # Create output directory
        output_dir = Path("plant_data")
        output_dir.mkdir(exist_ok=True)

        # All methods work with Path objects
        vertices_file = output_dir / "vertices.txt"
        plantarch.writePlantMeshVertices(plant_id, vertices_file)

        xml_file = output_dir / "plant.xml"
        plantarch.writePlantStructureXML(plant_id, xml_file)

        qsm_file = output_dir / "qsm.txt"
        plantarch.writeQSMCylinderFile(plant_id, qsm_file)

        print(f"All files saved to {output_dir.absolute()}")
```

**Path Features:**
- Works with both relative and absolute paths
- User's working directory is preserved across all operations
- Automatic path resolution before C++ operations
- Compatible with `pathlib.Path` and string paths

### Creating Plant Libraries

Save plants at different growth stages to build reusable libraries:

```python
from pathlib import Path
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

# Create library directory
library_dir = Path("soybean_library")
library_dir.mkdir(exist_ok=True)

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("soybean")

        # Save plants at multiple growth stages
        growth_stages = [10, 20, 30, 40, 50]  # days

        for age in growth_stages:
            # Create plant at this age
            plant_id = plantarch.buildPlantInstanceFromLibrary(
                base_position=vec3(0, 0, 0),
                age=float(age)
            )

            # Save to library
            filename = library_dir / f"soybean_day{age}.xml"
            plantarch.writePlantStructureXML(plant_id, str(filename))

            # Get statistics
            uuids = plantarch.getAllPlantUUIDs(plant_id)
            print(f"Day {age}: {len(uuids)} primitives -> {filename.name}")

print(f"\nCreated library with {len(growth_stages)} growth stages")
print(f"Library location: {library_dir.absolute()}")
```

**Using the Library:**

```python
# Load specific growth stage from library
with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("soybean")

        # Load day 30 plant
        library_file = Path("soybean_library/soybean_day30.xml")
        plant_ids = plantarch.readPlantStructureXML(str(library_file))
        print(f"Loaded plant {plant_ids[0]} from library")

        # Continue growing from library state
        plantarch.advanceTime(10.0)
```

### Multi-Plant Canopy Persistence

Save and load entire canopies for complex scene persistence:

```python
from pathlib import Path
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

# Save canopy
with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")

        # Create 3x3 canopy
        plant_ids = plantarch.buildPlantCanopyFromLibrary(
            canopy_center=vec3(0, 0, 0),
            plant_spacing=vec2(0.5, 0.5),
            plant_count=int2(3, 3),
            age=25.0
        )

        # Grow canopy
        plantarch.advanceTime(15.0)

        # Save each plant
        canopy_dir = Path("bean_canopy")
        canopy_dir.mkdir(exist_ok=True)

        for i, plant_id in enumerate(plant_ids):
            filename = canopy_dir / f"plant_{i}.xml"
            plantarch.writePlantStructureXML(plant_id, str(filename))

        print(f"Saved {len(plant_ids)} plants to {canopy_dir}")

# Load canopy
with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")

        loaded_plants = []
        for i in range(9):  # 3x3 = 9 plants
            filename = Path(f"bean_canopy/plant_{i}.xml")
            plant_ids = plantarch.readPlantStructureXML(str(filename), quiet=True)
            loaded_plants.extend(plant_ids)

        print(f"Loaded {len(loaded_plants)} plants from canopy")

        # Continue simulation
        plantarch.advanceTime(10.0)
```

### Integration Workflow Examples

**Workflow 1: Growth Time Series**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("maize")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=10.0)

        # Save snapshots at regular intervals
        time_series = [0, 5, 10, 15, 20]  # days from now

        for days in time_series:
            if days > 0:
                plantarch.advanceTime(float(days))

            # Save structure
            plantarch.writePlantStructureXML(plant_id, f"maize_t{days}.xml")

            # Export geometry
            plantarch.writePlantMeshVertices(plant_id, f"maize_t{days}_vertices.txt")

            print(f"Saved snapshot at t={days} days")
```

**Workflow 2: External Analysis Pipeline**

```python
from pyhelios import Context, PlantArchitecture
from pyhelios.types import *
import numpy as np

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("walnut")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=100.0)

        # Export for different analysis types

        # 1. TreeQSM format for biomechanics
        plantarch.writeQSMCylinderFile(plant_id, "walnut_biomech.txt")

        # 2. Vertices for convex hull analysis
        plantarch.writePlantMeshVertices(plant_id, "walnut_verts.txt")

        # 3. XML for archival
        plantarch.writePlantStructureXML(plant_id, "walnut_archive.xml")

        print("Exported to multiple formats for external analysis")

# External processing
vertices = np.loadtxt("walnut_verts.txt")
print(f"Loaded {len(vertices)} vertices for analysis")

# Your analysis code here...
```

### Error Handling

File I/O operations include comprehensive error handling:

```python
from pyhelios import Context, PlantArchitecture, PlantArchitectureError
from pyhelios.types import *

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("bean")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), age=20.0)

        try:
            # Attempt write operation
            plantarch.writePlantStructureXML(plant_id, "output/plant.xml")
        except PlantArchitectureError as e:
            print(f"Write failed: {e}")
            # Handle error (e.g., create directory)

        try:
            # Attempt read operation
            plant_ids = plantarch.readPlantStructureXML("nonexistent.xml")
        except PlantArchitectureError as e:
            print(f"Read failed: {e}")
            # Handle error

        # Parameter validation
        try:
            plantarch.writePlantStructureXML(-1, "plant.xml")
        except ValueError as e:
            print(f"Invalid parameter: {e}")
```

**Common Errors:**
- `ValueError`: Invalid parameters (negative plant ID, empty filename)
- `PlantArchitectureError`: File operation failed (permissions, missing file, invalid XML)
- Model not loaded before `readPlantStructureXML()` (must call `loadPlantModelFromLibrary()` first)

### Example Scripts

Complete working examples are available in `docs/examples/`:

- **`plantarch_file_io_sample.py`**: Comprehensive file I/O examples including:
  - Saving and loading plant structures
  - Exporting mesh vertices for external processing
  - TreeQSM format export for biomechanics
  - Creating plant libraries with growth stages
  - Multi-plant canopy persistence
  - Flexible path handling with pathlib

Run the examples:

```bash
python docs/examples/plantarch_file_io_sample.py
```