# Boundary-Layer Conductance Model Plugin Documentation {#BoundaryLayerConductanceDoc}

[TOC]

<table>
<tr><th>Dependencies</th><td>None</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import BoundaryLayerConductanceModel`</td></tr>
<tr><th>Main Class</th><td>\ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel "BoundaryLayerConductanceModel"</td></tr>
</table>

## System Requirements

<table>
  <tr>
    <th>Dependencies</th>
    <td>None</td>
  </tr>
  <tr>
    <th>Platforms</th>
    <td>Windows, Linux, macOS</td>
  </tr>
  <tr>
    <th>GPU</th>
    <td>Not required</td>
  </tr>
</table>

## Quick Start

```python
from pyhelios import Context, BoundaryLayerConductanceModel
from pyhelios.types import vec3, vec2

with Context() as context:
    # Create leaf geometry
    leaf_uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))

    # Set environmental conditions (optional - defaults used if not set)
    context.setPrimitiveDataFloat(leaf_uuid, "wind_speed", 2.0)  # m/s
    context.setPrimitiveDataFloat(leaf_uuid, "air_temperature", 298.0)  # K

    # Use boundary-layer conductance model
    with BoundaryLayerConductanceModel(context) as blc:
        # Set model for all primitives (default is Pohlhausen)
        blc.setBoundaryLayerModel("InclinedPlate")

        # Run calculation
        blc.run()

        # Get results
        gH = context.getPrimitiveData(leaf_uuid, "boundarylayer_conductance")
        print(f"Boundary-layer conductance: {gH[0]:.3f} mol air/m²-s")
```

## Known Issues {#BLCissues}

None.

## Introduction {#BLCIntro}

The boundary-layer conductance to heat describes the rate of energy transfer across the primitive boundary-layer for a given driving temperature difference. Currently, five different boundary-layer conductance models are available as part of this plug-in.

## BLConductanceModel Class Constructor {#BLCConstructor}

<table>
<tr><th>Constructors</th></tr>
<tr><td>\ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel "BoundaryLayerConductanceModel"</td></tr>
</table>

The \ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel "BoundaryLayerConductanceModel" class is initialized by passing the Helios context as an argument to the constructor.

## Input/Output Primitive Data {#BLCData}
 
### Input Primitive Data {#BLCInputData}

<table>
<tr><th>Primitive Data</th><th>Units</th><th>Data Type</th><th>Description</th><th>Available Plug-ins</th><th>Default Value</th></tr>
<tr><td>wind\_speed</td><td>m/s</td><td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly</td><td>Air wind speed just outside of primitive boundary-layer.</td><td>N/A</td><td>1 m/s</td></tr>
<tr><td>object\_length</td><td>m</td><td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly</td><td>Characteristic dimension of object formed by primitive.</td><td>N/A</td><td>Square root of primitive surface area</td></tr>
<tr><td>air\_temperature</td><td>Kelvin</td><td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly</td><td>Ambient air temperature outside of surface boundary layer.</td><td>N/A</td><td>293 K</td></tr>
<tr><td>temperature</td><td>Kelvin</td><td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly</td><td>Object surface temperature.</td><td>\ref pyhelios.EnergyBalance.EnergyBalanceModel "EnergyBalanceModel"</td><td>303 K</td></tr>
<tr><td>twosided\_flag</td><td>N/A</td><td>\htmlonly<span style="font-family: Courier, monospace; color: green;">uint</span>\endhtmlonly</td><td>Whether energy is transferred across one or both primitive faces: 0 = one-sided, 1 = two-sided.</td><td>N/A</td><td>1 (two-sided)</td></tr>
</table>

### Default Output Primitive Data {#BLOutputData}

<table>
<tr><th>Primitive Data</th><th>Units</th><th>Data Type</th><th>Description</th></tr>
<tr><td>boundarylayer\_conductance</td><td>mol air/m<sup>2</sup>-s</td><td>\htmlonly<span style="font-family: Courier, monospace; color: green;">float</span>\endhtmlonly</td><td>Primitive boundary-layer conductance calculated by this plug-in.</td></tr>
</table>

## Using the Boundary Layer Conductance Model Plug-in {#BLUse}

### Input Variables {#BLPrimData}

Inputs to the model are set by creating primitive variable data in the usual way. If a variable needed for a model input has not been create in the Context, the default value is assumed.

### Boundary-layer Conductance Models {#BLCModels}

There are five different built-in models for the boundary-layer conductance. The boundary-layer conductance model is set using the \ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel::setBoundaryLayerModel "setBoundaryLayerModel()" function, which takes as arguments the UUID(s) of primitives for which the model is to be set, and a string referencing the chosen model. Possible models are summarized in the table below and described in further detail below. If the \ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel::setBoundaryLayerModel "setBoundaryLayerModel()" is called for some UUIDs but not others, the plug-in will assume the default model (Pohlhausen) for any primitives for which no model was explicitly set.

It is also important to note that, by default, the length scale used to calculate the boundary-layer conductance is taken to be the square root of the primitive surface area. If the size of the object is different from the size of the primitive, then it is important to manually set the length scale to be the size of the object, as this is the relevant scale for boundary-layer development. This is usually necesary when using the boundary-layer conductance model for a sphere, for example.

The five available models are described in detail below:

<table>
<tr><th>Model</th><th>string argument</th></tr>
<tr><td>1. Pohlhausen Equation (default)</td><td>"Pohlhausen"</td></tr>
<tr><td>2. Inclined Plate</td><td>"InclinedPlate"</td></tr>
<tr><td>3. Laminar Sphere</td><td>"Sphere"</td></tr>
<tr><td>4. Ground Surface</td><td>"Ground"</td></tr>
<tr><td>5. Inclined Elliptical Leaf, Mixed Free-Forced Convection, Per Face</td><td>"Graefe"</td></tr>
</table>

#### 1. The Pohlhausen Equation (Laminar Flat Plate, Forced Convection) {#BLC1}

 The Pohlhausen equation is a classical similarity solution describing the boundary-layer conductance to heat for a flat plate parallel with the flow direction that is infinitely wide in the spanwise direction, and has finite length of \f$L\f$ in the streamwise direction. This model also assumes that the plate/primitive boundary-layer is laminar, and that convection is entirely forced (i.e., momentum forces dominate buoyancy forces). The boundary-layer conductance is calculated as

 \f$g_H = 0.135 n_s\sqrt{\frac{U}{L}}\f$,

 where \f$U\f$ is the wind speed just outside of the primitive boundary-layer, and \f$L\f$ is the characteristic length/dimension in the streamwise direction of the object that the primitive belongs to. For a leaf consisting of a single primitive, \f$L\f$ could be assumed to be the length of the primitive. If the primitive belongs to a Tile Compound Object, the plug-in will automatically use the dimension of the entire tile object and not that of a single patch/tile. Note that \f$g_H\f$ describes transfer from both sides of the plate/primitive, but transfer from each side of the plate/primitive is asymmetric because of buoyancy forces. \f$n_s\f$ is the number of primitive faces, which is determined by the value of primitive data "twosided_flag" (twosided\_flag=0 is single-sided and \f$n_s=1\f$, twosided\_flag=1 is two-sided and \f$n_s=2\f$).

#### 2. Laminar Inclined Plate, Mixed Free-Forced Convection {#BLC2}

 <a href="https://doi.org/10.1115/1.3247020">Chen et al. (1986)</a> provide a correlation for the boundary-layer conductance of a flat plate that is inclined with respect to the mean ambient flow direction. The correlation assumes that the plate is infinite in the spanwise direction, and has length \f$L\f$ in the other direction.

 The boundary-layer conductance for a plate inclined at \f$\theta_L\leq 75^\circ\f$ is given by

 \f$g_H(\theta_L)=\frac{\rho_a \nu}{Pr\,D_L}2F_1Re^{1/2}\left\{1\pm\left[\frac{2F_2\left(Gr\,\mathrm{cos}\,\theta_L/Re^2\right)^{1/4}}{3F_1}\right]^3\right\}^{1/3},\f$

and for \f$\theta_L>75^\circ\f$ as

\f$g_H(\theta_L)=\frac{\rho_a \nu}{Pr\,D_L}2F_1Re^{1/2}\left\{1\pm\left[\frac{F_3\left(Gr/Re^{5/2}\right)^{1/5}Gr^{C(\theta_L)}}{6\left[0.2+C(\theta_L)\right]F_1}\right]^3\right\}^{1/3},\f$

where \f$\rho_a\f$, \f$\nu\f$, and \f$Pr\f$ are respectively the molar density, kinematic viscosity, and Prandtl number of air, \f$L\f$ is the effective leaf dimension (<a href="https://doi.org/10.1115/1.3597463">Parkhurst 1968</a>), \f$Re\f$ is the Reynolds number based on \f$L\f$ and the local free-stream air velocity, and \f$Gr\f$ is the Grashof number which is defined here as

\f$Gr=\frac{g\beta\left(T_L-T_a\right)D_L^3}{\nu^2},\f$

where \f$g\f$ is the acceleration due to gravity, and \f$\beta\f$ is the volumetric thermal expansion coefficient which we approximate as the inverse of absolute ambient air temperature \f$1/T_a\f$ with \f$T_a\f$ in units of Kelvin. The plus and minus signs corresponds to buoyancy assisting flow and opposing flow cases, respectively. In the present model, the mean wind vector is always orthogonal to the gravity vector (transverse flow), and thus we always take the positive or buoyancy assisting flow case. The constants in the correlations are defined as

\f$F_1=0.399Pr^{1/3}\left[1+\left(0.0468/Pr\right)^{2/3}\right]^{-1/4},\f$

\f$F_2=0.75Pr^{1/2}\left[2.5\left(1+2Pr^{1/2}+2Pr\right)\right]^{-1/4},\f$

\f$F_3=Pr^{1/2}\left[0.25+1.6Pr^{1/2}\right]^{-1}\left(Pr/5\right)^{0.2+C(\theta_L)},\f$

\f$C(\theta_L)=0.070\left(\mathrm{cos}\,\theta_L\right)^{1/2}.\f$

Chen et al. (1986) mention that the equation for \f$\theta_L\leq 75^\circ\f$ is valid for \f$10^3\leq Re \leq 10^5\f$, and the equation for \f$\theta_L>75^\circ\f$ is valid for \f$10^3\leq GrPr \leq 10^9\f$.  We expect leaf Reynolds numbers somewhere between \f$5\times 10^3\f$ and \f$5\times 10^4\f$. Average \f$Gr Pr\f$ values are usually on the order of \f$10^6\f$. When \f$T_L \approx T_a\f$, it is possible for \f$Gr Pr\f$ to drop below \f$10^3\f$, however in these cases the net radiation is usually nearly zero and convective heat fluxes are low anyway.

#### 3. Laminar flow around a sphere {#BLC3}

 Following Eq. 4 of Smart and Sinclair (1976), forced convection heat transfer in laminar flow around a sphere is given by a Nusselt-Reynolds correlation

 \f$g_H = \frac{k_a/c_p}{L}\left(2 + 0.6\,\sqrt{Re}\;Pr^{1/3}\right)\f$,

 where \f$L\f$ is the sphere diameter, \f$Re = UL/\nu\f$ is the Reynolds number, \f$U\f$ is the wind speed outside of the sphere boundary-layer, \f$Pr = 0.7\f$ is the Prandtl number of air, \f$\nu = 1.568\times10^{-5}\f$ m\f$^2\f$/s is the kinematic viscosity of air, \f$k_a = 0.024\f$ W/m-K is the thermal conductivity of air, and \f$c_p = 29.25\f$ J/mol-K is the molar heat capacity of air.

#### 4. Flow over bare ground {#BLC4}

 <a href="https://doi.org/10.1016/S0168-1923(99)00005-2">Kustas and Norman (1999)</a> suggest a simple relationship for the convective heat conductance over flat, bare ground:

 \f$g_H = 0.166+0.5U,\f$

 where \f$U\f$ is the wind speed at a height above the soil surface where the effect of the soil surface roughness is minimal; typically 0.05 to 0.2 m.

#### 5. Inclined Elliptical Leaf, Mixed Free-Forced Convection, Per Face {#BLC5}

 This model is a C++ port of the general model of the <a href="https://github.com/Code4Plants/Leaf-Boundary-Layer">leaf-boundary-layer</a> package by Jan Graefe (Leibniz Institute of Vegetable and Ornamental Crops, v1.1.0, LGPL-2.1-or-later). Its free-convection core is the model of <a href="https://doi.org/10.1016/j.agrformet.2022.108884">Graefe, Grosch and Bitterlich (2022)</a> for inclined elliptical leaves, and the forced and mixed convection, laminar-turbulent transition, angle-of-attack and scalar-conductance extensions are those of the package. As its author requests, please cite both the paper and the package (Graefe, J., 2026, leaf-conductance: boundary-layer conductance of leaves under free, forced and mixed convection, version 1.1.0) when using this model. It gives the conductances of the upper and lower faces of a flat elliptical leaf of length \f$L\f$ and width \f$W\f$ (\f$L\geq W\f$) separately, for heat, water vapor and CO2. The upper face is the one facing up, which is the front face if the primitive normal points up.

 <b>Free convection.</b> The flux-proportional Nusselt numbers (m<sup>-1</sup>) of the upper (U) and lower (L) face of a leaf warmer than the air are (Eq. 3 of Graefe et al. 2022)

 \f$Nu_{i,U}=p_3L_i^{-1/4}\sin^{p_4}\theta\,Ra^{1/4},\quad Nu_{i,L}=p_3L_i^{-1/4}\sin^{1/4}\theta\,Ra^{1/4},\quad Nu_{h,U}=p_5L_h^{-1/4}\cos^{1/4}\theta\,Ra^{1/4},\quad Nu_{h,L}=p_6L_h^{-0.4}\cos^{0.2}\theta\,Ra^{0.2},\f$

 \f$Nu_c=5.3\sin(0.0338\,L/W+0.607)/\sqrt{S},\qquad Nu_F=\left\{\left[Nu_i^{p_1}+Nu_h^{p_1}\right]^{p_2/p_1}+Nu_c^{p_2}\right\}^{1/p_2},\f$

 where \f$\theta\f$ is the angle of the leaf normal from vertical, \f$S=\pi LW/4\f$ is the leaf area, \f$L_h=S/P\f$ is the characteristic length of a horizontal leaf with the perimeter \f$P\f$ implied by the dissection index of the ellipse, \f$L_i\f$ is the characteristic length of an inclined leaf, from the mean chord length along the direction of steepest ascent, \f$Ra=g|\Delta T|Pr/(T_a\nu^2)\f$ is a Rayleigh number without length scale, and \f$p_1\ldots p_6\f$ = 6, 1.42, 0.513, 0.4, 0.202, 0.492. For a leaf cooler than the air the upper and lower faces exchange expressions. Note that for a nearly horizontal leaf the fitted parameters give the stably stratified face (the lower face of a warm leaf) a larger conductance than the unstable face, unlike the classical correlations for large heated plates. The conduction limit \f$Nu_c\f$ makes small leaves exchange heat even in still air. On the unstable face, a turbulent free-convection contribution \f$0.14Ra^{1/3}\f$ is blended in as \f$(Nu_F^6+Nu_{turb}^6)^{1/6}\f$, which matters only for leaves of decimeter size and large temperature differences.

 <b>Forced convection.</b> The forced convection of each face is the flat-plate average Nusselt number of <a href="https://doi.org/10.1115/1.4046795">Lienhard (2020)</a>, laminar \f$0.664Re^{1/2}Pr^{1/3}\f$ up to a transition onset \f$Re_l=3.63\times 10^5\,TI^{-1.25}\f$ (bounded to \f$[2\times10^3, 5\times10^5]\f$, with the turbulence intensity \f$TI\f$ in %), then transitional and turbulent. The Reynolds number is based on the streamline length: the horizontal wind is projected onto the leaf plane, and the length of the leaf along that direction is weighted as in Eq. 4 of Graefe et al. (2022). If the wind direction is not given, or the wind is normal to the leaf, the orientation-averaged chord length is used. A finite-plate enhancement (1.161) and factors for the windward face, \f$1+0.226\sin\beta\f$, and the leeward face, \f$w(1+0.574\sin 2\beta)+0.833(1-w)\f$ with \f$w=\exp[-(\beta/31.2^\circ)^2]\f$, account for the angle of attack \f$\beta\f$ of the wind on the leaf; these were fitted by the package author to 815 thin-plate and leaf measurements.

 <b>Mixed convection and scalars.</b> Free and forced convection are combined on each face as \f$Nu=(Nu_{F,free}^3+Nu_{F,forced}^3)^{1/3}\f$, and the conductance to heat is \f$\kappa Nu\f$ with the thermal diffusivity \f$\kappa\f$ of air at the film temperature, converted to mol/m<sup>2</sup>-s with the molar density of air. The conductances to water vapor and CO2 are \f$g_s=g_H(D_s/\kappa)^k\f$, where \f$D_s\f$ is the molecular diffusivity and the exponent \f$k\f$ is weighted between the transport regimes (1 for conduction, 0.75 for laminar and 2/3 for turbulent free convection, 2/3 for laminar and 0.4 for turbulent forced convection).

 <b>Leaf shape.</b> The length, width and long axis of the leaf are those of an equivalent ellipse of the primitive's parent object, which is taken to be the whole leaf: the ellipse has the aspect ratio of the object's principal second moments of area and the object's area. The same ellipse is available for any set of primitives from \ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel::getLeafEllipse "getLeafEllipse()", for example to give a primitive that stands in for many leaves their dimensions. For a primitive without a parent object the primitive itself is used. The primitive data "leaf_length" and "leaf_width" override the size. The inclination and the angle of attack are those of the primitive's own normal, and the long axis is projected onto the primitive's plane. A primitive whose plane contains no part of the leaf's long axis, as can occur for strongly folded or rolled leaves, is an error, as are voxels.

```python
from pyhelios import Context, BoundaryLayerConductanceModel
from pyhelios.types import *

with Context() as context:
    leaf_object = context.addTileObject(center=vec3(0, 0, 1), size=vec2(0.1, 0.04),
                                        rotation=SphericalCoord(1, 0, 0), subdiv=int2(4, 4))
    leaf = context.getObjectPrimitiveUUIDs(leaf_object)

    with BoundaryLayerConductanceModel(context) as blc:
        blc.setBoundaryLayerModel("Graefe")
        ellipse = blc.getLeafEllipse(leaf)   # LeafEllipse(length, width, long_axis)
        blc.run()
```

### Setting the Boundary-layer Conductance Model To Be Used {#BLCSet}

```python
from pyhelios import Context, BoundaryLayerConductanceModel

# Declare the Context and add two primitives
with Context() as context:
    UUID0 = context.addPatch()
    UUID1 = context.addPatch()

    # Initialize the boundary-layer conductance Model
    with BoundaryLayerConductanceModel(context) as boundarylayerconductance:
        # This changes the boundary-layer conductance model for all (both) primitives
        boundarylayerconductance.setBoundaryLayerModel("InclinedPlate")

        # This changes the boundary-layer conductance model for the second primitive (while the first will keep the model set above)
        boundarylayerconductance.setBoundaryLayerModel("Ground", uuids=[UUID1])
```

### Running the Model {#BLCRun}

The model can be run to calculate the boundary-layer conductance for all primitives or a sub-set of primitives using the appropriate run function below.

<table>
<caption>Functions to perform boundary-layer conductance model calculations.</caption>
<tr><th>Model Run Function</th><th>Description</th></tr>
<tr><td>\ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel::run "run()"</td><td>Run model calculations for all primitives in the Context.</td></tr>
<tr><td>\ref pyhelios.BoundaryLayerConductance.BoundaryLayerConductanceModel::run "run(uuids)"</td><td>Run model calculations for a select set of primitives in the Context, which are specified by a list of their UUIDs.</td></tr>
</table>
