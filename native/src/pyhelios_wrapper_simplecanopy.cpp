// PyHelios C Interface - SimpleCanopy Functions
// Per-plant canopy radiation from crown envelopes and path-length distributions (helios-core 1.3.100)

#include "../include/pyhelios_wrapper_common.h"
#include "../include/pyhelios_wrapper_context.h"
#include "Context.h"
#include <algorithm>
#include <exception>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef SIMPLECANOPY_PLUGIN_AVAILABLE
#include "../include/pyhelios_wrapper_simplecanopy.h"
#include "SimpleCanopyModel.h"

namespace {

//! An argument rejected by the wrapper itself, reported with PYHELIOS_ERROR_INVALID_PARAMETER.
struct InvalidArgument : std::runtime_error {
    using std::runtime_error::runtime_error;
};

void require(bool condition, const std::string &message) {
    if (!condition) {
        throw InvalidArgument(message);
    }
}

//! Run body, translating any exception into the PyHelios error state; returns fallback on error.
template<typename R, typename F>
R guarded(const char *caller, R fallback, F &&body) {
    try {
        clearError();
        return body();
    } catch (const InvalidArgument &e) {
        setError(PYHELIOS_ERROR_INVALID_PARAMETER, std::string("ERROR (") + caller + "): " + e.what());
    } catch (const std::exception &e) {
        setError(PYHELIOS_ERROR_RUNTIME, std::string("ERROR (") + caller + "): " + e.what());
    } catch (...) {
        setError(PYHELIOS_ERROR_UNKNOWN, std::string("ERROR (") + caller + "): Unknown error");
    }
    return fallback;
}

template<typename F>
void guardedVoid(const char *caller, F &&body) {
    guarded(caller, 0, [&]() {
        body();
        return 0;
    });
}

void requireModel(const SimpleCanopyModel *model) {
    require(model != nullptr, "SimpleCanopyModel pointer is null");
}

EnvelopeShape toShape(int value) {
    require(value == 0 || value == 1, "shape must be 0 (RECT_PRISM) or 1 (ELLIPSOID), got " + std::to_string(value));
    return static_cast<EnvelopeShape>(value);
}

EnvelopeSizing toSizing(int value) {
    require(value == 0 || value == 1, "sizing must be 0 (PERCENTILE_TRIM) or 1 (MOMENT_MATCHED), got " + std::to_string(value));
    return static_cast<EnvelopeSizing>(value);
}

SamplingMode toSamplingMode(int value) {
    require(value == 0 || value == 1, "mode must be 0 (PER_CROWN_SILHOUETTE) or 1 (CANOPY_WIDE), got " + std::to_string(value));
    return static_cast<SamplingMode>(value);
}

LateralBC toLateralBC(int value) {
    require(value == 0 || value == 1, "lateral boundary condition must be 0 (DISCARD) or 1 (PERIODIC), got " + std::to_string(value));
    return static_cast<LateralBC>(value);
}

LeafAngleDistribution toLeafAngleDistribution(int value) {
    require(value >= 0 && value <= static_cast<int>(LeafAngleDistribution::TABULATED), "leaf angle distribution must be 0 to 8, got " + std::to_string(value));
    return static_cast<LeafAngleDistribution>(value);
}

helios::vec3 toVec3(const float *v, const char *name) {
    require(v != nullptr, std::string(name) + " pointer is null");
    return helios::make_vec3(v[0], v[1], v[2]);
}

std::vector<uint> toUUIDs(const unsigned int *uuids, size_t count) {
    require(count == 0 || uuids != nullptr, "UUID array is null");
    return std::vector<uint>(uuids, uuids + count);
}

void writeEnvelope(const CrownEnvelope &env, unsigned int *uints, int *ints, float *floats, float *tabG, size_t tabG_capacity, size_t *tabG_size) {
    require(uints && ints && floats && tabG_size, "Envelope output pointer is null");
    require(tabG_capacity == 0 || tabG != nullptr, "tabulated_G output pointer is null");
    uints[0] = env.plantID;
    uints[1] = env.tabulated_G_N_azimuth;
    ints[0] = static_cast<int>(env.shape);
    ints[1] = static_cast<int>(env.leaf_angle_distribution);
    ints[2] = env.valid ? 1 : 0;
    const float values[16] = {env.center.x, env.center.y, env.center.z, env.half_extents.x, env.half_extents.y, env.half_extents.z,
                              env.rotation_phi, env.leaf_area_total, env.leaf_area_density, env.G_zenith,
                              env.Beta_mu_inclination, env.Beta_nu_inclination, env.leaf_length,
                              env.leaf_ellipse_length, env.leaf_ellipse_width, env.leaf_inclination};
    std::copy(values, values + 16, floats);
    *tabG_size = env.tabulated_G.size();
    const size_t n = std::min(tabG_capacity, env.tabulated_G.size());
    std::copy(env.tabulated_G.begin(), env.tabulated_G.begin() + static_cast<std::ptrdiff_t>(n), tabG);
}

CrownEnvelope readEnvelope(const unsigned int *uints, const int *ints, const float *floats, const float *tabG, size_t tabG_count) {
    require(uints && ints && floats, "Envelope input pointer is null");
    require(tabG_count == 0 || tabG != nullptr, "tabulated_G input pointer is null");
    CrownEnvelope env;
    env.plantID = uints[0];
    env.tabulated_G_N_azimuth = uints[1];
    env.shape = toShape(ints[0]);
    env.leaf_angle_distribution = toLeafAngleDistribution(ints[1]);
    env.valid = ints[2] != 0;
    env.center = helios::make_vec3(floats[0], floats[1], floats[2]);
    env.half_extents = helios::make_vec3(floats[3], floats[4], floats[5]);
    env.rotation_phi = floats[6];
    env.leaf_area_total = floats[7];
    env.leaf_area_density = floats[8];
    env.G_zenith = floats[9];
    env.Beta_mu_inclination = floats[10];
    env.Beta_nu_inclination = floats[11];
    env.leaf_length = floats[12];
    env.leaf_ellipse_length = floats[13];
    env.leaf_ellipse_width = floats[14];
    env.leaf_inclination = floats[15];
    env.tabulated_G.assign(tabG, tabG + tabG_count);
    return env;
}

template<typename T>
size_t copyList(const std::vector<T> &values, T *out, size_t capacity) {
    require(capacity == 0 || out != nullptr, "Output array pointer is null");
    const size_t n = std::min(capacity, values.size());
    std::copy(values.begin(), values.begin() + static_cast<std::ptrdiff_t>(n), out);
    return values.size();
}

} // namespace

extern "C" {

// ----- Model management ----- //

PYHELIOS_API SimpleCanopyModel* createSimpleCanopyModel(helios::Context* context, PlantArchitecture* plantarchitecture) {
    return guarded<SimpleCanopyModel*>("createSimpleCanopyModel", nullptr, [&]() {
        require(context != nullptr, "Context pointer is null");
        require(plantarchitecture != nullptr, "PlantArchitecture pointer is null");
        return new SimpleCanopyModel(context, plantarchitecture);
    });
}

PYHELIOS_API void destroySimpleCanopyModel(SimpleCanopyModel* model) {
    guardedVoid("destroySimpleCanopyModel", [&]() { delete model; });
}

PYHELIOS_API void simpleCanopyEnableMessages(SimpleCanopyModel* model) {
    guardedVoid("SimpleCanopyModel::enableMessages", [&]() {
        requireModel(model);
        model->enableMessages();
    });
}

PYHELIOS_API void simpleCanopyDisableMessages(SimpleCanopyModel* model) {
    guardedVoid("SimpleCanopyModel::disableMessages", [&]() {
        requireModel(model);
        model->disableMessages();
    });
}

PYHELIOS_API int simpleCanopySelfTest(void) {
    return guarded("SimpleCanopyModel::selfTest", -1, []() { return SimpleCanopyModel::selfTest(); });
}

// ----- Free functions ----- //

PYHELIOS_API float simpleCanopyLeafAngleDistributionG(int distribution, float cos_zenith) {
    return guarded("leafAngleDistributionG", 0.f, [&]() { return leafAngleDistributionG(toLeafAngleDistribution(distribution), cos_zenith); });
}

PYHELIOS_API float simpleCanopyLeafAngleBetaDistributionG(float Beta_mu_inclination, float Beta_nu_inclination, float cos_zenith) {
    return guarded("leafAngleBetaDistributionG", 0.f, [&]() { return leafAngleBetaDistributionG(Beta_mu_inclination, Beta_nu_inclination, cos_zenith); });
}

// ----- Crown envelopes ----- //

PYHELIOS_API void simpleCanopyFitCrownEnvelopeFromUUIDs(SimpleCanopyModel* model, unsigned int plantID, const unsigned int* uuids, size_t uuid_count,
                                                        int shape, float trim_percentile_pct,
                                                        unsigned int* uints, int* ints, float* floats, float* tabG, size_t tabG_capacity, size_t* tabG_size) {
    guardedVoid("SimpleCanopyModel::fitCrownEnvelopeFromUUIDs", [&]() {
        requireModel(model);
        const CrownEnvelope env = model->fitCrownEnvelopeFromUUIDs(plantID, toUUIDs(uuids, uuid_count), toShape(shape), trim_percentile_pct);
        writeEnvelope(env, uints, ints, floats, tabG, tabG_capacity, tabG_size);
    });
}

PYHELIOS_API void simpleCanopyFitCrownEnvelopes(SimpleCanopyModel* model, int shape, float trim_percentile_pct) {
    guardedVoid("SimpleCanopyModel::fitCrownEnvelopes", [&]() {
        requireModel(model);
        model->fitCrownEnvelopes(toShape(shape), trim_percentile_pct);
    });
}

PYHELIOS_API void simpleCanopyFitCrownEnvelopesForPlants(SimpleCanopyModel* model, const unsigned int* plantIDs, size_t plant_count, int shape, float trim_percentile_pct) {
    guardedVoid("SimpleCanopyModel::fitCrownEnvelopes", [&]() {
        requireModel(model);
        model->fitCrownEnvelopes(toUUIDs(plantIDs, plant_count), toShape(shape), trim_percentile_pct);
    });
}

PYHELIOS_API void simpleCanopyFitGroupEnvelopes(SimpleCanopyModel* model, const unsigned int* plantIDs_flat, const unsigned int* group_sizes, size_t group_count,
                                                int shape, float trim_percentile_pct) {
    guardedVoid("SimpleCanopyModel::fitGroupEnvelopes", [&]() {
        requireModel(model);
        require(group_count == 0 || group_sizes != nullptr, "Group sizes array is null");
        size_t total = 0;
        for (size_t g = 0; g < group_count; g++) {
            total += group_sizes[g];
        }
        require(total == 0 || plantIDs_flat != nullptr, "Plant ID array is null");
        std::vector<std::vector<uint>> groups(group_count);
        size_t offset = 0;
        for (size_t g = 0; g < group_count; g++) {
            groups[g].assign(plantIDs_flat + offset, plantIDs_flat + offset + group_sizes[g]);
            offset += group_sizes[g];
        }
        model->fitGroupEnvelopes(groups, toShape(shape), trim_percentile_pct);
    });
}

PYHELIOS_API void simpleCanopyFitGroupEnvelopeFromUUIDs(SimpleCanopyModel* model, const unsigned int* plantIDs, size_t plant_count,
                                                        const unsigned int* uuids_flat, const unsigned int* uuid_counts, int shape, float trim_percentile_pct,
                                                        unsigned int* uints, int* ints, float* floats, float* tabG, size_t tabG_capacity, size_t* tabG_size) {
    guardedVoid("SimpleCanopyModel::fitGroupEnvelopeFromUUIDs", [&]() {
        requireModel(model);
        require(plant_count == 0 || uuid_counts != nullptr, "UUID counts array is null");
        size_t total = 0;
        for (size_t p = 0; p < plant_count; p++) {
            total += uuid_counts[p];
        }
        require(total == 0 || uuids_flat != nullptr, "UUID array is null");
        std::vector<std::vector<uint>> leaves(plant_count);
        size_t offset = 0;
        for (size_t p = 0; p < plant_count; p++) {
            leaves[p].assign(uuids_flat + offset, uuids_flat + offset + uuid_counts[p]);
            offset += uuid_counts[p];
        }
        const CrownEnvelope env = model->fitGroupEnvelopeFromUUIDs(toUUIDs(plantIDs, plant_count), leaves, toShape(shape), trim_percentile_pct);
        writeEnvelope(env, uints, ints, floats, tabG, tabG_capacity, tabG_size);
    });
}

PYHELIOS_API void simpleCanopySetEnvelopeSizing(SimpleCanopyModel* model, int sizing) {
    guardedVoid("SimpleCanopyModel::setEnvelopeSizing", [&]() {
        requireModel(model);
        model->setEnvelopeSizing(toSizing(sizing));
    });
}

PYHELIOS_API int simpleCanopyGetEnvelopeSizing(SimpleCanopyModel* model) {
    return guarded("SimpleCanopyModel::getEnvelopeSizing", -1, [&]() {
        requireModel(model);
        return static_cast<int>(model->getEnvelopeSizing());
    });
}

PYHELIOS_API void simpleCanopyGetCrownEnvelope(SimpleCanopyModel* model, unsigned int plantID,
                                               unsigned int* uints, int* ints, float* floats, float* tabG, size_t tabG_capacity, size_t* tabG_size) {
    guardedVoid("SimpleCanopyModel::getCrownEnvelope", [&]() {
        requireModel(model);
        writeEnvelope(model->getCrownEnvelope(plantID), uints, ints, floats, tabG, tabG_capacity, tabG_size);
    });
}

PYHELIOS_API size_t simpleCanopyGetEnvelopePlantIDs(SimpleCanopyModel* model, unsigned int* out, size_t capacity) {
    return guarded("SimpleCanopyModel::getAllCrownEnvelopes", size_t(0), [&]() {
        requireModel(model);
        std::vector<unsigned int> ids;
        for (const CrownEnvelope &env : model->getAllCrownEnvelopes()) {
            ids.push_back(env.plantID);
        }
        return copyList(ids, out, capacity);
    });
}

PYHELIOS_API void simpleCanopySetCrownEnvelope(SimpleCanopyModel* model, const unsigned int* uints, const int* ints, const float* floats,
                                               const float* tabG, size_t tabG_count) {
    guardedVoid("SimpleCanopyModel::setCrownEnvelope", [&]() {
        requireModel(model);
        model->setCrownEnvelope(readEnvelope(uints, ints, floats, tabG, tabG_count));
    });
}

PYHELIOS_API float simpleCanopyGetCrownG(SimpleCanopyModel* model, unsigned int plantID, const float* direction) {
    return guarded("SimpleCanopyModel::getCrownG", 0.f, [&]() {
        requireModel(model);
        return model->getCrownG(plantID, toVec3(direction, "direction"));
    });
}

// ----- Path-length distributions ----- //

PYHELIOS_API void simpleCanopyComputePathLengthDistributions(SimpleCanopyModel* model, const float* sun_direction, int N_rays, int N_bins) {
    guardedVoid("SimpleCanopyModel::computePathLengthDistributions", [&]() {
        requireModel(model);
        model->computePathLengthDistributions(toVec3(sun_direction, "sun_direction"), N_rays, N_bins);
    });
}

PYHELIOS_API size_t simpleCanopyGetPathLengthPDF(SimpleCanopyModel* model, unsigned int plantID, float* out, size_t capacity) {
    return guarded("SimpleCanopyModel::getPathLengthPDF", size_t(0), [&]() {
        requireModel(model);
        return copyList(model->getPathLengthPDF(plantID), out, capacity);
    });
}

PYHELIOS_API size_t simpleCanopyGetPathLengthBinEdges(SimpleCanopyModel* model, unsigned int plantID, float* out, size_t capacity) {
    return guarded("SimpleCanopyModel::getPathLengthBinEdges", size_t(0), [&]() {
        requireModel(model);
        return copyList(model->getPathLengthBinEdges(plantID), out, capacity);
    });
}

PYHELIOS_API float simpleCanopyGetSilhouetteArea(SimpleCanopyModel* model, unsigned int plantID) {
    return guarded("SimpleCanopyModel::getSilhouetteArea", 0.f, [&]() {
        requireModel(model);
        return model->getSilhouetteArea(plantID);
    });
}

// ----- Radiation settings and run ----- //

PYHELIOS_API void simpleCanopySetBand(SimpleCanopyModel* model, const char* label, float rho_leaf, float tau_leaf, float rho_soil) {
    guardedVoid("SimpleCanopyModel::setBand", [&]() {
        requireModel(model);
        require(label != nullptr, "Band label is null");
        model->setBand(label, rho_leaf, tau_leaf, rho_soil);
    });
}

PYHELIOS_API void simpleCanopySetDiffuseQuadrature(SimpleCanopyModel* model, int N_zenith, int N_azimuth) {
    guardedVoid("SimpleCanopyModel::setDiffuseQuadrature", [&]() {
        requireModel(model);
        model->setDiffuseQuadrature(N_zenith, N_azimuth);
    });
}

PYHELIOS_API void simpleCanopySetDiffuseRays(SimpleCanopyModel* model, int N_rays, int N_bins) {
    guardedVoid("SimpleCanopyModel::setDiffuseRays", [&]() {
        requireModel(model);
        model->setDiffuseRays(N_rays, N_bins);
    });
}

PYHELIOS_API void simpleCanopySetGroundArea(SimpleCanopyModel* model, float A_ground) {
    guardedVoid("SimpleCanopyModel::setGroundArea", [&]() {
        requireModel(model);
        model->setGroundArea(A_ground);
    });
}

PYHELIOS_API void simpleCanopySetSamplingMode(SimpleCanopyModel* model, int mode) {
    guardedVoid("SimpleCanopyModel::setSamplingMode", [&]() {
        requireModel(model);
        model->setSamplingMode(toSamplingMode(mode));
    });
}

PYHELIOS_API int simpleCanopyGetSamplingMode(SimpleCanopyModel* model) {
    return guarded("SimpleCanopyModel::getSamplingMode", -1, [&]() {
        requireModel(model);
        return static_cast<int>(model->getSamplingMode());
    });
}

PYHELIOS_API void simpleCanopySetCanopyWideRays(SimpleCanopyModel* model, int N_rays_canopy) {
    guardedVoid("SimpleCanopyModel::setCanopyWideRays", [&]() {
        requireModel(model);
        model->setCanopyWideRays(N_rays_canopy);
    });
}

PYHELIOS_API void simpleCanopySetCanopyWideDiffuseRays(SimpleCanopyModel* model, int N_rays_canopy_diffuse) {
    guardedVoid("SimpleCanopyModel::setCanopyWideDiffuseRays", [&]() {
        requireModel(model);
        model->setCanopyWideDiffuseRays(N_rays_canopy_diffuse);
    });
}

PYHELIOS_API void simpleCanopySetLateralBC(SimpleCanopyModel* model, int bc) {
    guardedVoid("SimpleCanopyModel::setLateralBC", [&]() {
        requireModel(model);
        model->setLateralBC(toLateralBC(bc));
    });
}

PYHELIOS_API int simpleCanopyGetLateralBC(SimpleCanopyModel* model) {
    return guarded("SimpleCanopyModel::getLateralBC", -1, [&]() {
        requireModel(model);
        return static_cast<int>(model->getLateralBC());
    });
}

PYHELIOS_API void simpleCanopySetCanopyFootprint(SimpleCanopyModel* model, float Lx, float Ly, float center_x, float center_y) {
    guardedVoid("SimpleCanopyModel::setCanopyFootprint", [&]() {
        requireModel(model);
        model->setCanopyFootprint(Lx, Ly, helios::make_vec2(center_x, center_y));
    });
}

PYHELIOS_API void simpleCanopyGetCanopyFootprint(SimpleCanopyModel* model, float* Lx, float* Ly, float* center_xy) {
    guardedVoid("SimpleCanopyModel::getCanopyFootprint", [&]() {
        requireModel(model);
        require(Lx && Ly && center_xy, "Output pointer is null");
        const helios::vec2 center = model->getCanopyFootprint(*Lx, *Ly);
        center_xy[0] = center.x;
        center_xy[1] = center.y;
    });
}

PYHELIOS_API void simpleCanopyRun(SimpleCanopyModel* model, const char* bandlabel, const float* sun_direction, float Q0_direct, float Q0_diffuse) {
    guardedVoid("SimpleCanopyModel::run", [&]() {
        requireModel(model);
        require(bandlabel != nullptr, "Band label is null");
        model->run(bandlabel, toVec3(sun_direction, "sun_direction"), Q0_direct, Q0_diffuse);
    });
}

PYHELIOS_API void simpleCanopyGetCrownResult(SimpleCanopyModel* model, unsigned int plantID, unsigned int* plantID_out, float* floats) {
    guardedVoid("SimpleCanopyModel::getCrownResult", [&]() {
        requireModel(model);
        require(plantID_out && floats, "Output pointer is null");
        const CrownResult r = model->getCrownResult(plantID);
        *plantID_out = r.plantID;
        const float values[15] = {r.G, r.silhouette_area, r.ground_footprint, r.LAI, r.P_l, r.Q_abs_direct, r.Q_abs_diffuse, r.Q_abs_soil,
                                  r.Q_abs_crown, r.Q_intercepted, r.recollision_probability, r.f_sun, r.f_shade, r.Q_abs_sunlit, r.Q_abs_shaded};
        std::copy(values, values + 15, floats);
    });
}

PYHELIOS_API void simpleCanopySetTerrain(SimpleCanopyModel* model, const unsigned int* uuids, size_t uuid_count) {
    guardedVoid("SimpleCanopyModel::setTerrain", [&]() {
        requireModel(model);
        model->setTerrain(toUUIDs(uuids, uuid_count));
    });
}

// ----- Proxy leaves and leaf-level coupling ----- //

PYHELIOS_API void simpleCanopyCreateProxyLeaves(SimpleCanopyModel* model) {
    guardedVoid("SimpleCanopyModel::createProxyLeaves", [&]() {
        requireModel(model);
        model->createProxyLeaves();
    });
}

PYHELIOS_API void simpleCanopyGetProxyLeaves(SimpleCanopyModel* model, unsigned int plantID, unsigned int* sunlit_shaded) {
    guardedVoid("SimpleCanopyModel::getProxyLeaves", [&]() {
        requireModel(model);
        require(sunlit_shaded != nullptr, "Output pointer is null");
        const ProxyLeaves proxies = model->getProxyLeaves(plantID);
        sunlit_shaded[0] = proxies.sunlit_UUID;
        sunlit_shaded[1] = proxies.shaded_UUID;
    });
}

PYHELIOS_API size_t simpleCanopyGetAllProxyLeafUUIDs(SimpleCanopyModel* model, unsigned int* out, size_t capacity) {
    return guarded("SimpleCanopyModel::getAllProxyLeafUUIDs", size_t(0), [&]() {
        requireModel(model);
        return copyList(model->getAllProxyLeafUUIDs(), out, capacity);
    });
}

PYHELIOS_API void simpleCanopyRunLongwave(SimpleCanopyModel* model, const char* bandlabel, const float* sun_direction, float sky_irradiance,
                                          float leaf_temperature, float ground_temperature, float leaf_emissivity, float ground_emissivity) {
    guardedVoid("SimpleCanopyModel::runLongwave", [&]() {
        requireModel(model);
        require(bandlabel != nullptr, "Band label is null");
        model->runLongwave(bandlabel, toVec3(sun_direction, "sun_direction"), sky_irradiance, leaf_temperature, ground_temperature, leaf_emissivity,
                           ground_emissivity);
    });
}

PYHELIOS_API void simpleCanopyGetPlantLeafExchange(SimpleCanopyModel* model, unsigned int plantID, float* floats) {
    guardedVoid("SimpleCanopyModel::getPlantLeafExchange", [&]() {
        requireModel(model);
        require(floats != nullptr, "Output pointer is null");
        const PlantLeafExchange e = model->getPlantLeafExchange(plantID);
        const float values[7] = {e.leaf_area, e.sunlit_leaf_area, e.net_photosynthesis, e.latent_flux, e.sensible_flux, e.transpiration, e.mean_leaf_temperature};
        std::copy(values, values + 7, floats);
    });
}

// ----- Fruit probes ----- //

PYHELIOS_API void simpleCanopyAddFruitProbesFromPlant(SimpleCanopyModel* model, unsigned int plantID, unsigned int max_probes, unsigned int seed) {
    guardedVoid("SimpleCanopyModel::addFruitProbesFromPlant", [&]() {
        requireModel(model);
        model->addFruitProbesFromPlant(plantID, max_probes, seed);
    });
}

PYHELIOS_API void simpleCanopyAddFruitProbes(SimpleCanopyModel* model, unsigned int plantID, const float* positions, size_t position_count, float diameter,
                                             float fruit_transmittance) {
    guardedVoid("SimpleCanopyModel::addFruitProbes", [&]() {
        requireModel(model);
        require(position_count == 0 || positions != nullptr, "Positions array is null");
        std::vector<helios::vec3> points(position_count);
        for (size_t i = 0; i < position_count; i++) {
            points[i] = helios::make_vec3(positions[3 * i], positions[3 * i + 1], positions[3 * i + 2]);
        }
        model->addFruitProbes(plantID, points, diameter, fruit_transmittance);
    });
}

PYHELIOS_API void simpleCanopyAddFruitProbesFromDistribution(SimpleCanopyModel* model, unsigned int plantID, unsigned int N_height, unsigned int N_depth,
                                                             const float* fraction, size_t fraction_count, unsigned int N_probes, float diameter,
                                                             unsigned int seed, float fruit_transmittance) {
    guardedVoid("SimpleCanopyModel::addFruitProbesFromDistribution", [&]() {
        requireModel(model);
        require(fraction_count == 0 || fraction != nullptr, "Fraction array is null");
        FruitDistribution distribution;
        distribution.N_height = N_height;
        distribution.N_depth = N_depth;
        distribution.fraction.assign(fraction, fraction + fraction_count);
        model->addFruitProbesFromDistribution(plantID, distribution, N_probes, diameter, seed, fruit_transmittance);
    });
}

PYHELIOS_API void simpleCanopySetFruitShadingDistance(SimpleCanopyModel* model, float distance) {
    guardedVoid("SimpleCanopyModel::setFruitShadingDistance", [&]() {
        requireModel(model);
        model->setFruitShadingDistance(distance);
    });
}

PYHELIOS_API void simpleCanopySetFruitAbsorptivity(SimpleCanopyModel* model, const char* bandlabel, float absorptivity) {
    guardedVoid("SimpleCanopyModel::setFruitAbsorptivity", [&]() {
        requireModel(model);
        require(bandlabel != nullptr, "Band label is null");
        model->setFruitAbsorptivity(bandlabel, absorptivity);
    });
}

PYHELIOS_API void simpleCanopyGetFruitProbeSizes(SimpleCanopyModel* model, unsigned int plantID, size_t* probe_count, size_t* source_count) {
    guardedVoid("SimpleCanopyModel::getFruitProbes", [&]() {
        requireModel(model);
        require(probe_count && source_count, "Output pointer is null");
        const std::vector<FruitProbe> probes = model->getFruitProbes(plantID);
        *probe_count = probes.size();
        size_t sources = 0;
        for (const FruitProbe &p : probes) {
            sources += p.source_UUIDs.size();
        }
        *source_count = sources;
    });
}

PYHELIOS_API void simpleCanopyGetFruitProbes(SimpleCanopyModel* model, unsigned int plantID, unsigned int* plantIDs, float* positions, float* diameters,
                                             float* weights, float* transmittances, unsigned int* sunlit_UUIDs, unsigned int* shaded_UUIDs,
                                             unsigned int* source_counts, size_t probe_capacity, unsigned int* source_UUIDs, size_t source_capacity) {
    guardedVoid("SimpleCanopyModel::getFruitProbes", [&]() {
        requireModel(model);
        const std::vector<FruitProbe> probes = model->getFruitProbes(plantID);
        size_t sources = 0;
        for (const FruitProbe &p : probes) {
            sources += p.source_UUIDs.size();
        }
        require(probe_capacity == probes.size() && source_capacity == sources,
                "Output capacities do not match the plant's fruit probes (call simpleCanopyGetFruitProbeSizes first)");
        require(probes.empty() || (plantIDs && positions && diameters && weights && transmittances && sunlit_UUIDs && shaded_UUIDs && source_counts),
                "Output pointer is null");
        require(sources == 0 || source_UUIDs != nullptr, "Source UUID output pointer is null");
        size_t offset = 0;
        for (size_t i = 0; i < probes.size(); i++) {
            const FruitProbe &p = probes[i];
            plantIDs[i] = p.plantID;
            positions[3 * i] = p.position.x;
            positions[3 * i + 1] = p.position.y;
            positions[3 * i + 2] = p.position.z;
            diameters[i] = p.diameter;
            weights[i] = p.weight;
            transmittances[i] = p.fruit_transmittance;
            sunlit_UUIDs[i] = p.sunlit_UUID;
            shaded_UUIDs[i] = p.shaded_UUID;
            source_counts[i] = static_cast<unsigned int>(p.source_UUIDs.size());
            std::copy(p.source_UUIDs.begin(), p.source_UUIDs.end(), source_UUIDs + offset);
            offset += p.source_UUIDs.size();
        }
    });
}

PYHELIOS_API size_t simpleCanopyGetAllFruitProxyUUIDs(SimpleCanopyModel* model, unsigned int* out, size_t capacity) {
    return guarded("SimpleCanopyModel::getAllFruitProxyUUIDs", size_t(0), [&]() {
        requireModel(model);
        return copyList(model->getAllFruitProxyUUIDs(), out, capacity);
    });
}

PYHELIOS_API size_t simpleCanopyGetFruitProbeStates(SimpleCanopyModel* model, unsigned int plantID, float* out, size_t capacity) {
    return guarded("SimpleCanopyModel::getFruitProbeStates", size_t(0), [&]() {
        requireModel(model);
        require(capacity == 0 || out != nullptr, "Output array pointer is null");
        const std::vector<FruitProbeState> states = model->getFruitProbeStates(plantID);
        const size_t n = std::min(capacity, states.size());
        for (size_t i = 0; i < n; i++) {
            const FruitProbeState &s = states[i];
            const float values[9] = {s.position.x, s.position.y, s.position.z, s.diameter, s.weight, s.sunlit_probability, s.sun_fruit_transmittance,
                                     s.temperature_sunlit, s.temperature_shaded};
            std::copy(values, values + 9, out + 9 * i);
        }
        return states.size();
    });
}

PYHELIOS_API void simpleCanopyGetPlantFruitTemperature(SimpleCanopyModel* model, unsigned int plantID, float* floats) {
    guardedVoid("SimpleCanopyModel::getPlantFruitTemperature", [&]() {
        requireModel(model);
        require(floats != nullptr, "Output pointer is null");
        const PlantFruitTemperature t = model->getPlantFruitTemperature(plantID);
        const float values[5] = {t.fruit_count, t.sunlit_fraction, t.mean_temperature, t.mean_sunlit_temperature, t.mean_shaded_temperature};
        std::copy(values, values + 5, floats);
    });
}

PYHELIOS_API float simpleCanopyGetFruitFractionAbove(SimpleCanopyModel* model, unsigned int plantID, float temperature_threshold) {
    return guarded("SimpleCanopyModel::getFruitFractionAbove", 0.f, [&]() {
        requireModel(model);
        return model->getFruitFractionAbove(plantID, temperature_threshold);
    });
}

PYHELIOS_API void simpleCanopyClearFruitProbes(SimpleCanopyModel* model) {
    guardedVoid("SimpleCanopyModel::clearFruitProbes", [&]() {
        requireModel(model);
        model->clearFruitProbes();
    });
}

// ----- Results and cache control ----- //

PYHELIOS_API float simpleCanopyGetCrownSunlitFractionAlt(SimpleCanopyModel* model, unsigned int plantID) {
    return guarded("SimpleCanopyModel::getCrownSunlitFraction_alt", 0.f, [&]() {
        requireModel(model);
        return model->getCrownSunlitFraction_alt(plantID);
    });
}

PYHELIOS_API size_t simpleCanopyGetPlantIDsWithResults(SimpleCanopyModel* model, unsigned int* out, size_t capacity) {
    return guarded("SimpleCanopyModel::getPlantIDsWithResults", size_t(0), [&]() {
        requireModel(model);
        return copyList(model->getPlantIDsWithResults(), out, capacity);
    });
}

PYHELIOS_API float simpleCanopyGetCanopyAbsorbedPerGroundArea(SimpleCanopyModel* model) {
    return guarded("SimpleCanopyModel::getCanopyAbsorbedPerGroundArea", 0.f, [&]() {
        requireModel(model);
        return model->getCanopyAbsorbedPerGroundArea();
    });
}

PYHELIOS_API void simpleCanopyInvalidate(SimpleCanopyModel* model, unsigned int plantID) {
    guardedVoid("SimpleCanopyModel::invalidate", [&]() {
        requireModel(model);
        model->invalidate(plantID);
    });
}

PYHELIOS_API void simpleCanopyInvalidateAll(SimpleCanopyModel* model) {
    guardedVoid("SimpleCanopyModel::invalidateAll", [&]() {
        requireModel(model);
        model->invalidateAll();
    });
}

} // extern "C"

#endif // SIMPLECANOPY_PLUGIN_AVAILABLE
