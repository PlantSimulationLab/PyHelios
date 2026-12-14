# Leaf Optics Plugin Documentation {#LeafOpticsDoc}

[TOC]

<table>
<tr><th>Dependencies</th><td>None</td></tr>
<tr><th>Python Import</th><td>`from pyhelios import LeafOptics`</td></tr>
<tr><th>Main Class</th><td>\ref pyhelios.LeafOptics.LeafOptics "LeafOptics"</td></tr>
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
from pyhelios import Context, LeafOptics
from pyhelios.types import vec3, vec2

with Context() as context:
    # Create leaf geometry
    uuid = context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))

    # Use LeafOptics plugin
    with LeafOptics(context) as leafoptics:
        # Get properties from species library
        props = leafoptics.getPropertiesFromLibrary("sunflower")

        # Compute spectra and assign to geometry
        leafoptics.run([uuid], props, "sunflower")

        # Retrieve computed spectra
        wavelengths, reflectance, transmittance = leafoptics.getLeafSpectra(props)
        print(f"Spectral range: {wavelengths[0]}-{wavelengths[-1]} nm ({len(wavelengths)} points)")
```

## Introduction {#LOIntro}

This plug-in computes leaf spectral reflectance and transmittance using the
PROSPECT family of models.  The implementation follows the <a href="https://doi.org/10.1016/j.rse.2017.08.004">PROSPECT--PRO</a>
formulation with eight absorbing constituents and a structural parameter
\f$N\f$ that represents the number of elementary layers in the leaf.  Output
spectra cover the range 400--2500&nbsp;nm in 1&nbsp;nm steps.

For each wavelength \f$\lambda\f$ the absorption coefficient of a single layer
is calculated as
\f[ k(\lambda)=\frac{C_{ab}a_{ab}(\lambda)+C_{ar}a_{ar}(\lambda)+C_{an}a_{an}(\lambda)+C_{br}a_{br}(\lambda)
+C_{w}a_{w}(\lambda)+C_{m}a_{m}(\lambda)+C_{p}a_{p}(\lambda)+C_{c}a_{c}(\lambda)}{N}, \f]
where the \f$C\f$ variables are the constituent masses per area and the
\f$a(\lambda)\f$ terms are the specific absorption coefficients loaded from the
internal spectral library.  Fresnel equations are used to compute surface
reflectance and a radiative transfer solution gives the total leaf
reflectance and transmittance.

## LeafOptics Class Constructor {#LOConstructor}

<table>
<tr><th>Constructors</th></tr>
<tr><td>\ref pyhelios.LeafOptics.LeafOptics "LeafOptics"</td></tr>
</table>

The constructor simply stores a pointer to the Helios context and loads the
spectral library data required by the model.

## LeafOpticsProperties Structure {#LOProps}

The \ref pyhelios.LeafOptics.LeafOpticsProperties "LeafOpticsProperties" structure stores the biochemical inputs to the
model.

<table>
 <tr><th>Member</th><th>Units</th><th>Description</th><th>Default Value</th></tr>
 <tr><td>numberlayers</td><td>unitless</td><td>Leaf structure parameter \f$N\f$</td><td>1.5</td></tr>
 <tr><td>brownpigments</td><td>unitless</td><td>Mass of brown pigments</td><td>0</td></tr>
 <tr><td>chlorophyllcontent</td><td>\f$\mu\f$g&nbsp;cm\f$^{-2}\f$</td><td>Total chlorophyll</td><td>30</td></tr>
 <tr><td>carotenoidcontent</td><td>\f$\mu\f$g&nbsp;cm\f$^{-2}\f$</td><td>Total carotenoids</td><td>7</td></tr>
 <tr><td>anthocyancontent</td><td>\f$\mu\f$g&nbsp;cm\f$^{-2}\f$</td><td>Anthocyanins</td><td>1</td></tr>
 <tr><td>watermass</td><td>g&nbsp;cm\f$^{-2}\f$</td><td>Equivalent water thickness</td><td>0.015</td></tr>
 <tr><td>drymass</td><td>g&nbsp;cm\f$^{-2}\f$</td><td>Dry matter mass (PROSPECT-D mode), i.e. the leaf mass per area. Typical leaves hold 0.003-0.01 g/cm\f$^2\f$; the leaves of the ANGERS and LOPEX datasets, to which PROSPECT was calibrated, average about 0.005.</td><td>0.006</td></tr>
 <tr><td>protein</td><td>g&nbsp;cm\f$^{-2}\f$</td><td>Protein mass</td><td>0</td></tr>
 <tr><td>carbonconstituents</td><td>g&nbsp;cm\f$^{-2}\f$</td><td>Cellulose and other carbon compounds</td><td>0</td></tr>
 <tr><td>V2Z</td><td>unitless, [0,1]</td><td>Violaxanthin↔zeaxanthin de-epoxidation state. Used by the radiation plugin's solar-induced fluorescence (SIF) pipeline; ignored by PROSPECT.</td><td>0</td></tr>
 <tr><td>fqe</td><td>unitless</td><td>Intrinsic fluorescence quantum-efficiency scalar applied on top of the per-leaf Phi_F at SIF emission time. Ignored by PROSPECT.</td><td>1</td></tr>
</table>

> **SIF parameters (helios-core v1.3.72+):** `V2Z` and `fqe` are inert for the pure
> reflectance/transmittance calculation. They are written to `fluspect_biochem_<label>`
> global data on every `run()` so the radiation plugin's SIF camera can look them up
> per primitive when building Fluspect-B emission kernels.

### Input Validation {#LOValidation}

As of helios-core 1.3.80, the model validates its inputs before computing a spectrum and raises \ref pyhelios.LeafOptics.LeafOpticsError "LeafOpticsError" for values that are physically meaningless:

<table>
 <tr><th>Parameter</th><th>Requirement</th><th>Reason</th></tr>
 <tr><td>numberlayers</td><td>\f$N \ge 1\f$</td><td>\f$N\f$ counts the elementary layers making up the leaf. \f$N < 1\f$ makes the Stokes exponent \f$N-1\f$ negative, which inverts the layer stack, and \f$N = 0\f$ divides by zero when computing the per-layer absorption coefficient. Use \f$N = 1\f$ for a single compact layer.</td></tr>
 <tr><td>All constituent contents</td><td>\f$\ge 0\f$</td><td>Constituent contents are masses (or concentrations) per unit leaf area. A negative value would contribute negative absorption. Set a constituent to zero to disable it.</td></tr>
</table>

The constituent contents subject to the non-negativity check are `chlorophyllcontent`, `carotenoidcontent`, `anthocyancontent`, `brownpigments`, `watermass`, `drymass`, `protein`, and `carbonconstituents`.

Validation applies to every entry point that computes a spectrum, including \ref pyhelios.LeafOptics.LeafOptics::getLeafSpectra "getLeafSpectra()" and \ref pyhelios.LeafOptics.LeafOptics::run "run()".

Note that the SIF fields `V2Z` and `fqe` are **not** validated, since they are inert for the PROSPECT reflectance/transmittance calculation.

#### Leaves With No Dry Matter {#LOModeNoDryMatter}

If `drymass`, `protein`, and `carbonconstituents` are all zero, the leaf has no dry matter at all. This is **not** an error — the model still runs and returns a spectrum — but it is almost always a mistake, so a warning is printed unless messages have been disabled with \ref pyhelios.LeafOptics.LeafOptics::disableMessages "disableMessages()". Set at least one dry-matter parameter to a non-zero value to suppress it.

Note that a leaf with no dry matter *and* no water and no pigments is perfectly non-absorbing at every wavelength. This is handled correctly (the elementary-layer transmittance is 1, so the leaf reflects and transmits all incident radiation with no absorption), but such a leaf is not physically meaningful.

## Integration with the Radiation SIF Pipeline {#LOSIFIntegration}

The radiation plugin includes a Fluspect-B / van der Tol pipeline for simulating solar-induced chlorophyll fluorescence (SIF) — see [SIF camera](plugin_radiation.md#sif-camera) in the radiation docs. LeafOptics is the canonical way to author the per-leaf biochemistry that pipeline needs.

### What LeafOptics Writes for SIF {#LOSIFData}

Every `run(uuids, props, label)` call emits one extra global-data entry and one extra primitive-data label, in addition to the reflectance and transmittance outputs:

| Output | Type | Description |
|---|---|---|
| Global data `fluspect_biochem_<label>` | list of 11 floats | Fluspect-B biochemistry vector in fixed field order: `[Cab, Cca, Cw, Cdm, Cs, Cant, Cp, Cbc, N, V2Z, fqe]`. |
| Primitive data `fluspect_spectrum` | `string` | Stamped on every UUID — value is `"fluspect_biochem_<label>"`. The radiation plugin reads this per primitive to identify fluorescing leaves; primitives without it are silently treated as non-fluorescing (stems, soil, etc.). `runOnMaterial()` sets it once as material data instead, which the radiation plugin reads ahead of primitive data ([Spectra on a Material](#LORunOnMaterial)). |

The biochemistry vector is keyed by label, so leaves sharing a spectrum label share a single Fluspect-B kernel in the radiation plugin's per-label kernel cache. This is automatic — no extra API to enable. A cached kernel is recomputed whenever the biochemistry stored under its label changes (for example when `run()` is called again with the same label and new properties), and SIF follows leaves that are moved to a different label.

### Field Mapping (LeafOpticsProperties → Fluspect-B) {#LOSIFFields}

| `LeafOpticsProperties` Member | Fluspect-B Field | Notes |
|---|---|---|
| `chlorophyllcontent` | C<sub>ab</sub> | Drives the dominant red-edge absorption that emits at 685 nm. |
| `carotenoidcontent` | C<sub>ca</sub> | Combined with V2Z controls absorption in the 400–550 nm excitation range. |
| `watermass` | C<sub>w</sub> | Equivalent water thickness (cm). |
| `drymass` | C<sub>dm</sub> | PROSPECT-D dry matter (g/cm²). Set to 0 in PROSPECT-PRO mode. |
| `brownpigments` | C<sub>s</sub> | Senescence/brown-pigment content. |
| `anthocyancontent` | C<sub>ant</sub> | |
| `protein` | C<sub>p</sub> | PROSPECT-PRO only. |
| `carbonconstituents` | C<sub>bc</sub> | PROSPECT-PRO only. |
| `numberlayers` | N | Mesophyll layer parameter. |
| `V2Z` | V2Z | SIF-only field; ignored by PROSPECT. |
| `fqe` | f<sub>qe</sub> | SIF-only field; ignored by PROSPECT. |

### Minimal SIF Wiring Example {#LOSIFExample}

```python
from pyhelios import Context, LeafOptics
from pyhelios.LeafOptics import LeafOpticsProperties
from pyhelios.types import vec3, vec2

with Context() as context:
    leaf_uuids = [context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))]
    with LeafOptics(context) as leafoptics:
        props = LeafOpticsProperties()
        props.chlorophyllcontent = 40.0   # Cab, ug/cm^2
        props.carotenoidcontent  = 10.0   # Cca, ug/cm^2
        props.numberlayers       = 1.5
        props.watermass          = 0.009  # cm
        props.drymass            = 0.012  # g/cm^2
        props.V2Z                = 0.0    # dark-adapted; SIF-only
        props.fqe                = 1.0    # no calibration scalar; SIF-only
        leafoptics.run(leaf_uuids, props, "myleaf")

# Now the radiation plugin's SIF pipeline can find every leaf in leaf_uuids via the
# "fluspect_spectrum" primitive data and look up its biochemistry from the
# "fluspect_biochem_myleaf" global data — no further wiring required.
```

> **Note:** the reverse path `getPropertiesFromSpectrum()` does not currently populate `V2Z` or `fqe` as primitive data — those fields are SIF-only and are read by the radiation plugin directly from the `fluspect_biochem_*` global-data vector.

## Using the LeafOptics Plug-in {#LOUse}

The model can be run to produce global spectra and, optionally, assign those
spectra and optical properties to a set of primitives.

```python
from pyhelios import Context, LeafOptics
from pyhelios.LeafOptics import LeafOpticsProperties
from pyhelios.types import vec3, vec2

with Context() as context:
    with LeafOptics(context) as leafoptics:
        # Set custom properties
        props = LeafOpticsProperties()
        props.chlorophyllcontent = 40.0
        props.watermass = 0.02

        # Create leaf geometry
        leafIDs = [context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))]

        # Run the model
        leafoptics.run(leafIDs, props, "example")
```

This command creates global data labeled
"leaf_reflectivity_example" and "leaf_transmissivity_example" containing the
computed spectra.  The spectra labels are also stored as primitive data for the
specified UUIDs together with the biochemical property values.

### Spectra on a Material {#LORunOnMaterial}

For a large canopy, the spectra can instead be assigned once to a named material that the leaves
share, with \ref pyhelios.LeafOptics.LeafOptics.runOnMaterial "runOnMaterial()" (helios-core
1.3.101+). The labels are then stored as the material data `"reflectivity_spectrum"`,
`"transmissivity_spectrum"` and `"fluspect_spectrum"`, which the radiation model reads for every
primitive of the material, instead of once per primitive (see "Setting radiative properties on a
material" in the [radiation plug-in documentation](plugin_radiation.md)). Automatic materials
(labels beginning with `"__auto_"`, and the default material; check with
\ref pyhelios.Context.Context.isMaterialAutomatic "Context.isMaterialAutomatic()") are refused,
since every primitive of the same color or texture shares them; a `"__copy_"` material, a
primitive's own copy of a named material, is accepted. Spectral textures from class maps and the
optional output primitive data are per primitive, so they still need
\ref pyhelios.LeafOptics.LeafOptics.run "run()" with the leaves' UUIDs.

```python
context.addMaterial("bean_leaf")
context.assignMaterialToPrimitive(leafIDs, "bean_leaf")
leafoptics.runOnMaterial("bean_leaf", props, "example")
```

A material value takes precedence over primitive data with the same label, so
\ref pyhelios.LeafOptics.LeafOptics.run "run()" prints a warning when it sets spectra on
primitives whose material already has them; change the material's spectra with `runOnMaterial()`
instead, or clear them with `Context.clearMaterialData()`.

## Using the Built-in Species Library {#LOLibrary}

The LeafOptics class includes a built-in species library that provides pre-configured optical properties for common plant species. This simplifies model usage by eliminating the need to manually specify biochemical parameters.

### Basic Usage {#LOLibraryBasic}

Use the \ref pyhelios.LeafOptics.LeafOptics::getPropertiesFromLibrary "getPropertiesFromLibrary()" method to return a \ref pyhelios.LeafOptics.LeafOpticsProperties "LeafOpticsProperties" structure with species-specific values:

```python
from pyhelios import Context, LeafOptics
from pyhelios.types import vec3, vec2

with Context() as context:
    with LeafOptics(context) as leafoptics:
        # Get properties from library
        props = leafoptics.getPropertiesFromLibrary("default")

        # Create leaf geometry
        leafIDs = [context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))]

        # Run the model
        leafoptics.run(leafIDs, props, "example")
```

The method returns a \ref pyhelios.LeafOptics.LeafOpticsProperties "LeafOpticsProperties" structure with the nine PROSPECT biochemistry parameters populated (numberlayers, chlorophyllcontent, carotenoidcontent, anthocyancontent, brownpigments, watermass, drymass, protein, carbonconstituents). The optional Fluspect-B SIF fields (`V2Z`, `fqe`) keep their dataclass defaults (0.0 and 1.0); set them on the returned object if you intend to use the radiation plugin's SIF camera.

### Available Species {#LOLibrarySpecies}

The library contains PROSPECT-D parameters fitted to measured leaf spectra by robust optimization. Most species are fitted to LOPEX93 spectral library samples; `"common_bean"` and `"cowpea"` are fitted to spectra from the GEMINI field experiments. All species use PROSPECT-D mode (drymass > 0, protein = 0, carbonconstituents = 0).

<table>
 <tr><th>Species Label</th><th>Scientific Name</th><th>N</th><th>Cab<br>(µg/cm²)</th><th>Car<br>(µg/cm²)</th><th>Ant<br>(µg/cm²)</th><th>Cbrown</th><th>Cw<br>(g/cm²)</th><th>Cm<br>(g/cm²)</th><th>R²</th><th>Source</th></tr>
 <tr><td>"default"</td><td>-</td><td>1.50</td><td>30.0</td><td>7.00</td><td>1.00</td><td>0.000</td><td>0.0150</td><td>0.0060</td><td>-</td><td>Helios defaults (the defaults of `LeafOpticsProperties`)</td></tr>
 <tr><td>"garden_lettuce"</td><td><i>Lactuca sativa</i> L.</td><td>2.01</td><td>30.3</td><td>6.99</td><td>1.36</td><td>0.107</td><td>0.0282</td><td>0.0053</td><td>0.993</td><td>LOPEX93 sample 0021</td></tr>
 <tr><td>"alfalfa"</td><td><i>Medicago sativa</i> L.</td><td>2.01</td><td>43.6</td><td>10.3</td><td>1.34</td><td>0.000</td><td>0.0190</td><td>0.0047</td><td>0.994</td><td>LOPEX93 sample 0036</td></tr>
 <tr><td>"corn"</td><td><i>Zea mays</i> L.</td><td>1.59</td><td>22.9</td><td>3.97</td><td>0.00</td><td>0.727</td><td>0.0150</td><td>0.0044</td><td>0.975</td><td>LOPEX93 sample 0041</td></tr>
 <tr><td>"sunflower"</td><td><i>Helianthus annuus</i> L.</td><td>1.76</td><td>54.1</td><td>12.9</td><td>1.75</td><td>0.011</td><td>0.0186</td><td>0.0064</td><td>0.995</td><td>LOPEX93 sample 0081</td></tr>
 <tr><td>"english_walnut"</td><td><i>Juglans regia</i> L.</td><td>1.56</td><td>55.9</td><td>12.5</td><td>1.74</td><td>0.000</td><td>0.0128</td><td>0.0058</td><td>0.994</td><td>LOPEX93 sample 0091</td></tr>
 <tr><td>"rice"</td><td><i>Oryza sativa</i> L.</td><td>1.67</td><td>37.2</td><td>10.0</td><td>0.00</td><td>0.028</td><td>0.0101</td><td>0.0048</td><td>0.998</td><td>LOPEX93 sample 0106</td></tr>
 <tr><td>"soybean"</td><td><i>Glycine max</i> L.</td><td>1.54</td><td>46.4</td><td>12.1</td><td>0.65</td><td>0.000</td><td>0.0101</td><td>0.0029</td><td>0.997</td><td>LOPEX93 sample 0116</td></tr>
 <tr><td>"wine_grape"</td><td><i>Vitis vinifera</i> L.</td><td>1.43</td><td>50.9</td><td>12.5</td><td>1.44</td><td>0.080</td><td>0.0109</td><td>0.0060</td><td>0.997</td><td>LOPEX93 sample 0276</td></tr>
 <tr><td>"tomato"</td><td><i>Lycopersicum esculentum</i></td><td>1.40</td><td>48.3</td><td>11.6</td><td>1.45</td><td>0.000</td><td>0.0156</td><td>0.0026</td><td>0.997</td><td>LOPEX93 sample 0316</td></tr>
 <tr><td>"common_bean"</td><td><i>Phaseolus vulgaris</i> L.</td><td>1.44</td><td>42.4</td><td>15.6</td><td>0.84</td><td>0.000</td><td>0.0150</td><td>0.0020</td><td>-</td><td>GEMINI field experiments, day 35</td></tr>
 <tr><td>"cowpea"</td><td><i>Vigna unguiculata</i> L.</td><td>1.23</td><td>61.5</td><td>25.6</td><td>2.52</td><td>0.000</td><td>0.0221</td><td>0.0011</td><td>-</td><td>GEMINI field experiments, day 48</td></tr>
</table>

**Notes:**
- Species names are case-insensitive (e.g., "corn" and "CORN" are equivalent).
- R² values computed as 1 - (RMSE² / variance), indicating goodness-of-fit to measured spectra. A dash indicates that the reference spectra are not distributed with Helios, so the value is not reported.
- All parameters were fitted without affine calibration using visible-robust optimization.
- LOPEX93 dataset: Hosgood B. et al. (1994), Leaf Optical Properties Experiment 93 (LOPEX93), EUR 16095 EN.

### Error Handling {#LOLibraryError}

A species name that is not in the library (e.g., a misspelled one) raises `LeafOpticsError`, whose message lists the species the library holds (since helios-core 1.3.96; previously the default leaf was returned with a warning). The lookup is case-insensitive. Use `"default"` for the default leaf.

### Extending the Species Library {#LOLibraryExtend}

To add new species to the library, edit the species library data in the Helios C++ source code at `plugins/leafoptics/src/LeafOptics.cpp`. The library supports both PROSPECT-D mode (using drymass) and PROSPECT-PRO mode (using protein and carbonconstituents). Contact the PyHelios developers to request new species additions.

## Retrieving PROSPECT Parameters from Spectra {#LORetrieve}

The LeafOptics class maintains an internal mapping between spectrum labels and the PROSPECT parameters used to generate them. This allows users to retrieve the original model parameters from primitives that have been assigned LeafOptics-generated spectra.

### Basic Usage {#LORetrieveBasic}

The \ref pyhelios.LeafOptics.LeafOptics::getPropertiesFromSpectrum "getPropertiesFromSpectrum()" method reads each primitive's "reflectivity_spectrum" as the radiation model does, from its named material if the material has it (as \ref pyhelios.LeafOptics.LeafOptics.runOnMaterial "runOnMaterial()" sets it) and otherwise from its primitive data, and, if it matches a spectrum generated by the LeafOptics instance, assigns the corresponding PROSPECT parameters as primitive data:

```python
from pyhelios import Context, LeafOptics
from pyhelios.LeafOptics import LeafOpticsProperties
from pyhelios.types import vec3, vec2

with Context() as context:
    with LeafOptics(context) as leafoptics:
        # Generate spectra for different leaf types
        healthy_leaf = LeafOpticsProperties()
        healthy_leaf.chlorophyllcontent = 45.0
        healthy_leaf.carotenoidcontent = 12.0

        stressed_leaf = LeafOpticsProperties()
        stressed_leaf.chlorophyllcontent = 20.0
        stressed_leaf.brownpigments = 0.3

        # Create primitives
        healthy_IDs = [context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))]
        stressed_IDs = [context.addPatch(center=vec3(0, 0, 2), size=vec2(0.1, 0.1))]

        # Run model for each leaf type
        leafoptics.run(healthy_IDs, healthy_leaf, "healthy")
        leafoptics.run(stressed_IDs, stressed_leaf, "stressed")

        # Later, retrieve parameters from primitives based on their assigned spectra
        all_leaves = healthy_IDs + stressed_IDs
        leafoptics.getPropertiesFromSpectrum(all_leaves)

        # Each primitive now has parameter data matching its assigned spectrum
        chl = context.getPrimitiveData(healthy_IDs[0], "chlorophyll")
        # chl[0] = 45.0 (from healthy_leaf parameters)

        chl = context.getPrimitiveData(stressed_IDs[0], "chlorophyll")
        # chl[0] = 20.0 (from stressed_leaf parameters)
```

### Method Behavior {#LORetrieveBehavior}

For each UUID passed to \ref pyhelios.LeafOptics.LeafOptics::getPropertiesFromSpectrum "getPropertiesFromSpectrum()":

1. The method reads "reflectivity_spectrum" from the primitive's named material, or else from its primitive data (helios-core 1.3.101+; earlier versions read primitive data only)
2. If the spectrum label starts with "leaf_reflectivity_", it extracts the user-provided label
3. If that label matches a spectrum generated by this LeafOptics instance, the corresponding parameters are assigned as primitive data
4. Primitives without matching spectra are silently skipped (no error is thrown)

### Assigned Primitive Data Labels {#LORetrieveLabels}

The method assigns primitive data using the same labels as \ref pyhelios.LeafOptics.LeafOptics::setProperties "setProperties()":

<table>
 <tr><th>Primitive Data Label</th><th>Parameter</th><th>Condition</th></tr>
 <tr><td>"chlorophyll"</td><td>chlorophyllcontent</td><td>Always</td></tr>
 <tr><td>"carotenoid"</td><td>carotenoidcontent</td><td>Always</td></tr>
 <tr><td>"anthocyanin"</td><td>anthocyancontent</td><td>Always</td></tr>
 <tr><td>"brown"</td><td>brownpigments</td><td>If brownpigments > 0</td></tr>
 <tr><td>"water"</td><td>watermass</td><td>Always</td></tr>
 <tr><td>"drymass"</td><td>drymass</td><td>If drymass > 0 (PROSPECT-D mode)</td></tr>
 <tr><td>"protein"</td><td>protein</td><td>If drymass = 0 (PROSPECT-PRO mode)</td></tr>
 <tr><td>"cellulose"</td><td>carbonconstituents</td><td>If drymass = 0 (PROSPECT-PRO mode)</td></tr>
</table>

### Important Notes {#LORetrieveNotes}

- The parameter mapping is stored per LeafOptics instance. If you create a new LeafOptics object, it will not have access to spectra generated by a previous instance.
- Only spectra generated using the \ref pyhelios.LeafOptics.LeafOptics::run "run()" methods are tracked. Manually created global data with "leaf_reflectivity_" prefixes will not match.
- The method always overwrites existing primitive data for the parameters listed above.
- Both overloads are available: pass a list of UUIDs for multiple primitives or a single UUID for one primitive.

## Optional Output Primitive Data {#LOOptionalOutput}

By default, the LeafOptics plug-in writes **no** leaf constituent concentrations to primitive data. Output is opt-in: call \ref pyhelios.LeafOptics.LeafOptics::optionalOutputPrimitiveData "optionalOutputPrimitiveData()" with the desired labels before calling run(), and only those labels will be written.

```python
from pyhelios import Context, LeafOptics
from pyhelios.LeafOptics import LeafOpticsProperties
from pyhelios.types import vec3, vec2

with Context() as context:
    with LeafOptics(context) as leafoptics:
        # Enable selective output for better performance
        leafoptics.optionalOutputPrimitiveData("chlorophyll")
        leafoptics.optionalOutputPrimitiveData("carotenoid")

        # Run model
        props = LeafOpticsProperties()
        leafIDs = [context.addPatch(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))]
        leafoptics.run(leafIDs, props, "example")
```

<table>
 <tr>
    <th>Primitive Data Label</th>
    <th>Units</th>
    <th>Data Type</th>
    <th>Description</th>
 </tr>
 <tr>
    <td>chlorophyll</td>
    <td>\f$\mu\f$g cm\f$^{-2}\f$</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Total chlorophyll content</td>
 </tr>
 <tr>
    <td>carotenoid</td>
    <td>\f$\mu\f$g cm\f$^{-2}\f$</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Total carotenoid content</td>
 </tr>
 <tr>
    <td>anthocyanin</td>
    <td>\f$\mu\f$g cm\f$^{-2}\f$</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Anthocyanin content</td>
 </tr>
 <tr>
    <td>brown</td>
    <td>unitless</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Brown pigment content (only written if value > 0)</td>
 </tr>
 <tr>
    <td>water</td>
    <td>g cm\f$^{-2}\f$</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Equivalent water thickness</td>
 </tr>
 <tr>
    <td>drymass</td>
    <td>g cm\f$^{-2}\f$</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Dry matter mass (PROSPECT-D mode only, when drymass > 0)</td>
 </tr>
 <tr>
    <td>protein</td>
    <td>g cm\f$^{-2}\f$</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Protein mass (PROSPECT-PRO mode only, when drymass = 0)</td>
 </tr>
 <tr>
    <td>cellulose</td>
    <td>g cm\f$^{-2}\f$</td>
    <td><span style="font-family: Courier, monospace; color: green;">float</span></td>
    <td>Cellulose and carbon compounds (PROSPECT-PRO mode only, when drymass = 0)</td>
 </tr>
</table>

## Leaf Optics Selected by Object Data {#LOObjectData}

\ref pyhelios.LeafOptics.LeafOptics::runFromObjectData "runFromObjectData()" gives each leaf the spectra for the value of one of its object data. It is intended for leaves that pass through stages, such as the stages of appearance that PlantArchitecture writes as `"leaf_texture_stage"` object data when leaves change color as they age (enable it with `PlantArchitecture.optionalOutputObjectData("leaf_texture_stage")`). One `LeafOpticsProperties` is given for each value, starting from 0:

```python
from pyhelios import Context, LeafOptics, LeafOpticsProperties
from pyhelios.types import vec3, vec2

with Context() as context:
    leaves = [context.addTileObject(center=vec3(i, 0, 1), size=vec2(0.1, 0.1)) for i in range(3)]
    context.setObjectDataUInt(leaves, "leaf_texture_stage", [0, 1, 2])
    leaf_uuids = context.getObjectPrimitiveUUIDs(leaves)

    stage_properties = [
        LeafOpticsProperties(chlorophyllcontent=45.0, carotenoidcontent=10.0),  # green leaf
        LeafOpticsProperties(chlorophyllcontent=15.0, carotenoidcontent=8.0),   # yellowing leaf
        LeafOpticsProperties(chlorophyllcontent=2.0, carotenoidcontent=4.0,
                             brownpigments=0.8),                                # senesced leaf
    ]

    with LeafOptics(context) as leafoptics:
        leafoptics.runFromObjectData(leaf_uuids, "leaf_texture_stage", stage_properties, "leaf_stage")
        # ... the object data changes (e.g. PlantArchitecture.advanceTime) ...
        leafoptics.runFromObjectData(leaf_uuids, "leaf_texture_stage", stage_properties, "leaf_stage")
```

Each primitive is assigned the spectra of its object's value, labelled from the given label and the value, for example `"leaf_reflectivity_leaf_stage_2"` and `"leaf_transmissivity_leaf_stage_2"`. Calling the method again after the object data has changed, such as after each time step, moves primitives to the spectra of their new value and gives new primitives their spectra. Each spectrum is recalculated on every call, which takes little time since there is one spectrum per value rather than per leaf.

Some things to keep in mind:

- The object data must be of type int or uint, and every value present must have properties. Every primitive must belong to an object with the object data. Otherwise an error is raised and no primitive is given spectra. (PyHelios raises `ValueError` for a primitive with no parent object, which the native plug-in would otherwise skip with only a warning.)
- Primitives given spectra by this method cannot also be given spectra by the nitrogen-based mode (below) of the same LeafOptics, or the other way around, since each would overwrite the other's. A `LeafOpticsError` is raised instead.
- LeafOptics does not provide properties for stages of senescence, which differ between species. During senescence, chlorophyll is generally lost faster than carotenoids, which is why leaves turn yellow, and brown pigments accumulate later.

## Leaves with a Class Map {#LeafOpticsClassMaps}

A leaf photograph used as a leaf texture shows tissues that differ optically, such as the pale midrib of a grass leaf. A **class map** of the texture (a grayscale PNG of integer classes with the texture's resolution, in which class 0 marks exactly its transparent texels) records where each tissue is, and the XML file of the same name beside it defines each class relative to the leaf:

```xml
<helios>
  <leaf_class_map provenance="...">
    <class id="1" chlorophyll_scale="0.87" visible_reflectance_scale="0.43"/>
    <class id="2" chlorophyll_scale="0.26" visible_reflectance_scale="2.19"/>
  </leaf_class_map>
</helios>
```

Since helios-core 1.3.96, when \ref pyhelios.LeafOptics.LeafOptics::run "run()" is given primitives that carry the primitive data `"spectral_class_map"`, it gives them a spectral texture (see [Spectral Textures](user_guide.html#SpectralTexture) in the user guide) instead of a single spectrum. Each class has the spectra of the given properties with:

- the chlorophyll and carotenoid contents multiplied by its `chlorophyll_scale`, and
- the reflectivity below 700 nm multiplied by its `visible_reflectance_scale`, blending linearly to no change at 750 nm, and where that increases it, no further than a reflectivity plus transmissivity of 0.98.

So the classes follow the properties the leaf is given, and a class with both scales equal to 1 has exactly the leaf's spectra. The spectra are written as global data `leaf_reflectivity_[label]_[class map]_class[k]` and `leaf_transmissivity_[label]_[class map]_class[k]`, and the palette is named `leaf_[label]_[class map]`, where `[class map]` is the class map's file name without its extension. The primitives are still given `"reflectivity_spectrum"`, `"transmissivity_spectrum"` and `"fluspect_spectrum"` as usual, though the radiation model uses the spectral texture rather than the first two. Calling `run()` again with new properties recalculates the class spectra, and \ref pyhelios.LeafOptics.LeafOptics::runFromObjectData "runFromObjectData()" and the nitrogen-based mode give each value or nitrogen bin its own palette in the same way.

The sorghum, maize and wheat library models of the PlantArchitecture plug-in record the class map of their leaf photograph (SorghumLeaf_classes.png, which picks out the midrib) on their leaves, and the apple models record AppleLeaf_classes.png, so running LeafOptics on them is all that is needed (see `LeafPrototype.leaf_class_map_file`):

```python
from pyhelios import Context, LeafOptics, PlantArchitecture
from pyhelios.types import vec3

with Context() as context:
    with PlantArchitecture(context) as plantarch:
        plantarch.loadPlantModelFromLibrary("sorghum")
        plant_id = plantarch.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 40)
        uuids = plantarch.getAllPlantUUIDs(plant_id)

    with LeafOptics(context) as leafoptics:
        properties = leafoptics.getPropertiesFromLibrary("corn")
        leafoptics.run(uuids, properties, "sorghum")  # leaves with a midrib, stems with one spectrum
```

Without LeafOptics, the class map is not used, and leaves have whatever spectra or values they are given. Bark and fruit class maps, which are defined relative to a library spectrum rather than to a leaf, are applied by `RadiationModel.applySpectralClassMaps()` instead; LeafOptics leaves them alone.

Some things to keep in mind:

- An error is raised, before any primitive is changed, if a class map does not exist, has no class definitions, defines its classes other than as 1, 2, 3 and so on, has a class the definitions lack, or has a scale that is not a positive number.
- A leaf triangle whose (u,v) coordinates cover only transparent texels of the texture can take no class, so PlantArchitecture does not record the class map on it, and it gets the single spectrum.
- Class maps and their definitions for other leaf textures can be made with the scripts in `helios-core/utilities/leaf_class_maps` (see its README), which fit the classes to the colors of the leaf photograph after removing its shading.

## Nitrogen-Based Automatic Leaf Optics {#LONitrogenAuto}

Instead of specifying pigments directly, LeafOptics can derive each leaf's chlorophyll and carotenoid content from its nitrogen content. Pass a `LeafOpticsProperties_Nauto` to `run()` **without a label**. The plug-in groups the primitives by parent object, reads the `"leaf_nitrogen_gN_m2"` object data (g N m\f$^{-2}\f$, normally written by the PlantArchitecture nitrogen model) from each object, and computes:

- \f$C_{ab}\f$ (\f$\mu\f$g cm\f$^{-2}\f$) = \f$N_{area}\f$ \f$\times\f$ 100 \f$\times\f$ `f_photosynthetic` \f$\times\f$ `N_to_Cab_coefficient`, clamped to [5, 80]
- \f$C_{ar}\f$ = \f$C_{ab}\f$ \f$\times\f$ `Car_to_Cab_ratio`

All other PROSPECT parameters are fixed at the values in `LeafOpticsProperties_Nauto`. To limit the number of spectra, leaves are grouped into `num_bins` bins spaced evenly across the nitrogen range; each bin gets one spectrum stored as global data `leaf_reflectivity_Nauto_<i>`, `leaf_transmissivity_Nauto_<i>` and `fluspect_biochem_Nauto_<i>`, and every primitive of an object is assigned its bin's spectrum.

```python
from pyhelios import Context, LeafOptics
from pyhelios.LeafOptics import LeafOpticsProperties_Nauto
from pyhelios.types import vec3, vec2

with Context() as context:
    leaf = context.addTileObject(center=vec3(0, 0, 1), size=vec2(0.1, 0.1))
    context.setObjectDataFloat(leaf, "leaf_nitrogen_gN_m2", 2.0)
    leaf_uuids = context.getObjectPrimitiveUUIDs(leaf)

    with LeafOptics(context) as leafoptics:
        leafoptics.run(leaf_uuids, LeafOpticsProperties_Nauto(num_bins=20))

        # ... nitrogen changes (e.g. PlantArchitecture.advanceTime) ...
        leafoptics.updateNitrogenBasedSpectra()  # reassign leaves whose nitrogen moved
```

| Member | Default | Description |
|---|---|---|
| `f_photosynthetic` | 0.50 | Fraction of leaf N in photosynthetic machinery [0-1] |
| `N_to_Cab_coefficient` | 0.40 | Chlorophyll per unit photosynthetic N (g chlorophyll per g N); only its product with `f_photosynthetic` matters (see below) |
| `Car_to_Cab_ratio` | 0.25 | Carotenoid to chlorophyll ratio |
| `numberlayers`, `anthocyancontent`, `brownpigments`, `watermass`, `drymass`, `protein`, `carbonconstituents` | 1.5, 1.0, 0.0, 0.015, 0.006, 0.0, 0.0 | Fixed PROSPECT parameters |
| `V2Z`, `fqe` | 0.0, 1.0 | SIF parameters, fixed across bins |
| `num_bins` | 20 | Number of spectrum bins (one bin if all leaves share the same nitrogen) |
| `reassignment_threshold` | 0.0 | Relative N change (fraction of bin centre) required before reassignment; 0 disables it |
| `min_reassignment_change` | 0.05 | Absolute N change (g m\f$^{-2}\f$) required before reassignment; the new bin must also be closer by half this amount |

**The nitrogen-to-chlorophyll factor is a model assumption, not a measured relationship.** Only the product `f_photosynthetic` \f$\times\f$ `N_to_Cab_coefficient` affects the result: it is the mass of chlorophyll per unit mass of leaf nitrogen. The defaults (0.50 \f$\times\f$ 0.40) give 0.20 g chlorophyll per g N, about 3.1 mmol chlorophyll per mol N. No source gives this value directly; it is consistent with about 1.25% of leaf N lying in the chlorophyll molecules themselves and about 12% in the chlorophyll-protein complexes (Evans and Seemann, 1989, as used by <a href="https://doi.org/10.1046/j.1365-3040.2001.00724.x">Evans and Poorter, 2001</a>), and with leaf chlorophyll being approximately proportional to leaf N (<a href="https://doi.org/10.1104/pp.72.2.297">Evans, 1983</a>). The ratio varies: shade-grown leaves can have roughly 1.5-2.5 times more chlorophyll per unit N than sun leaves (<a href="https://doi.org/10.1007/BF00377192">Evans, 1989</a>). Plausible values of the product range from about 0.10 g/g (sun-grown, high-N leaves) to 0.30 g/g (shade-grown or low-N leaves); calibrate it for the species and conditions simulated where measurements are available.

Behavior notes:

- The first nitrogen-mode `run()` creates the bins and fixes the parameters; parameters passed on later calls are ignored. Later calls track added and removed primitives, reassign leaves whose nitrogen changed, and rebuild the bins if any leaf's nitrogen moves outside their range.
- `updateNitrogenBasedSpectra()` is a faster update for an unchanged primitive set; it never rebuilds bins, and raises `LeafOpticsError` if nitrogen mode has not been started.
- A leaf object without `"leaf_nitrogen_gN_m2"` data raises `LeafOpticsError`. Primitives that are not part of a compound object are skipped with a warning.
- Optional output primitive data (see \ref LOOptionalOutput) is written from each bin's derived pigments.
