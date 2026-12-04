# LiDAR Point Cloud Plugin Documentation {#LiDARDoc}

![LiDAR](images/LiDAR.png)

[TOC]

<table>
<tr><th>Dependencies</th><td>Visualizer plugin<br>CollisionDetection plugin</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import LiDARCloud`</td></tr>
<tr><th>Main Class</th><td>\ref pyhelios.LiDARCloud.LiDARCloud "LiDARCloud"</td></tr>
</table>

## Known Issues {#LiDARissues}

- The LiDAR plugin requires the Visualizer plugin to be loaded in the build (it is a build-time dependency).
- `calculateLeafArea()` handles both single-return and multi-return data automatically. `isMultiReturnData()` (helios-core 1.3.85) reports which kind the cloud holds: True if any hit has `target_count` greater than 1. This is a behavioral switch, not just a descriptive property — `triangulateHitPoints()` triangulates first returns only (with an adaptive separation filter) for multi-return data and treats every return independently otherwise, and the two can differ substantially in reconstructed surface area — so a cloud assembled by hand (for example through `addHitPoints()`) can confirm which branch will run. Multi-return data must also carry the `timestamp` and `target_index` fields; if `target_count > 1` is present but either is missing, `isMultiReturnData()` raises rather than reporting an answer the rest of the pipeline cannot act on.

## Introduction {#LiDARintro}

The LiDAR plugin is used to process terrestrial LiDAR data into information that is useful for plant models. For example, this may be to determine leaf area and angle distributions at the voxel scale, or to reconstruct individual leaves and add them to the Context.

## Dependencies {#LiDARdepends}

The LiDAR plugin uses the CollisionDetection plugin for ray tracing. GPU acceleration is optional and controlled through the CollisionDetection plugin:
- For CPU-only operation: No additional dependencies required
- For GPU acceleration: NVIDIA CUDA-capable GPU and CUDA runtime (managed by CollisionDetection plugin)

To enable GPU acceleration for faster processing of large point clouds, call `enableCDGPUAcceleration()` before running scans:

```python
from pyhelios import LiDARCloud

with LiDARCloud() as pointcloud:
    pointcloud.enableCDGPUAcceleration()   # Enable GPU acceleration before running scans
```

GPU acceleration can be turned off again with `disableCDGPUAcceleration()`. To check whether a usable GPU is present before enabling it, call `isGPUAvailable()` (true only if the plugin was compiled with CUDA, a CUDA device is present at runtime, and `HELIOS_NO_GPU` is unset); `isGPUAccelerationEnabled()` reports whether GPU acceleration is currently toggled on.

For long-running synthetic scans you can observe progress without blocking: `setSyntheticScanProgressPointer(ctypes.c_int)` registers a caller-owned counter that `syntheticScan()` updates with the 0-based index of the scan currently being ray-traced (set to `getScanCount()` when finished), and `setProgressCallback(fn)` registers a Python callback invoked with `(progress_fraction, message)` during the scan (pass `None` to clear either one).

## Class Constructor {#LiDARConstructor}

<table>
<tr><th>Constructors</th></tr>
<tr><td>\ref pyhelios.LiDARCloud.LiDARCloud "LiDARCloud()"</td></tr>
</table>

The \ref pyhelios.LiDARCloud.LiDARCloud "LiDARCloud" class contains point cloud data, and is used to perform processing operations on the data. The class constructor does not take any arguments. It supports the context manager protocol for automatic resource cleanup.

```python
from pyhelios import LiDARCloud

# Initialize the LiDAR point cloud
with LiDARCloud() as pointcloud:
    # Perform operations
    pass
```

## Input Primitive Data {#LiDARInputData}

<table>
  <tr><th>Primitive Data Label</th><th>Symbol</th><th>Units</th><th>Data Type</th><th>Description</th><th>Available Plug-ins</th><th>Default Value</th></tr>
  <tr><td>reflectivity_lidar</td><td>\f$\rho_l\f$</td><td>unitless</td><td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly</td><td>Primitive reflectivity in the waveband of the laser. This is used to calculate the return intensity in synthetic scans.</td><td>N/A</td><td>1.0</td></tr>
</table>

## Background Information {#LiDARbg}

### Coordinates and Scan Pattern {#LiDARcoord}

The algorithms associated with the LiDAR plugin work with data obtained from a rectangular scan pattern. In this scan pattern, points are sampled at equally spaced intervals in both the zenithal (\f$\theta\f$) and azimuthal (\f$\varphi\f$) directions. At a given azimuthal angle, some range of zenithal angles are consecutively scanned, which represents a "scan line". Each scan line starts at some zenithal angle \f$\theta\f$<sub>min</sub> and ends at some zenithal angle \f$\theta\f$<sub>max</sub>. After recording a scan line at the first azimuthal angle \f$\varphi\f$<sub>min</sub>, the scanner incrementally moves to the next adjacent azimuthal scan direction and records the next scan line until it reaches the azimuthal angle \f$\varphi\f$<sub>max</sub>.

The number of zenithal points within each scan line is given by \f$\mathrm{N}_{\theta}\f$, and the total number of scan lines (i.e., number of individual azimuthal directions) is given by \f$\mathrm{N}_{\varphi}\f$.

Angles passed to the Python API (e.g. `addScan()`) are specified in **radians**. Angles given in an XML scan file are specified in **degrees** (matching the C++ XML convention). Distance units are arbitrary, but must be used consistently.

![Coordinate System](images/CoordinateSystem.jpeg)
*Scan pattern: the scanner traverses some range of zenithal and azimuthal angles to explore a portion of the spherical space surrounding the scanner.*

![Hit Schematic](images/HitSchematic.jpeg)
*For each scan direction, the scanner records the (x,y,z) Cartesian position of the point of intersection between the ray path and the object's surface. Each Cartesian position corresponds to spherical coordinate (zenith,azimuth) representing the scan direction.*

![Rectangular Scan](images/RectangularScan.png)
*The rectangular scan pattern creates quadrilateral polygons between four neighboring points.*

### Single-return vs. multi-return LiDAR data {#LiDARreturn}

The laser beam emitted from a LiDAR instrument has some finite diameter, which increases with distance from the scanner. In many cases, the beam diameter may be larger than the width of individual leaves by the time it reaches the canopy. This means that a single laser pulse may intersect multiple objects along its path to the ground.

LiDAR data is commonly classified along two independent axes that are easy to conflate. The first is the instrument's *detection method*: a **discrete-return** instrument detects peaks in the returning signal in real time and records a small number of discrete points per pulse, whereas a **full-waveform** instrument digitizes and stores the entire returned signal as a function of time (the "waveform"), from which the individual returns are later extracted. The second axis is the number of returns recorded per pulse: **single-return** (one hit point per pulse) versus **multi-return** (several hit points per pulse, e.g. first, second, ..., last). These two axes are independent: discrete-return instruments routinely record multiple returns per pulse, and full-waveform instruments also ultimately output discrete returns once the waveform is decomposed.

The Helios LiDAR plugin works entirely with **discrete return points** — it does not produce, store, or export a digitized waveform. What it distinguishes, and what this documentation refers to throughout, is the number of returns recorded per pulse:
- **Single-return** data records a single hit point per laser pulse. The distance recorded for the hit point is an effective average distance to all objects intersected by the beam.
- **Multi-return** data records multiple hit point locations along a single laser pulse. Multi-return data is preferred in dense canopies, where a single-return measurement would rarely record the location of the ground beneath the foliage.

Real instruments that produce multi-return data (such as the RIEGL VZ series) are often full-waveform internally, but the exported point cloud — and everything Helios simulates and processes — consists of discrete returns, not waveforms.

![Waveform Schematic](images/WaveformSchematic.jpeg)

### Scan Metadata {#ScanMetadata}

Each scan has a set of parameters or "metadata" that must be specified in order to process the data. Some parameters are optional, while some are required. The following metadata is needed to define the overall scan itself, in addition to individual scan hit points. Note that XML tags are case-sensitive.

The tags in the table below are common to *all* scan types. The tags that define the *geometry* of the scan depend on the scan pattern (selected with the \<scanPattern> tag) and are listed separately for each pattern in \ref ScanRaster and \ref ScanSpinningMultibeam below.

<table>
<tr><th>Metadata</th><th>XML tag</th><th>Description</th><th>Python parameter (addScan/addScanSpinning)</th><th>Default behavior</th></tr>
<tr><td>Scanner origin</td><td>\<origin></td><td>(x,y,z) coordinate of the scanner. This is the position where the scanner rays are sent from.</td><td>origin (vec3)</td><td>None: REQUIRED</td></tr>
<tr><td>Scan pattern</td><td>\<scanPattern></td><td>Geometric pattern of beam directions: either raster (a uniform angular grid in zenith and azimuth — the default panoramic terrestrial-scanner pattern) or spinning_multibeam (a rotating multi-channel sensor such as a Velodyne, Ouster, or Hesai unit). The geometry of each pattern is defined by additional tags listed below.</td><td>addScan() (raster) or addScanSpinning() (spinning multibeam)</td><td>raster</td></tr>
<tr><td>Translation</td><td>\<translation></td><td>Global (x,y,z) translation to be applied to entire scan, including the origin and all hit points.</td><td>Use coordinateShift()</td><td>No translation</td></tr>
<tr><td>Rotation</td><td>\<rotation></td><td>Global spherical rotation (theta,phi) to be applied to the entire scan, including the origin and all hit points.</td><td>Use coordinateRotation()</td><td>No rotation</td></tr>
<tr><td>Beam exit diameter (meters)</td><td>\<exitDiameter></td><td>Effective diameter of laser beam exiting the instrument. Only used for multi-return synthetic data generation.</td><td>exit_diameter</td><td>0 (single return)</td></tr>
<tr><td>Beam divergence angle (rad)</td><td>\<beamDivergence></td><td>Angle of laser beam divergence after exiting the instrument. Only used for multi-return synthetic data generation.</td><td>beam_divergence</td><td>0</td></tr>
<tr><td>Range noise std. dev. (meters)</td><td>\<rangeNoiseStdDev></td><td>Standard deviation of zero-mean Gaussian noise added to the measured range (distance) of each return during synthetic scan generation. The hit point is displaced along the beam direction, producing the along-beam component of the positional error. Only used for synthetic data generation.</td><td>range_noise_stddev</td><td>0 (no noise)</td></tr>
<tr><td>Angular noise std. dev. (rad)</td><td>\<angleNoiseStdDev></td><td>Standard deviation of zero-mean Gaussian jitter applied to the pointing direction of each pulse during synthetic scan generation. This produces the across-beam (lateral) component of the positional error, which grows with range. Only used for synthetic data generation.</td><td>angle_noise_stddev</td><td>0 (no jitter)</td></tr>
<tr><td>Scanner tilt (roll, pitch)</td><td>\<scanTilt></td><td>Global scanner tilt applied to the entire scan frame about the scanner origin during synthetic scan generation. This models the residual tilt of the scanner spin axis away from true vertical (plumb) that a real terrestrial scanner's dual-axis inclinometer reports. Two angles are given (roll then pitch), applied in that order, in a right-handed, Z-up body frame: roll is a right-hand rotation about the body lateral axis and pitch is a right-hand rotation about the body forward (azimuth-zero) axis. Commercial scanners do not share a universal inclinometer sign convention, so verify signs against the specific instrument. Only used for synthetic data generation. **XML uses degrees; Python API uses radians.**</td><td>scan_tilt_roll, scan_tilt_pitch (radians)</td><td>0 0 (perfectly level)</td></tr>
<tr><td>Return mode</td><td>\<returnMode></td><td>How a pulse reports detected returns during analytic-waveform synthetic scan generation (more than one ray per pulse): <tt>multi</tt> reports every detected return with no limit (discrete multi-return instrument), while <tt>single</tt> reports a limited number of points per pulse — at most \<maxReturns> of them, selected by \<singleReturnSelection>. A single ray per pulse always produces an idealized exact intersection. Set in Python with `setScanReturnMode()` (`ReturnMode.MULTI`/`ReturnMode.SINGLE`) or the `return_mode` argument of `syntheticScan()`. Only used for synthetic data generation.</td><td>setScanReturnMode() / syntheticScan(return_mode=...)</td><td>multi</td></tr>
<tr><td>Single-return selection</td><td>\<singleReturnSelection></td><td>Which return(s) are kept when \<returnMode> is <tt>single</tt> and more returns than \<maxReturns> are resolved: <tt>strongest</tt> (largest echo amplitude), <tt>first</tt> (nearest), or <tt>last</tt> (farthest). The kept returns are always reported nearest-first. Only used for synthetic data generation.</td><td>setScanSingleReturnSelection() (SingleReturnSelection enum)</td><td>strongest</td></tr>
<tr><td>Maximum returns per pulse</td><td>\<maxReturns></td><td>Maximum number of returns reported per pulse when \<returnMode> is <tt>single</tt>: <tt>1</tt> = single-return, <tt>2</tt> = dual-return, <tt>N</tt> = N-return. When a pulse resolves more returns than this, the \<singleReturnSelection> policy chooses which to keep. Must be at least 1. Ignored when \<returnMode> is <tt>multi</tt>. Only used for synthetic data generation.</td><td>setScanMaxReturns()</td><td>1 (single-return)</td></tr>
<tr><td>Pulse width / range resolution (meters)</td><td>\<pulseWidth></td><td>Range-resolution distance used to merge sub-ray hits into discrete returns: two surfaces closer than this distance merge into a single return, reproducing the range-resolution (dead-zone) limit of a real instrument. (Alternatively specify \<pulseDuration> in seconds in XML.) When 0, the synthetic scanner uses the `pulse_distance_threshold` argument of `syntheticScan()` instead. Only used for synthetic data generation.</td><td>setScanPulseWidth()</td><td>0 (use syntheticScan argument)</td></tr>
<tr><td>Detection threshold (energy fraction)</td><td>\<detectionThreshold></td><td>Minimum return energy fraction (range-normalized echo amplitude as a fraction of total per-pulse beam energy) for a return to be detected. Returns weaker than this are discarded, modeling the noise floor of a real instrument. The default of 0.001 (-30 dB) matches the noise floor measured in terrestrial RIEGL scans; a threshold under 1/N has no effect with N sub-rays per pulse, so at ~40 rays/pulse every resolved return is reported. Raising it to ~2/N suppresses single-sub-ray returns at the cost of discarding partial interceptions a real instrument would detect, which biases leaf-area inversion low. Only used for synthetic data generation.</td><td>setScanDetectionThreshold()</td><td>0.001</td></tr>
<tr><td>Record partial misses</td><td>\<recordPartialMisses></td><td>Whether a multi-return pulse that is only partly intercepted also records a miss point (intensity 0) for the part of the beam that left the scene, when miss recording is on. A real instrument never records that point; set to false to produce the record a real instrument provides (plus a gap-filled miss for each fully transmitted pulse). Equal-weight leaf-area inversion reads close to unbiased with these points and high without them, so validating an inversion only on default synthetic scans understates its bias on real data. Single-return mode never records a partial miss. Only used for synthetic data generation.</td><td>setScanRecordPartialMisses()</td><td>true</td></tr>
<tr><td>ASCII point cloud file</td><td>\<filename></td><td>File containing point cloud data to be read.</td><td>Loaded via loadXML()</td><td>No file will be read</td></tr>
<tr><td>ASCII file column format</td><td>\<ASCII_format></td><td>Labels for columns in ASCII point cloud file. See \ref ScanIO for possible values and examples.</td><td>column_format, or loaded via loadXML()</td><td>x y z</td></tr>
</table>

#### Rectangular raster scan pattern {#ScanRaster}

The default scan pattern (\<scanPattern> raster \</scanPattern>, or simply omitting the \<scanPattern> tag) is a rectangular raster: a uniform angular grid of \f$\mathrm{N}_\theta\times\mathrm{N}_\varphi\f$ beam directions spanning the zenith range [\f$\theta\f$<sub>min</sub>,\f$\theta\f$<sub>max</sub>] and the azimuth range [\f$\varphi\f$<sub>min</sub>,\f$\varphi\f$<sub>max</sub>]. This corresponds to a panoramic terrestrial laser scanner operating in gridded mode (e.g. RIEGL VZ, Leica, FARO Focus). In the Python API a raster scan is created with `addScan()`. The geometry is defined by the following tags, in addition to the common tags above:

<table>
<tr><th>Metadata</th><th>XML tag</th><th>Description</th><th>Python parameter (addScan)</th><th>Default behavior</th></tr>
<tr><td>Size</td><td>\<size></td><td>Number of scan points in the theta (zenithal) and phi (azimuthal) directions, \f$\mathrm{N}_\theta\f$ and \f$\mathrm{N}_\varphi\f$.</td><td>Ntheta, Nphi (int)</td><td>None: REQUIRED</td></tr>
<tr><td>\f$\theta\f$<sub>min</sub></td><td>\<thetaMin></td><td>Minimum scan theta (zenithal) angle. \f$\theta\f$<sub>min</sub>=0 if the scan starts from upward vertical, \f$\theta\f$<sub>min</sub>=90° (π/2 rad) if the scan starts from horizontal. **XML uses degrees; Python API uses radians.**</td><td>theta_range[0] (radians)</td><td>0</td></tr>
<tr><td>\f$\theta\f$<sub>max</sub></td><td>\<thetaMax></td><td>Maximum scan theta (zenithal) angle. \f$\theta\f$<sub>max</sub>=90° (π/2 rad) if the scan ends at horizontal, \f$\theta\f$<sub>max</sub>=180° (π rad) if the scan ends at downward vertical. **XML uses degrees; Python API uses radians.**</td><td>theta_range[1] (radians)</td><td>π</td></tr>
<tr><td>\f$\varphi\f$<sub>min</sub></td><td>\<phiMin></td><td>Minimum scan phi (azimuthal) angle. \f$\varphi\f$<sub>min</sub>=0 if the scan starts pointing in the +y direction, \f$\varphi\f$<sub>min</sub>=90° (π/2 rad) if the scan starts pointing in the +x direction. **XML uses degrees; Python API uses radians.**</td><td>phi_range[0] (radians)</td><td>0</td></tr>
<tr><td>\f$\varphi\f$<sub>max</sub></td><td>\<phiMax></td><td>Maximum scan phi (azimuthal) angle. NOTE: \f$\varphi\f$<sub>max</sub> can be greater than 360° (2π rad) if \f$\varphi\f$<sub>min</sub> > 0 and the scanner makes a full rotation in the azimuthal direction, in which case \f$\varphi\f$<sub>max</sub> = \f$\varphi\f$<sub>min</sub> + 360°. **XML uses degrees; Python API uses radians.**</td><td>phi_range[1] (radians)</td><td>2π</td></tr>
</table>

```xml
<scan>
  <origin> 0 0 0 </origin>
  <size> 2500 4500 </size>
  <thetaMin> 30 </thetaMin>
  <thetaMax> 130 </thetaMax>
  <phiMin> 0 </phiMin>
  <phiMax> 360 </phiMax>
</scan>
```

#### Spinning multibeam scan pattern {#ScanSpinningMultibeam}

A rotating multi-channel sensor (e.g. Velodyne, Ouster, Hesai) is the most common pattern for mobile and UAV plant scanning. \f$\mathrm{N}_\theta\f$ laser channels are each fixed at their own (generally non-uniformly spaced) elevation angle, and the whole head rotates continuously while the platform moves along a trajectory. The pattern is represented internally as the same \f$\mathrm{N}_\theta\times\mathrm{N}_\varphi\f$ scan table used by a raster scan, so all downstream processing — ray tracing, hit tables, leaf-area and leaf-angle inversion — is identical to a raster scan. Each synthetic hit additionally records a `channel` data value giving the laser channel (scan-table row) that produced it.

A spinning sensor is set up from its **physical parameters** — channel elevation angles, azimuth resolution, pulse repetition rate (PRF), and a platform trajectory — not from a hand-sized azimuth grid. In the Python API this is `addScanSpinning()`; in XML it is the `<azimuthStep>`, `<PRF>`, and trajectory tags. See \ref LiDARphysical for the full setup (including a stationary "spin in place" capture) and \ref LiDARspinning for the `addScanSpinning()` reference. The geometric pattern of a stored scan can be queried with `getScanPattern()` (returns `ScanPattern.SPINNING_MULTIBEAM`) and its per-channel zenith angles with `getScanBeamZenithAngles()`; the acquisition mode is `getScanMode()` (`ScanMode.SPINNING`).

\note Leaf-area inversion requires the population of transmitted (miss) beams. For raster scans loaded from real instruments these can be reconstructed with `gapfillMisses()`, which assumes a regular angular grid. For non-raster patterns, generate synthetic scans with miss recording enabled by calling `syntheticScan()` with `record_misses=True` (see \ref LiDARsynthmisses), which records the misses directly and does not rely on grid reconstruction.

\note The triangulation distance passed to `triangulateHitPoints()` should be matched to the point spacing of the pattern. Spinning multibeam channels are spaced more coarsely in the vertical (zenithal) direction than a dense raster scan, so a larger triangulation distance may be needed for leaf-angle and leaf-area reconstruction.

The scan pattern of a stored scan can be queried with `getScanPattern()` (returns `ScanPattern.RASTER` or `ScanPattern.SPINNING_MULTIBEAM`), and the per-channel zenith angles of a multibeam scan with `getScanBeamZenithAngles()` (returns an empty list for a raster scan).

### Hit Point Data {#AddHits}

In addition to scan metadata, the data collected by the scan itself must also be added to the plugin. This can be achieved by either reading data from an ASCII text file, or performing a synthetic scan. At a minimum, point cloud data consists of the Cartesian (x,y,z) coordinates of each hit in the scan. Additionally, hit points may also have an associated r-g-b color value, or some other scalar data value such as intensity or temperature.

For the processing algorithms to work, the scan direction associated with each hit point must also be known. This can be specified directly as a (\f$\theta\f$,\f$\varphi\f$) spherical coordinate, or using the row (i.e., index in the scanline: 1...\f$\mathrm{N}_\theta\f$) and column (i.e., scanline index: 1...\f$\mathrm{N}_\varphi\f$). Otherwise, it will calculate the scan direction by drawing a line between the scan origin position and the hit point.

For multi-return data, additional information is needed about the hit points. Specifically, the total number of hit points along the pulse. The index can start at 0 or 1 for the first hit along the pulse, it just should be consistent for all points.

## Loading Scan Data from File {#ScanIO}

Scan metadata is typically specified by loading an XML file containing the relevant metadata for each scan. For real data, the XML file specifies the path to an ASCII text file that contains the data for each scan. For synthetic data, the parameters of the simulated scan are loaded from the XML file and used to perform the scan.

The code below gives a sample XML file for loading multiple scans. As specified in the metadata table above, not all entries are required.

```xml
<helios>
  <scan>
    <filename> /path/to/data/file.xyz </filename>
    <ASCII_format> x y z r255 g255 b255 target_count target_index timestamp </ASCII_format>
    <origin> 0 0 0 </origin>
    <size> 2500 4500 </size>
    <thetaMin> 30 </thetaMin>
    <thetaMax> 130 </thetaMax>
    <phiMin> 0 </phiMin>
    <phiMax> 360 </phiMax>
    <translation> 1.2 1.5 -10.2 </translation>
    <rotation> 20 180 </rotation>
    <exitDiameter> 0.005 </exitDiameter>
    <beamDivergence> 0.003 </beamDivergence>
  </scan>
</helios>
```

The ASCII text file containing the data is a plain text file, where each row corresponds to a hit point and each column is some data value associated with that hit point. The "ASCII_format" tag defines the column format of the ASCII text file (in this case, file.xyz). Each entry in the list specifies the meaning of each column. Possible fields are listed in the table below:

<table>
<tr><th>Label</th><th>Description</th><th>Default behavior</th></tr>
<tr><td>x</td><td>x-component of the (x,y,z) Cartesian coordinate of the hit point.</td><td>None: REQUIRED</td></tr>
<tr><td>y</td><td>y-component of the (x,y,z) Cartesian coordinate of the hit point.</td><td>None: REQUIRED</td></tr>
<tr><td>z</td><td>z-component of the (x,y,z) Cartesian coordinate of the hit point.</td><td>None: REQUIRED</td></tr>
<tr><td>zenith (or zenith_rad)</td><td>Zenithal angle (degrees) of scan ray direction corresponding to the hit point. If "zenith_rad" is used, theta has units of radians rather than degrees.</td><td>Calculated from scan origin and hit (x,y,z)</td></tr>
<tr><td>azimuth (or azimuth_rad)</td><td>Azimuthal angle (degrees) of scan ray direction corresponding to the hit point. If "azimuth_rad" is used, phi has units of radians rather than degrees.</td><td>Calculated from scan origin and hit (x,y,z)</td></tr>
<tr><td>r (or r255)</td><td>Red component of (r,g,b) hit color. If "r" tag is used, r is a floating point value between 0 and 1. If "r255" is used, r is an integer between 0 and 255.</td><td>r=1 or r255=255</td></tr>
<tr><td>g (or g255)</td><td>Green component of (r,g,b) hit color. If "g" tag is used, g is a floating point value between 0 and 1. If "g255" is used, g is an integer between 0 and 255.</td><td>g=0 or g255=0</td></tr>
<tr><td>b (or b255)</td><td>Blue component of (r,g,b) hit color. If "b" tag is used, b is a floating point value between 0 and 1. If "b255" is used, b is an integer between 0 and 255.</td><td>b=0 or b255=0</td></tr>
<tr><td>target_count</td><td>Number of hits along scan pulse.</td><td>Assumed to be single-return data</td></tr>
<tr><td>target_index</td><td>Index of hit along scan pulse. Can count from 0 or from 1 (as LAS/LAZ return numbers do); the convention is decided per scan: if any return of the scan has index 0 the scan is 0-based, otherwise 1-based. Two returns of one pulse (one timestamp) may not share an index.</td><td>Assumed to be single-return data</td></tr>
<tr><td>timestamp</td><td>Acquisition time of the pulse that produced the hit point. Every return of one pulse carries the same timestamp and different pulses carry different ones, since returns are grouped into a beam by their shared timestamp. Timestamps must therefore be stored at full precision: timestamps rounded on export (e.g. to 32-bit floats) are shared by several pulses and are rejected by calculateLeafArea() and gapfillMisses().</td><td>Assumed to be single-return data</td></tr>
<tr><td>row</td><td>Scan-grid row index (zenithal/theta direction) of the hit point. Used by gapfillMisses() to reconstruct miss directions when timestamps are unavailable (see below).</td><td>N/A</td></tr>
<tr><td>column</td><td>Scan-grid column index (azimuthal/phi direction) of the hit point. Used by gapfillMisses() to reconstruct miss directions when timestamps are unavailable (see below).</td><td>N/A</td></tr>
<tr><td>is_miss</td><td>Miss flag for the hit (1 = miss/transmitted beam, 0 = return). When present in the imported file, misses are read directly and no reconstruction is needed (see \ref LiDARmisses).</td><td>N/A</td></tr>
<tr><td>deviation</td><td>Indication of variability in return within a given hit point. Note: this is never used for real data, but can be output for synthetic data.</td><td>N/A</td></tr>
<tr><td>echo_width</td><td>Range spread (width) of the return in meters: the transmit pulse range-extent combined in quadrature with the range spread of the surfaces that merged into the return. Note: this is computed for synthetic data only (analytic-waveform multi-ray scans).</td><td>N/A</td></tr>
<tr><td>intensity</td><td>Range-normalized intensity of return, equal to \f$\rho\,\cos\theta\f$ (per-primitive reflectivity times the incidence-angle cosine) with the \f$1/R^2\f$ range loss of the LiDAR range equation normalized out, so it is independent of the scanner-to-target range. Note: this is never used for real data, but can be output for synthetic data.</td><td>N/A</td></tr>
<tr><td>reflectance</td><td>Synthetic return reflectance in decibels, \f$10\,\log_{10}|I|\f$ where \f$I\f$ is the range-normalized intensity, relative to a perfect Lambertian reflector at normal incidence (0 dB). Output only when "reflectance" is listed in the ASCII_format. Note: this is computed for synthetic data only.</td><td>N/A</td></tr>
<tr><td>(label)</td><td>User-defined floating-point data value. "label" can be any string describing data. For example, "temperature", etc.</td><td>N/A</td></tr>
</table>

\note When a point cloud is written with `exportPointCloud()` or `exportScans()`, each ASCII data file begins with a comment-line header that starts with '#' and lists the column field names (the same fields given in the "ASCII_format" tag), for example \# x y z intensity reflectance. This makes the exported file self-describing and follows the conventional ASCII point-cloud header recognized by tools such as CloudCompare. The header is written by default; pass `write_header=False` to `exportPointCloud()` to suppress it. When loading, any line beginning with '#' is treated as a comment and skipped, so headered files round-trip without modification.

The XML file can be automatically loaded into the point cloud using the `loadXML()` method:

```python
from pyhelios import LiDARCloud

with LiDARCloud() as pointcloud:
    pointcloud.loadXML("/path/to/file.xml")
```

### Miss points (transmitted beams) and how to export them {#LiDARmisses}

\warning **This is the single most common source of inaccurate leaf-area results from real scan data.** The leaf-area inversion (`calculateLeafArea()`) **requires** the population of *miss points* — laser pulses that were fired but did not return from any object, having passed through the canopy to the sky. The canopy gap fraction that the inversion is built on is, by definition, the number of pulses with no canopy return divided by the total number of pulses fired in that direction range, so the no-return pulses are an essential part of the measurement, not optional metadata. An ordinary point cloud contains *only* points where something was hit, so most instrument software **drops the no-return pulses when it exports a point cloud**. If you import such a "returns-only" file and run the leaf-area inversion without taking one of the steps below, the gap fraction has no valid denominator and the result will be badly biased. `calculateLeafArea()` detects this case and raises an error rather than silently producing a wrong number.

A hit point is flagged as a miss with the per-hit `is_miss` data value (1 = miss, 0 = return). You can check programmatically whether the cloud contains any misses with `hasMisses()`, and whether a particular hit is a miss with `isHitMiss(index)`. The miss points themselves are placed along their beam at the distance returned by `LiDARCloud.getMissDistance()`. You can satisfy the requirement in one of three ways, listed from most to least faithful to the original measurement:

<table>
<tr><th>#</th><th>Approach</th><th>What you must provide in the imported ASCII file</th><th>When to use</th></tr>
<tr><td>1</td><td>**Import the misses directly**</td><td>An ASCII file that includes the no-return pulses, with an is_miss column (1 for the no-return pulses, 0 for returns) listed in the \<ASCII_format>. Including row/column or timestamp as well is recommended but not required once is_miss is present.</td><td>**Preferred.** The true fired-beam geometry is used directly, with no reconstruction or assumptions.</td></tr>
<tr><td>2</td><td>**Reconstruct the misses** with gapfillMisses()</td><td>A returns-only ASCII file that still carries either row and column scan-grid indices, or a per-return timestamp, in the \<ASCII_format>. gapfillMisses() infers the empty (sky) directions of the scan grid from the returns and emits a miss for each.</td><td>When you cannot export the no-return pulses but *can* export the row/column indices or timestamps. Works only for a regular raster scan grid.</td></tr>
<tr><td>3</td><td>**Generate a synthetic scan** with miss recording</td><td>Helios geometry plus a scan definition; call syntheticScan() with record_misses=True (see \ref LiDARsynthmisses).</td><td>When you are simulating, not importing, real data. Misses are recorded directly; this is the only option for non-raster (e.g. spinning-multibeam) patterns.</td></tr>
</table>

If you import a returns-only file with *none* of `is_miss`, `row`/`column`, or `timestamp` from a static raster scan, `gapfillMisses()` places each return on the scan's declared raster from its direction (see \ref LiDARleafarea), so approach 2 still works provided the scan's declared angular ranges, size, tilt and azimuth offset describe the instrument. For a moving-platform scan without that information there is no way to recover the miss directions, and neither approach 1 nor 2 is possible. The triangulation, leaf-angle, and plant-reconstruction routines do not require misses and will still run, but the leaf-area inversion cannot. In that case you must re-export the data from the original instrument project so that the necessary information is retained, because it was discarded at export time and cannot be reconstructed afterward.

#### Exporting from instrument software so that misses survive {#LiDARmissexport}

Helios imports plain ASCII/text point-cloud files (see `loadXML()` and the column table above); it does not read vendor binary formats (PTX, FLS, RDB, E57, LAS, etc.) directly. The task at export time is therefore to produce an ASCII file that satisfies approach 1 or 2 above. Exact menu names and options vary between software packages and versions, so the guidance below describes *what capability to look for* and how it maps to the Helios columns, rather than an exact click-path; verify the specifics against your software's current documentation.

- **FARO (SCENE, Focus).** The simplest path is approach 2: export the scan to ASCII `XYZ` with the **"Include row/col"** option enabled, which writes the scan-grid row and column index of each return as additional columns. This is an ordinary *unstructured* export — it contains only the returns, not the empty cells — but because every return is tagged with its grid row and column, `gapfillMisses()` can reconstruct the empty (miss) directions. Map those columns to the Helios `row` and `column` tokens in the \<ASCII_format> (together with x, y, z and any intensity/color you want), then call `gapfillMisses()`.
- **Leica (Cyclone, RTC360 / ScanStation / BLK) and any scanner that exports a gridded PTX file.** The PTX format is an ASCII grid: its header records the number of columns and rows, and it then writes one line for *every* cell of the scan grid — including the no-return cells, which are written with zero coordinates and zero intensity (a line such as 0 0 0 0) so that the full scan-line grid is preserved. The practical workflow is to export the structured scan as PTX, then convert it to a Helios ASCII file with a short script that walks the PTX grid and writes, for each cell, the columns row column x y z plus `is_miss` (1 for a zero/no-return cell, 0 otherwise). With `is_miss` present you are using approach 1; with only `row`/`column` present you are using approach 2 and call `gapfillMisses()`.
- **RIEGL (RiSCAN PRO / RDB, V-Line scanners).** RiSCAN PRO's ASCII export has an option to omit invalid/no-return measurements, so check that this option is *not* applied if you intend to export them directly. The most robust RIEGL path is approach 2 using timestamps: export the per-return `timestamp` (mapped to the Helios `timestamp` column) along with x, y, z, and let `gapfillMisses()` reconstruct the miss directions.
- **Mobile / UAV spinning sensors (Velodyne, Ouster, Hesai, etc.).** These do not produce a regular raster grid, so `gapfillMisses()` cannot be used (it assumes a raster grid). Either export the no-return shots directly if the sensor driver emits them (flag those as `is_miss=1`), or model the measurement as a synthetic scan in Helios with `record_misses=True`.
- **CloudCompare and generic ASCII/CSV tools.** These operate on returns only and have no concept of a transmitted/no-return beam, so they cannot create misses that were not already present in their input. Use them only to *re-save* a cloud that already carries the `is_miss` flag or the `row`/`column`/`timestamp` columns, and check that those columns survive the round-trip and that the column order matches the \<ASCII_format> tag used on import.

\note If you only have a returns-only export and cannot regenerate it from the original instrument project, the leaf-area inversion cannot be made accurate for that data. Helios deliberately fails fast in this situation rather than returning a misleadingly precise but biased leaf area.

The example below shows the import-and-reconstruct workflow (approach 2) for a returns-only export that carries per-return timestamps:

```xml
<helios>
  <scan>
    <filename> /path/to/data/returns_only.xyz </filename>
    <ASCII_format> x y z timestamp target_index target_count </ASCII_format>
    <origin> 0 0 0 </origin>
    <size> 2500 4500 </size>
    <thetaMin> 30 </thetaMin>
    <thetaMax> 130 </thetaMax>
    <phiMin> 0 </phiMin>
    <phiMax> 360 </phiMax>
  </scan>
</helios>
```

```python
from pyhelios import Context, LiDARCloud

with Context() as context:
    with LiDARCloud() as pointcloud:
        pointcloud.loadXML("/path/to/file.xml")
        pointcloud.gapfillMisses()                  # reconstruct transmitted-beam (miss) directions
        pointcloud.triangulateHitPoints(Lmax=0.05, max_aspect_ratio=5)
        pointcloud.calculateLeafArea(context)
```

If the file already contains the misses (approach 1, e.g. converted from a PTX grid), include `is_miss` in the \<ASCII_format> and the `gapfillMisses()` call can be omitted:

```xml
<ASCII_format> row column x y z is_miss </ASCII_format>
```

### Adding scan data programmatically {#ScanIOAPI}

Scans do not have to be defined in an XML file — they can also be created entirely in code through the API, which is useful when scan parameters are computed at runtime, when hit points come from another source, or when building automated tests. A raster scan is registered with `addScan()` (a spinning multibeam scan with `addScanSpinning()`, see \ref LiDARphysical), which returns the integer scan ID. Hit points are then added to that scan with `addHitPoint()`.

The example below creates a rectangular raster scan, adds it to the point cloud, and adds a single hit point. Angles passed to `addScan()` are in **radians**.

```python
import math
from pyhelios import LiDARCloud
from pyhelios.types import vec3, SphericalCoord

with LiDARCloud() as pointcloud:
    # Define a rectangular raster scan (angles in radians)
    scan_id = pointcloud.addScan(
        origin=vec3(0.0, 0.0, 1.0),
        Ntheta=250, theta_range=(0.0, math.pi),        # zenith range [rad]
        Nphi=450, phi_range=(0.0, 2.0 * math.pi),      # azimuth range [rad]
        exit_diameter=0.0, beam_divergence=0.0
    )

    # Add a hit point to the scan. The ray direction is given as a
    # SphericalCoord (radius, elevation, azimuth); addHitPoint also accepts an
    # optional RGBcolor as a fourth argument.
    pointcloud.addHitPoint(
        scan_id,
        vec3(5.0, 0.0, 1.0),
        SphericalCoord(radius=5.0, elevation=0.0, azimuth=0.0)
    )
```

A spinning multibeam scan is created with `addScanSpinning()` from physical instrument parameters — per-channel **elevation** angles, an azimuth resolution, a PRF, and a trajectory — rather than a hand-sized azimuth grid. See \ref LiDARphysical for the full reference; a stationary tripod capture is shown below:

```python
import math
from pyhelios import LiDARCloud
from pyhelios.types import vec3

with LiDARCloud() as pointcloud:
    # Define a 16-channel spinning sensor spanning -15 deg to +15 deg elevation, spun in place for 1 s
    beam_elev = [math.radians(e) for e in range(-15, 16, 2)]  # elevation above horizon (radians)
    scan_id = pointcloud.addScanSpinning(
        beam_elevation_angles=beam_elev,
        azimuth_step=math.radians(0.2),     # 0.2 deg azimuth resolution
        pulse_rate_hz=600000.0,             # 600 kHz PRF
        traj_t=[0.0, 1.0],
        traj_pos=[[0, 0, 1.5], [0, 0, 1.5]],     # two coincident poses = spin in place
        traj_rot=[[0, 0, 0, 1], [0, 0, 0, 1]],
    )
```

`addHitPoint()` also accepts an optional hit color (\ref pyhelios.types.RGBcolor "RGBcolor"). For loading many hit points at once, PyHelios provides bulk helpers that add many hit points in one call: `addHitPoints()` (positions, directions, optional colors) and `addHitPointsWithData()` (additionally a per-hit named-scalar data map — the in-memory equivalent of the non-standard ASCII columns, which is what multi-return leaf-area workflows need so that `gapfillMisses()` can group beams by pulse). For synthetic (simulated) scans, hit points are generated automatically by ray tracing the Helios geometry instead of being added by hand — see \ref LiDARsynthetic.

A raster scan can also carry a global azimuth (heading) offset via the `scan_azimuth_offset` keyword (radians; default 0), a right-hand rotation about the world +z axis applied on top of the azimuth sweep. Together with `scan_tilt_roll`/`scan_tilt_pitch` it completes the roll/pitch/yaw orientation of a static scanner. It is queryable with `getScanAzimuthOffset()`.

### Moving-platform (mobile/airborne) scans {#LiDARmoving}

Terrestrial scans (`addScan()`) fire all pulses from a single fixed origin. For mobile or airborne LiDAR the scanner moves during the sweep, so PyHelios provides `addScanMoving()`, which drives the scanner pose from a timestamped 6-DOF trajectory. For each pulse the synthetic-scan generator computes its acquisition time \f$t = t_0 + \mathrm{ordinal}/\mathrm{pulse\_rate\_hz}\f$, interpolates the platform pose at that time (linear position, SLERP orientation), and emits a per-pulse origin \f$\mathbf{o} = \mathbf{pos} + R(\mathbf{q})\,\mathbf{lever\_arm}\f$ and direction \f$\mathbf{d} = R(\mathbf{q})\,R(\mathbf{boresight})\,\mathbf{d}_{body}\f$. Every resulting hit and miss records its own origin (queryable with `getHitOrigin()`), real timestamp, and firing index. The static tilt fields are not used in this mode — attitude comes entirely from the trajectory quaternions composed with the fixed boresight misalignment.

The orientation trajectory may be supplied either as quaternions `(qx, qy, qz, qw)` (Hamilton body→world; `rot_is_quaternion=True`, the default) or as roll/pitch/yaw Euler angles in radians (`rot_is_quaternion=False`). Prefer quaternions when the trajectory comes from an INS/IMU.

```python
import math
from pyhelios import Context, LiDARCloud
from pyhelios.types import vec3, vec2

with Context() as context:
    context.addPatch(center=vec3(0, 0, 0), size=vec2(10, 10))
    with LiDARCloud() as pointcloud:
        # A platform flying along +x at 10 m altitude, looking straight down
        scan_id = pointcloud.addScanMoving(
            Ntheta=16, theta_range=(2.8, 3.14),     # near-nadir fan
            Nphi=64, phi_range=(-0.2, 0.2),
            exit_diameter=0.0, beam_divergence=0.0,
            traj_t=[0.0, 1.0],
            traj_pos=[[-5, 0, 10], [5, 0, 10]],
            traj_rot=[[0, 0, 0, 1], [0, 0, 0, 1]],  # identity quaternions
            rot_is_quaternion=True,
            lever_arm=[0, 0, 0], boresight_rpy=[0, 0, 0],
            pulse_rate_hz=10000.0,
        )
        pointcloud.syntheticScan(context, record_misses=True)
        origin0 = pointcloud.getHitOrigin(0)   # per-pulse emission origin (z ~ 10)
```

Because the pulses of a moving scan do not lie on a fixed zenith/azimuth grid, they **cannot be triangulated**, so the usual G(theta)-from-triangulation path is unavailable. Leaf area for moving scans is computed with the `Gtheta` overload of `calculateLeafArea()` (see \ref LiDARleafarea), which takes a caller-supplied G(theta) and uses each hit's per-pulse beam origin.

### Physical-parameter spinning and moving-raster scans {#LiDARphysical}

`addScan()` and `addScanMoving()` are the lower-level entry points that take the internal \f$\mathrm{N}_\theta\times\mathrm{N}_\varphi\f$ scan grid directly. For a real mobile, UAV, or airborne instrument PyHelios also provides two **physical-parameter** entry points that take the instrument's real parameters and derive the internal sampling grid, rotation rate, revolution count, and per-pulse timing for you. A scan created this way is self-describing: query `getScanMode()` (a `ScanMode`), `getScanRotationRate()`, `getScanRevolutions()`, and `getScanStepsPerRev()` to introspect it.

#### Spinning multibeam (`addScanSpinning()`) {#LiDARspinning}

A spinning multibeam sensor rotates continuously through 360° while the platform moves along a trajectory, so there is no partial-arc azimuth range — the only azimuth control is the angular resolution. `addScanSpinning()` takes per-channel beam **elevation** angles (radians above the horizon, where zenith = π/2 − elevation), an azimuth resolution, a pulse repetition rate (PRF), a 6-DOF trajectory, and the lever arm / boresight. Helios derives the azimuth step count, rotation rate (`PRF / (channels × steps_per_rev)`), revolution count, and full multi-revolution azimuth sweep; you never specify an azimuth range, step count, or revolution count. The scan's `getScanMode()` is `ScanMode.SPINNING`.

```python
import math
from pyhelios import Context, LiDARCloud, ScanMode
from pyhelios.types import vec3, vec2

with Context() as context:
    context.addPatch(center=vec3(0, 0, 0), size=vec2(20, 20))
    with LiDARCloud() as pointcloud:
        beam_elev = [math.radians(e) for e in range(-15, 16, 2)]  # elevation above horizon (radians)
        scan_id = pointcloud.addScanSpinning(
            beam_elevation_angles=beam_elev,
            azimuth_step=math.radians(0.2),     # 0.2 deg azimuth resolution
            pulse_rate_hz=600000.0,             # 600 kHz PRF
            traj_t=[0.0, 1.0],
            traj_pos=[[-5, 0, 10], [5, 0, 10]],
            traj_rot=[[0, 0, 0, 1], [0, 0, 0, 1]],  # identity quaternions
            rot_is_quaternion=True,
            column_format=["x", "y", "z", "origin_x", "origin_y", "origin_z", "timestamp"],
        )
        print(pointcloud.getScanMode(scan_id) == ScanMode.SPINNING)   # True
        print(pointcloud.getScanStepsPerRev(scan_id), pointcloud.getScanRotationRate(scan_id))
        pointcloud.syntheticScan(context, record_misses=True)
```

A free-spinning sensor cannot be held at a fixed pose without overlapping itself, so for a **stationary** capture (a spinning sensor on a tripod) supply a trajectory of two coincident poses — the same position and orientation — separated in time by the acquisition duration. The time gap determines how long the sensor spins and therefore how many revolutions it makes.

#### Moving raster (`addScanMovingRaster()`) {#LiDARmovingraster}

For a non-spinning sensor carried on a moving platform, `addScanMovingRaster()` takes the per-frame angular fan resolution (\f$\mathrm{N}_\theta\times\mathrm{N}_\varphi\f$ over the zenith and azimuth ranges), a quaternion trajectory, and a PRF, and derives the per-pulse time sampling along the trajectory. The scan's `getScanMode()` is `ScanMode.MOVING_RASTER`.

```python
import math
from pyhelios import LiDARCloud
from pyhelios.types import vec3

with LiDARCloud() as pointcloud:
    scan_id = pointcloud.addScanMovingRaster(
        Ntheta=16, theta_range=(2.8, 3.14),       # near-nadir fan (radians)
        Nphi=64, phi_range=(-0.2, 0.2),
        pulse_rate_hz=100000.0,
        traj_t=[0.0, 1.0],
        traj_pos=[[-5, 0, 10], [5, 0, 10]],
        traj_quat=[[0, 0, 0, 1], [0, 0, 0, 1]],   # identity quaternions
    )
```

\note Both physical-parameter entry points round-trip through XML: `exportScans()` writes the physical parameters plus a trajectory sidecar CSV, and `loadXML()` reads spinning/moving-raster scans back from `<azimuthStep>`, `<PRF>`, `<leverArm>`, `<boresight>`, and inline `<trajectory>`/`<pose>` (or `<trajectoryFile>`) tags. Like all moving scans, they cannot be triangulated, so leaf area uses the `Gtheta` overload of `calculateLeafArea()`.

#### Rotating-Risley-prism rosette (`addScanRisley()`) {#LiDARrisley}

A Livox rosette-pattern sensor (Mid-40/Mid-70/Avia) fires a single beam through a stack of continuously rotating wedge prisms, tracing a non-repetitive rosette inside a circular field of view (denser toward the center). `addScanRisley()` takes the prism stack — a list of `RisleyPrism` objects (`wedge_angle`, `refractive_index`, `rotor_rate`, `phase`, all SI/radians) in beam-traversal order — the refractive index of the surrounding air, a pulse repetition rate, and a 6-DOF trajectory (quaternion or Euler). The per-pulse beam direction is computed by full Snell's-law refraction through the rotating prisms at each pulse's time; the field of view is an emergent property of the wedge angles and refractive indices, not a directly specified parameter. The scan is stored as a single-row (\f$\mathrm{N}_\theta=1\f$) table with `getScanMode()` `ScanMode.RISLEY_PRISM` and `getScanPattern()` `ScanPattern.RISLEY_PRISM`; query the prisms with `getScanRisleyPrisms()` and the air index with `getScanRisleyRefractiveIndexAir()`. Like a spinning scan it is always trajectory-driven, so a stationary tripod capture is two coincident poses separated in time by the acquisition duration.

```python
import math
from pyhelios import Context, LiDARCloud, RisleyPrism, ScanMode
from pyhelios.types import vec3, vec2

with Context() as context:
    context.addPatch(center=vec3(0, 0, 0), size=vec2(20, 20))
    with LiDARCloud() as pointcloud:
        # Two counter-rotating wedge prisms (the canonical Livox configuration).
        prisms = [RisleyPrism(wedge_angle=math.radians(15), refractive_index=1.51,
                              rotor_rate=420.0, phase=0.0),
                  RisleyPrism(wedge_angle=math.radians(15), refractive_index=1.51,
                              rotor_rate=-380.0, phase=0.0)]
        scan_id = pointcloud.addScanRisley(
            prisms=prisms, refractive_index_air=1.0003, pulse_rate_hz=100000.0,
            traj_t=[0.0, 0.1],
            traj_pos=[[0, 0, 1.5], [0, 0, 1.5]],     # stationary tripod capture
            traj_rot=[[0, 0, 0, 1], [0, 0, 0, 1]],   # identity quaternions
        )
        print(pointcloud.getScanMode(scan_id) == ScanMode.RISLEY_PRISM)   # True
        pointcloud.syntheticScan(context, record_misses=True)
```

\note Only the rotating-Risley-prism rosette mechanism is modeled; Livox's deterministic line-scan mode and the newer MEMS/galvanometer non-repetitive patterns are different mechanisms not covered by this entry point.

## Establishing Grid Cells {#LiDARgrid}

Rectangular grid cells are used as the basis for processing point cloud data. For example, total leaf area (or leaf area density) may be calculated for each grid cell. Grid cells or "voxels" are parallelpiped volumes. The top and bottom faces are always horizontal, but the cells can be rotated in the azimuthal direction.

Grid cells are defined by specifying the (x,y,z) position of its center, and the size of the cell in the x, y, and z directions. Additional optional information can also be provided for grid cells, which are detailed below.

<table>
<tr><th>Tag</th><th>Description</th><th>Default behavior</th></tr>
<tr><td>center</td><td>(x,y,z) Cartesian coordinates of cell center.</td><td>None: REQUIRED</td></tr>
<tr><td>size</td><td>Length of cell sides in x, y, and z directions.</td><td>None: REQUIRED</td></tr>
<tr><td>rotation</td><td>Azimuthal rotation of the cell. XML uses degrees, as does the Python `addGrid()` rotation argument; `addGridCell()` takes radians (see the note below).</td><td>0</td></tr>
<tr><td>Nx</td><td>Grid cell subdivisions in the x-direction.</td><td>1</td></tr>
<tr><td>Ny</td><td>Grid cell subdivisions in the y-direction.</td><td>1</td></tr>
<tr><td>Nz</td><td>Grid cell subdivisions in the z-direction.</td><td>1</td></tr>
</table>

The grid cell subdivisions options allow the cells to be easily split up into a grid of smaller cells. For example, Nx=Ny=Nz=3 would create 27 grid cells similar to a "Rubik's cube".

### Loading grid cells from XML file {#LiDARgridXML}

Grid cell options can be specified in an XML file using the tags listed in the table above. Multiple grid cells are added by simply adding more \<grid>...\</grid> groups to the XML file. These are loaded along with the scans by `loadXML()`.

```xml
<grid>
  <center> 0 0 0.5 </center>
  <size> 1 1 1 </size>
  <rotation> 30 </rotation>
  <Nx> 3 </Nx>
  <Ny> 3 </Ny>
  <Nz> 3 </Nz>
</grid>
```

### Adding grid cells programmatically {#LiDARgridAPI}

Grid cells can also be added programmatically using the `addGrid()` method, without needing to specify them in an XML file. This is useful when grid parameters are computed at runtime or when setting up scans entirely in code. The `addGrid()` method takes the (x,y,z) center of the grid, the size of the grid in each dimension, the number of subdivisions in each dimension, and the azimuthal rotation angle (in degrees). A single grid cell can be added with `addGridCell()`.

\note The rotation units differ between the two methods, mirroring the native API: `addGrid()` takes **degrees** (it converts internally), while `addGridCell()` takes **radians** (it stores the angle directly). `getCellRotation()` reports **degrees**, matching `addGrid()`.

```python
from pyhelios import LiDARCloud
from pyhelios.types import vec3

with LiDARCloud() as pointcloud:
    # Add a rectangular grid with subdivisions (creates 3x3x3 = 27 cells)
    pointcloud.addGrid(
        center=vec3(0.0, 0.0, 0.5),   # (x,y,z) center of grid
        size=vec3(1.0, 1.0, 1.0),     # size in x,y,z directions
        ndiv=[3, 3, 3],               # number of subdivisions
        rotation=0.0                  # azimuthal rotation in degrees
    )

    # Or add an individual grid cell (rotation here is in radians)
    pointcloud.addGridCell(
        center=vec3(5.0, 5.0, 0.5),
        size=vec3(1.0, 1.0, 0.5),
        rotation=0.0
    )

    # Query grid cell properties
    for i in range(pointcloud.getGridCellCount()):
        center = pointcloud.getCellCenter(i)
        size = pointcloud.getCellSize(i)
        rotation = pointcloud.getCellRotation(i)   # degrees
        print(f"Cell {i}: center=({center.x}, {center.y}, {center.z}), size=({size.x}, {size.y}, {size.z})")
```

\note `getCellCenter()` returns the **true world-space center**. For a grid built with a non-zero `rotation`, this is the lattice center rotated about the grid anchor (about +z), so it lies in the same rotated frame as the hit points, scan origins, and grid bounding box.

### Terrain-following grids {#LiDARgridTerrain}

By default `addGrid()` builds an axis-regular lattice, which is a poor fit for a canopy over sloping ground: the bottom layer of voxels cuts through the terrain in some places and floats above it in others. Passing `column_z_offsets` shifts each vertical column of voxels in z by a per-column amount, so the grid can track an external terrain surface such as a DEM.

The offsets are given row-major as `[j*ndiv[0] + i]`, one value per (x,y) column, so the list length must be `ndiv[0]*ndiv[1]`. Omitting the argument (or passing all zeros) reproduces the axis-regular grid exactly.

```python
from pyhelios import LiDARCloud
from pyhelios.types import vec3

nx, ny, nz = 4, 4, 5

# Per-column ground elevation, e.g. sampled from a DEM at each column center.
column_z_offsets = [dem_elevation(i, j) for j in range(ny) for i in range(nx)]

with LiDARCloud() as pointcloud:
    pointcloud.addGrid(
        center=vec3(0.0, 0.0, 1.0),
        size=vec3(4.0, 4.0, 2.0),
        ndiv=[nx, ny, nz],
        rotation=0.0,
        column_z_offsets=column_z_offsets
    )
```

The offset is a pure vertical shift applied to the stored lattice center before any rotation, and is also recorded on each cell as its ground height.

### Determining grid dimensions {#LiDARgridDimensions}

One way to figure out the appropriate dimension and position of the voxel grid is using the Visualizer and trial-and-error. Make a guess of the voxel parameters, then visualize the point cloud and voxels together and adjust accordingly. This can be tedious and time-consuming because you need to re-run the entire code each time.

An often faster way to figure out the dimensions of the voxel grid is to use point cloud visualization software such as [Cloud Compare](https://www.cloudcompare.org). Load the point cloud data into Cloud Compare, then add a Box (file->Primitive Factory). You can translate or rotate the box by clicking on the Box object in the DB Tree pane, then select the menu item Edit->Translate/Rotate. To change the box size, click on the box vertices in the DB Tree pane, then go to Edit->Multiply/Scale. You can then find the resulting box location and dimensions in the Properties pane.

![LiDAR Voxel Grid](images/LiDARvoxelgrid.png)

## Processing LiDAR Data {#LiDARprocess}

### Hit Point Triangulation {#LiDARtri}

A triangulation between adjacent points is typically required for any of the available data processing algorithms. In the triangulation, adjacent hit points are connected to form a mesh of triangular solid surfaces. The algorithm for performing this triangulation is described in detail in [Bailey and Mahaffee (2017a)](http://dx.doi.org/doi:10.1016/j.rse.2017.03.011).

There are two possible options to be specified when performing the triangulation. A required option is \f$L_{max}\f$, which is the maximum allowable length of a triangle side. This parameter prevents triangles from connecting adjacent leaves (i.e., we only want triangles to be formed with neighboring points on the same leaf). Typically we want \f$L_{max}\f$ to be much larger than the spacing between adjacent hit points, and much smaller than the characteristic length of a leaf. For example, [Bailey and Mahaffee (2017a)](http://dx.doi.org/doi:10.1016/j.rse.2017.03.011) used 5cm for a cottonwood tree.

Another optional parameter is the maximum allowable aspect ratio of a triangle, which is the ratio of the length of the longest triangle side to the shortest triangle side. This has a similar effect as the \f$L_{max}\f$ parameter, and works better in some cases.

\note **Multi-Return Data:** For multi-return LiDAR data (detected automatically via the target_count field), the triangulation automatically filters for first returns only (the lowest target_index, whether the scan counts returns from 0 or from 1), since later returns along the same pulse can create spurious triangles between spatially distant surfaces. In addition to the standard aspect ratio filter, an adaptive separation ratio filter is applied. This filter calculates the ratio of spatial distance to angular separation for each triangle edge and rejects triangles where this ratio is anomalously high (indicating points that are angularly close but spatially distant, characteristic of "sliver" triangles from beam spreading). The threshold is automatically calculated as 8.5 times the 25th percentile of the separation ratio distribution, eliminating the need for manual tuning. This approach is robust across different leaf sizes and scan resolutions.

The following code sample illustrates how to perform a triangulation.

```python
from pyhelios import LiDARCloud

with LiDARCloud() as pointcloud:
    pointcloud.loadXML("/path/to/file.xml")

    # Perform triangulation with Lmax=0.05 and maximum aspect ratio of 5
    pointcloud.triangulateHitPoints(Lmax=0.05, max_aspect_ratio=5)
```

After triangulation, `getTriangleCount()` returns the number of triangles, and `getTriangulationStats()` returns a diagnostic dictionary (`candidates`, `dropped_lmax`, `dropped_aspect`, `dropped_degenerate`) that tells you whether a sparse mesh is data-limited (few candidates) or filter-limited (many candidates dropped by Lmax/aspect).

### Calculating Leaf Area for Each Grid Cell {#LiDARleafarea}

Using the triangulation and defined grid cells, the plugin can calculate the leaf area (and leaf area density) for each grid cell. The algorithm for calculating leaf area is described in detail in [Bailey and Mahaffee (2017b)](http://dx.doi.org/doi:10.1088/1361-6501/aa5cfd) (except that weighting by the sine of the scan zenith direction is not applied).

Performing the calculations is simple and requires no inputs. Note that the leaf area calculation requires that the triangulation has been performed beforehand. If no triangulation is available, the plugin will assume a uniformly distributed leaf angle orientation (\f$G=0.5\f$). The leaf area calculation also requires that at least one grid cell was defined.

The leaf area calculation **requires** that the point cloud contains "miss" points: fired pulses that did not intersect any object and reached the sky. Misses count the laser beams transmitted through each voxel, which is the denominator of the transmission-probability inversion; without them the inversion is ill-posed, so `calculateLeafArea()` will raise an error if no misses are present. Many scanners do not record a hit point for a miss, so the misses must be supplied either by importing a scan format that retains them or by synthesizing them with the `gapfillMisses()` method (which infers the sky/miss directions from the recorded returns). Misses are flagged with the per-hit `is_miss` data field (1 = miss, 0 = return), which is set automatically by `gapfillMisses()` and by `syntheticScan()` with `record_misses=True`, and is carried through when present in imported data. Use `hasMisses()` to check whether the cloud contains misses before running the inversion. **If you are importing real scan data, see \ref LiDARmisses for how to export your data from common instrument software (RIEGL, Leica, FARO, etc.) so that the misses — or the row/column/timestamp information needed to reconstruct them — are retained.**

`gapfillMisses()` reconstructs the empty cells of the scan grid using one of two strategies, selected automatically per scan based on the data attached to the returns:
- **Row/column reconstruction** (used when the returns carry `row` and `column` hit data; preferred when both row/column and timestamp data are present). The native scan-grid indices give the 2D theta/phi raster directly. A robust per-row generative model is fit from the returns (per-row median zenith and a robust Theil-Sen azimuth fit), so the reconstruction does not require the scan to be perfectly level or regular and does not require timestamps. The `row`/`column` indices are read from the ASCII columns of the same name.
- **Timestamp reconstruction** (used when the returns carry `timestamp` data but not row/column). The scan grid is reconstructed by sorting returns by timestamp and detecting sweep boundaries from the angular sequence, then interpolating/extrapolating along the inferred sweeps.

The timestamp path requires that a timestamp identify one pulse. Timestamps rounded more coarsely than the scanner fires -- a common result of a 32-bit float round-trip through an export or a tool such as CloudCompare -- are shared by several pulses. `gapfillMisses()` detects this before using the timestamps (returns of one pulse lie along one beam, so returns that share a timestamp but point in different directions belong to different pulses) and raises an error stating the timestamp resolution. `calculateLeafArea()` applies the same check when it groups returns into beams by timestamp, whether or not the returns carry `target_count`/`target_index`, so rounded timestamps are rejected there too, including after gap-filling. It also rejects a pulse whose returns contradict each other -- a `target_index` repeated within the pulse, or more returns than the pulse's `target_count` -- with an error naming those columns. The exact fix is to re-export the scan with its GPS time at full (64-bit) precision and the scanner's original return numbers.

If a static raster scan's returns carry neither `row`/`column` nor `timestamp` data, `gapfillMisses()` places each return on the scan's declared raster from its direction, through the scan's tilt and azimuth offset, records the cells as `row`/`column` data, and synthesizes the misses through the row/column path; the misses carry no timestamp, and `calculateLeafArea()` then inverts each return as its own pulse. This takes the declared raster -- its zenith and azimuth ranges, size, tilt and azimuth offset -- as the scanner's, and first checks that the returns bear it out: it raises an error when more than a quarter of the returns lie over a quarter cell from the centre of their cell (a wrong step, tilt or offset), when only one row or column in every *k* holds returns (a raster *k* times finer than the scanner's), or when more than 5% of the returns fall outside the raster (a wrong extent or offset). The checks need at least 200 returns; a scan with fewer is gap-filled on its declared raster unchecked. A moving-platform scan (or a spinning multibeam or Risley-prism scan) with neither `row`/`column` nor `timestamp` data cannot be gap-filled, and `gapfillMisses()` raises an error. (A scan containing no returns at all is skipped gracefully.)

Example leaf area calculation:

```python
from pyhelios import Context, LiDARCloud
from pyhelios.types import vec3, vec2

with Context() as context:
    # Add geometry to context
    context.addPatch(center=vec3(0, 0, 0.5), size=vec2(0.1, 0.1))

    with LiDARCloud() as lidar:
        lidar.loadXML("/path/to/file.xml")

        # Add grid cells
        lidar.addGrid(center=vec3(0, 0, 0.5), size=vec3(10, 10, 1), ndiv=[5, 5, 2], rotation=0.0)

        # Reconstruct miss directions (if not already present in the data)
        lidar.gapfillMisses()

        # Triangulate hit points
        lidar.triangulateHitPoints(Lmax=0.05, max_aspect_ratio=5)

        # Assign hit points to grid cells
        lidar.calculateHitGridCell()

        # Calculate leaf area for each grid cell
        lidar.calculateLeafArea(context)

        # Export results
        lidar.exportLeafAreas("leaf_areas.txt")
        lidar.exportLeafAreaDensities("leaf_area_densities.txt")

        # Query individual cell results
        for i in range(lidar.getGridCellCount()):
            leaf_area = lidar.getCellLeafArea(i)
            lad = lidar.getCellLeafAreaDensity(i)
            print(f"Cell {i}: LA={leaf_area:.4f} m^2, LAD={lad:.4f} m^2/m^3")
```

Each voxel's leaf area density \f$a\f$ is the root of \f$\frac{1}{N}\sum_j e^{-a\,dr_j\,G(\theta)} = P\f$, over the path lengths \f$dr_j\f$ of the \f$N\f$ beams that entered it, with \f$P\f$ its transmission probability. The left side is decreasing and convex in \f$a\f$, so the root is unique and Newton's method, started from the mean-path value \f$-\ln P/(\overline{dr}\,G(\theta))\f$, reaches it at any density. No upper limit is placed on \f$a\f$. A voxel that stopped every beam has no finite root, and \f$N\f$ beams cannot resolve a transmission much below \f$1/(2N+2)\f$ in any case (Pimont et al. 2018), so \f$P\f$ is floored there.

Because \f$P\f$ is estimated from a finite number of beams and the root is a convex function of the intercepted fraction \f$I = 1-P\f$, the root alone reads high on average when few beams are transmitted (Pimont et al. 2018). The inversion subtracts that bias, \f$\tfrac{1}{2}h''(I)\,\mathrm{var}(I)\f$, where \f$h\f$ is the root as a function of \f$I\f$ and \f$\mathrm{var}(I)\f$ is the variance of the beams' transmitted fractions over \f$N\f$. It is below 1% once a voxel transmits a few dozen beams, and removes most of a bias of several percent in voxels crossed by 30 to 100 beams; with fewer than about ten it over-corrects. A voxel with \f$P\f$ at the floor takes their value for \f$I = 1\f$, \f$\ln(2N+2)/(\overline{dr}\,G)\f$, uncorrected.

> **Note:** Since helios-core 1.3.100, dense voxels read higher than before (the earlier solver replaced a leaf area density above 5 with a linear approximation that read a fraction of the Beer's-law value), and every voxel has the finite-sample bias above subtracted.

### Gathering First-Return and Subset Inversions in the Same Pass {#LiDARleafareachannels}

\ref pyhelios.LiDARCloud.LiDARCloud.enableLeafAreaChannels "enableLeafAreaChannels()" makes every leaf-area inversion that follows -- whole-grid, block or chunked -- gather three more inversions in the same walk of the beams, each solved at \f$G(\theta)=1\f$ so that it reports an extinction coefficient (leaf area density times \f$G\f$). The channels are named by \ref pyhelios.LiDARCloud.LeafAreaChannel "LeafAreaChannel":

- `LeafAreaChannel.FIRST_RETURN`: every beam's first return alone, as an inversion of a cloud holding only first returns and misses would read it;
- `LeafAreaChannel.SUBSET`: every return of the beams in a subset, equally weighted, as the main inversion of a cloud holding only those pulses would read it;
- `LeafAreaChannel.SUBSET_FIRST_RETURN`: the first returns of that subset.

The subset is named per return by a hit data label (nonzero puts the return's pulse in the subset). Every stored return must carry it, with one value per pulse, and virtualized misses, which carry no data, are refused. A beam's first return is the return numbered first when the returns carry `target_index`, and its nearest return otherwise. The main inversion's results are unchanged, and the channels are read per grid cell with `getLeafAreaChannelExtinction()`, `getLeafAreaChannelBeamCount()` and `getLeafAreaChannelMeanPathLength()`, which return numpy arrays in grid-cell order.

The channels exist to correct the multi-return bias of equal weighting. With a beam of finite width, a leaf that blocks part of a pulse leaves the rest of its energy to travel on; where nothing lies behind the voxel that energy returns no echo, and the pulse counts as fully intercepted. First returns are biased the same way everywhere, by footprint dilation. Taking as the subset the pulses whose ray meets a surface beyond the grid (the ground, say), where equal weighting is reliable, the ratio of the subset's first-return to equal-weighting extinction measures that dilation, and the first-return channel divided by it is free of the bias wherever the ratio holds.

```python
from pyhelios import LeafAreaChannel

pointcloud.enableLeafAreaChannels("ground_backed")   # per-hit data, 1 for pulses whose ray meets the ground
pointcloud.calculateLeafArea(context, min_voxel_hits=5, element_width=0.05, Gtheta=0.5)
first = pointcloud.getLeafAreaChannelExtinction(LeafAreaChannel.FIRST_RETURN)
sub_equal = pointcloud.getLeafAreaChannelExtinction(LeafAreaChannel.SUBSET)
sub_first = pointcloud.getLeafAreaChannelExtinction(LeafAreaChannel.SUBSET_FIRST_RETURN)
pointcloud.disableLeafAreaChannels()
```

### Leaf area inversion uncertainty (confidence intervals) {#LiDARleafareauncertainty}

In addition to the leaf-area point estimate, the plugin can quantify the **statistical sampling uncertainty** of the per-voxel leaf area density (LAD), following [Pimont et al. (2018)](https://doi.org/10.1016/j.rse.2018.06.024). Each voxel is sampled by a finite number \f$N\f$ of beams, so the transmittance statistic used in the inversion has sampling variance that depends on \f$N\f$, the optical depth, the spread of beam path lengths, and the size of the vegetation elements.

\warning The confidence intervals reported here are **sampling uncertainty conditional on the beams that entered the voxel**. They do NOT capture occlusion/coverage bias (voxels shadowed by foreground vegetation so that beams never penetrate), which is a systematic coverage problem rather than random sampling error and does not shrink with \f$N\f$. They are also **conditional on the projection coefficient** \f$G(\theta)\f$ and do NOT include the uncertainty in \f$G(\theta)\f$ itself. The group-scale interval is the robust quantity to report.

In PyHelios, uncertainty is computed by passing both a `min_voxel_hits` value and an `element_width` (a characteristic vegetation element width in meters, e.g. mean leaf width) to `calculateLeafArea()`. If a non-positive `element_width` is passed, the element-position variance term is omitted and the reported uncertainty is **sampling-only**. The leaf-area point estimate is identical regardless of this argument.

\note **Triangulation-free inversion (`Gtheta`).** The standard inversion uses triangulation only to estimate the per-voxel mean leaf-projection coefficient \f$G(\theta)\f$. For scans that cannot be triangulated — chiefly moving-platform scans (\ref LiDARmoving) — pass an explicit `Gtheta` (in \f$(0,1]\f$; use 0.5 for a spherical/random leaf-angle distribution) to `calculateLeafArea()` along with `min_voxel_hits` and `element_width`. This selects a beam-origin-aware inversion that does **not** require `triangulateHitPoints()` and is geometrically correct for a scanner that moved during acquisition. It still requires miss points like the other overloads.

\note **Per-cell G(theta) (helios-core 1.3.85).** `Gtheta` also accepts a sequence with one value per grid cell, in grid-cell order (the order of `getCellCenter()`), for a canopy whose leaf-angle distribution varies in space — typically with height. Its length must equal `getGridCellCount()` and every value must be in \f$(0,1]\f$; both are checked before the inversion runs. Like the single-value form it needs no triangulation and still requires miss points.

```python
n = pointcloud.getGridCellCount()
# e.g. more erect leaves in the upper cells, spherical below
G_per_cell = [0.4 if pointcloud.getCellCenter(i).z > 1.0 else 0.5 for i in range(n)]
pointcloud.calculateLeafArea(context, min_voxel_hits=1, element_width=0.05, Gtheta=G_per_cell)
```

Single-voxel confidence intervals are routinely \f$\pm 50\f$–\f$100\%\f$ and are only valid in specific \f$(L, L_1, N)\f$ ranges (Pimont et al. 2018, Table 3); the accessors refuse to emit an interval outside that envelope (the `valid` flag is then False). The **recommended path is the group-scale interval** (`getGroupLADConfidenceInterval()`), which aggregates over a set of voxels (a vertical slice, a whole plant) and yields much tighter intervals (\f$\pm 5\f$–\f$10\%\f$).

```python
from pyhelios import Context, LiDARCloud

with Context() as context:
    with LiDARCloud() as pointcloud:
        pointcloud.loadXML("/path/to/file.xml")
        pointcloud.gapfillMisses()
        pointcloud.triangulateHitPoints(Lmax=0.05, max_aspect_ratio=5)

        # Calculate leaf area with uncertainty. element_width is the mean element (leaf)
        # width in meters; pass <=0 for sampling-only uncertainty. Requires min_voxel_hits.
        pointcloud.calculateLeafArea(context, min_voxel_hits=1, element_width=0.05)

        # Single-voxel confidence interval on leaf area (95%).
        valid, lower, upper = pointcloud.getCellLeafAreaConfidenceInterval(0, 0.95)
        if valid:
            print(f"Cell 0 leaf area 95% CI: [{lower}, {upper}] m^2")

        # Recommended: group-scale confidence interval on mean LAD over a set of voxels.
        group = list(range(pointcloud.getGridCellCount()))
        valid, mean_lad, glo, ghi = pointcloud.getGroupLADConfidenceInterval(group, 0.95)
        if valid:
            print(f"Mean LAD 95% CI: {mean_lad} in [{glo}, {ghi}] 1/m")

        # Export per-voxel uncertainty
        # (cell_index leaf_area beam_count I_rdi LAD_std_error ci_valid).
        pointcloud.exportLeafAreaUncertainty("lad_uncertainty.txt")
```

The per-voxel sufficient statistics are also available individually via `getCellBeamCount()`, `getCellRelativeDensityIndex()`, `getCellMeanPathLength()`, and `getCellLADVariance()` (the sampling variance of LAD in \f$(1/m)^2\f$, or \f$-1\f$ where undefined).

### Plant Reconstruction {#LiDARreconstruction}

A leaf-by-leaf reconstruction can be performed for the plant of interest using the method described in [Bailey and Ochoa (2018)](https://www.sciencedirect.com/science/article/pii/S0034425718300191). The reconstruction utilizes the triangulation and leaf area computations to ensure the correct leaf angle and area distributions on average, and thus requires that these routines have been run before performing the reconstruction.

There are two types of available reconstructions:

1. **Triangular reconstruction**: Directly uses triangles resulting from the triangulation to produce the reconstruction. The advantage is that it does not require any assumption about the shape of the leaf and can give a more direct reconstruction in some cases. However, this reconstruction is typically not recommended as it often results in many small triangle groups that don't necessarily resemble actual leaves.

2. **Alpha Mask reconstruction**: Replaces the triangle groups with a "prototype" leaf (which is an alpha mask). This ensures that all reconstructed leaves are representative of an actual leaf in terms of shape and size.

\note Plant reconstruction methods (`leafReconstructionAlphaMask()`, `addReconstructedTriangleGroupsToContext()`, `addLeafReconstructionToContext()`, `trunkReconstruction()`) are not yet wrapped in the current PyHelios implementation. For now, use the C++ API for reconstruction operations. Note that PyHelios does provide `addTrianglesToContext()`, which adds the triangulated mesh to the Context as triangle primitives.

## Generating Synthetic (Simulated) LiDAR Data {#LiDARsynthetic}

The LiDAR plugin can simulate single-return and multi-return measurements based on the geometry in the Context. Ray-tracing is used to simulate the emission of radiation from the instrument, and based on ray-object intersection tests with primitive geometry in the model domain, the simulated hit points can be determined. Both the rectangular raster and spinning multibeam scan patterns are supported (see \ref ScanRaster and \ref ScanSpinningMultibeam). Note that the simulated output consists of discrete return points; Helios does not generate or store a digitized waveform (see \ref LiDARreturn).

To simulate single-return data, each laser pulse is modeled by a single ray emanating from the scanner origin. Rays are launched according to the scan parameters currently specified in the LiDARCloud. After calling the appropriate synthetic scan generation function, the simulated scan data will be added to the LiDARCloud as if it was imported from real LiDAR data. In addition to the (x,y,z) location of the ray intersection, the model also produces estimates of return intensity, deviation, and can return an identifier for the intersected object.

The synthetic return intensity is computed as \f$I = \rho\,\cos\theta\f$, where \f$\rho\f$ is the per-primitive reflectivity (primitive data `reflectivity_lidar`, default 1) and \f$\theta\f$ is the angle between the laser beam and the surface normal at the hit point. The intensity reported by Helios is **range-normalized**: the \f$1/R^2\f$ geometric loss that a real instrument's return amplitude incurs over the scanner-to-target range \f$R\f$ is normalized out, so a given surface produces the same intensity regardless of how far it is from the scanner. The model does not currently include atmospheric attenuation, transmitted-pulse energy, detector gain, leaf transmittance, or multiple scattering. If the ASCII_format of the scan includes the `reflectance` tag, the scanner additionally records the return reflectance in decibels, \f$10\,\log_{10}|I|\f$, relative to a perfect Lambertian reflector at normal incidence (0 dB).

For multi-return data simulation, multiple sub-rays are cast for a single laser beam pulse, spread over the beam divergence cone and (if a finite `exit_diameter` is given) the exit aperture. Each sub-ray carries a **Gaussian footprint weight** \f$w=\exp(-2(r/r_0)^2)\f$ set by its offset \f$r\f$ from the beam axis, so the beam has the Gaussian transverse irradiance profile of a real laser rather than a uniform "top-hat". The sorted sub-ray hits of a pulse are treated as an **analytic sum-of-Gaussians waveform** from which discrete returns are detected:
- Sub-ray hits separated by less than the **range resolution** (the scan's `setScanPulseWidth()`, or the `pulse_distance_threshold` argument when the pulse width is 0) merge into a single return at the energy-weighted range. Two surfaces within one pulse width therefore blend into one intermediate-range "ghost"/"mixed pixel" point.
- A return whose intensity falls below the **detection threshold** (`setScanDetectionThreshold()`) is discarded, modeling the noise floor of a real instrument.
- With miss recording on, a multi-return pulse that is only partly intercepted also records a miss point for its escaped energy. `setScanRecordPartialMisses(scanID, False)` drops these points, which a real instrument never reports.
- In **single/limited-return** mode (`setScanReturnMode(scanID, ReturnMode.SINGLE)`) at most `getScanMaxReturns()` returns per pulse are reported, chosen by the scan's `SingleReturnSelection` policy; in **multi-return** mode (the default) every surviving return is reported.

The model also records the target count, target index, timestamp, and an `echo_width` (pulse range-extent in quadrature with the merged-surface range spread) for each hit point. Note that single-return waveform mode is no cheaper than multi-return — the full sub-ray bundle is still traced; only the idealized one-ray-per-pulse mode (`rays_per_pulse` omitted) avoids the bundle.

The return mode can also be chosen per `syntheticScan()` call via the `return_mode` argument, which overrides each scan's stored mode for that call only:

```python
from pyhelios import Context, LiDARCloud, ReturnMode, SingleReturnSelection
from pyhelios.types import vec3, vec2

with Context() as context:
    context.addPatch(center=vec3(0, 0, 0.5), size=vec2(1, 1))
    with LiDARCloud() as lidar:
        scan_id = lidar.addScan(
            origin=vec3(0, 0, 2),
            Ntheta=100, theta_range=(0.0, 1.57),
            Nphi=100, phi_range=(0.0, 6.28),
            exit_diameter=0.005, beam_divergence=0.003,
        )
        # Configure a dual-return, first/last-favoring instrument
        lidar.setScanMaxReturns(scan_id, 2)
        lidar.setScanSingleReturnSelection(scan_id, SingleReturnSelection.FIRST)

        # Single/limited-return analytic-waveform scan
        lidar.syntheticScan(
            context, rays_per_pulse=100, pulse_distance_threshold=0.02,
            return_mode=ReturnMode.SINGLE, record_misses=True,
        )
```

Per-hit synthetic data values (`intensity`, `distance`, `timestamp`, `target_index`, `target_count`, `deviation`, `echo_width`, `nRaysHit`, plus any primitive-data labels listed in the scan's `column_format`) can be queried after the scan with `getHitData()` (guard with `doesHitDataExist()`), or bulk-exported for all hits with `getHitDataAll(label)`. For large clouds (millions of points) prefer the NumPy bulk exports, which pull a whole field across a single FFI call: `getHitsXYZRGBArrays()` (returns `(N,3)` float32 coordinates and colors), `getHitDataArray(label)` (`(N,)` float32, NaN where the label is absent), `getHitScanIDArray()` (`(N,)` int32), and `getHitMissArray()` (`(N,)` int32, 1 = miss). For the fastest whole-field scalar read, `getHitDataColumn(label)` / `getHitDataColumnArray(label)` use the columnar readers and return full float64 precision (with an `absent_value` placeholder where the label is absent for a hit) rather than the float32 of `getHitDataAll`/`getHitDataArray`.

\note Synthetic scanning requires the CollisionDetection plugin for ray tracing. PyHelios initializes it automatically when needed; you can also initialize it explicitly with `initializeCollisionDetection(context)`.

### XML parameter file for synthetic data {#LiDARsynthxml}

To generate synthetic single-return LiDAR data, first add all desired model geometry to the Context. Then create a LiDARCloud instance and load an XML file containing the scan parameters (or define the scan in code with `addScan()`/`addScanSpinning()`). As in the case of importing a real point cloud dataset, the XML file must specify the scan origin and the scan resolution at a minimum. However, for synthetic data generation, you will not specify a filename to read containing point cloud data, as this data will be generated by the simulation. You can optionally specify the ASCII_format tag, which will determine which additional data fields should be recorded for each hit point.

If no ASCII_format tag is provided in the XML file, the default is to record the (x,y,z) position of the hit point. Note that you can add multiple \<scan>\</scan> blocks in a single XML file to perform multiple scans.

### Synthetic single-return data {#LiDARsynthdiscrete}

Once the scan parameters have been defined, a single-return synthetic scan is performed by calling `syntheticScan(context)` without the optional `rays_per_pulse` and `pulse_distance_threshold` arguments.

\note In PyHelios the single-return `syntheticScan(context)` call records miss points (transmitted beams) **by default** (`record_misses=True`), so the resulting cloud can be fed directly to `calculateLeafArea()`. This differs from the C++ `syntheticScan(context)` convenience overload, which does not record misses. To produce a returns-only single-return cloud (e.g. for triangulation or plant reconstruction, which do not need misses), pass `record_misses=False`. See \ref LiDARsynthmisses for details.

Example XML file for single-return synthetic scanning:

```xml
<helios>
  <scan>
    <ASCII_format> x y z r255 g255 b255 </ASCII_format>
    <origin> 0 0 1.0 </origin>
    <size> 2500 4500 </size>
    <thetaMin> 30 </thetaMin>
    <thetaMax> 130 </thetaMax>
    <phiMin> 0 </phiMin>
    <phiMax> 360 </phiMax>
  </scan>
</helios>
```

Example Python code for single-return synthetic scanning:

```python
from pyhelios import Context, LiDARCloud
from pyhelios.types import vec3, vec2

with Context() as context:
    # Add model geometry
    context.addPatch(center=vec3(0, 0, 0.5), size=vec2(1, 1))

    with LiDARCloud() as lidar:
        # Load scan parameters from XML
        lidar.loadXML("/path/to/file.xml")

        # Generate synthetic data
        lidar.syntheticScan(context)

        print(f"Generated {lidar.getHitCount()} hit points")

        # Export results
        lidar.exportPointCloud("/path/to/output.xyz")
```

### Synthetic multi-return data {#LiDARsynthwaveform}

Generation of synthetic multi-return data is similar to single-return, except that additional information is needed to define the scan and simulation. In the XML file (or `addScan()` call), the user must specify the diameter of the laser beam at the scan origin using the \<exitDiameter> tags (`exit_diameter`), as well as the angle of beam divergence in radians using the \<beamDivergence> tags (`beam_divergence`). If the exit diameter value is not specified, the default value of 0 is used, which means that the model will revert to single-return data generation. If the beam divergence value is not specified, a default beam divergence of 0 is assumed, which effectively means the beam will remain perfectly cylindrical with diameter of exitDiameter.

Running the multi-return synthetic data generation requires two additional parameters:

1. **Number of rays per pulse** (`rays_per_pulse`): Sets the maximum possible number of hits per pulse. Specifying 1 ray/pulse effectively creates a single-return simulation. Ideally, you want a large number of rays/pulse because it allows for more hits/pulse if needed and results in more accurate simulations. The drawback is that simulations take longer to run. A value on the order of 100 is usually reasonable.

2. **Distance threshold** (`pulse_distance_threshold`): For each simulated laser pulse, the rays/pulse are launched from the scan origin. When some or all of those rays intersect the same surface, they will record a slightly different distance for each ray. Similar distances, which are presumed to lie on the same surface, are aggregated into a single hit point if they are within this distance threshold of each other. Specifying too small of a distance threshold may result in many duplicate hit points on the same surface. Specifying too large of a threshold may result in hit points that lie in between two disconnected surfaces. A threshold value that is smaller than the leaf or branch width is usually reasonable.

Example XML file for multi-return synthetic data:

```xml
<helios>
  <scan>
    <ASCII_format> x y z r255 g255 b255 target_count target_index timestamp </ASCII_format>
    <origin> 0 0 1.0 </origin>
    <size> 2500 4500 </size>
    <thetaMin> 30 </thetaMin>
    <thetaMax> 130 </thetaMax>
    <phiMin> 0 </phiMin>
    <phiMax> 360 </phiMax>
    <exitDiameter> 0.005 </exitDiameter>
    <beamDivergence> 0.003 </beamDivergence>
  </scan>
</helios>
```

Example Python code for multi-return synthetic scanning:

```python
from pyhelios import Context, LiDARCloud
from pyhelios.types import vec3, vec2

with Context() as context:
    # Add model geometry
    context.addPatch(center=vec3(0, 0, 0.5), size=vec2(1, 1))

    with LiDARCloud() as lidar:
        # Load scan parameters (with exitDiameter and beamDivergence)
        lidar.loadXML("/path/to/file.xml")

        # Generate synthetic multi-return data
        lidar.syntheticScan(
            context,
            rays_per_pulse=100,
            pulse_distance_threshold=0.02
        )

        # Export results
        lidar.exportPointCloud("/path/to/output.xyz")
```

Synthetic hit points can be labeled based on the primitive they intersect via the value of the primitive data "object_label" of type int. In order to enable synthetic data labeling, the column "object_label" must be included within the scan's column format (\<ASCII_format> tag or the `column_format` argument).

### Recording miss points in a synthetic scan {#LiDARsynthmisses}

\warning A synthetic scan that records only the returns cannot be used with `calculateLeafArea()`, which requires misses (see \ref LiDARmisses). If you are generating synthetic data in order to run the leaf-area inversion — the most common reason to do so — you must turn miss recording on.

In PyHelios, miss recording is controlled by the `record_misses` argument of `syntheticScan()`, which is honored by **both** the single-return path (`rays_per_pulse` omitted) and the multi-return path (`rays_per_pulse` specified), and **defaults to `True`**. When enabled, the misses are recorded directly along their true fired-beam directions, each flagged with `is_miss=1`, so no grid reconstruction (`gapfillMisses()`) is needed — and this is the only way to obtain misses for non-raster patterns such as spinning multibeam. The companion `scan_grid_only` argument is an independent memory optimization (it restricts recording to rays that intersect the voxel grid) and can be left `False`.

```python
from pyhelios import Context, LiDARCloud
from pyhelios.types import vec3, vec2

with Context() as context:
    context.addPatch(center=vec3(0, 0, 0.5), size=vec2(1, 1))

    with LiDARCloud() as pointcloud:
        pointcloud.loadXML("/path/to/file.xml")

        # Multi-return synthetic scan WITH misses recorded (record_misses defaults to True):
        pointcloud.syntheticScan(
            context,
            rays_per_pulse=100,
            pulse_distance_threshold=0.02,
            scan_grid_only=False,
            record_misses=True,
            append=False
        )

        # Misses are present, so no gapfillMisses() call is needed:
        pointcloud.triangulateHitPoints(Lmax=0.05, max_aspect_ratio=5)
        pointcloud.calculateLeafArea(context)
```

\note Recording misses adds one hit point for every transmitted pulse, which can substantially increase the number of stored hits for a sparse canopy. If you only need the returns (for triangulation, leaf-angle distributions, or plant reconstruction, none of which require misses), set `record_misses=False`. It is specifically the leaf-area (gap-fraction) inversion that needs them.

### Synthetic measurement noise {#LiDARsynthnoise}

By default, synthetic hit points lie exactly on the surface that the ray intersects. Real LiDAR instruments have finite measurement precision, so each recorded point contains random error. This error is *anisotropic* — it does not scatter equally in all three Cartesian directions — and is naturally decomposed into two components that act along orthogonal axes of the per-point error ellipsoid:

- **Range (along-beam) error** — an error in the measured distance, which displaces the point *along* the beam direction. This is usually the dominant term and, for most instruments, is roughly independent of range.
- **Angular (across-beam) error** — a small random error in the pointing direction of each pulse, which displaces the point *across* the beam. The resulting lateral error is approximately \f$\rho\,\sigma_\theta\f$ (range times the angular standard deviation), so it *grows with range* and tends to dominate at long range.

The two components are configured independently. In the Python API they are set with the `range_noise_stddev` (meters) and `angle_noise_stddev` (radians) arguments to `addScan()`/`addScanSpinning()`/`addScanMovingRaster()`; in an XML scan file they are the \<rangeNoiseStdDev> and \<angleNoiseStdDev> tags. Typical terrestrial laser scanner range precision is on the order of 0.002–0.012 m. Misses are not perturbed by either term. If a value is 0 (the default), that component is disabled; with both disabled, points lie exactly on the surface. The appropriate magnitudes should be taken from the instrument datasheet. The stored noise standard deviations can be queried with `getScanRangeNoiseStdDev()` and `getScanAngleNoiseStdDev()`.

For example, to emulate an instrument with a 3 mm range precision and 0.2 mrad pointing jitter via XML:

```xml
<helios>
  <scan>
    <origin> 0 0 1.0 </origin>
    <size> 2500 4500 </size>
    <thetaMin> 30 </thetaMin>
    <thetaMax> 130 </thetaMax>
    <phiMin> 0 </phiMin>
    <phiMax> 360 </phiMax>
    <rangeNoiseStdDev> 0.003 </rangeNoiseStdDev>
    <angleNoiseStdDev> 0.0002 </angleNoiseStdDev>
  </scan>
</helios>
```

The same scan defined in code:

```python
import math
from pyhelios import LiDARCloud
from pyhelios.types import vec3

with LiDARCloud() as pointcloud:
    pointcloud.addScan(
        origin=vec3(0, 0, 1.0),
        Ntheta=2500, theta_range=(math.radians(30), math.radians(130)),
        Nphi=4500, phi_range=(0.0, 2.0 * math.pi),
        exit_diameter=0.0, beam_divergence=0.0,
        range_noise_stddev=0.003,   # 3 mm range precision
        angle_noise_stddev=0.0002   # 0.2 mrad pointing jitter
    )
```

\note Both noise components are applied to single-return and multi-return synthetic scans, and are independent of the beam-divergence/exit-diameter footprint sampling (which models the within-beam spread, not measurement error). The noise draws use the Context's random number generator; call `context.seedRandomGenerator(seed)` before `syntheticScan()` to obtain reproducible noisy scans.

A global scanner tilt away from plumb can also be modeled with the `scan_tilt_roll` / `scan_tilt_pitch` arguments (radians) of `addScan()`, or the \<scanTilt> XML tag (degrees) — see \ref ScanMetadata. (Static tilt does not apply to moving or spinning scans, whose attitude comes entirely from the trajectory and boresight.) The stored values can be read back with `getScanTiltRoll()` and `getScanTiltPitch()`.

## Visualizing Results {#LiDARvis}

Results can be visualized using the Visualizer plugin for Helios. There are two possible means for doing so. First, is to add the relevant geometry to the Context (e.g. with `addTrianglesToContext()`), then visualize primitives in the Context using the Visualizer. This works for the triangulation and plant reconstructions, but cannot be used to visualize just the point cloud since there is no "point" primitive in the Context.

The second option, in the C++ API, is to add geometry directly to the Visualizer using the LiDAR plugin's `addHitsToVisualizer()`, `addGridToVisualizer()`, and `addTrianglesToVisualizer()` functions.

\note The Visualizer includes automatic culling optimization for large point clouds (tens of millions of points), making it suitable for visualizing even very large LiDAR datasets with interactive performance.

\note The direct Visualizer-integration methods (`addHitsToVisualizer()`, `addGridToVisualizer()`, `addTrianglesToVisualizer()`) are not yet wrapped in the current PyHelios implementation. For visualization, add the triangulated mesh to the Context with `addTrianglesToContext()` and visualize the Context, export point clouds and use external tools like Cloud Compare, or use the C++ API.

## Writing Results to File {#LiDARoutput}

Results of data processing can be easily written to file for external analysis. The following table lists available export methods. Data is written to an ASCII text file, where each line in the file corresponds to a different data point (e.g., hit point, triangle, etc.).

<table>
<tr><th>Method</th><th>Description</th></tr>
<tr><td>exportPointCloud(filename, write_header=True)</td><td>Write the entire point cloud to ASCII file (usually only used for generated synthetic data). A #-prefixed column header is written by default; pass write_header=False to suppress it.</td></tr>
<tr><td>exportScans(filename)</td><td>Write an XML metadata file describing all scans plus one ASCII point cloud file per scan (auto-named &lt;base&gt;_&lt;scanID&gt;.xyz). The XML can be re-loaded with loadXML().</td></tr>
<tr><td>exportTriangleNormals(filename)</td><td>Write the unit normal vectors [nx ny nz] of all triangles formed from triangulation.</td></tr>
<tr><td>exportTriangleAreas(filename)</td><td>Write the areas of all triangles formed from triangulation.</td></tr>
<tr><td>exportLeafAreas(filename)</td><td>Write the leaf area contained within each voxel.</td></tr>
<tr><td>exportLeafAreaDensities(filename)</td><td>Write the leaf area density of each voxel.</td></tr>
<tr><td>exportLeafAreaUncertainty(filename)</td><td>Write the per-voxel leaf-area inversion sampling uncertainty (columns: cell_index leaf_area beam_count I_rdi LAD_std_error ci_valid). Requires calculateLeafArea() to have been run with an element_width.</td></tr>
<tr><td>exportGtheta(filename)</td><td>Write the G(theta) leaf-angle projection value for each voxel.</td></tr>
</table>

Example of writing results to file:

```python
from pyhelios import Context, LiDARCloud

with Context() as context:
    with LiDARCloud() as pointcloud:
        pointcloud.loadXML("/path/to/file.xml")

        pointcloud.triangulateHitPoints(Lmax=0.05, max_aspect_ratio=5)

        # Calculate hit grid cell assignments and leaf area
        pointcloud.calculateHitGridCell()
        pointcloud.calculateLeafArea(context)

        # Export all available data
        pointcloud.exportPointCloud("../output/pointcloud.xyz")
        pointcloud.exportTriangleNormals("../output/triangle_normals.txt")
        pointcloud.exportTriangleAreas("../output/triangle_areas.txt")
        pointcloud.exportLeafAreas("../output/leaf_areas.txt")
        pointcloud.exportLeafAreaDensities("../output/leaf_area_densities.txt")
```

## Memory Budgeting and Large Clouds {#LiDARmemory}

A point cloud of tens of millions of returns is dominated by two costs: the steady-state storage of the hit points and their scalar-data columns, and the transient of growing those arrays. Growing by repeated insertion reallocates geometrically, and during every reallocation the old and new buffers are both live — for a large cloud that transient is gigabytes on top of the steady-state cost, and on Windows it is charged against the system commit limit at allocation time, so a load that would comfortably fit once settled can still fail while growing.

`reserveHitPoints()` removes the transient entirely by reserving the hit array and every scalar-data column at once. It only reserves capacity: no hit points are created and `getHitCount()` is unchanged. Reserving less than the eventual total is harmless, as is reserving more.

`estimateHitPointMemory()` reports the resident bytes a cloud of a given size will occupy. Each stored point costs the size of a hit point plus, for every scalar-data label the cloud carries, one double of value and one byte of presence — the columnar store is dense, so every label costs on every point. It is most accurate once at least one point exists, since it reads the labels created so far.

`setMaxHitPoints()` caps the number of stored hit points. Exceeding the cap raises an error naming the projected point count and the limit, rather than throwing from inside the allocator where neither the scan responsible nor the size is visible. The default of 100 million is deliberately generous — it guards against a mis-specified scan grid exhausting the machine, and is not a statement about machine capacity. Raise it when the machine genuinely has the memory, or pass 0 to disable the check.

```python
from pyhelios import LiDARCloud

with LiDARCloud() as pointcloud:
    print(f"{pointcloud.estimateHitPointMemory(40_000_000) / 1e9:.1f} GB for 40M points")

    pointcloud.setMaxHitPoints(200_000_000)   # this machine has the memory
    pointcloud.reserveHitPoints(40_000_000)   # avoid the reallocation transient
    pointcloud.loadXML("large_scan.xml")
```

| Method | Description |
|---|---|
| [reserveHitPoints(hit_count)](pyhelios.LiDARCloud.LiDARCloud.reserveHitPoints) | Reserve capacity for hit points and every scalar-data column |
| [estimateHitPointMemory(hit_count)](pyhelios.LiDARCloud.LiDARCloud.estimateHitPointMemory) | Estimated resident bytes for a cloud of that size |
| [setMaxHitPoints(max_hits)](pyhelios.LiDARCloud.LiDARCloud.setMaxHitPoints) | Cap on stored hit points; 0 disables the check |
| [getMaxHitPoints()](pyhelios.LiDARCloud.LiDARCloud.getMaxHitPoints) | Current cap |
| [getDefaultMaxHitPoints()](pyhelios.LiDARCloud.LiDARCloud.getDefaultMaxHitPoints) | Default cap (100 million) |
| [estimateTriangulationMemory(point_count, triangles_held=True)](pyhelios.LiDARCloud.LiDARCloud.estimateTriangulationMemory) | Estimated peak bytes of triangulating one scan |
| [setMaxTriangulationMemory(max_bytes)](pyhelios.LiDARCloud.LiDARCloud.setMaxTriangulationMemory) | Limit on the memory a triangulation may need; 0 disables the check |
| [getMaxTriangulationMemory()](pyhelios.LiDARCloud.LiDARCloud.getMaxTriangulationMemory) | Current triangulation limit |

Triangulation needs working memory on top of the stored hit points: about 190 bytes per triangulated return for the Delaunay tessellation, and about as much again while a scan's triangles are held (a mesh retained in the cloud is added to both). Since helios-core 1.3.100, `triangulateHitPoints()` and `triangulateHitPointsStreamed()` add up what each scan will need before triangulating and raise an error naming the scan and the amounts if it exceeds `setMaxTriangulationMemory()`, leaving the previous triangulation in place, instead of exhausting the machine part-way through. The limit defaults to four fifths of the machine's physical memory; set it by hand inside a container or under any other per-process memory limit, which the default cannot see.

## Virtualized Gap-Filled Misses {#LiDARvirtualmisses}

A miss synthesized by `gapfillMisses()` through the row/column path is a pure function of its scan-grid cell, so it is stored implicitly — a per-cell occupancy bit plus a scan-wide angular model — rather than as an element of the hit array. Such points are counted by `getHitCount()` and readable through every accessor, but occupy no per-point storage. This is what makes gap-filling a fine scan grid affordable.

The virtualization is invisible except in two respects.

First, **read the cloud back through the bulk accessors**. Resolving a virtualized miss by index requires locating its scan and row and then scanning that row's occupancy bits, which is O(N<sub>phi</sub>) per call. `getHitXYZColumn()` and `getHitScanIDColumn()` walk each scan's occupancy bitset in row-major order — which is index order — so every hit costs O(1). The existing bulk readers (`getHitsXYZRGB()`, `getHitScanIDArray()`, `getHitMissArray()`, `getHitDataArray()`) already take this path; a Python loop over the per-index getters does not.

Second, `materializeMisses()` converts every virtualized miss into a stored hit point. Every observable is unchanged by this — it trades the memory saving for real storage — and it happens automatically before any operation that renumbers the hit index space (adding or deleting a hit point, writing hit data or a grid cell), so calling it explicitly is only needed to pay that cost at a chosen moment.

`gapfillMissesCount()` does the same work as `gapfillMisses()` but returns only the number of points added, skipping the position vector that gap-filling a fine grid would otherwise allocate and most callers discard.

```python
pointcloud.gapfillMissesCount()               # returns the count, not the positions
print(pointcloud.getVirtualMissCount(), "misses held implicitly")

xyz = pointcloud.getHitXYZColumn()            # one pass, O(1) per hit
scan_ids = pointcloud.getHitScanIDColumn()
```

| Method | Description |
|---|---|
| [gapfillMissesCount(scanID=None, ...)](pyhelios.LiDARCloud.LiDARCloud.gapfillMissesCount) | Gapfill and return only how many points were added |
| [getVirtualMissCount(scanID=None)](pyhelios.LiDARCloud.LiDARCloud.getVirtualMissCount) | Misses currently held in virtualized form, in every scan or in one |
| [hasVirtualMisses()](pyhelios.LiDARCloud.LiDARCloud.hasVirtualMisses) | Whether any virtualized miss exists |
| [materializeMisses()](pyhelios.LiDARCloud.LiDARCloud.materializeMisses) | Convert virtualized misses into stored hit points |
| [getHitXYZColumn()](pyhelios.LiDARCloud.LiDARCloud.getHitXYZColumn) | Every hit position in index order, in one pass |
| [getHitScanIDColumn()](pyhelios.LiDARCloud.LiDARCloud.getHitScanIDColumn) | Every hit scan ID in index order, in one pass |
| [getScanGridDirection(scanID, row, column)](pyhelios.LiDARCloud.LiDARCloud.getScanGridDirection) | Beam direction at a grid cell, from the fitted model |

\note `getScanGridDirection()` requires that `gapfillMisses()` has already run on the scan through the row/column path, since that is what fits the angular model. It raises otherwise.

### Removing Hit Data and Assigning Scan-Grid Cells {#LiDARdeletehitdata}

Imported per-hit data is sometimes wrong in a way later processing would trust: timestamps rounded more coarsely than the scanner fires cannot group returns into pulses, and a `target_index` can be rewritten on export. `deleteHitData(label)` removes one per-hit data column from every hit, leaving every other column intact. Removing `"timestamp"` or `"gapfillMisses_code"` also removes it from misses synthesized by `gapfillMisses()`; the labels those misses depend on (`"is_miss"`, `"row"`, `"column"`, `"nRaysHit"`, and `"origin_x"`/`"origin_y"`/`"origin_z"` on a moving scan) cannot be removed while any scan holds synthesized misses.

`getNominalScanGridCell(scanID, point)` returns the `(row, column)` cell of a static raster scan that a point lies in, the inverse of the raster the synthetic scanner fires, taking into account the scan's tilt and azimuth offset. The cell is not clamped, so a point outside the declared raster maps outside `[0, Ntheta) x [0, Nphi)`. Use it to give returns `row`/`column` data when their timestamps cannot identify their pulses; the cells are only as good as the declared raster. It raises for moving, spinning-multibeam and Risley-prism scans.

```python
# A static scan exported with rounded timestamps: drop them and gap-fill by direction.
pointcloud.deleteHitData("timestamp")
pointcloud.deleteHitData("target_index")   # multi-return data only
pointcloud.gapfillMisses()

row, column = pointcloud.getNominalScanGridCell(0, vec3(1.2, 3.4, 0.5))
```

| Method | Description |
|---|---|
| [deleteHitData(label)](pyhelios.LiDARCloud.LiDARCloud.deleteHitData) | Remove a per-hit data column from every hit |
| [getNominalScanGridCell(scanID, point)](pyhelios.LiDARCloud.LiDARCloud.getNominalScanGridCell) | Static-raster `(row, column)` cell a point lies in |

## Scans That Are Never Stored {#LiDARlargestreamed}

Storing a scan's returns in the cloud costs 44 bytes a return plus its data columns; 100 million returns is about 6 GB before any processing. Since helios-core 1.3.100 the steps that lead to leaf area can be run without storing a single hit point: the gap-fill and the triangulation read the scan's returns from a callback, and the inversion takes them in chunks. For the gap-fill and the inversion the memory used is then that of the voxel grid, the scan's raster (one bit per cell) and one chunk, whatever the number of returns; the triangulation still needs memory in proportion to the returns inside the grid. All three give the results of their whole-cloud counterparts: the same gap-filled misses bit for bit as a cloud that stores the scan's returns in the order they are supplied, and the same per-voxel leaf area to the last bit or two of a float.

### Streamed gap-filling {#LiDARstreamedgapfill}

\ref pyhelios.LiDARCloud.LiDARCloud.gapfillMissesStreamed "gapfillMissesStreamed()" gives a scan the misses `gapfillMisses()` would, reading the returns through a \ref pyhelios.LiDARCloud.ScanReturnSource "ScanReturnSource": the number of returns, the labels supplied for each, and a function `read(first, n)` returning `(xyz, values)` for any requested range. The function is called many times over, so the data behind it must be re-readable -- a `numpy.memmap` of a file is the natural fit, and `ScanReturnSource.from_arrays()` builds a source from such arrays.

```python
import numpy as np
from pyhelios import ScanReturnSource

xyz = np.load("scan_xyz.npy", mmap_mode="r")           # (N, 3), sorted by timestamp
timestamps = np.load("scan_time.npy", mmap_mode="r")   # (N,)
source = ScanReturnSource(len(timestamps), ["timestamp"],
                          lambda first, n: (xyz[first:first + n], timestamps[first:first + n, None]))
misses = pointcloud.gapfillMissesStreamed(scanID, source)
```

The route is chosen as for a stored scan: row/column indices where the source supplies them, otherwise timestamps, and a moving-platform scan always by its timestamps (add `origin_x`, `origin_y`, `origin_z` labels). For the timestamp route the returns must be supplied sorted by timestamp. A scan with row/column indices, or one whose timestamps lie on its declared pulse clock, is read once or twice; a real scanner's timestamped scan, whose pulse period and raster are measured from the returns, about thirty times, most passes reading only the timestamps. A source that supplies neither timestamps nor row/column indices is refused (store the scan and use `gapfillMisses()`), as is a scan that also has hit points stored. An exception raised by `read` aborts the call and is re-raised.

### Keeping a gap-fill result {#LiDARvirtualmissrecord}

The misses are held as a compact record -- which raster cells returned nothing, the fitted angular model and the pulse clock -- a few megabytes for a raster of a hundred million pulses. \ref pyhelios.LiDARCloud.LiDARCloud.getVirtualMisses "getVirtualMisses()" reads that record as a \ref pyhelios.LiDARCloud.VirtualMissData "VirtualMissData" and `setVirtualMisses()` attaches it to a scan again, in the same or another cloud, without the scan's returns, so a gap-fill need not be repeated. \ref pyhelios.LiDARCloud.LiDARCloud.getVirtualMissRange "getVirtualMissRange()" computes the positions, times, raster cells and origins of any range of a scan's misses, for display or export in blocks, and `getVirtualMissCount(scanID)` gives the count per scan.

```python
record = pointcloud.getVirtualMisses(scanID)       # a dataclass; pickle it with the scan's data
other.setVirtualMisses(scanID, record)             # same misses in another cloud
block = other.getVirtualMissRange(scanID, 0, 100_000)
print(block.xyz.shape, block.timestamp[:3], block.row[:3], block.column[:3])
```

### Chunked leaf-area inversion {#LiDARchunkedleafarea}

\ref pyhelios.LiDARCloud.LiDARCloud.beginLeafArea "beginLeafArea()" starts an inversion whose returns arrive through `addLeafAreaChunk()`, a scan at a time; `endLeafAreaScan()` closes each scan and `finishLeafArea()` writes the per-voxel results that `calculateLeafArea()` writes. Every option of the whole-cloud inversion is available: G(theta) from the triangulation (`Gtheta=None`), as one value or per voxel; a block of the grid (`ijk_min`, `ijk_max`); `min_voxel_hits` and the element width; multi-return pulses, recorded and gap-filled misses, hidden returns inferred from `target_count`, and moving-platform scans.

```python
labels = ["timestamp", "target_index", "target_count", "is_miss"]
pointcloud.beginLeafArea(min_voxel_hits=1, element_width=0.05, Gtheta=0.5)
for scanID in range(pointcloud.getScanCount()):
    for xyz, values in read_chunks(scanID):        # in time order, cut between pulses
        pointcloud.addLeafAreaChunk(scanID, xyz, labels, values)
    pointcloud.endLeafAreaScan(scanID)
pointcloud.finishLeafArea()
```

The chunk arrays follow `addHitPointsBulk()`: `(N, 3)` float64 positions and `(N, len(labels))` float64 values, `NaN` where a return lacks a value. The labels read are `timestamp`, `target_index`, `target_count`, `is_miss` and, for a moving-platform scan, `origin_x`, `origin_y`, `origin_z`. The rules a caller must keep to, each of which is checked:

- **One scan at a time, each closed once.** A scan's gap-filled misses are traced with it; a scan that holds gap-filled misses but has no returns to supply is traced by closing it alone. Every scan with gap-filled misses must be closed. A scan with no gap-filled misses that is never supplied contributes nothing, so leaving out a scan that crosses the grid biases the result exactly as leaving its hit points out of a stored cloud would.
- **Chunks in time order, cut between pulses.** When every return of a scan's first chunk carries a timestamp, returns are grouped into pulses by shared timestamp, and each later chunk must begin after every timestamp already received. Within a chunk the order is free. Recorded misses must be merged into that order, not appended after the scan.
- **Timestamps for every return of a scan, or for none.** Without timestamps every return is its own pulse and chunks may come in any order.
- **The same labels in every chunk of a scan.**
- **Nothing else changes the cloud meanwhile.** Adding, deleting or transforming hit points, gap-filling a scan or changing the grid while an inversion is in progress is an error.

An error from any of the calls cancels the inversion and leaves the grid's earlier results in place, as does `cancelLeafArea()`. The per-voxel sums cost three doubles and the path lengths of the voxel's beams (up to a 3 kB histogram) per voxel for each thread -- about 100 MB per thread for a grid of 32,000 voxels once every voxel has been crossed often. This is the memory that does not shrink with the chunk size; a block inversion sizes it to the block.

### G(theta) from a streamed triangulation {#LiDARstreamedtri}

\ref pyhelios.LiDARCloud.LiDARCloud.triangulateHitPointsStreamed "triangulateHitPointsStreamed()" gives each voxel the leaf-angle sums `triangulateHitPoints()` gives it, reading every scan from a `ScanReturnSource`, and `beginLeafArea()` with `Gtheta=None` then takes G(theta) from them. It is given one source per scan, in scan order, and triangulates every scan in the one call. A source supplies each return's position and, for multi-return data, its `target_index`, `target_count` and `timestamp`, with `is_miss` if it includes misses. The result is that of a cloud that stores every return of every scan in the order the sources supply them, bit for bit. With `scalar_field`, `threshold` and `comparator`, a return is not triangulated if "scalar (comparator) threshold" (one of `">"`, `"<"`, `"="`); a return whose value is NaN is kept, as is every return when the source does not list the label.

This step is not bounded by a chunk: a Delaunay tessellation needs all of a scan's triangulated returns at once, about 190 bytes per triangulated return (`estimateTriangulationMemory()`), so 50 million triangulated returns take 8 to 10 GB. A scan that would need more than `setMaxTriangulationMemory()` allows is refused before anything is changed. The mesh is not retained: set a sink with `setTriangulationSink()` to receive each scan's triangles. The streamed triangulation refuses a cloud that has hit points stored.

```python
# 1. G(theta): every scan read from its source
pointcloud.triangulateHitPointsStreamed([source], Lmax=0.05, max_aspect_ratio=5)
# 2. misses
pointcloud.gapfillMissesStreamed(scanID, source)   # or pointcloud.setVirtualMisses(scanID, saved_record)
# 3. leaf area, G(theta) from the triangulation
pointcloud.beginLeafArea(min_voxel_hits=1, element_width=0.05)
# ... addLeafAreaChunk() / endLeafAreaScan() for each scan ...
pointcloud.finishLeafArea()
```

| Method | Description |
|---|---|
| [gapfillMissesStreamed(scanID, source, gapfill_grid_only=False, add_flags=False)](pyhelios.LiDARCloud.LiDARCloud.gapfillMissesStreamed) | Gap-fill a scan read through a callback; returns the miss count |
| [getVirtualMisses(scanID)](pyhelios.LiDARCloud.LiDARCloud.getVirtualMisses) | A scan's gap-filled misses as a compact `VirtualMissData` record |
| [setVirtualMisses(scanID, data)](pyhelios.LiDARCloud.LiDARCloud.setVirtualMisses) | Attach a recorded set of misses to a scan |
| [getVirtualMissRange(scanID, first, count)](pyhelios.LiDARCloud.LiDARCloud.getVirtualMissRange) | Positions, times, raster cells and origins of a range of misses |
| [beginLeafArea(min_voxel_hits, element_width, Gtheta=None, ijk_min=None, ijk_max=None)](pyhelios.LiDARCloud.LiDARCloud.beginLeafArea) | Begin a chunked inversion |
| [addLeafAreaChunk(scanID, xyz, labels=None, values=None)](pyhelios.LiDARCloud.LiDARCloud.addLeafAreaChunk) | Add a chunk of a scan's returns |
| [endLeafAreaScan(scanID)](pyhelios.LiDARCloud.LiDARCloud.endLeafAreaScan) | Close a scan |
| [finishLeafArea()](pyhelios.LiDARCloud.LiDARCloud.finishLeafArea) | Invert every voxel and store the results |
| [cancelLeafArea()](pyhelios.LiDARCloud.LiDARCloud.cancelLeafArea) | Abandon the inversion in progress |
| [triangulateHitPointsStreamed(sources, Lmax, max_aspect_ratio=4.0, ...)](pyhelios.LiDARCloud.LiDARCloud.triangulateHitPointsStreamed) | Triangulate scans read through callbacks |

## Cropped Clouds and target_count {#LiDARcroppedreturns}

The equal-weighting inversion counts, per pulse, the returns inside and beyond each voxel it pierces. Those counts come from the returns *present in the cloud*, so deleting a pulse's later returns (cropping to the voxel grid, removing the ground, keeping one class of points) leaves its surviving in-voxel return as the whole beam: a pulse that was three-quarters transmitted reads as fully intercepted, and LAD comes out high.

`calculateLeafArea()` closes that gap when the surviving returns still carry the per-pulse `target_index` and `target_count` the scanner wrote. A pulse's returns are ordered by range and a beam crosses the (convex) grid in one contiguous segment, so the removed returns can be placed from the surviving indices alone:

- indices **below** the smallest surviving index were before the first surviving return -- before the grid, no effect;
- indices **above** the largest surviving index were beyond the last surviving return -- beyond the grid, counted as transmitted through every voxel the beam pierces;
- indices **between** two surviving returns cannot be placed. They are left out and reported as ambiguous.

The placement is exact when the cloud was cropped to the grid's extent. A cloud cropped *inside* the grid (a class filter, say) produces ambiguous returns, and a removed return that actually sat inside the same voxel as the last survivor is placed beyond it -- the inversion cannot tell, so check the tally. A stand-in miss (a return flagged `is_miss` sharing the pulse's timestamp, which a cropping tool may emit for the removed energy) is ignored for counting when the inference applies; its geometry still sets the beam direction.

Pulses whose returns lack either column, or whose declared count matches the returns present, are untouched. Misses grouped alone -- gap-filled or recorded -- are unaffected.

```python
pointcloud.calculateLeafArea(context, min_voxel_hits=5, element_width=0.05)
st = pointcloud.getCroppedReturnStats()
print(st["hidden_after"], "returns placed beyond the grid and counted as transmitted")
if st["hidden_ambiguous"]:
    print(st["beams_ambiguous"], "pulses had returns removed between surviving returns")
```

| Method | Description |
|---|---|
| [getCroppedReturnStats()](pyhelios.LiDARCloud.LiDARCloud.getCroppedReturnStats) | What the last inversion inferred from `target_count`: returns placed before / beyond the grid, or unplaceable |

## Exact Path Lengths {#LiDARexactpaths}

The leaf-area inversion bins per-beam voxel path lengths once a voxel accumulates many samples, which bounds memory that would otherwise grow without limit with scan size. Binning recovers the extinction coefficient far inside the solver's tolerance, so the default is appropriate for essentially all data. `setExactPathLengths(True)` keeps every sample instead — an escape hatch for unusual geometry, or for confirming that binning is not responsible for a difference between two results.

```python
pointcloud.setExactPathLengths(True)
pointcloud.calculateLeafAreaGPU()
```

| Method | Description |
|---|---|
| [setExactPathLengths(exact)](pyhelios.LiDARCloud.LiDARCloud.setExactPathLengths) | Keep every path-length sample instead of binning |
| [getExactPathLengths()](pyhelios.LiDARCloud.LiDARCloud.getExactPathLengths) | Whether samples are kept exactly |

## PyHelios API Coverage

The PyHelios `LiDARCloud` binding covers the full standard workflow — scan definition (raster, spinning multibeam, moving-platform, and physical-parameter spinning/moving-raster, with noise and tilt), scan-mode introspection (`getScanMode()`, `getScanStepsPerRev()`, `getScanRotationRate()`, `getScanRevolutions()`), analytic-waveform return-mode configuration (`setScanReturnMode()`/`setScanMaxReturns()`/`setScanSingleReturnSelection()`/`setScanPulseWidth()`/`setScanDetectionThreshold()` and the `syntheticScan(return_mode=...)` override), hit-point import/bulk-add, columnar bulk reads (`getHitDataColumn()`/`getHitDataColumnArray()`), miss handling (`gapfillMisses()`, `gapfillMissesCount()`, virtualized-miss introspection, synthetic `record_misses`), memory budgeting (`reserveHitPoints()`, `estimateHitPointMemory()`, `setMaxHitPoints()`, `setMaxTriangulationMemory()`), processing scans that are never stored (`gapfillMissesStreamed()`, `triangulateHitPointsStreamed()`, the chunked `beginLeafArea()` inversion, `getVirtualMisses()`/`setVirtualMisses()`), first-return and subset leaf-area channels (`enableLeafAreaChannels()`), one-pass columnar hit readers (`getHitXYZColumn()`, `getHitScanIDColumn()`), path-length accumulation mode (`setExactPathLengths()`), grid definition including terrain-following columns (`addGrid(column_z_offsets=...)`) and cell queries (`getCellCenter()`, `getCellSize()`, `getCellRotation()`), triangulation, leaf-area inversion with uncertainty/confidence intervals, G(theta), GPU control, and all of the file-export routines above.

The following C++ features are documented in the native LiDAR plugin but **not yet wrapped** in PyHelios. For these, use the C++ API:

- **Plant reconstruction**: `leafReconstructionAlphaMask()`, `addReconstructedTriangleGroupsToContext()`, `addLeafReconstructionToContext()`, `trunkReconstruction()`
- **Direct Visualizer integration**: `addHitsToVisualizer()`, `addGridToVisualizer()`, `addTrianglesToVisualizer()`
- **Additional I/O**: `exportPointCloudPTX()` (PTX format), `loadASCIIFile()` (direct ASCII loading without XML), `loadTreeQSM()`
- **Triangle distribution exports**: `exportTriangleInclinationDistribution()`, `exportTriangleAzimuthDistribution()`
- **Additional scan/grid queries**: `getScanRangeTheta()`, `getScanRangePhi()`, `getScanBeamExitDiameter()`, `getScanBeamDivergence()`, `getGridBoundingBox()`

## Complete Example

```python
import math
from pyhelios import Context, LiDARCloud
from pyhelios.types import vec3, vec2

with Context() as context:
    # Add model geometry to scan
    context.addPatch(center=vec3(0, 0, 0.5), size=vec2(1, 1))

    with LiDARCloud() as pointcloud:
        # Define a terrestrial raster scan (angles in radians)
        scan_id = pointcloud.addScan(
            origin=vec3(0, 0, 2),
            Ntheta=200, theta_range=(math.radians(30), math.radians(130)),
            Nphi=400, phi_range=(0.0, 2.0 * math.pi),
            exit_diameter=0.005, beam_divergence=0.003
        )

        # Add a voxel grid for leaf-area inversion
        pointcloud.addGrid(center=vec3(0, 0, 0.5), size=vec3(2, 2, 1), ndiv=[2, 2, 2])

        # Generate a synthetic multi-return scan with misses recorded
        pointcloud.syntheticScan(
            context, rays_per_pulse=100, pulse_distance_threshold=0.02,
            record_misses=True
        )
        print(f"Point cloud has {pointcloud.getHitCount()} points "
              f"(has misses: {pointcloud.hasMisses()})")

        # Generate triangle mesh
        pointcloud.triangulateHitPoints(Lmax=0.05, max_aspect_ratio=5)
        print(f"Generated {pointcloud.getTriangleCount()} triangles")

        # Leaf-area inversion
        pointcloud.calculateHitGridCell()
        pointcloud.calculateLeafArea(context)

        # Export results
        pointcloud.exportPointCloud("processed_scan.xyz")
        pointcloud.exportLeafAreas("leaf_areas.txt")
```

## References

- Bailey, B.N. and Mahaffee, W.F., 2017. Rapid measurement of the three-dimensional distribution of leaf area using terrestrial laser scanning. *Remote Sensing of Environment* 188: 154-167. [doi:10.1016/j.rse.2017.03.011](http://dx.doi.org/doi:10.1016/j.rse.2017.03.011)

- Bailey, B.N. and Mahaffee, W.F., 2017. Rapid, high-resolution measurement of leaf area and leaf orientation using terrestrial LiDAR scanning data. *Measurement Science and Technology* 28(6): 064006. [doi:10.1088/1361-6501/aa5cfd](http://dx.doi.org/doi:10.1088/1361-6501/aa5cfd)

- Bailey, B.N. and Ochoa, M.H., 2018. Semi-direct tree reconstruction using terrestrial LiDAR point cloud data. *Remote Sensing of Environment* 208: 133-144. [doi:10.1016/j.rse.2018.02.013](https://doi.org/10.1016/j.rse.2018.02.013)

- Pimont, F., Soma, M. and Dupuy, J.-L., 2018. Accounting for observational errors in the estimation of leaf area density and the related parameters from terrestrial LiDAR. *Remote Sensing of Environment* 215: 343-370. [doi:10.1016/j.rse.2018.06.024](https://doi.org/10.1016/j.rse.2018.06.024)

## See Also

- \ref pyhelios.Context.Context "Context" - 3D primitive management
- \ref pyhelios.LiDARCloud.LiDARCloud::initializeCollisionDetection "initializeCollisionDetection()" - Ray tracing for synthetic scans
- [Visualizer](@ref VisualizerDoc) - 3D visualization of point clouds
- [Complete Helios C++ LiDAR Documentation](https://baileylab.ucdavis.edu/software/helios/documentation/html/_li_d_a_r_doc.html)
