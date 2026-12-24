## What PyHelios is

PyHelios is the Python interface to Helios, a C++ library for 3D plant and environmental simulation.
A simulation is a Python script that builds geometry in a `Context` and runs plug-in models on it
(`RadiationModel`, `PlantArchitecture`, `EnergyBalanceModel`, `LiDARCloud`, `Visualizer`, ...). Do not
edit PyHelios or Helios library sources to make a script work. If the API seems to be missing
something or to misbehave, stop and tell the user.

## Setting up a simulation case

1. **Pin down the question first.** Confirm with the user what is simulated, at what scale (leaf,
   plant, canopy), over what period, and which outputs they need. The outputs decide the plug-ins.
2. **Work from the docs and docstrings, not memory.** PyHelios and Helios change between versions and
   your training data is likely out of date. Read the docstring of every class and method you call,
   and the plug-in's page in the PyHelios documentation (`docs/plugin_<name>.md` in the source tree,
   https://plantsimulationlab.github.io/PyHelios/ online) for units, primitive data labels, and
   required call order. The examples in `docs/examples/` are runnable starting points.
3. **Check which plug-ins the installed build has:** `python -m pyhelios.plugins status`. A plug-in
   left out of the build raises a "plugin not available" error; that is a build question, not a code
   bug.
4. **Read all output.** Read stdout and stderr in full, every time. Helios prints a `WARNING` when an
   input is suspicious or a result may be wrong, and still runs to completion. Do not report success
   until every warning is resolved or reported to the user.
5. **Start small, then scale.** Run a reduced case first (few plants, coarse resolution, few time
   steps) and sanity-check the outputs physically before the full run.
6. **Look at every image before handing it over.** Open each image the script writes (Visualizer
   `printWindow()`, radiation camera images) and inspect it: scene in frame, not black, blank, or
   saturated, plausible sky, lighting, and colors. Fix problems before reporting.

## Choosing how to render images

PyHelios makes images in three ways. Pick by what the image is for, and ask the user if that is unclear.

- **Visualizer OpenGL view** (`Visualizer.printWindow()`, `plotInteractive()`): fast, for previews and
  interactive viewing. Start here while a scene is still being built and needs many test renders.
- **Visualizer path tracer** (`Visualizer.renderPathTraced()`): high-quality, realistic still images
  when only an RGB image is needed. Primitive colors act as RGB reflectances, not spectra, so its pixel
  values are not radiometric measurements.
- **Radiation camera** (`RadiationModel.addRadiationCamera()`): multispectral or thermal images, or
  images coupled to the simulated physics, such as leaf optics, leaf nitrogen, temperatures from the
  energy balance, or the radiation model's absorbed fluxes. It needs a ray-tracing backend and the most
  set-up (see the radiation camera pitfalls below).

## Conventions

- **Coordinates:** right-handed, z up, +y North, +x East; azimuth clockwise from North (from +y
  toward +x).
- **Angles:** core geometry uses **radians** (`SphericalCoord`, `make_SphericalCoord()`,
  `Context.rotatePrimitive()`, `Context.rotateObject()`), and `make_SphericalCoord()` takes
  *elevation*, not zenith. Plug-in setters often take **degrees**, sometimes inconsistently within one
  class (LiDAR `addGrid()` takes degrees, `addGridCell()` radians). Check each parameter's docstring; a
  test with angle 0 cannot tell the two apart.
- **Units:** SI unless the docs say otherwise. Radiation flux is a density (W/m²): summing it over
  primitives is meaningless; weight by primitive area.
- **Use the Helios types** (`vec2`, `vec3`, `RGBcolor`, `SphericalCoord`, ... from `pyhelios.types`)
  where a method asks for them; some also accept a plain list or tuple. Passing the wrong Helios type
  (an `RGBcolor` where a `vec3` belongs) raises a validation error naming the parameter, so read it
  rather than converting blindly.
- **Plug-ins communicate through named primitive data.** A misspelled label or wrong data type fails
  at run time or reads nothing. Each plug-in doc tabulates its input and output labels.
- **Use context managers** (`with Context() as context:`, `with RadiationModel(context) as radiation:`)
  so native resources are released, and do not use a plug-in model after its `Context` is closed.

## Pitfalls

- **Errors are fatal on purpose.** Read the exception message and fix the cause. Never catch it to
  continue, and never substitute made-up default values.
- **Longitude and UTC offset are positive WEST** (`SolarPosition`, `Context.setLocation()`), the
  opposite of maps, GPS, and ISO 6709: Davis, CA (121.76 W, UTC-8) is `longitude=121.76,
  utc_offset=8`.
- **`Context.setTime()` takes `(hour, minute, second)`**, the reverse of the C++ argument order. A
  swapped call silently sets midnight and gives zero solar flux.
- **The radiation plug-in needs a ray-tracing backend** (CUDA/OptiX or Vulkan). The plug-in being
  available does not mean a backend exists; constructing a `RadiationModel` raises without one.
- **Periodic scenes need `RadiationModel.enforcePeriodicBoundary()`** (rows, a plot cut from a larger
  field). Without it, edge plants get extra side light and see a dark void below the horizon.
- **The periodic period is the bounding box of *all* traced geometry, not the ground.**
  `enforcePeriodicBoundary()` places the wrap faces on the bounding box of the primitives given to
  `updateGeometry()` that are not invisible. A leaf that overhangs the ground widens the period, which
  leaves ground-free gaps between copies and makes the plant spacing wrong. After building the scene,
  cut at the ground's edges with `collision.sliceAtBounds()` and set `invisibility_flag` to 1 on what
  lies outside, crop to the ground's extent with `Context.cropDomain()` / `cropDomainX()` /
  `cropDomainY()` (which delete whole primitives), or make the ground cover every primitive.
- **Set optical properties on named materials in large scenes.** `reflectivity_spectrum`,
  `transmissivity_spectrum`, `reflectivity_<band>`, `transmissivity_<band>`, `emissivity_<band>` and the
  surface-layer data can be set once with `Context.setMaterialData()` on a material assigned to the
  primitives (`addMaterial()`, `assignMaterialToPrimitive()`), instead of on every primitive. The
  material's value wins over primitive data with the same label. Automatic materials (labels starting
  `__auto_`, and the default; check with `Context.isMaterialAutomatic()`) refuse such data at run time:
  create and assign a named material first.
- **Primitives left out of `EnergyBalanceModel.run(uuids)` still emit longwave.** The radiation model
  emits from every primitive at its `temperature` primitive data, and at 300 K where none is set.
  Write `temperature` onto excluded stems or panicles yourself (e.g. the air temperature) before each
  longwave run.
- **Radiation camera images need `SolarPosition` for realistic light:** the sun direction plus
  `calculateDirectSolarSpectrum()` and `calculateDiffuseSolarSpectrum()`, and for the most realistic
  sky `enablePragueSkyModel()` / `updatePragueSkyModel()`. Without a diffuse flux the sky renders
  black; a hand-made source has an unrealistic spectrum.
- **Photorealistic RGB renders need `RadiationModel.enableCameraFluxSmoothing()`**, or faceted curved
  surfaces render as flat panels and cast shadows step at facet edges. Leave it off when pixel values
  are used quantitatively: smoothed pixels no longer match the `radiation_flux_*` primitive data.
  Geometry that smoothing skips still steps: standalone patches/triangles, boxes, disks, and a
  polymesh without a face table.
- **A default `CameraProperties` is a shallow-focus lens:** f/1.0 (`lens_diameter=0.05`,
  `lens_focal_length=0.05`) focused at 1 m, so anything at another distance renders blurred. Set
  `lens_diameter=0` for a pinhole camera, or set `focal_plane_distance` to the subject distance.
- **Camera images need geometry fine enough to resolve shadows.** The usual culprit is the ground:
  one large patch or a coarse tile shows little or no shadow. Build it with
  `Context.addAdaptiveTileObject()`, which refines sub-patches toward a target point.
- **Give the default ground texture its relief map.** When a ground uses the default dirt texture
  (`textures/dirt.jpg` under `pyhelios.assets.get_visualizer_assets()`), also call
  `Context.setPrimitiveNormalMap(ground_uuids, <same folder>/textures/dirt_normal.png)` on its
  primitives, or it shades as a flat photo. `dirt_height.png` beside it is the same relief as a bump
  map (`setPrimitiveBumpMap(ground_uuids, path, 8.0)`). Use one or the other, not both: a primitive
  holds a single map, so a second call replaces the first. Use the per-primitive setters, because
  `setMaterialNormalMap()` refuses the automatic `__` materials that textured tiles get.
- **An unseeded `Context` is different every run.** Plug-ins that draw random values (e.g. plant
  architecture) use its generator, which is seeded from the clock. Call
  `Context.seedRandomGenerator()` right after constructing the `Context` when results must be
  reproducible. Even seeded, results can differ across platforms.
- **Assign a material before setting a primitive's color.** The color is stored on the material, so
  `setPrimitiveColor()` followed by `assignMaterialToPrimitive()` leaves the primitive black.
- **`rotateObject()` / `scaleObject()` with `about_origin=True` pivot about the object's own origin**
  (its bounding-box center at creation), not about (0,0,0). For a polymesh, the translation in
  `getObjectTransformationMatrix()` is an arbitrary anchor, not the origin; use `getObjectCenter()`.
- **`LiDARCloud.addScan()` clamps a negative minimum azimuth to 0**; a scan aimed along +x has
  azimuths around π/2.
- **Never `os.chdir()` to make assets load.** PyHelios resolves its shipped assets itself; output
  paths you pass stay relative to your working directory.
- **Visualizer rectangle and disk light sources emit upward (+z) until rotated**
  (`Visualizer.addRectangleLightSource()`, `addDiskLightSource()`), from one face only, as the
  radiation model's do. Their rotation is a `vec3` in radians; pass `vec3(math.pi, 0, 0)` to point one
  down at the scene. Left unrotated above a canopy, it lights nothing below it.
- **Visualizer light source intensity is surface brightness, not total output**
  (`Visualizer.setLightSourceIntensity()`). A source lights a surface by the fraction of the
  surface's view it fills, so a small or distant source at the default intensity of 1 looks dark: a
  sphere of radius R at distance d needs an intensity of (d/R)^2 to match the directional light.
- **No display:** construct the `Visualizer` with `headless=True`.
