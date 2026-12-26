// PyHelios C Interface - PlantArchitecture Functions
// Provides procedural plant modeling using plant architecture library

#ifndef PYHELIOS_WRAPPER_PLANTARCHITECTURE_H
#define PYHELIOS_WRAPPER_PLANTARCHITECTURE_H

// Flat layouts shared with pyhelios/wrappers/UPlantArchitectureWrapper.py, which reads them back with
// getPlantArchitectureMarshalLayout() and refuses to marshal through a library built with other sizes.
#define PYHELIOS_JOINT_ID_SIZE 6
#define PYHELIOS_ARTICULATION_LINK_INTS (5 + PYHELIOS_JOINT_ID_SIZE)
#define PYHELIOS_ARTICULATION_JOINT_INTS 3
#define PYHELIOS_ARTICULATION_JOINT_FLOATS 15
#define PYHELIOS_LEAF_SHAPE_FLOATS 13
// getFloralBudState(): per flower or fruit [organ_axis(3), organ_normal(3), FloralPlacement, collision_turn_axis(3), collision_turn_angle]
#define PYHELIOS_FLORAL_ORGAN_STATE_FLOATS 11

#include "pyhelios_wrapper_common.h"

#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE

// Mirror of USDExportParameters (PlantArchitecture.h), shared by the plantarchitecture, physicsengine and robotics wrappers.
// Field order must match CUSDExportParameters in pyhelios/wrappers/UPlantArchitectureWrapper.py. Booleans travel as int.
// segmented_leaf_objIDs (segmented_leaf_count values) is used only when has_segmented_leaf_objIDs is not zero; otherwise
// every leaf is divided. An empty list with has_segmented_leaf_objIDs set divides none.
typedef struct {
    float elastic_modulus;
    float wood_density;
    float damping_time_constant;
    float armature_stability_ratio;
    float physics_steps_per_second;
    float static_friction;
    float dynamic_friction;
    float restitution;
    float organ_spring_stiffness;
    float organ_spring_damping;
    float leaf_mass_per_area;
    float fruit_mass;
    float flower_mass;
    unsigned int solver_position_iterations;
    float min_segment_length;
    unsigned int leaf_segments;
    float leaf_bending_stiffness;
    int has_segmented_leaf_objIDs;
    const unsigned int *segmented_leaf_objIDs;
    unsigned int segmented_leaf_count;
    float petiole_elastic_modulus;
    int gravity_preload;
    float damping_ratio;
    int physx_solver_type; // 0 for "TGS", 1 for "PGS"
    float contact_stiffness;
    float contact_damping;
    float max_joint_velocity;
} PyHeliosUSDExportParameters;

#ifdef __cplusplus
extern "C" {
#endif

// Forward declaration
struct PlantArchitecture;

// PlantArchitecture management functions
PYHELIOS_API PlantArchitecture* createPlantArchitecture(helios::Context* context);
PYHELIOS_API void destroyPlantArchitecture(PlantArchitecture* plantarch);

// Plant library functions
PYHELIOS_API int loadPlantModelFromLibrary(PlantArchitecture* plantarch, const char* plant_label);
PYHELIOS_API unsigned int buildPlantInstanceFromLibrary(PlantArchitecture* plantarch, float* base_position, float age, char** param_keys, float* param_values, int param_count);
PYHELIOS_API int buildPlantCanopyFromLibrary(PlantArchitecture* plantarch, float* canopy_center, float* plant_spacing, int* plant_count, float age, float germination_rate, unsigned int** plant_ids, int* num_plants, char** param_keys, float* param_values, int param_count_params);
PYHELIOS_API int advanceTime(PlantArchitecture* plantarch, float dt);
// Advance a single plant, a subset of plants, or all plants by whole years plus days.
PYHELIOS_API int advanceTimeForPlant(PlantArchitecture* plantarch, unsigned int plantID, float dt);
PYHELIOS_API int advanceTimeForPlants(PlantArchitecture* plantarch, unsigned int* plantIDs, int count, float dt);
PYHELIOS_API int advanceTimeYears(PlantArchitecture* plantarch, int time_step_years, float time_step_days);

// Attraction points steer shoot growth toward targets. plantID < 0 selects the global form.
// Points are a flat array of 3*point_count floats (x,y,z per point).
PYHELIOS_API int enableAttractionPoints(PlantArchitecture* plantarch, int plantID, float* points, int point_count, float view_half_angle_deg, float look_ahead_distance, float attraction_weight);
PYHELIOS_API int disableAttractionPoints(PlantArchitecture* plantarch, int plantID);
PYHELIOS_API int updateAttractionPoints(PlantArchitecture* plantarch, int plantID, float* points, int point_count);
PYHELIOS_API int appendAttractionPoints(PlantArchitecture* plantarch, int plantID, float* points, int point_count);
PYHELIOS_API int setAttractionParameters(PlantArchitecture* plantarch, int plantID, float view_half_angle_deg, float look_ahead_distance, float attraction_weight, float obstacle_reduction_factor);

// Custom plant building functions
PYHELIOS_API unsigned int addPlantInstance(PlantArchitecture* plantarch, float* base_position, float current_age);
PYHELIOS_API int deletePlantInstance(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API unsigned int addBaseStemShoot(PlantArchitecture* plantarch, unsigned int plantID, unsigned int current_node_number, float* base_rotation, float internode_radius, float internode_length_max, float internode_length_scale_factor_fraction, float leaf_scale_factor_fraction, float radius_taper, const char* shoot_type_label);
PYHELIOS_API unsigned int appendShoot(PlantArchitecture* plantarch, unsigned int plantID, int parent_shoot_ID, unsigned int current_node_number, float* base_rotation, float internode_radius, float internode_length_max, float internode_length_scale_factor_fraction, float leaf_scale_factor_fraction, float radius_taper, const char* shoot_type_label);
PYHELIOS_API unsigned int addChildShoot(PlantArchitecture* plantarch, unsigned int plantID, int parent_shoot_ID, unsigned int parent_node_index, unsigned int current_node_number, float* shoot_base_rotation, float internode_radius, float internode_length_max, float internode_length_scale_factor_fraction, float leaf_scale_factor_fraction, float radius_taper, const char* shoot_type_label, unsigned int petiole_index);

// Plant query functions
PYHELIOS_API int getAvailablePlantModels(PlantArchitecture* plantarch, char*** model_names, int* count);
// Shoot type labels. Pass plant_model_name = nullptr and plantID = -1 for the currently loaded
// model, a model name to query one without loading it, or plantID >= 0 for a plant instance.
// Caller frees the result with freeStringArray().
PYHELIOS_API int listShootTypeLabels(PlantArchitecture* plantarch, const char* plant_model_name, int plantID, char*** labels, int* count);
PYHELIOS_API unsigned int* getAllPlantObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);
PYHELIOS_API unsigned int* getAllPlantUUIDs(PlantArchitecture* plantarch, unsigned int plantID, bool include_hidden, int* count);
// Leaf queries. Both return thread-local static storage; do NOT free.
/** @brief PlantArchitecture::getPlantLeafObjectIDsNearFruit(); valid until the next call on this thread */
PYHELIOS_API unsigned int* getPlantLeafObjectIDsNearFruit(PlantArchitecture* plantarch, unsigned int plantID, float distance, unsigned int* count);
PYHELIOS_API unsigned int* getPlantLeafObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);
// *count is set to the number of BASE POSITIONS; the returned buffer holds 3*count floats (x,y,z each).
PYHELIOS_API float* getPlantLeafBases(PlantArchitecture* plantarch, unsigned int plantID, int* count);

// Remaining organ queries. All return thread-local static storage; do NOT free.
// An organ absent at the plant's current growth stage yields *count == 0 and a valid
// (empty) buffer, which is not an error condition -- callers must not treat an empty
// result as a failure. Reproductive organs in particular exist only once the plant
// reaches the corresponding stage.
PYHELIOS_API unsigned int* getPlantPetioleObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);
PYHELIOS_API unsigned int* getPlantPeduncleObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);
PYHELIOS_API unsigned int* getPlantFlowerObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);
PYHELIOS_API unsigned int* getPlantFruitObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);

// Scene-wide organ queries across every plant. Thread-local static storage; do NOT free.
PYHELIOS_API unsigned int* plantArchitectureGetAllUUIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* getAllLeafUUIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* getAllInternodeUUIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* getAllPetioleUUIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* getAllPeduncleUUIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* getAllFlowerUUIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* getAllFruitUUIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* plantArchitectureGetAllObjectIDs(PlantArchitecture* plantarch, int* count);
PYHELIOS_API unsigned int* getAllPlantIDs(PlantArchitecture* plantarch, int* count);

// Shoot topology inspection (read-only). All return thread-local static storage; do NOT free.
PYHELIOS_API unsigned int* getAllPlantShootIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);
PYHELIOS_API void getPlantShootTopology(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int* out);
PYHELIOS_API int* getPlantShootChildIDs(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int* count);
// *count is set to the number of VERTICES; the returned buffer holds 3*count floats (x,y,z per vertex).
PYHELIOS_API float* getPlantShootInternodeVertices(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int* count);
// *count is set to the number of radius values (one per vertex, i.e. equal to the vertex count).
PYHELIOS_API float* getPlantShootInternodeRadii(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int* count);

// Shoot hierarchy accessors (helios-core 1.3.82). Array returns use thread-local static
// storage; do NOT free. Scalar returns use an out-param and report failure via getLastErrorCode().
// Returns the ID of the shoot this shoot grew from, or -1 for the base stem shoot.
PYHELIOS_API int getParentShootID(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
// Branching order: base stem is 0, a branch off it is 1. Axis continuations from appendShoot()
// keep the parent's rank, so this is not the same as getShootDepth().
PYHELIOS_API unsigned int getShootRank(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
// Number of steps through the shoot tree to the base stem shoot, counting axis continuations.
PYHELIOS_API unsigned int getShootDepth(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
// Shoot IDs from the given shoot to the base stem shoot inclusive.
PYHELIOS_API unsigned int* getPathToRoot(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int* count);
// Direct children of a shoot, ordered by the node they attach to. Excludes pruned shoots.
PYHELIOS_API unsigned int* getChildShootIDs(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int* count);
// All descendants depth-first, excluding the shoot itself and any pruned shoots.
PYHELIOS_API unsigned int* getAllDescendantShootIDs(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int* count);
// Shoot IDs grouped by rank. Returned flat, with *group_count groups whose lengths are written
// to *group_sizes (also thread-local static, do NOT free). Group i holds the shoots of rank i, and
// a rank with no live shoots is an empty group, so the group index always equals the rank.
PYHELIOS_API unsigned int* getShootIDsByRank(PlantArchitecture* plantarch, unsigned int plantID, int** group_sizes, int* group_count, int* total_count);
// Parent-to-children map. Parent IDs are written to *parent_ids and the child IDs of parent i are
// the next (*group_sizes)[i] entries of the returned flat child buffer. Only shoots that have
// children appear. All three buffers are thread-local static; do NOT free.
PYHELIOS_API unsigned int* getShootHierarchyMap(PlantArchitecture* plantarch, unsigned int plantID, unsigned int** parent_ids, int** group_sizes, int* parent_count, int* total_children);
// Shoots with no children. Excludes pruned shoots.
PYHELIOS_API unsigned int* getTerminalShootIDs(PlantArchitecture* plantarch, unsigned int plantID, int* count);
// 1 if the shoot was pruned away entirely, 0 if it is live, -1 on error.
PYHELIOS_API int isShootPruned(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);

// Memory cleanup functions
PYHELIOS_API void freeStringArray(char** strings, int count);
PYHELIOS_API void freeIntArray(unsigned int* array);

// Message control
// Prefixed with "plantArchitecture" because the visualizer wrapper already
// exports plain enableMessages/disableMessages with C linkage.
PYHELIOS_API void plantArchitectureEnableMessages(PlantArchitecture* plantarch);
PYHELIOS_API void plantArchitectureDisableMessages(PlantArchitecture* plantarch);

// Ground clipping
PYHELIOS_API void enableGroundClipping(PlantArchitecture* plantarch, float ground_height);

// Collision detection functions
PYHELIOS_API int enableSoftCollisionAvoidance(PlantArchitecture* plantarch, const unsigned int* target_UUIDs, int uuid_count, const unsigned int* target_IDs, int id_count, bool enable_petiole, bool enable_fruit);
PYHELIOS_API void disableCollisionDetection(PlantArchitecture* plantarch);
PYHELIOS_API void setSoftCollisionAvoidanceParameters(PlantArchitecture* plantarch, float view_half_angle_deg, float look_ahead_distance, int sample_count, float inertia_weight);
PYHELIOS_API void setCollisionRelevantOrgans(PlantArchitecture* plantarch, bool include_internodes, bool include_leaves, bool include_petioles, bool include_flowers, bool include_fruit);
PYHELIOS_API int enableSolidObstacleAvoidance(PlantArchitecture* plantarch, const unsigned int* obstacle_UUIDs, int uuid_count, float avoidance_distance, bool enable_fruit_adjustment, bool enable_obstacle_pruning);
PYHELIOS_API int setStaticObstacles(PlantArchitecture* plantarch, const unsigned int* target_UUIDs, int uuid_count);
PYHELIOS_API unsigned int* getPlantCollisionRelevantObjectIDs(PlantArchitecture* plantarch, unsigned int plant_id, int* count);

// File I/O functions
PYHELIOS_API int writePlantMeshVertices(PlantArchitecture* plantarch, unsigned int plantID, const char* filename);
PYHELIOS_API int writePlantStructureXML(PlantArchitecture* plantarch, unsigned int plantID, const char* filename);
PYHELIOS_API int writeQSMCylinderFile(PlantArchitecture* plantarch, unsigned int plantID, const char* filename);
// The WithParameters functions replaced writePlantStructureUSD() and computePlantArticulation(), which took the settings as separate
// values: a library that has only the old ones is reported as out of date instead of ignoring the newer settings.
PYHELIOS_API int writePlantStructureUSDWithParameters(PlantArchitecture* plantarch, unsigned int plantID, const char* filename, const PyHeliosUSDExportParameters* parameters);
PYHELIOS_API int registerGrowthFrame(PlantArchitecture* plantarch, unsigned int plantID, float min_segment_length);
PYHELIOS_API int writePlantGrowthUSD(PlantArchitecture* plantarch, unsigned int plantID, const char* filename, float seconds_per_frame);
PYHELIOS_API int clearGrowthFrames(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API unsigned int getGrowthFrameCount(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API int readPlantStructureXML(PlantArchitecture* plantarch, const char* filename, bool quiet, unsigned int** plant_ids, int* num_plants);

// Parameter management functions
PYHELIOS_API const char* getCurrentShootParametersJSON(PlantArchitecture* plantarch, const char* shoot_type_label);
PYHELIOS_API int defineShootTypeFromJSON(PlantArchitecture* plantarch, helios::Context* context, const char* shoot_type_label, const char* json_params);

// Carbohydrate / nitrogen model parameters (get returns default-constructed template; set applies to a plant)
PYHELIOS_API const char* getDefaultCarbohydrateParametersJSON();
PYHELIOS_API int setPlantCarbohydrateParametersFromJSON(PlantArchitecture* plantarch, unsigned int plantID, const char* json_params);
PYHELIOS_API const char* getDefaultNitrogenParametersJSON();
PYHELIOS_API int setPlantNitrogenParametersFromJSON(PlantArchitecture* plantarch, unsigned int plantID, const char* json_params);

// Phenological control functions
PYHELIOS_API int setPlantPhenologicalThresholds(PlantArchitecture* plantarch, unsigned int plantID, float time_to_dormancy_break, float time_to_flower_initiation, float time_to_flower_opening, float time_to_fruit_set, float time_to_fruit_maturity, float time_to_dormancy, float max_leaf_lifespan, int is_evergreen);
PYHELIOS_API int disablePlantPhenology(PlantArchitecture* plantarch, unsigned int plantID);

// Dormancy control functions
PYHELIOS_API int makePlantDormant(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API int breakPlantDormancy(PlantArchitecture* plantarch, unsigned int plantID);
// Returns 1 if dormant, 0 if not, -1 on error (check the error code to disambiguate).
PYHELIOS_API int isPlantDormant(PlantArchitecture* plantarch, unsigned int plantID);

// Pruning and organ removal functions
// pruneBranch removes the phytomer at node_index and everything distal to it,
// recursing into every child shoot of the pruned nodes.
PYHELIOS_API int pruneBranch(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index);
// harvestPlant removes flowers and fruit only; leaves are left in place.
PYHELIOS_API int harvestPlant(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API int removeShootLeaves(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
PYHELIOS_API int removeShootVegetativeBuds(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
PYHELIOS_API int removeShootFloralBuds(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
PYHELIOS_API int removePlantLeaves(PlantArchitecture* plantarch, unsigned int plantID);

// Plant state query functions
PYHELIOS_API float getPlantAge(PlantArchitecture* plantarch, unsigned int plantID);
// Maximum age in days beyond which the plant stops growing (helios-core 1.3.82).
PYHELIOS_API float getPlantMaxAge(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API int setPlantMaxAge(PlantArchitecture* plantarch, unsigned int plantID, float max_age);
PYHELIOS_API float getPlantHeight(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API float sumPlantLeafArea(PlantArchitecture* plantarch, unsigned int plantID);

// ---- Reconstruction from measured geometry (helios-core 1.3.85) ----
// Build a shoot whose internode path follows caller-supplied node positions (a QSM, a digitized
// skeleton, photogrammetry) instead of being generated from the shoot type's curvature/tortuosity.
// node_positions is a flat array of 3*node_count floats (x,y,z per node, base first); node_radii has
// node_count entries. N+1 nodes define N phytomers. parent_shoot_ID = -1 creates a base stem shoot.
// growth_shoot_type_label selects the two-type overload: NULL or "" grows the shoot with the build type,
// otherwise the named type governs node caps, apical curvature and the type of shoots its buds produce.
// Returns the new shoot ID, or 0 with an error set (check getLastErrorCode()).
PYHELIOS_API unsigned int addShootFromNodePositions(PlantArchitecture* plantarch, unsigned int plantID, int parent_shoot_ID, unsigned int parent_node_index, const float* node_positions, const float* node_radii, int node_count, const char* shoot_type_label, const char* growth_shoot_type_label, unsigned int petiole_index);
// Prescribe the centerline of one petiole from measured node positions (flat 3*node_count floats, base
// first) and radii (node_count entries). The first position is snapped onto the parent internode tip.
// Returns 0 on success, -1 on error.
PYHELIOS_API int setPetioleNodePositions(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, const float* node_positions, const float* node_radii, int node_count);
// Prescribe the base position, orientation and size of every leaf on one petiole. leaf_bases is a flat
// array of 3*leaf_count floats; leaf_rotations is a flat array of 3*leaf_count floats holding
// (pitch, yaw, roll) in RADIANS in the petiole/internode frame (AxisRotation field order); leaf_sizes has
// leaf_count entries. leaf_count must equal the number of leaves already on the petiole.
// leaf_stalk_lengths (helios-core 1.3.97, optional): NULL, or leaf_count stalk (petiolule) lengths in meters.
// leaf_stalk_bases (helios-core 1.3.97, optional): NULL, or a flat array of 3*leaf_count floats giving where
// each leaf's stalk leaves the petiole, in world coordinates. Returns 0 on success, -1 on error.
PYHELIOS_API int setPetioleLeafGeometry(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, const float* leaf_bases, const float* leaf_rotations, const float* leaf_sizes, int leaf_count, const float* leaf_stalk_lengths, const float* leaf_stalk_bases);
// 1 if the shoot was built by addShootFromNodePositions(), 0 if its geometry was generated, -1 on error.
PYHELIOS_API int isShootGeometryPrescribed(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);

// ---- helios-core 1.3.86 additions ----
// Change the number of leaves (leaflets) on one petiole of an existing phytomer, rebuilding them
// procedurally. Call before setPetioleLeafGeometry() for the same petiole. leaf_count must be >= 1.
// Returns 0 on success, -1 on error.
PYHELIOS_API int setPetioleLeafCount(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_count);
// Set the target length of internodes grown at the apex of an existing shoot. A shoot built by
// addShootFromNodePositions() otherwise grows toward the mean of its prescribed internode lengths.
// NOTE: this value is NOT saved by writePlantStructureXML(), so it must be set again after
// readPlantStructureXML(). internode_length_max must be > 0. Returns 0 on success, -1 on error.
PYHELIOS_API int setShootInternodeLengthMax(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, float internode_length_max);

// ---- Bud and apex control ----
// Stop a shoot's apical meristem adding further phytomers, so the shoot no longer extends at its tip.
// This does NOT change the state of any vegetative bud, so the shoot can still throw laterals; pair it
// with removeShootVegetativeBuds() to stop both. Returns 0 on success, -1 on error.
PYHELIOS_API int terminateShootApicalBud(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
// Number of axillary vegetative buds on a shoot, summed over every phytomer and every petiole.
// bud_state filters to buds in that BudState (0=DORMANT, 1=ACTIVE, 2=FLOWER_CLOSED, 3=FLOWER_OPEN,
// 4=FRUITING, 5=DEAD); -1 counts buds in any state. Buds are never erased from a shoot -- only their
// state changes -- so the unfiltered count is stable over the life of the shoot.
// Returns -1 on error, which is why callers must check getLastErrorCode() rather than the sign of the
// result: a count of 0 is a legitimate answer.
PYHELIOS_API int getShootVegetativeBudCount(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, int bud_state);
// Number of leaf compound objects on a plant (NOT primitives -- a leaf built from many triangles counts
// once, and a compound leaf contributes one per leaflet). Returns -1 on error.
PYHELIOS_API int getPlantLeafCount(PlantArchitecture* plantarch, unsigned int plantID);

// ---- helios-core 1.3.87 additions ----
// Leaf angle distribution tracking. Where setPlantLeafAngleDistribution() re-aims every leaf of a
// finished plant in one shot, these steer the distribution through growth: each leaf is given a target
// as it emerges and turns onto it while it expands, so a fully grown leaf never moves again.
//
// lambda_degrees trades filling the distribution against keeping each leaf near the angle the model
// gave it: 0 leaves the plant unchanged, and values of order 180 match the distribution as closely as
// the growing plant allows. Enabling tracking on an already-tracked plant replaces the target, so the
// target may be varied over the plant's life.
//
// All return 0 on success, -1 on error.
PYHELIOS_API int enablePlantLeafAngleDistributionTracking(PlantArchitecture* plantarch, unsigned int plantID, float Beta_mu_inclination, float Beta_nu_inclination, float eccentricity,
                                                          float ellipse_rotation_degrees, float lambda_degrees);
// Multi-plant form of the above. plantIDs holds count entries.
PYHELIOS_API int enablePlantLeafAngleDistributionTrackingMulti(PlantArchitecture* plantarch, const unsigned int* plantIDs, int count, float Beta_mu_inclination, float Beta_nu_inclination,
                                                               float eccentricity, float ellipse_rotation_degrees, float lambda_degrees);
// Steer inclination only, leaving azimuth to the procedural model.
PYHELIOS_API int enablePlantLeafElevationAngleDistributionTracking(PlantArchitecture* plantarch, unsigned int plantID, float Beta_mu_inclination, float Beta_nu_inclination, float lambda_degrees);
// Steer azimuth only, leaving inclination to the procedural model.
PYHELIOS_API int enablePlantLeafAzimuthAngleDistributionTracking(PlantArchitecture* plantarch, unsigned int plantID, float eccentricity, float ellipse_rotation_degrees, float lambda_degrees);
// Stop steering. Leaves already steered keep the orientation they reached; leaves emerging afterward
// are left where the procedural model puts them.
PYHELIOS_API int disablePlantLeafAngleDistributionTracking(PlantArchitecture* plantarch, unsigned int plantID);
// 1 if tracking is in effect for this plant, 0 if not, -1 on error.
PYHELIOS_API int isPlantLeafAngleDistributionTrackingEnabled(PlantArchitecture* plantarch, unsigned int plantID);

// Per-phytomer petiole and leaf growth-target control. node_index selects the phytomer within the
// shoot and petiole_index the petiole within that phytomer. All return 0 on success, -1 on error,
// except getPetioleLengthAt(), which returns a negative value on error.
//
// Current arclength (m) of one petiole's centerline. This is the length right now, not the mature
// length it is growing toward, and bending does not change it. Returns -1 on error.
PYHELIOS_API float getPetioleLengthAt(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index);
// Mean current arclength (m) over every petiole on the phytomer; 0 if it has none. Returns -1 on error.
PYHELIOS_API float getPhytomerPetioleLength(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index);
// Scale the fully-elongated length every petiole on the phytomer is growing toward, leaving their
// present lengths where they are. scale_factor must be > 0.
PYHELIOS_API int scalePetioleMaxLength(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float scale_factor);
// Set one petiole's current length as a fraction of its fully-elongated length, leaving the leaves it
// carries at the size they are. The leaves ride out along the petiole as it lengthens.
PYHELIOS_API int setPetioleScaleFraction(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, float petiole_scale_factor_fraction);
// Set one petiole's length and its leaves' size together, each as a fraction of its own fully-elongated
// value, in a single pass.
PYHELIOS_API int setPetioleAndLeafScaleFraction(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index,
                                                float petiole_scale_factor_fraction, float leaf_scale_factor_fraction);
// Scale the size every leaf on the phytomer is expanding toward, leaving the blades where they are:
// the expansion fraction moves the other way, so a full-grown leaf given a larger target becomes a
// partly-expanded leaf of the same size. scale_factor must be > 0.
PYHELIOS_API int scaleLeafSizeMax(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float scale_factor);
// Re-aim one leaf's blade onto target_normal (world coordinates, need not be normalized), writing the
// angles back onto the phytomer so the new orientation survives a writePlantStructureXML() /
// readPlantStructureXML() round trip. The leaf must have geometry in the Context.
PYHELIOS_API int setLeafNormal(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index,
                               float nx, float ny, float nz);
// Bend one petiole, and the leaves it carries, under its leaflets' weight for the leaf's current size
// and the petiole's age. Always computed from the recorded rest shape rather than the current shape, so
// repeated calls do not accumulate. A no-op for a rigid petiole (petiole.flexibility unset), a petiole
// whose centerline was prescribed, one carrying a prescribed leaf, or when neither the load nor the
// compliance has changed since the last call.
PYHELIOS_API int bendPetioleUnderLeafWeight(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index);
// Record one petiole's current centerline as its undeformed rest shape, and mark it as needing to be
// bent again. Call after replacing a centerline wholesale so bendPetioleUnderLeafWeight() bends from
// the new shape.
PYHELIOS_API int recordPetioleRestShape(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index);

// ---- Posing a finished plant ----
// Re-aim every leaf of the given plants so that inclination follows a Beta distribution, realized over
// the plants as a whole. With set_azimuth nonzero, azimuth is also made to follow an ellipsoidal
// distribution; otherwise eccentricity and ellipse_rotation_degrees are ignored and azimuths are kept.
// Leaves are assigned targets by quantile of their current angle, so repeated calls keep the same leaf
// ordering. plantIDs holds count entries. Returns 0 on success, -1 on error.
PYHELIOS_API int setPlantLeafAngleDistribution(PlantArchitecture* plantarch, const unsigned int* plantIDs, int count, float Beta_mu_inclination, float Beta_nu_inclination, int set_azimuth,
                                               float eccentricity, float ellipse_rotation_degrees);
// bendPetioleUnderLeafWeight() for a petiole whose leaves have been posed (by setLeafNormal(),
// setPlantLeafAngleDistribution() or setPetioleLeafGeometry()), which it otherwise leaves alone. The posed
// leaves are carried along the petiole and turned with it like generated ones. Returns 0 on success, -1 on error.
PYHELIOS_API int bendPetioleWithPosedLeavesUnderLeafWeight(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index);
// Bending flexibility of the petioles of one phytomer, which is drawn from petiole.flexibility when the
// phytomer is created and held for its life. Returns -1 on error.
PYHELIOS_API float getPetioleFlexibility(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index);
// Replace that flexibility (>= 0). Geometry is not moved until bendPetioleUnderLeafWeight() is called,
// which does nothing at a flexibility of zero, so a bent petiole is straightened with a small positive
// value rather than zero. Returns 0 on success, -1 on error.
PYHELIOS_API int setPetioleFlexibility(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float flexibility);

// ---- Built-geometry organ queries (helios-core 1.3.85) ----
// Measured from the geometry actually built, one entry per organ, visited shoot by shoot and then
// phytomer by phytomer. All return thread-local static storage; do NOT free.
// One-sided area (m^2) of each leaf at its present size; leaves without geometry are omitted.
PYHELIOS_API float* getPlantLeafAreas(PlantArchitecture* plantarch, unsigned int plantID, int* count);
// Length (m) of each internode measured along its built node positions; one entry per phytomer.
PYHELIOS_API float* getPlantInternodeLengths(PlantArchitecture* plantarch, unsigned int plantID, int* count);
// Inclination (degrees, 0 = horizontal, folded to [0,90]) of each leaf from its area-weighted normal.
PYHELIOS_API float* getPlantLeafInclinations(PlantArchitecture* plantarch, unsigned int plantID, int* count);

// ---- Phytomer creation callback (helios-core 1.3.88) ----
// Called once for each new phytomer, after the plugin has attached it to its shoot, so the callback may address it
// through the per-phytomer functions below. node_index is the phytomer's index on its shoot; shoot_node_index is the
// plugin's own argument, which at initial build is the shoot's node count rather than the index. Return 0 on
// success; any other value makes the enclosing native call fail.
typedef int (*PyheliosPhytomerCreationCallback)(unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int shoot_node_index, unsigned int parent_shoot_node_index,
                                                unsigned int shoot_max_nodes, float plant_age);
// Install callback as the creation function of an existing shoot type, replacing any function it had (including a
// library one); NULL restores the function the type had before a callback was first installed. Shoots created earlier
// keep the function they were created with, except that one created with a callback installed looks the callback up
// by label when called, so replacing or clearing it (restoring the original) takes effect for those shoots too.
PYHELIOS_API int setPhytomerCreationFunction(PlantArchitecture* plantarch, const char* shoot_type_label, PyheliosPhytomerCreationCallback callback);

// ---- Per-timestep phytomer callback ----
// Called for every phytomer of the shoot type on every advanceTime sub-step, after the phytomer's age has been
// advanced. node_index is the phytomer's index on its shoot and phytomer_age its age in days. Return 0 on success;
// any other value makes the enclosing native call fail.
typedef int (*PyheliosPhytomerCallback)(unsigned int plantID, unsigned int shootID, unsigned int node_index, float phytomer_age);
// Install callback as the per-timestep callback of an existing shoot type, replacing any function it had (including
// a library one); NULL restores the function the type had before a callback was first installed. The function is
// copied into each phytomer when it is created, so phytomers created earlier keep the function they were created
// with, except that one created with a callback installed looks the callback up by label when called, so replacing
// or clearing it (restoring the original) takes effect for those phytomers too.
PYHELIOS_API int setPhytomerCallbackFunction(PlantArchitecture* plantarch, const char* shoot_type_label, PyheliosPhytomerCallback callback);

// ---- Python fruit and flower prototype functions ----
// Called whenever the plugin needs a new fruit or flower prototype for the shoot type: once per unique prototype
// (InflorescenceParameters::unique_prototypes), or for every organ when that is zero. The callback builds the
// prototype's geometry in the Context it was installed with (unit size, base at the origin, axis along +x) and writes
// the ID of the object holding it to objID_out. The build parameters are the plant's sampled organ build parameters,
// count name/value pairs valid only during the call. flower_is_open is 1 for an open flower. Return 0 on success;
// any other value makes the enclosing native call fail.
typedef int (*PyheliosFruitPrototypeCallback)(unsigned int subdivisions, const char* const* parameter_names, const float* parameter_values, unsigned int count, unsigned int* objID_out);
typedef int (*PyheliosFlowerPrototypeCallback)(unsigned int subdivisions, int flower_is_open, const char* const* parameter_names, const float* parameter_values, unsigned int count,
                                               unsigned int* objID_out);
// Install callback as the fruit (flower) prototype function of an existing shoot type. Each install binds the callback
// to one of 32 slots, freed only when the PlantArchitecture is destroyed, so shoots created earlier and prototypes the
// plugin has already cached keep the function they were made with. The type's parameters name the function
// "PythonFruitPrototype_<slot>" ("PythonFlowerPrototype_<slot>"), and parameters carrying that name may define
// other shoot types, which then share the function. NULL restores the function the type had before a callback was
// first installed on it.
PYHELIOS_API int setFruitPrototypeFunction(PlantArchitecture* plantarch, helios::Context* context, const char* shoot_type_label, PyheliosFruitPrototypeCallback callback);
PYHELIOS_API int setFlowerPrototypeFunction(PlantArchitecture* plantarch, helios::Context* context, const char* shoot_type_label, PyheliosFlowerPrototypeCallback callback);

// ---- Library phytomer creation and callback functions by name ----
// The functions the library plant models use (declared in Assets.h, e.g. "AlmondPhytomerCreationFunction",
// "GrapevinePhytomerCallbackFunction") can be installed on any existing shoot type by name, replacing whatever
// function it had, including a Python callback. An unknown or empty name sets PYHELIOS_ERROR_INVALID_PARAMETER.
PYHELIOS_API int setPhytomerCreationFunctionByName(PlantArchitecture* plantarch, const char* shoot_type_label, const char* function_name);
PYHELIOS_API int setPhytomerCallbackFunctionByName(PlantArchitecture* plantarch, const char* shoot_type_label, const char* function_name);
// Name of the library function a shoot type currently carries; "" if it has none or carries a function that is not a
// library one (a Python callback). NULL on error.
PYHELIOS_API const char* getPhytomerCreationFunctionName(PlantArchitecture* plantarch, const char* shoot_type_label);
PYHELIOS_API const char* getPhytomerCallbackFunctionName(PlantArchitecture* plantarch, const char* shoot_type_label);
// Names accepted by the two setters above, separated by newlines.
PYHELIOS_API const char* getLibraryPhytomerCreationFunctionNames();
PYHELIOS_API const char* getLibraryPhytomerCallbackFunctionNames();

// ---- Per-phytomer growth targets (helios-core 1.3.88) ----
// Out-of-range node, petiole and leaf indices set PYHELIOS_ERROR_INVALID_PARAMETER. Return 0 on success, -1 on error.
// Set the fully-elongated length (m) of one internode; the present length is rescaled only if it exceeds the new target.
PYHELIOS_API int setInternodeMaxLength(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float length);
// Scale the fully-elongated length of one internode; the present length is rescaled only if it exceeds the new target.
PYHELIOS_API int scaleInternodeMaxLength(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float scale_factor);
// Scale every leaf on the phytomer, both its present geometry and the size it is expanding toward.
PYHELIOS_API int scaleLeafPrototypeScale(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float scale_factor);
// As above, for the leaves of one petiole.
PYHELIOS_API int scaleLeafPrototypeScaleAt(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, float scale_factor);

// ---- Live phyllotaxy (helios-core 1.3.88) ----
// Set the phyllotactic angle (degrees) the shoot's next phytomers draw from: a constant when use_normal is 0,
// otherwise normal(mean, std_dev), which draws from the Context generator even when std_dev is 0.
PYHELIOS_API int setShootPhyllotacticAngle(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, float mean_degrees, float std_dev_degrees, int use_normal);

// ---- Per-phytomer readouts (helios-core 1.3.88) ----
// Scalars return -1 on error. Arrays return thread-local static storage (do NOT free) with *count set; vec3 arrays
// are flattened x,y,z and *count is the number of vec3 values.
PYHELIOS_API float getPhytomerAge(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index);
PYHELIOS_API float getInternodeLength(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index);
// Radius (m) at the base of the internode.
PYHELIOS_API float getInternodeRadius(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index);
PYHELIOS_API float* getInternodeNodePositions(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, int* count);
// Unit axis at stem_fraction (0 = base, 1 = tip) written to axis[3].
PYHELIOS_API int getInternodeAxisVector(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float stem_fraction, float* axis);
PYHELIOS_API int getPetioleAxisVector(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, float stem_fraction, unsigned int petiole_index,
                                      float* axis);
PYHELIOS_API float* getPetioleVertices(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, int* count);
PYHELIOS_API float* getPetioleRadii(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, int* count);
// Layout: [petiole_count, leaves_on_petiole_0, ..., leaves_on_petiole_{n-1}, objID...]; *count is the total length.
PYHELIOS_API unsigned int* getPhytomerLeafObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, int* count);
PYHELIOS_API int getLeafBasePosition(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index,
                                     float* position);

// ---- Per-model leaf inclination distribution and plant nitrogen (helios-core 1.3.88) ----
// Writes (mu, nu) to mu_nu[2]; (0, 0) when the model declares none.
PYHELIOS_API int getPlantModelLeafInclinationDistribution(PlantArchitecture* plantarch, const char* plant_model_name, float* mu_nu);
// Both positive sets the distribution, both zero clears it.
PYHELIOS_API int setPlantModelLeafInclinationDistribution(PlantArchitecture* plantarch, const char* plant_model_name, float Beta_mu_inclination, float Beta_nu_inclination);
// 1 if declared, 0 if not, -1 on error.
PYHELIOS_API int doesPlantModelDeclareLeafInclinationDistribution(PlantArchitecture* plantarch, const char* plant_model_name);
// Nitrogen (g N) in the plant's available pool; -1 on error.
PYHELIOS_API float getPlantAvailableNitrogen(PlantArchitecture* plantarch, unsigned int plantID);

// ---- helios-core 1.3.89 additions ----
// One-sided blade area (m^2) of a leaf object, excluding petiolule primitives; -1 on error.
PYHELIOS_API float getLeafBladeArea(PlantArchitecture* plantarch, unsigned int leaf_objID);
// Local light exposure in [0,1] from the plant's shadow-propagation grid at a world position (3 floats); -1 on error.
PYHELIOS_API float getShadowLightExposureAtPoint(PlantArchitecture* plantarch, unsigned int plantID, const float* position);
// One realization of PhytomerParameters::resample(), drawn with the Context's generator: every distributed
// field of the input phytomer-parameters JSON comes back as a constant holding its draw. nullptr on error.
PYHELIOS_API const char* resamplePhytomerParametersJSON(helios::Context* context, const char* json_params);

// ---- helios-core 1.3.93 additions ----
// Light exposure in [0,1] at a world position (3 floats) from the shadow grid captured at the plant's most recent
// seasonal peak canopy; -1 on error.
PYHELIOS_API float getSeasonPeakLightExposureAtPoint(PlantArchitecture* plantarch, unsigned int plantID, const float* position);
// Build parameter names a library model accepts, newline-separated; *count is the number of names ("" when none). nullptr on error.
PYHELIOS_API const char* getPlantModelBuildParameterNames(PlantArchitecture* plantarch, const char* plant_model_name, int* count);
// Build parameters a plant was built with: *names_out receives the newline-separated names and the return value
// the matching values; *count is the number of parameters. nullptr (with *count 0) when there are none or on error.
PYHELIOS_API float* getPlantBuildParameters(PlantArchitecture* plantarch, unsigned int plantID, const char** names_out, int* count);

// ---- helios-core 1.3.95 additions ----
// Regenerate one petiole of an existing phytomer from its own pitch (degrees off the internode), curvature (degrees per
// meter), length (m) and the world direction it leans toward (3 floats), and rebuild its leaves on it. 0 on success, -1 on error.
PYHELIOS_API int setPetioleShape(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, const float* outward_direction, float pitch_degrees, float curvature, float length);
// Rebuild one petiole's leaflets with their own count, leaflet_offset, leaflet_scale and prototype_scale. 0 on success, -1 on error.
// intercalary_leaflet_scale (helios-core 1.3.96): negative keeps the phytomer's current value; zero for a leaf with none
PYHELIOS_API int setPetioleLeaflets(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_count, float leaflet_offset, float leaflet_scale, float prototype_scale, float intercalary_leaflet_scale);
// Rebuild one petiole's leaflets turned by their own pitch, yaw and roll (degrees). 0 on success, -1 on error.
PYHELIOS_API int setPetioleLeafletAngles(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, float pitch_degrees, float yaw_degrees, float roll_degrees);
// Rebuild one petiole's leaflets with their own aspect ratio, longitudinal and lateral curvature and midrib fold. 0 on success, -1 on error.
PYHELIOS_API int setPetioleLeafShape(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, float aspect_ratio, float longitudinal_curvature, float lateral_curvature, float midrib_fold_fraction);
// Rebuild one petiole's leaflets each turned by its own (pitch, yaw, roll) offset in degrees: three arrays of count floats,
// count the petiole's number of leaflets. 0 on success, -1 on error.
PYHELIOS_API int setPetioleLeafletAngleOffsets(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, const float* pitch_degrees, const float* yaw_degrees, const float* roll_degrees, unsigned int count);
// Make every leaf of a plant use at least the given image of LeafPrototype::leaf_texture_series. 0 on success, -1 on error.
PYHELIOS_API int setPlantMinimumLeafTextureStage(PlantArchitecture* plantarch, unsigned int plantID, unsigned int stage);
// Write the plant's minimum leaf texture stage to *stage. 0 on success, -1 on error.
PYHELIOS_API int getPlantMinimumLeafTextureStage(PlantArchitecture* plantarch, unsigned int plantID, unsigned int* stage);
// Static PlantArchitecture::generateLeafTextureStages(); needs no PlantArchitecture or Context. options_json is a JSON object
// with any of "senescence_colors" ([[r,g,b],...]), "senesced_textures" ([path,...]), "onset_map", "patchiness",
// "transition_width", "noise_seed"; omitted keys keep the LeafTextureStageOptions defaults (nullptr or "" for all defaults).
// Returns a JSON array of the stage image paths (stage 0 is the leaf texture); nullptr on error.
PYHELIOS_API const char* generateLeafTextureStages(const char* leaf_texture, const char* output_directory, unsigned int stage_count, const char* options_json);

// ---- Plant-level queries ----
// "dormant", "vegetative", "reproductive" or "senescent"; nullptr on error.
PYHELIOS_API const char* determinePhenologyStage(PlantArchitecture* plantarch, unsigned int plantID);
// Plant model label the plant was built from; nullptr on error.
PYHELIOS_API const char* getPlantName(PlantArchitecture* plantarch, unsigned int plantID);
// Current node count of one shoot; 0 on error (check getLastErrorCode()).
PYHELIOS_API unsigned int getShootNodeCount(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID);
// Vertical extent of the base stem (plus any same-rank shoot appended to it); -1 on error.
PYHELIOS_API float getPlantStemHeight(PlantArchitecture* plantarch, unsigned int plantID);
// Writes the plant's base position (3 floats); 0 on success, -1 on error.
PYHELIOS_API int getPlantBasePosition(PlantArchitecture* plantarch, unsigned int plantID, float* position);
// Base positions of several plants as x,y,z triples; *count is the number of positions. nullptr on error.
PYHELIOS_API float* getPlantBasePositions(PlantArchitecture* plantarch, const unsigned int* plantIDs, int plant_count, int* count);
// Sets the base position (3 floats), translating a plant that already has shoots. 0 on success, -1 on error.
PYHELIOS_API int setPlantBasePosition(PlantArchitecture* plantarch, unsigned int plantID, const float* position);
// Internode (tube) object IDs of a plant; a non-null shoot_type_label restricts them to shoots of that type. nullptr on error.
PYHELIOS_API unsigned int* getPlantInternodeObjectIDs(PlantArchitecture* plantarch, unsigned int plantID, const char* shoot_type_label, int* count);
// Leaf-area-weighted histogram of leaf inclination (Nbins bins over 0-90 deg) or azimuth (0-360 deg) pooled over
// plant_count plants; *count is Nbins. nullptr on error.
PYHELIOS_API float* getPlantLeafInclinationAngleDistribution(PlantArchitecture* plantarch, const unsigned int* plantIDs, int plant_count, unsigned int Nbins, int normalize, int* count);
PYHELIOS_API float* getPlantLeafAzimuthAngleDistribution(PlantArchitecture* plantarch, const unsigned int* plantIDs, int plant_count, unsigned int Nbins, int normalize, int* count);

// Nitrogen model controls. Leaf N per area and the plant stress factor are written as the object data
// "leaf_nitrogen_gN_m2" and "nitrogen_stress_factor" by advanceTime() while the model is enabled.
// Each returns 0 on success, -1 on error (isNitrogenModelEnabled: 1 or 0, -1 on error).
PYHELIOS_API int enableNitrogenModel(PlantArchitecture* plantarch);
PYHELIOS_API int disableNitrogenModel(PlantArchitecture* plantarch);
PYHELIOS_API int isNitrogenModelEnabled(PlantArchitecture* plantarch);
// initial_leaf_N_area is the leaf nitrogen content per unit leaf area (g N/m^2) every existing leaf starts at.
PYHELIOS_API int initializeNitrogenPools(PlantArchitecture* plantarch, float initial_leaf_N_area);
PYHELIOS_API int initializePlantNitrogenPools(PlantArchitecture* plantarch, unsigned int plantID, float initial_leaf_N_area);
// amount_gN (g N) is added to each plant, split between its root and available pools.
PYHELIOS_API int addPlantNitrogen(PlantArchitecture* plantarch, unsigned int plantID, float amount_gN);
PYHELIOS_API int addPlantsNitrogen(PlantArchitecture* plantarch, const unsigned int* plantIDs, int plant_count, float amount_gN);

// Progress callback
PYHELIOS_API void plantarch_setProgressCallback(PlantArchitecture* pa_ptr, void (*callback)(float, const char*));

// Cancellation flag — set before a build/canopy/advanceTime call so a non-zero
// flag (written from another thread) stops the build between plants/timesteps.
PYHELIOS_API void plantarch_setCancelFlag(PlantArchitecture* pa_ptr, volatile int* flag);

//=============================================================================
// helios-core 1.3.96: leaf roll, leaf shape, fruit-branch collision avoidance, nitrogen pools
//=============================================================================

PYHELIOS_API int setPetioleLeafRoll(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, float roll_fraction);
PYHELIOS_API int setPlantLeafRoll(PlantArchitecture* plantarch, unsigned int plantID, float roll_fraction);

/**
 * @brief Get the blade shape a leaf currently has (Phytomer::getLeafShape)
 * @param values Output: PYHELIOS_LEAF_SHAPE_FLOATS (13) floats {aspect_ratio, midrib_fold_fraction, longitudinal_curvature, longitudinal_curvature_exponent,
 *        lateral_curvature, petiole_roll, wave_period, wave_amplitude, roll_fraction, lattice_offset.x, lattice_offset.y, lattice_offset.z,
 *        sweep_curvature (helios-core 1.3.101)}
 * @param subdivisions Output: 2 uints {subdivisions_x, subdivisions_y}
 */
PYHELIOS_API int getLeafShape(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index, float* values, unsigned int* subdivisions);

/** @brief Rebuild one leaf's blade to a new shape in its existing object (Phytomer::reshapeLeaf); same layout as getLeafShape */
PYHELIOS_API int reshapeLeaf(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index, const float* values, const unsigned int* subdivisions);

PYHELIOS_API int enableFruitBranchCollisionAvoidance(PlantArchitecture* plantarch);
PYHELIOS_API int disableFruitBranchCollisionAvoidance(PlantArchitecture* plantarch);
PYHELIOS_API int setFruitBranchCollisionParameters(PlantArchitecture* plantarch, float max_swing_deg, float candidate_refresh_days, float clearance, float settle_rate_deg_per_day);

PYHELIOS_API int enablePlantLeafElevationAngleDistributionTrackingMultiple(PlantArchitecture* plantarch, const unsigned int* plantIDs, unsigned int count, float Beta_mu_inclination, float Beta_nu_inclination, float lambda_degrees);

PYHELIOS_API float getPlantFruitNitrogen(PlantArchitecture* plantarch, unsigned int plantID);
PYHELIOS_API float getPlantRootNitrogen(PlantArchitecture* plantarch, unsigned int plantID);

//=============================================================================
// helios-core 1.3.97: appended measured shoots and in-place reshape query
//=============================================================================

// Append a shoot whose internode path follows measured node positions, continuing the axis of its parent shoot
// (PlantArchitecture::appendShootFromNodePositions). node_positions is a flat array of 3*node_count floats (base first),
// node_radii has node_count entries. growth_shoot_type_label NULL or "" grows the shoot with the build type.
// Returns the new shoot ID, or 0 with an error set (check getLastErrorCode()).
PYHELIOS_API unsigned int appendShootFromNodePositions(PlantArchitecture* plantarch, unsigned int plantID, int parent_shoot_ID, const float* node_positions, const float* node_radii, int node_count, const char* shoot_type_label, const char* growth_shoot_type_label);

/**
 * @brief Whether reshapeLeaf would keep the leaf's primitives for a new shape (Phytomer::canReshapeLeafInPlace)
 * @param values PYHELIOS_LEAF_SHAPE_FLOATS (13) floats in the getLeafShape layout
 * @param subdivisions 2 uints {subdivisions_x, subdivisions_y}
 * @param result Output: 1 if the primitives would be kept, 0 if the blade would be re-meshed
 * @return 0 on success, -1 on error
 */
PYHELIOS_API int canReshapeLeafInPlace(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index, const float* values, const unsigned int* subdivisions, int* result);

//=============================================================================
// helios::collision closest-point queries (collisiondetection CollisionGeometry.h, helios-core 1.3.96).
// Compiled here because the plantarchitecture plug-in always links collisiondetection.
// Points are passed as float[3].
//=============================================================================

/** @brief Closest points between segments p1-q1 and p2-q2; returns the squared distance between them */
PYHELIOS_API float collisionClosestPointsOnSegments(const float* p1, const float* q1, const float* p2, const float* q2, float* closest1, float* closest2);

/** @brief Closest point of triangle a-b-c to point p, written to out */
PYHELIOS_API void collisionClosestPointOnTriangle(const float* p, const float* a, const float* b, const float* c, float* out);

/** @brief Closest points between segment p-q and triangle a-b-c; returns the squared distance between them */
PYHELIOS_API float collisionClosestPointsSegmentTriangle(const float* p, const float* q, const float* a, const float* b, const float* c, float* on_segment, float* on_triangle);

//=============================================================================
// helios-core 1.3.98: plant joint poses and articulation
// joint = 6 uints [type, shootID, node_index, petiole_index, bud_index, flower_index] (flower_index since 1.3.101)
// pose  = 6 floats [pitch_degrees, yaw_degrees, roll_degrees, length_scale, bend_degrees, bend_lateral_degrees] (bends since 1.3.99)
// frame = 13 floats [pivot(3), parent_axis(3), organ_axis(3), pitch_axis(3), length]
//=============================================================================

/** @brief PlantArchitecture::getPlantJoints(); returns PYHELIOS_JOINT_ID_SIZE*count uints, valid until the next call on this thread */
PYHELIOS_API unsigned int* getPlantJoints(PlantArchitecture* plantarch, unsigned int plantID, unsigned int* count);
/** @brief PlantArchitecture::getPlantJointFrame() into frame_out[13] */
PYHELIOS_API int getPlantJointFrame(PlantArchitecture* plantarch, unsigned int plantID, const unsigned int* joint, float* frame_out);
/** @brief PlantArchitecture::setPlantJointPose() */
PYHELIOS_API int setPlantJointPose(PlantArchitecture* plantarch, unsigned int plantID, const unsigned int* joint, const float* pose);
/** @brief PlantArchitecture::setPlantJointPoses(); joints is PYHELIOS_JOINT_ID_SIZE*count uints, poses 6*count floats */
PYHELIOS_API int setPlantJointPoses(PlantArchitecture* plantarch, unsigned int plantID, const unsigned int* joints, const float* poses, unsigned int count);
/** @brief PlantArchitecture::setPlantJointLength() */
PYHELIOS_API int setPlantJointLength(PlantArchitecture* plantarch, unsigned int plantID, const unsigned int* joint, float length);
/** @brief PlantArchitecture::setShootNodePositions(); node_positions is 3*node_count floats */
PYHELIOS_API int setShootNodePositions(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, const float* node_positions, unsigned int node_count);
/** @brief PlantArchitecture::getPlantJointPose() into pose_out[6] */
PYHELIOS_API int getPlantJointPose(PlantArchitecture* plantarch, unsigned int plantID, const unsigned int* joint, float* pose_out);
/** @brief PlantArchitecture::isPlantPosed(); 1, 0, or -1 on error */
PYHELIOS_API int isPlantPosed(PlantArchitecture* plantarch, unsigned int plantID);
/** @brief PlantArchitecture::resetPlantPose() */
PYHELIOS_API int resetPlantPose(PlantArchitecture* plantarch, unsigned int plantID);
/** @brief PlantArchitecture::bakePlantPose() */
PYHELIOS_API int bakePlantPose(PlantArchitecture* plantarch, unsigned int plantID);

/** @brief PlantArchitecture::getPlantArticulation(); caches the result on this thread */
PYHELIOS_API int computePlantArticulationWithParameters(PlantArchitecture* plantarch, unsigned int plantID, const PyHeliosUSDExportParameters* parameters,
                                                        unsigned int* link_count, unsigned int* joint_count);
/** @brief Copy cached links: link_ints[PYHELIOS_ARTICULATION_LINK_INTS*n] = [type, parent, source_objID, joint(6), leaf_segment, leaf_segment_count], link_floats[14*n] */
PYHELIOS_API int copyPlantArticulationLinks(int* link_ints, float* link_floats, unsigned int link_count);
/** @brief Triangle corners of a segment of a divided leaf (3 floats each, three corners per triangle); valid until the next call on this thread */
PYHELIOS_API const float* getPlantArticulationLinkTriangles(unsigned int link_index, unsigned int* corner_count);
/** @brief Indices of the leaf's mesh vertices that move with a segment; valid until the cache is computed again or cleared */
PYHELIOS_API const unsigned int* getPlantArticulationLinkVertices(unsigned int link_index, unsigned int* vertex_count);
/** @brief Name of a cached link; returns its full length */
PYHELIOS_API int getPlantArticulationLinkName(unsigned int link_index, char* buffer, int buffer_size);
/** @brief Copy cached joints: joint_ints[PYHELIOS_ARTICULATION_JOINT_INTS*n], joint_floats[PYHELIOS_ARTICULATION_JOINT_FLOATS*n] */
PYHELIOS_API int copyPlantArticulationJoints(int* joint_ints, float* joint_floats, unsigned int joint_count);
/** @brief Release the cached articulation of this thread */
PYHELIOS_API void clearPlantArticulationCache();

//=============================================================================
// helios-core 1.3.99: phenological spread, per-leaf droop, prescribed blade midribs, petiole tip positioning
// Points and normals are flat arrays of 3*count floats.
//=============================================================================

/** @brief PlantArchitecture::setPlantPhenologicalSpread() */
PYHELIOS_API int setPlantPhenologicalSpread(PlantArchitecture* plantarch, unsigned int plantID, float budbreak_duration, float flowering_duration, float fruit_maturity_duration);
/** @brief PlantArchitecture::setLeafDroop(); droops is 0 or 1 */
PYHELIOS_API int setLeafDroop(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index, int droops);
/** @brief PlantArchitecture::doesLeafDroop(); 1, 0, or -1 on error */
PYHELIOS_API int doesLeafDroop(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index);
/** @brief PlantArchitecture::setLeafMidrib() with rolls (radians); roll_count is 0 or point_count */
PYHELIOS_API int setLeafMidribWithRolls(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index,
                                        const float* midrib, unsigned int point_count, const float* rolls, unsigned int roll_count);
/** @brief PlantArchitecture::setLeafMidrib() with upper-side normals */
PYHELIOS_API int setLeafMidribWithNormals(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index,
                                          const float* midrib, unsigned int point_count, const float* normals, unsigned int normal_count);
/** @brief PlantArchitecture::getLeafMidrib(); returns 7*count floats [position(3), normal(3), roll] per station, valid until the next call on this thread */
PYHELIOS_API float* getLeafMidrib(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index, unsigned int* count);
/** @brief PlantArchitecture::clearLeafMidrib() */
PYHELIOS_API int clearLeafMidrib(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index);
/** @brief PlantArchitecture::hasLeafMidrib(); 1, 0, or -1 on error */
PYHELIOS_API int hasLeafMidrib(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int leaf_index);
/** @brief PlantArchitecture::setGeometryUpdateScheduling(); force_update_on_collision is 0 or 1 */
PYHELIOS_API int setGeometryUpdateScheduling(PlantArchitecture* plantarch, int update_frequency, int force_update_on_collision);
/** @brief PlantArchitecture::setPetioleTipPosition(); tip_position is float[3] */
PYHELIOS_API int setPetioleTipPosition(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, const float* tip_position);

//=============================================================================
// helios-core 1.3.101: floral bud prescription, leaf sweep, self-intersection pruning, leaf PAR.
// A floral bud is addressed by (shootID, node_index, petiole_index, bud_index), as in its PLANT_JOINT_PEDUNCLE joint.
//=============================================================================

/** @brief Sizes of the flat layouts this library marshals: joint IDs (PYHELIOS_JOINT_ID_SIZE uints) and LeafShapeValues (PYHELIOS_LEAF_SHAPE_FLOATS floats) */
PYHELIOS_API int getPlantArchitectureMarshalLayout(unsigned int* joint_id_size, unsigned int* leaf_shape_floats);
/** @brief PlantArchitecture::setPeduncleTipPosition(); tip_position is float[3] */
PYHELIOS_API int setPeduncleTipPosition(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                        const float* tip_position);
/** @brief PlantArchitecture::setPeduncleNodePositions(); node_positions is 3*node_count floats, node_radii node_count floats */
PYHELIOS_API int setPeduncleNodePositions(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                          const float* node_positions, const float* node_radii, int node_count);
/** @brief PlantArchitecture::setPeduncleFlowerGeometry(); flower_bases and flower_rotations (pitch, yaw, roll in radians) are 3*flower_count floats */
PYHELIOS_API int setPeduncleFlowerGeometry(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                           const float* flower_bases, const float* flower_rotations, const float* flower_sizes, int flower_count);
/** @brief PlantArchitecture::setPeduncleFlowerCount() */
PYHELIOS_API int setPeduncleFlowerCount(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                        unsigned int flower_count);
/** @brief PlantArchitecture::setPetioleLeafSweep(); sweep_curvature in radians */
PYHELIOS_API int setPetioleLeafSweep(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, float sweep_curvature);
/** @brief PlantArchitecture::pruneSelfIntersectingShoots(); writes the number of cuts to cut_count */
PYHELIOS_API int pruneSelfIntersectingShoots(PlantArchitecture* plantarch, unsigned int plantID, float clearance, unsigned int* cut_count);
/** @brief PlantArchitecture::accumulateLeafPAR() */
PYHELIOS_API int accumulateLeafPAR(PlantArchitecture* plantarch, float duration_hours);

// Phytomer-level floral organ functions: they bypass the plant-level checks and the prescribed marking of PlantArchitecture::setPeduncle*()

/** @brief Phytomer::pedicelHasJoint(); 1, 0, or -1 on error */
PYHELIOS_API int pedicelHasJoint(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                 unsigned int flower_index);
/**
 * @brief Read FloralBud placement fields into bud_state[3] = {peduncle_placement (FloralPlacement), prescribed_flower_count, flower_sizes_prescribed (0 or 1)},
 *        and the AxisRotation placement fields of each flower or fruit
 * @return PYHELIOS_FLORAL_ORGAN_STATE_FLOATS*organ_count floats, valid until the next call on this thread; NULL when the bud has no flowers or fruit
 */
PYHELIOS_API float* getFloralBudState(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                      unsigned int* bud_state, unsigned int* organ_count);
/** @brief Phytomer::moveFloralOrganToFrame(); organ_base, organ_axis and organ_normal are float[3], scale_change a factor > 0 */
PYHELIOS_API int moveFloralOrganToFrame(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                        unsigned int flower_index, const float* organ_base, const float* organ_axis, const float* organ_normal, float scale_change);
/** @brief Phytomer::replacePeduncleCenterline(); node_positions is 3*node_count floats */
PYHELIOS_API int replacePeduncleCenterline(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                           const float* node_positions, const float* node_radii, int node_count);
/** @brief Phytomer::recordFloralOrganCollisionTurn(); axis is float[3], angle in radians */
PYHELIOS_API int recordFloralOrganCollisionTurn(PlantArchitecture* plantarch, unsigned int plantID, unsigned int shootID, unsigned int node_index, unsigned int petiole_index, unsigned int bud_index,
                                                unsigned int flower_index, const float* axis, float angle);

#ifdef __cplusplus
}
#endif

#endif // PLANTARCHITECTURE_PLUGIN_AVAILABLE

#endif // PYHELIOS_WRAPPER_PLANTARCHITECTURE_H
