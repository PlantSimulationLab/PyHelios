// PyHelios C Interface - SimpleCanopy Header
// Per-plant canopy radiation from crown envelopes and path-length distributions (helios-core 1.3.100)

#ifndef PYHELIOS_WRAPPER_SIMPLECANOPY_H
#define PYHELIOS_WRAPPER_SIMPLECANOPY_H

#ifdef SIMPLECANOPY_PLUGIN_AVAILABLE

#include "pyhelios_wrapper_common.h"
#include "Context.h"
#include "SimpleCanopyModel.h"

#ifdef __cplusplus
extern "C" {
#endif

/*
 * CrownEnvelope marshalling. An envelope crosses the boundary as three fixed arrays plus the
 * variable-length tabulated G:
 *   uints[2]   = {plantID, tabulated_G_N_azimuth}
 *   ints[3]    = {shape (EnvelopeShape), leaf_angle_distribution (LeafAngleDistribution), valid}
 *   floats[16] = {center.x, center.y, center.z, half_extents.x, half_extents.y, half_extents.z,
 *                 rotation_phi, leaf_area_total, leaf_area_density, G_zenith,
 *                 Beta_mu_inclination, Beta_nu_inclination, leaf_length,
 *                 leaf_ellipse_length, leaf_ellipse_width, leaf_inclination}
 * Envelope outputs also take tabulated_G (capacity tabG_capacity) and tabG_size, which is always set
 * to the length of the envelope's table; at most tabG_capacity values are copied.
 *
 * CrownResult marshalling: floats[15] = {G, silhouette_area, ground_footprint, LAI, P_l,
 *   Q_abs_direct, Q_abs_diffuse, Q_abs_soil, Q_abs_crown, Q_intercepted, recollision_probability,
 *   f_sun, f_shade, Q_abs_sunlit, Q_abs_shaded}.
 *
 * Functions returning a list take an output array and its capacity, return the list's full length,
 * and copy at most capacity entries; call with capacity 0 to size the buffer.
 */

// Model management (both pointers are required)
PYHELIOS_API SimpleCanopyModel* createSimpleCanopyModel(helios::Context* context, PlantArchitecture* plantarchitecture);
PYHELIOS_API void destroySimpleCanopyModel(SimpleCanopyModel* model);
PYHELIOS_API void simpleCanopyEnableMessages(SimpleCanopyModel* model);
PYHELIOS_API void simpleCanopyDisableMessages(SimpleCanopyModel* model);
PYHELIOS_API int simpleCanopySelfTest(void);

// Free functions
PYHELIOS_API float simpleCanopyLeafAngleDistributionG(int distribution, float cos_zenith);
PYHELIOS_API float simpleCanopyLeafAngleBetaDistributionG(float Beta_mu_inclination, float Beta_nu_inclination, float cos_zenith);

// Crown envelopes
PYHELIOS_API void simpleCanopyFitCrownEnvelopeFromUUIDs(SimpleCanopyModel* model, unsigned int plantID, const unsigned int* uuids, size_t uuid_count,
                                                        int shape, float trim_percentile_pct,
                                                        unsigned int* uints, int* ints, float* floats, float* tabG, size_t tabG_capacity, size_t* tabG_size);
PYHELIOS_API void simpleCanopyFitCrownEnvelopes(SimpleCanopyModel* model, int shape, float trim_percentile_pct);
PYHELIOS_API void simpleCanopyFitCrownEnvelopesForPlants(SimpleCanopyModel* model, const unsigned int* plantIDs, size_t plant_count, int shape, float trim_percentile_pct);
PYHELIOS_API void simpleCanopyFitGroupEnvelopes(SimpleCanopyModel* model, const unsigned int* plantIDs_flat, const unsigned int* group_sizes, size_t group_count,
                                                int shape, float trim_percentile_pct);
PYHELIOS_API void simpleCanopyFitGroupEnvelopeFromUUIDs(SimpleCanopyModel* model, const unsigned int* plantIDs, size_t plant_count,
                                                        const unsigned int* uuids_flat, const unsigned int* uuid_counts, int shape, float trim_percentile_pct,
                                                        unsigned int* uints, int* ints, float* floats, float* tabG, size_t tabG_capacity, size_t* tabG_size);
PYHELIOS_API void simpleCanopySetEnvelopeSizing(SimpleCanopyModel* model, int sizing);
PYHELIOS_API int simpleCanopyGetEnvelopeSizing(SimpleCanopyModel* model);
PYHELIOS_API void simpleCanopyGetCrownEnvelope(SimpleCanopyModel* model, unsigned int plantID,
                                               unsigned int* uints, int* ints, float* floats, float* tabG, size_t tabG_capacity, size_t* tabG_size);
PYHELIOS_API size_t simpleCanopyGetEnvelopePlantIDs(SimpleCanopyModel* model, unsigned int* out, size_t capacity);
PYHELIOS_API void simpleCanopySetCrownEnvelope(SimpleCanopyModel* model, const unsigned int* uints, const int* ints, const float* floats,
                                               const float* tabG, size_t tabG_count);
PYHELIOS_API float simpleCanopyGetCrownG(SimpleCanopyModel* model, unsigned int plantID, const float* direction);

// Path-length distributions (per-crown silhouette mode)
PYHELIOS_API void simpleCanopyComputePathLengthDistributions(SimpleCanopyModel* model, const float* sun_direction, int N_rays, int N_bins);
PYHELIOS_API size_t simpleCanopyGetPathLengthPDF(SimpleCanopyModel* model, unsigned int plantID, float* out, size_t capacity);
PYHELIOS_API size_t simpleCanopyGetPathLengthBinEdges(SimpleCanopyModel* model, unsigned int plantID, float* out, size_t capacity);
PYHELIOS_API float simpleCanopyGetSilhouetteArea(SimpleCanopyModel* model, unsigned int plantID);

// Radiation settings and run
PYHELIOS_API void simpleCanopySetBand(SimpleCanopyModel* model, const char* label, float rho_leaf, float tau_leaf, float rho_soil);
PYHELIOS_API void simpleCanopySetDiffuseQuadrature(SimpleCanopyModel* model, int N_zenith, int N_azimuth);
PYHELIOS_API void simpleCanopySetDiffuseRays(SimpleCanopyModel* model, int N_rays, int N_bins);
PYHELIOS_API void simpleCanopySetGroundArea(SimpleCanopyModel* model, float A_ground);
PYHELIOS_API void simpleCanopySetSamplingMode(SimpleCanopyModel* model, int mode);
PYHELIOS_API int simpleCanopyGetSamplingMode(SimpleCanopyModel* model);
PYHELIOS_API void simpleCanopySetCanopyWideRays(SimpleCanopyModel* model, int N_rays_canopy);
PYHELIOS_API void simpleCanopySetCanopyWideDiffuseRays(SimpleCanopyModel* model, int N_rays_canopy_diffuse);
PYHELIOS_API void simpleCanopySetLateralBC(SimpleCanopyModel* model, int bc);
PYHELIOS_API int simpleCanopyGetLateralBC(SimpleCanopyModel* model);
PYHELIOS_API void simpleCanopySetCanopyFootprint(SimpleCanopyModel* model, float Lx, float Ly, float center_x, float center_y);
PYHELIOS_API void simpleCanopyGetCanopyFootprint(SimpleCanopyModel* model, float* Lx, float* Ly, float* center_xy);
PYHELIOS_API void simpleCanopyRun(SimpleCanopyModel* model, const char* bandlabel, const float* sun_direction, float Q0_direct, float Q0_diffuse);
PYHELIOS_API void simpleCanopyGetCrownResult(SimpleCanopyModel* model, unsigned int plantID, unsigned int* plantID_out, float* floats);
PYHELIOS_API void simpleCanopySetTerrain(SimpleCanopyModel* model, const unsigned int* uuids, size_t uuid_count);

// Proxy leaves and leaf-level coupling
PYHELIOS_API void simpleCanopyCreateProxyLeaves(SimpleCanopyModel* model);
PYHELIOS_API void simpleCanopyGetProxyLeaves(SimpleCanopyModel* model, unsigned int plantID, unsigned int* sunlit_shaded);
PYHELIOS_API size_t simpleCanopyGetAllProxyLeafUUIDs(SimpleCanopyModel* model, unsigned int* out, size_t capacity);
PYHELIOS_API void simpleCanopyRunLongwave(SimpleCanopyModel* model, const char* bandlabel, const float* sun_direction, float sky_irradiance,
                                          float leaf_temperature, float ground_temperature, float leaf_emissivity, float ground_emissivity);
// floats[7] = {leaf_area, sunlit_leaf_area, net_photosynthesis, latent_flux, sensible_flux, transpiration, mean_leaf_temperature}
PYHELIOS_API void simpleCanopyGetPlantLeafExchange(SimpleCanopyModel* model, unsigned int plantID, float* floats);

// Fruit probes
PYHELIOS_API void simpleCanopyAddFruitProbesFromPlant(SimpleCanopyModel* model, unsigned int plantID, unsigned int max_probes, unsigned int seed);
PYHELIOS_API void simpleCanopyAddFruitProbes(SimpleCanopyModel* model, unsigned int plantID, const float* positions, size_t position_count, float diameter,
                                             float fruit_transmittance);
PYHELIOS_API void simpleCanopyAddFruitProbesFromDistribution(SimpleCanopyModel* model, unsigned int plantID, unsigned int N_height, unsigned int N_depth,
                                                             const float* fraction, size_t fraction_count, unsigned int N_probes, float diameter,
                                                             unsigned int seed, float fruit_transmittance);
PYHELIOS_API void simpleCanopySetFruitShadingDistance(SimpleCanopyModel* model, float distance);
PYHELIOS_API void simpleCanopySetFruitAbsorptivity(SimpleCanopyModel* model, const char* bandlabel, float absorptivity);
// Sizes of a plant's fruit probe list: the number of probes and the total number of their source UUIDs.
PYHELIOS_API void simpleCanopyGetFruitProbeSizes(SimpleCanopyModel* model, unsigned int plantID, size_t* probe_count, size_t* source_count);
// Per probe: plantID, position (3 floats), diameter, weight, fruit_transmittance, sunlit and shaded proxy UUIDs, and its number of
// source UUIDs; source_UUIDs holds every probe's source UUIDs in probe order. Capacities must equal simpleCanopyGetFruitProbeSizes.
PYHELIOS_API void simpleCanopyGetFruitProbes(SimpleCanopyModel* model, unsigned int plantID, unsigned int* plantIDs, float* positions, float* diameters,
                                             float* weights, float* transmittances, unsigned int* sunlit_UUIDs, unsigned int* shaded_UUIDs,
                                             unsigned int* source_counts, size_t probe_capacity, unsigned int* source_UUIDs, size_t source_capacity);
PYHELIOS_API size_t simpleCanopyGetAllFruitProxyUUIDs(SimpleCanopyModel* model, unsigned int* out, size_t capacity);
// 9 floats per probe: {position.x, position.y, position.z, diameter, weight, sunlit_probability, sun_fruit_transmittance,
// temperature_sunlit, temperature_shaded}; capacity counts probes.
PYHELIOS_API size_t simpleCanopyGetFruitProbeStates(SimpleCanopyModel* model, unsigned int plantID, float* out, size_t capacity);
// floats[5] = {fruit_count, sunlit_fraction, mean_temperature, mean_sunlit_temperature, mean_shaded_temperature}
PYHELIOS_API void simpleCanopyGetPlantFruitTemperature(SimpleCanopyModel* model, unsigned int plantID, float* floats);
PYHELIOS_API float simpleCanopyGetFruitFractionAbove(SimpleCanopyModel* model, unsigned int plantID, float temperature_threshold);
PYHELIOS_API void simpleCanopyClearFruitProbes(SimpleCanopyModel* model);

// Results and cache control
PYHELIOS_API float simpleCanopyGetCrownSunlitFractionAlt(SimpleCanopyModel* model, unsigned int plantID);
PYHELIOS_API size_t simpleCanopyGetPlantIDsWithResults(SimpleCanopyModel* model, unsigned int* out, size_t capacity);
PYHELIOS_API float simpleCanopyGetCanopyAbsorbedPerGroundArea(SimpleCanopyModel* model);
PYHELIOS_API void simpleCanopyInvalidate(SimpleCanopyModel* model, unsigned int plantID);
PYHELIOS_API void simpleCanopyInvalidateAll(SimpleCanopyModel* model);

#ifdef __cplusplus
}
#endif

#endif // SIMPLECANOPY_PLUGIN_AVAILABLE

#endif // PYHELIOS_WRAPPER_SIMPLECANOPY_H
