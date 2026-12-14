# Energy Balance Model Plugin Documentation {#EnergyBalanceDoc}

![EnergyBalance](images/EnergyBalance.jpg)

[TOC]

<table>
<tr><th>Dependencies</th><td>None (CUDA optional for GPU acceleration)</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import EnergyBalanceModel`</td></tr>
<tr><th>Main Class</th><td>\ref pyhelios.EnergyBalance.EnergyBalanceModel "EnergyBalanceModel"</td></tr>
</table>

## System Requirements

<table>
  <tr>
    <th>Dependencies</th>
    <td>None required (OpenMP recommended for parallel CPU execution)</td>
  </tr>
  <tr>
    <th>Platforms</th>
    <td>Windows, Linux, macOS</td>
  </tr>
  <tr>
    <th>GPU</th>
    <td>Optional - NVIDIA CUDA-capable GPU for GPU acceleration</td>
  </tr>
  <tr>
    <th>Execution Modes</th>
    <td>Three-tier: GPU (CUDA) → OpenMP (parallel CPU) → Serial CPU fallback</td>
  </tr>
</table>

**Note:** CUDA is **optional**. The plugin automatically selects the best available execution mode: GPU acceleration with CUDA if available, parallel CPU with OpenMP if available, or serial CPU as fallback. OpenMP is recommended for most workloads on systems without CUDA.

## Quick Start

```python
from pyhelios import Context, EnergyBalanceModel
from pyhelios.types import vec3, vec2

with Context() as context:
    # Create minimal geometry
    uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(1, 1))

    # Optional: air_temperature defaults to 300 K if not set
    context.setPrimitiveDataFloat(uuid, "air_temperature", 300.0)  # Kelvin

    # REQUIRED: radiation_flux_<band> must exist for every band added below.
    # Normally these are produced by running RadiationModel; they are set
    # directly here so this example is self-contained.
    context.setPrimitiveDataFloat(uuid, "radiation_flux_PAR", 200.0)  # W/m^2
    context.setPrimitiveDataFloat(uuid, "radiation_flux_NIR", 200.0)  # W/m^2
    context.setPrimitiveDataFloat(uuid, "radiation_flux_LW", 400.0)   # W/m^2

    # Use energy balance plugin
    with EnergyBalanceModel(context) as energybalance:
        # Add radiation bands
        energybalance.addRadiationBand("PAR")
        energybalance.addRadiationBand("NIR")
        energybalance.addRadiationBand("LW")

        # Run steady-state model
        energybalance.run()

        # Get results
        temperature = context.getPrimitiveData(uuid, "temperature")
        print(f"Surface temperature: {temperature:.2f} K")
```

## Dependencies {#EBDepends}

<table>
 <tr>
  <th>Installation Method</th>
  <th>Dependency</th>
  <td>\image html apple-logo.png</td>
  <td>\image html unix-logo.png</td>
  <td>\image html windows-logo.png</td>
 </tr>
 <tr>
  <td rowspan="2">**Runtime**<br>(pip install)</td>
  <td>NVIDIA GPU</td>
  <td colspan="3">Optional - Enables GPU acceleration if available</td>
 </tr>
 <tr>
  <td>CUDA Runtime</td>
  <td colspan="3">Optional - Version 9.0+ for GPU acceleration<br>If not available, uses OpenMP CPU mode or serial fallback</td>
 </tr>
 <tr>
  <td>**Runtime**<br>(recommended)</td>
  <td>OpenMP</td>
  <td colspan="3">Recommended - Enables parallel CPU execution<br>Typically included with GCC/Clang compilers</td>
 </tr>
 <tr style="border-top: 3px double #888">
  <td>**Build from Source**<br>(optional)</td>
  <td>CUDA Toolkit</td>
  <td colspan="3">Optional - Version 9.0+ with nvcc compiler for GPU support<br><a href="https://developer.nvidia.com/cuda-downloads">Download CUDA Toolkit</a></td>
 </tr>
</table>

**Execution Mode Selection:**
The plugin automatically selects the best available execution mode at runtime:
1. **GPU mode (CUDA)** - Fastest, requires NVIDIA GPU and CUDA
2. **Parallel CPU mode (OpenMP)** - Recommended for systems without GPU, uses multi-core parallelization
3. **Serial CPU mode** - Fallback if neither GPU nor OpenMP available

**For GPU acceleration setup**, see the comprehensive \ref CUDASetup "CUDA Setup Guide", which covers:
- Choosing the correct CUDA toolkit version: \ref ChoosingCUDA
- Platform-specific installation steps (Windows, Linux)
- GPU timeout settings for Windows: \ref PCGPUTimeout
- Troubleshooting common issues


## Known Issues {#EBissues}

None.

## Introduction {#EBIntro}

 This model plugin calculates a local energy balance for every primitive, and ultimately predicts sensible, latent, and longwave fluxes as well as surface temperature. The energy balance equation is solved using one of three execution modes:

 1. **GPU acceleration (CUDA)** - Parallel execution on NVIDIA GPU for maximum performance
 2. **OpenMP parallel CPU** - Multi-core CPU parallelization (recommended for systems without GPU)
 3. **Serial CPU** - Single-threaded fallback if neither GPU nor OpenMP available

 The execution mode is automatically selected based on available hardware and compiled libraries. GPU acceleration can be explicitly controlled using \ref pyhelios.EnergyBalance.EnergyBalanceModel::enableGPUAcceleration "enableGPUAcceleration()" and \ref pyhelios.EnergyBalance.EnergyBalanceModel::disableGPUAcceleration "disableGPUAcceleration()".

 The model is solving the steady-state budget between absorbed radiation, emitted radiation, sensible heat exchange, and latent heat exchange, which is written as

 \f[ R-n_s\varepsilon\sigma T_s^4 = c_p g_H \left( T_s-T_a \right) + \lambda g_M \left(\frac{e_s(T_s)f_s-e_s(T_a)h}{p_{atm}}\right)+C_p\frac{dT_s}{dt}+Q_{other}\f]

 Variables in this equation are listed in this table:

 <table>
 <tr><th>Variable (units)</th><th>Description</th></tr>
 <tr><td>\f$R\f$ (W/m<sup>2</sup>)</td><td>Absorbed all-wave radiation flux (shortwave+longwave).</td></tr>
 <tr><td>\f$T_s\f$ (K)</td><td>Primitive surface temperature.
 <tr><td>\f$T_a\f$ (K)</td><td>Air temperature just outside primitive boundary-layer.</td></tr>
 <tr><td>\f$g_H\f$ (mol air/m<sup>2</sup>-s)</td><td>Conductance to heat from primitive surface to outside of boundary-layer.</td></tr>
 <tr><td>\f$g_S\f$ (mol air/m<sup>2</sup>-s)</td><td>Conductance to moisture between sub-surface air spaces to surface (e.g., for leaves this is stomatal conductance).</td></tr>
 <tr><td>\f$g_M\f$ (mol air/m<sup>2</sup>-s)</td><td>Conductance to moisture from primitive surface to outside of boundary-layer.</td></tr>
 <tr><td>\f$e_s(T)\f$ (Pa)</td><td>Saturation vapor pressure at temperature T. Calculated from Tetens equation (see <a href="https://en.wikipedia.org/wiki/Tetens_equation">en.wikipedia.org/wiki/Tetens_equation</a>)</td></tr>
 <tr><td>\f$f_s\f$</td><td>Relative humidity of air at primitive surface.</td></tr>
 <tr><td>\f$h\f$</td><td>Relative humidity of air outside of boundary-layer.</td></tr>
 <tr><td>\f$p_{atm}\f$ (Pa)</td><td>Atmospheric pressure.</td></tr>
 <tr><td>\f$C_p\f$ (J/m<sup>2</sup>/<sup>o</sup>C)</td><td>Heat capacity of object.</td></tr>
 <tr><td>\f$Q_{other}\f$ (W/m<sup>2</sup>)</td><td>Any surface fluxes other than radiation, convection, latent, or storage.</td></tr>
 <tr><td>\f$\varepsilon\f$</td><td>Surface emissivity for thermal radiation (see below).</td></tr>
 <tr><td>\f$n_s\f$</td><td>Number of primitive faces with heat transfer, set by the primitive "twosided_flag": \f$n_s=1\f$ for a single-sided primitive (twosided_flag=0, e.g., the ground), and \f$n_s=2\f$ for a two-sided primitive (twosided_flag=1, e.g., leaves).</td></tr>
 </table>

 The emitted radiation is the same as the emission computed by the \ref pyhelios.RadiationModel.RadiationModel "RadiationModel" in the bands added to the energy balance model, so that the energy a surface emits matches what other surfaces and the sky exchange with it. In the usual case, emission is enabled for a single longwave band without wavelength bounds, which emits \f$\varepsilon\sigma T_s^4\f$, and \f$\varepsilon\f$ is the "emissivity_[band]" of that band. The thermal spectrum may instead be divided among several emitting bands with wavelength bounds, for example to represent an emissivity that varies with wavelength. Each such band emits only its share of the blackbody spectrum, \f$F_b(T)\f$, so the emissivity is the sum over the emitting bands

 \f[ \varepsilon = \sum_b \varepsilon_b F_b(T_s), \f]

 with \f$F_b=1\f$ for a band without wavelength bounds. If the scattering depth of an emitting band is 0, the \ref pyhelios.RadiationModel.RadiationModel "RadiationModel" treats surfaces as black in that band and emits \f$\sigma T^4\f$ regardless of the emissivity, so \f$\varepsilon_b=1\f$ is used for it here as well. The blackbody fractions are evaluated at the initial surface temperature, at which the \ref pyhelios.RadiationModel.RadiationModel "RadiationModel" computed the emission. The emitting bands must account for the blackbody spectrum once: `run()` raises an error if bounded emitting bands overlap, if \f$\sum_b F_b\f$ is less than 0.95 or greater than 1.01, or if more than one band without wavelength bounds emits (or one emits alongside a bounded thermal band). A thermal camera band such as 8-14 \f$\mu\f$m therefore cannot be the only longwave band of the energy balance, and should not be added to the energy balance model alongside a broadband longwave band.

 Constants are given by:

 <table>
 <tr><th>Constant (units) <th>Value <th>Description</th>
 <tr><td>\f$c_p\f$ (J/mol/K) <td>29.25 <td>Heat capacity of air.
 <tr><td>\f$\lambda\f$ (J/mol) <td>44,000 <td> Latent heat of vaporization of air.
 </table>

## Class Constructor {#EBConstructor}

<table>
<tr><th>Constructors</th></tr>
<tr><td>\ref pyhelios.EnergyBalance.EnergyBalanceModel "EnergyBalanceModel"</td></tr>
</table>

The \ref pyhelios.EnergyBalance.EnergyBalanceModel "EnergyBalanceModel" class is initialized by passing the Helios context as an argument to the constructor. 

## Primitive Data {#EBData}

### Input Primitive Data {#EBInputData}

 <table>
 <tr><th>Primitive Data <th>Units <th>Data Type <th>Description <th>Available Plug-ins <th>Default Value
 <tr><td>radiation\_flux\_[*] <td>W/m<sup>2</sup> <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Net absorbed radiation flux for band [*] (e.g., radiation_flux_PAR). <td>Can be computed by \ref pyhelios.RadiationModel.RadiationModel "RadiationModel" plug-in. <td>N/A (must add at least one band)
 <tr><td>emissivity\_[*] <td>unitless <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Surface emissivity for band [*], used for the emitted thermal radiation term. The emissivity of each band for which emission is enabled in the \ref pyhelios.RadiationModel.RadiationModel "RadiationModel" is weighted by the share of the blackbody spectrum that band emits (see \ref EBIntro). When no emission information is available (radiation fluxes set manually without running the \ref pyhelios.RadiationModel.RadiationModel "RadiationModel"), the first band that defines an emissivity is used. It may also be set once on the primitive's named material (\ref pyhelios.Context.Context.setMaterialData "Context.setMaterialData()"), whose value takes precedence over primitive data, as in the \ref pyhelios.RadiationModel.RadiationModel "RadiationModel" (helios-core 1.3.101+; see "Setting radiative properties on a material" in the radiation plug-in documentation). <td>Can be set by \ref pyhelios.RadiationModel.RadiationModel "RadiationModel" plug-in. <td>1.0
 <tr><td>wind\_speed <td>m/s <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Air wind speed just outside of primitive boundary-layer. <td>N/A <td>1 m/s
 <tr><td>object\_length <td>m <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Characteristic dimension of object formed by primitive. <td>N/A <td>Square root of primitive surface area
 <tr><td>boundarylayer\_conductance<td>mol air/m<sup>2</sup>-s <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Leaf boundary-layer conductance to heat, summed over both faces of a two-sided primitive. <td>\ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel "BoundaryLayerConductanceModel" plug-in <td>Try calculating from model \f$0.135\sqrt{\frac{U}{L}}\f$
 <tr><td>air\_temperature <td>Kelvin <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Ambient air temperature outside of surface boundary layer. <td>N/A <td>300 K
 <tr><td>moisture\_conductance <td>mol air/m<sup>2</sup>-s <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Conductance to moisture between sub-surface air spaces and surface (e.g., for leaves this is stomatal conductance). <td>Can be computed by \ref pyhelios.StomatalConductance.StomatalConductanceModel "StomatalConductanceModel" plug-in. <td>0
 <tr><td>surface\_humidity <td>unitless <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Relative humidity of air immediately above surface evaporating site. <td>N/A <td>1.0 (saturated)
 <tr><td>air\_humidity <td>unitless <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Ambient air relative humidity outside of surface boundary layer. <td>N/A <td>0.5
 <tr><td>air\_pressure <td>Pascals <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Atmospheric pressure. <td>N/A <td>101,000 Pa
 <tr><td>heat\_capacity <td> J/m<sup>2</sup>/<sup>o</sup>C <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Heat capacity of object. <td>N/A <td>0
 <tr><td>other\_surface\_flux <td>W/m<sup>2</sup> <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Other surface energy fluxes. <td>N/A <td>0
 <tr><td>twosided\_flag <td>N/A <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">uint</span>\endhtmlonly <td>Flag indicating the number of primitive faces with heat transfer (twosided\_flag = 0 for one-sided heat transfer; twosided\_flag = 1 for two-sided heat transfer). Can also be set via the material system using Context::setMaterialTwosidedFlag(). When a user-assigned material exists, the material's twosided\_flag takes precedence over primitive data. <td>N/A <td>1 </tr>
 <tr><td>stomatal\_sidedness <td>\f$\zeta\f$ <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Ratio of stomatal density on the upper leaf surface to the sum of the stomatal density on upper and lower leaf surfaces. Note: if "twosided_flag" is equal to 0, stomatal\_sidedness will be automatically set to 0.<td>N/A <td>0  </tr>
 </table>

### Default Output Primitive Data {#EBOutputData}
 
 <table>
 <tr><th>Primitive Data <th>Units <th>Data Type <th>Description
 <tr><td>temperature <td>Kelvin <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Primitive surface temperature.
 <tr><td>sensible\_flux <td>W/m<sup>2</sup> <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Sensible heat flux.
 <tr><td>latent\_flux <td>W/m<sup>2</sup> <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Latent heat flux.
 </table>

### Optional Output Primitive Data {#EBOptionalOutputData}
 
 <table>
 <tr><th>Primitive Data <th>Units <th>Data Type <th>Description
 <tr><td>boundarylayer\_conductance\_out <td>mol air/m<sup>2</sup>-s <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Primitive boundary-layer conductance calculated by this plug-in.
 <tr><td>vapor\_pressure\_deficit <td>mol/mol <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Surface vapor pressure deficit.
 <tr><td>storage\_flux <td>W/m<sup>2</sup> <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Storage heat flux.
 <tr><td>net\_radiation\_flux <td>W/m<sup>2</sup> <td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly <td>Primitive net radiation flux (absorption minus emission).
 </table>

## Using the Energy Balance Model Plug-in {#EBUse}

### Input Variables {#EBPrimData}

 Inputs to the model are set by creating primitive variable data in the usual way. If a variable needed for a model input has not been create in the Context, the default value is assumed.

### Input Radiative Bands {#EBRad}

In order for the model to calculate the absorbed all-wave radiation flux, it needs to know the names of all radiation bands that were added to the radiation model. This is done using the function \ref pyhelios.EnergyBalance.EnergyBalanceModel::addRadiationBand "addRadiationBand()". In the following example, assume we have three radiative wavebands "PAR", "NIR", and "LW".

```python
# Initialize the Model
with EnergyBalanceModel(context) as energybalance:
    energybalance.addRadiationBand("PAR")
    energybalance.addRadiationBand("NIR")
    energybalance.addRadiationBand("LW")
```

### Boundary-layer Conductance Model {#EBblc}

The primitive boundary-layer conductance can either be set using the \ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel "BoundaryLayerConductanceModel" plug-in, or using the default model which is the Polhausen equation. Note also that custom conductance values can also be provided by setting the value of primitive data labeled 'boundarylayer_conductance', which overrides the computed model value.

 It is also important to note that, by default, the length scale used to calculate the boundary-layer conductance is taken to be the square root of the primitive surface area. If the size of the object is different from the size of the primitive, then it is important to manually set the length scale to be the size of the object, as this is the relevant scale for boundary-layer development.

 The default boundary-layer conductance is calculated as

 \f$g_H = 0.135 n_s\sqrt{\frac{U}{L}}\f$,

 where \f$U\f$ is the wind speed just outside of the primitive boundary-layer, and \f$L\f$ is the characteristic length/dimension of the object that the primitive belongs to. For a leaf consisting of a single primitive, \f$L\f$ could be assumed to be the length of the primitive. \f$n_s\f$ is the number of primitive faces, which is determined by the value of primitive data "twosided_flag" (twosided\_flag=0 is single-sided and \f$n_s=1\f$, twosided\_flag=1 is two-sided and \f$n_s=2\f$).

### Canopy Airspace Model {#EBcanopyairspace}

By default the air temperature and humidity surrounding each leaf are held at whatever the
'air_temperature' and 'air_humidity' primitive data say, so the canopy cannot influence the air
that drives its own transpiration. \ref pyhelios.EnergyBalance.EnergyBalanceModel::enableCanopyAirspaceModel "enableCanopyAirspaceModel()"
resolves the within-canopy air temperature \f$T_{ac}\f$ and vapor pressure \f$e_{ac}\f$ from a
vertically layered resistance network instead. The canopy airspace is divided into vertical layers
of equal leaf area index, each exchanging sensible heat and water vapor with the leaves it
contains, with its neighboring layers, and -- for the bottom and top layers -- with the soil
surface and the above-canopy reference air.

Unlike \ref pyhelios.EnergyBalance.EnergyBalanceModel::enableAirEnergyBalance "enableAirEnergyBalance()",
which evolves a prognostic atmospheric boundary layer and thereby assumes a horizontally infinite
canopy, this model imposes the measured above-canopy air state as a fixed boundary condition. It is
therefore appropriate for canopies of limited extent subject to advection, such as an orchard
block. **The two models determine the same air state and may not both be enabled.** Because the
canopy airspace model solves for a steady state, it also cannot be combined with the form of
`run()` that takes a timestep.

The above-canopy boundary condition is read from global data 'air_temperature_reference',
'air_humidity_reference' and 'wind_speed_reference' when present, and otherwise falls back to the
model's default values.

| Method | Effect |
|---|---|
| `enableCanopyAirspaceModel(canopy_UUIDs, canopy_height_m, reference_height_m, leaf_area_index, num_layers=1, ground_UUIDs=None)` | Enable the model. `reference_height_m` must exceed `canopy_height_m`; `num_layers=1` gives a single within-canopy node |
| `disableCanopyAirspaceModel()` | Return to a single surface energy balance pass using the current 'air_temperature' and 'air_humidity' |
| `setCanopyAirspaceConvergence(tolerance_K=0.01, max_iterations=50)` | Temperature tolerance (K) and iteration cap of the coupled solution |
| `setCanopyAirspaceGroundHeight(ground_height_m)` | Height of the ground from which all canopy heights are measured (see below) |
| `enableCanopyAirspaceStabilityCorrection()` | Correct turbulent transport above and at the top of the canopy for atmospheric stability (the default) |
| `disableCanopyAirspaceStabilityCorrection()` | Assume neutral stability throughout |

Running the model sets primitive data 'air_temperature', 'air_humidity' and 'wind_speed' on the
canopy and ground primitives, and reports global data 'canopy_air_temperature', 'canopy_air_humidity', their
per-layer counterparts, 'aerodynamic_resistance', 'canopy_airspace_iterations', 'friction_velocity'
(friction velocity above the canopy, m/s) and 'canopy_stability_parameter' (the Monin-Obukhov
stability parameter \f$\zeta=(z_H-d)/L\f$ at the reference height; negative is unstable, positive is
stable, and zero is neutral -- always zero when the stability correction is disabled). It also adds
'boundarylayer_conductance_out' to the optional outputs, which the airspace solution requires.

The aerodynamic resistance above the canopy follows Perrier (1975), which holds for neutral
stability. When the canopy is warmer than the air above it, buoyancy enhances turbulent mixing
(unstable conditions), and when it is cooler, as on a clear night, buoyancy suppresses it (stable
conditions). By default the model corrects for this using Monin-Obukhov similarity theory, so that

\f[ u_* = \frac{\kappa u}{\ln\left[\frac{z_m-d}{z_{oM}}\right] - \psi_m\left(\frac{z_m-d}{L}\right) + \psi_m\left(\frac{z_{oM}}{L}\right)}, \qquad r_a = \frac{\ln\left[\frac{z_H-d}{h_c-d}\right] - \psi_h\left(\frac{z_H-d}{L}\right) + \psi_h\left(\frac{h_c-d}{L}\right)}{\kappa u_*}, \f]

which reduces to the neutral expression when \f$L\rightarrow\infty\f$. The integrated stability
functions \f$\psi_m\f$ and \f$\psi_h\f$ are those of Paulson (1970) with the Businger-Dyer
coefficients for unstable conditions and of Beljaars and Holtslag (1991) for stable conditions. The
Obukhov length is

\f[ L = -\frac{u_*^3\,T}{\kappa g\,\Delta T_v/r_a}, \f]

where \f$T\f$ is the reference air temperature and \f$\Delta T_v\f$ is the virtual temperature of the
uppermost canopy airspace layer minus that of the reference air. The eddy diffusivity at the canopy
top used for the within-canopy layer conductances is likewise corrected,
\f$K(h_c)=\kappa u_*(h_c-d)/\phi_h\left(\frac{h_c-d}{L}\right)\f$, so that it is continuous with the
resistance above the canopy. The correction is turned off with
\ref pyhelios.EnergyBalance.EnergyBalanceModel::disableCanopyAirspaceStabilityCorrection "disableCanopyAirspaceStabilityCorrection()",
in which case neutral stability is assumed throughout, and back on with
\ref pyhelios.EnergyBalance.EnergyBalanceModel::enableCanopyAirspaceStabilityCorrection "enableCanopyAirspaceStabilityCorrection()".

> **Note:** Before helios-core 1.3.93 the canopy airspace model always assumed neutral stability, so
> daytime canopy air temperatures came out warmer, and nighttime ones closer to the reference air,
> than they do now.

The ground primitive set may be empty, in which case there is no exchange with the soil surface.
Otherwise the soil enters the lowest layer in the same way as a leaf, using the conductances and
surface temperatures of the ground primitives as computed by their own surface energy balance, so
the heat and water vapor released by the soil are exactly what the airspace receives. Soil fluxes
are averaged over the area of the ground primitives, which are taken to represent the soil surface
beneath the whole canopy footprint, so ground geometry extending beyond the canopy does not scale
the soil contribution. Soil evaporation is governed by the 'moisture_conductance' (zero by default,
i.e., a dry soil) and 'surface_humidity' primitive data of the ground primitives. Leaves act as
water vapor sources at their 'surface_humidity' (1 by default, i.e., a saturated substomatal
airspace) times the saturation vapor pressure at the leaf temperature.

Unless primitive data 'boundarylayer_conductance' is set for a ground primitive, its boundary-layer
conductance is the bare-soil relation of Kustas and Norman (1999),
\f$g_{bl}=41.56\,(0.004+0.012U_s)\f$ mol/m\f$^2\f$-s, evaluated at the wind speed at the soil surface
\f$U_s\f$, rather than the flat-plate relation used for other primitives. This is the same relation
as the "Ground" model of the boundary-layer conductance plug-in. A conductance set by the user or by
that plug-in is used unchanged.

Each canopy primitive exchanges with the airspace in proportion to its one-sided leaf area, which is
its surface area unless it carries the primitive data 'represented_leaf_area' (m², float). This lets
one primitive stand in for many leaves, as the sunlit and shaded proxy leaves of the
\ref pyhelios.SimpleCanopy.SimpleCanopyModel "SimpleCanopyModel" do: each proxy then exchanges with
the airspace as the leaf area it represents rather than as its own small surface area. Either every
canopy primitive or none must carry the label; mixing the two is an error, as is a negative value or
a total of zero. The label is read on every call to `run()`, so it may change between calls.

All heights are measured from the ground: the canopy height and reference height given to
`enableCanopyAirspaceModel()`, and the primitive heights in the wind profile and the layer
boundaries. The ground height is the area-weighted mean height of the ground primitives. Without
ground primitives it is taken as the height of the lowest canopy primitive, which is the ground only
when the foliage reaches it; for a tree canopy, or for primitives that represent leaves rather than
resolve them, set it with
\ref pyhelios.EnergyBalance.EnergyBalanceModel::setCanopyAirspaceGroundHeight "setCanopyAirspaceGroundHeight()".
The value takes precedence over the ground primitives and persists until `disableCanopyAirspaceModel()`.
Representative primitives do not describe the vertical distribution of the leaves, so a single layer
should be used with them.

> **Note:** Before helios-core 1.3.100 the within-canopy wind speed and layer heights were measured
> from the lowest canopy primitive while the canopy height was measured from the ground, so a canopy
> whose lowest leaves are above the ground, such as a tree canopy, under-predicted boundary-layer
> conductance.

Every primitive given to `enableCanopyAirspaceModel()`, canopy and ground alike, must also be
included in the primitives passed to `run()`. The within-canopy wind speeds are written during
`run()`, so if boundary-layer conductances are instead supplied by the
\ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel "BoundaryLayerConductanceModel"
run before the energy balance, it reads the 'wind_speed' left by the previous call to `run()` (or its
default value on the first call), and its conductances lag a change in the reference wind speed by
one call.

```python
from pyhelios import Context, EnergyBalanceModel
from pyhelios.types import vec3, vec2

with Context() as context:
    leaves = [context.addPatch(center=vec3(0, 0, 0.5 + 0.2 * i), size=vec2(0.3, 0.3))
              for i in range(10)]
    ground = [context.addPatch(center=vec3(0, 0, 0), size=vec2(4, 4))]

    # Above-canopy boundary condition
    context.setGlobalDataFloat("air_temperature_reference", 300.0)
    context.setGlobalDataFloat("air_humidity_reference", 0.5)
    context.setGlobalDataFloat("wind_speed_reference", 2.0)

    with EnergyBalanceModel(context) as energy_balance:
        energy_balance.addRadiationBand("SW")
        energy_balance.enableCanopyAirspaceModel(
            canopy_UUIDs=leaves, canopy_height_m=2.5, reference_height_m=5.0,
            leaf_area_index=2.0, num_layers=5, ground_UUIDs=ground)
        energy_balance.setCanopyAirspaceConvergence(tolerance_K=0.01, max_iterations=50)
        energy_balance.run()

        T_ac = context.getGlobalDataFloat("canopy_air_temperature")
```

### Moisture Conductance {#EBgm}

 For surfaces that are not completely dry or completely saturated with water, availability of water at the surface determines the rate of moisture transfer from the surface. This is represented by the surface moisture conductance \f$g_S\f$, and corresponds to the conductance between the sub-surface air spaces and the surface.

  For a dry surface, \f$g_S=0\f$ and thus there is no moisture transfer at the surface. For a surface that is saturated with water (e.g., a lake, puddle), \f$g_S\rightarrow\infty\f$ as the supply of water at the surface is theoretically infinite.

  For surfaces such as leaves and the soil in which surface moisture is present but limited, \f$g_S\f$ will have some intermediate value typically on the order of 0.1 mol air/m<sup>2</sup>-s.

  The "moisture_conductance" primitive data must be finite and zero or more: `run()` raises an `EnergyBalanceModelError` naming the primitive for a negative or non-finite value (helios-core 1.3.97+). A negative conductance was previously used as given and reversed the surface's transpiration.

  For leaves, \f$g_S\f$ corresponds to the conductance to water vapor between the intercellular (sub-stomatal) air spaces and the surface of the leaf, which we call the stomatal conductance. When stomata are closed, \f$g_S\rightarrow 0\f$, as water transfer is restricted by the stomata.

  For the soil surface, the physical interpretation of \f$g_S\f$ is slightly less intuitive, and corresponds to the rate at which water vapor can diffuse from just below the soil to the surface. This is impacted by the soil texture, and the "tortuosity" of the path water vapor must take through the soil, among other factors.

   Once the water vapor has diffused to the surface, the rate of transfer is then determined by the surface boundary-layer conductance. The sub-surface conductance and boundary-layer conductance act in serial, and can be combined to yield an overall moisture conductance between the sub-surface air spaces and the outside of the boundary layer according to

   \f$g_M = \dfrac{1.08g_H}{n_s}g_S\left[\dfrac{\zeta}{1.08g_H/n_s+g_S\zeta}+\dfrac{(1-\zeta)}{1.08g_H/n_s+g_S(1-\zeta)}\right]\f$,

   where \f$g_H\f$ is the boundary-layer conductance to heat summed over all \f$n_s\f$ faces of the primitive, and \f$1.08g_H/n_s\f$ gives the boundary-layer conductance to moisture of a single face considering the differences in diffusivity between water vapor and heat. Moisture leaving a face crosses only that face's boundary layer, so the stomatal conductance on each face acts in series with the boundary-layer conductance of that face alone.

   \f$\zeta=\dfrac{D_{upper}}{D_{lower}+D_{upper}}\f$

   is the stomatal sidedness, which is the ratio of the stomatal density of the upper leaf surface to the sum of the upper and lower leaf surface densities, which is set by the primitive data value "stomatal_sidedness". For leaves, \f$\zeta=0\f$ corresponds to hypostomatous leaves (stomata on one side), and \f$\zeta=0.5\f$ to amphistomatous leaves (stomata equally on both sides). It is important to note that if \f$n_s=1\f$, then the value of \f$\zeta\f$ will be overridden and set to 0.

### Running the Steady-State Model {#EBRun}

The model is run assuming steady-state conditions (heat storage term is zero) using the \ref pyhelios.EnergyBalance.EnergyBalanceModel::run "run()" function, which will run the model for all primitives in the Context if no argument is given, or will run the model for a subset of primitives if a list of UUIDs is given as the argument. Each UUID may appear only once in that list; a repeated UUID raises an error naming the primitive, as does a UUID that does not exist.

<table>
<caption>Functions to run the steady-state energy balance model.</caption>
<tr><th>Model Run Function</th><th>Description</th></tr>
<tr><td>\ref pyhelios.EnergyBalance.EnergyBalanceModel::run "run()"</td><td>Run the model for all primitives in the Context.</td></tr>
<tr><td>\ref pyhelios.EnergyBalance.EnergyBalanceModel::run "run(uuids)"</td><td>Run the model for a select set of primitives in the Context, which are specified by a list of their UUIDs.</td></tr>
</table>

<p> <br><br> </p>

```python
from pyhelios import Context, EnergyBalanceModel
from pyhelios.types import vec3, vec2

# Initialize the Context
with Context() as context:
    # Add Patch primitive
    center = vec3(0, 0, 1)
    size = vec2(1, 1)
    UUID = context.addPatch(center, size)

    with EnergyBalanceModel(context) as energybalance:
        energybalance.addRadiationBand("PAR")
        energybalance.addRadiationBand("NIR")
        energybalance.addRadiationBand("LW")

        energybalance.run()
```

#### Unsteady model with heat storage {#EBRunUS}

 Additional functions are available to run the unsteady energy balance model with heat storage. If the timestep argument "dt" is passed with value greater than 0, and the heat capacity \f$C_p\f$ is greater than 0, the unsteady energy balance equation will be applied with the heat storage term included. The following equation is then solved for the surface temperature at time \f$t+\Delta t\f$

 \f[ R-n_s\varepsilon\sigma T_s(t+\Delta t)^4 - c_p g_H \left( T_s(t+\Delta t)-T_a \right) - \lambda g_M \left(\frac{e_s(T_s(t+\Delta t))f_s-e_s(T_a)h}{p_{atm}}\right)-Q_{other} - C_p\dfrac{T_s(t+\Delta t) - T_s(t)}{\Delta t} = 0.\f]

 The timestep should be chosen such that it is significantly smaller than the characteristic time constant of heat storage.

 Functions for running the unsteady energy balance model are listed below.

<table>
<caption>Functions to run the unsteady energy balance model.</caption>
<tr><th>Model Run Function</th><th>Description</th></tr>
<tr><td>\ref pyhelios.EnergyBalance.EnergyBalanceModel::run "run(dt)"</td><td>Run the model for all primitives in the Context and advance in time by dt seconds.</td></tr>
<tr><td>\ref pyhelios.EnergyBalance.EnergyBalanceModel::run "run(uuids, dt)"</td><td>Run the model for a select set of primitives in the Context, which are specified by a list of their UUIDs, and advance in time by dt seconds.</td></tr>
</table>

 Note that you can run the steady-state model for some primitives but run the unsteady model for others simply by changing the value of the heat capacity primitive data. This is illustrated in the code example below.

<p> <br><br> </p>

```python
from pyhelios import Context, EnergyBalanceModel
from pyhelios.types import vec3, vec2

# Initialize the Context
with Context() as context:
    # Add one Patch primitive
    center = vec3(0, 0, 1)
    size = vec2(1, 1)
    UUID1 = context.addPatch(center, size)

    # Add a second Patch primitive
    center = vec3(2, 0, 1)
    UUID2 = context.addPatch(center, size)

    # Set the heat capacity of the first patch so that the unsteady energy balance model will be run
    Cp = 10000  # J/m^2-oC
    context.setPrimitiveDataFloat(UUID1, "heat_capacity", Cp)

    with EnergyBalanceModel(context) as energybalance:
        energybalance.addRadiationBand("PAR")
        energybalance.addRadiationBand("NIR")
        energybalance.addRadiationBand("LW")

        dt = 180
        energybalance.run(dt)
```
