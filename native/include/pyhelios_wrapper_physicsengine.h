// PyHelios C Interface - PhysicsEngine Header
// MuJoCo-based rigid and articulated body simulation of Helios geometry and plants

#ifndef PYHELIOS_WRAPPER_PHYSICSENGINE_H
#define PYHELIOS_WRAPPER_PHYSICSENGINE_H

#ifdef PHYSICSENGINE_PLUGIN_AVAILABLE

#include "pyhelios_wrapper_common.h"
#include "Context.h"
#include "PhysicsEngine.h"
#include "ContactSensor.h"

#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE
#include "PlantPhysics.h"
#include "pyhelios_wrapper_plantarchitecture.h" // PyHeliosUSDExportParameters
#endif

// Plain-data mirrors of the plug-in's structs. Field order must match the ctypes Structures in
// pyhelios/wrappers/UPhysicsEngineWrapper.py. Booleans travel as int; strings are NUL-terminated
// within their arrays.

#define PYHELIOS_PHYSICS_NAME_CAPACITY 32

// Mirror of PhysicsEngineParameters (PhysicsEngine.h)
typedef struct {
    float timestep;
    char integrator[PYHELIOS_PHYSICS_NAME_CAPACITY];
    char solver[PYHELIOS_PHYSICS_NAME_CAPACITY];
    float contact_time_constant;
    int articulation_collisions;
    float articulation_collision_margin;
    int keep_initial_link_overlaps;
    int ground_collisions;
    float friction;
    int gravity;
    int merge_welded_links;
    float memory_arena_megabytes;
    float ground_friction;
    float ground_rolling_friction;
    int rupture_persistence_steps;
    float broken_joint_damping_fraction;
    float soft_contact_radius;
    float soft_contact_stiffness;
    float soft_contact_damping;
    float soft_contact_max_force;
} PyHeliosPhysicsEngineParameters;

// A PhysicsArticulation (PhysicsEngine.h) as flat arrays. Per link (link_count): NUL-separated names and labels,
// parent_indices, positions (3), orientations (qw, qx, qy, qz), masses, inertia_diagonals (3), joint_types
// (PhysicsJointType), anchors_in_parent (3), hinge_axes (3), stiffnesses, spring_preloads (3), dampings, armatures,
// max_rotations, rupture_moments. Per shape
// (shape_count): shape_links (the link it belongs to), shape_types (PhysicsShapeType), shape_sizes (3),
// shape_positions (3), shape_orientations (4), shape_colors (3), and shape_vertex_counts, the number of convex mesh
// vertices of each shape, whose positions follow one another in mesh_vertices (3 each). contact_exclusions holds
// contact_exclusion_count pairs of link indices.
typedef struct {
    const char *name;
    unsigned int link_count;
    const char *link_names;
    const char *link_labels;
    const int *parent_indices;
    const float *positions;
    const float *orientations;
    const float *masses;
    const float *inertia_diagonals;
    const int *joint_types;
    const float *anchors_in_parent;
    const float *hinge_axes;
    const float *stiffnesses;
    const float *spring_preloads;
    const float *dampings;
    const float *armatures;
    const float *max_rotations;
    const float *rupture_moments;
    unsigned int shape_count;
    const unsigned int *shape_links;
    const int *shape_types;
    const float *shape_sizes;
    const float *shape_positions;
    const float *shape_orientations;
    const float *shape_colors;
    const unsigned int *shape_vertex_counts;
    const float *mesh_vertices;
    unsigned int contact_exclusion_count;
    const unsigned int *contact_exclusions;
} PyHeliosPhysicsArticulation;

#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE

// Mirror of PlantPhysicsParameters (PlantPhysics.h). The link lists are pointer and count.
typedef struct {
    int apply_joint_armature;
    float max_joint_bend_degrees;
    int leaf_collisions;
    float leaf_collision_thickness;
    char leaf_collision_shape[PYHELIOS_PHYSICS_NAME_CAPACITY];
    int rigid_internodes;
    int rigid_leaves;
    const unsigned int *flexible_links;
    unsigned int flexible_link_count;
    const unsigned int *detachable_links;
    unsigned int detachable_link_count;
    const unsigned int *stiffness_scaled_links;
    const float *stiffness_scales;
    unsigned int stiffness_scaled_link_count;
    float modulus_of_rupture;
} PyHeliosPlantPhysicsParameters;

#endif // PLANTARCHITECTURE_PLUGIN_AVAILABLE

#ifdef __cplusplus
extern "C" {
#endif

// ---------------------------------------------------------------- engine management
PYHELIOS_API void getDefaultPhysicsEngineParameters(PyHeliosPhysicsEngineParameters *parameters);
PYHELIOS_API PhysicsEngine *createPhysicsEngine(helios::Context *context);
PYHELIOS_API void destroyPhysicsEngine(PhysicsEngine *engine);

// ---------------------------------------------------------------- building the scene (before initialize)
PYHELIOS_API unsigned int physicsEngineAddArticulation(PhysicsEngine *engine, const PyHeliosPhysicsArticulation *articulation);
PYHELIOS_API unsigned int physicsEngineAddKinematicBox(PhysicsEngine *engine, const float *center, const float *size, const float *color);
PYHELIOS_API void physicsEngineAddModelFile(PhysicsEngine *engine, const char *filename, const char *prefix, const float *position, float yaw_degrees, int gravity_compensation);
PYHELIOS_API void physicsEngineAddPositionServo(PhysicsEngine *engine, const char *joint_name, float stiffness, float damping, float force_limit, float armature);
PYHELIOS_API void physicsEngineAddForceTorqueSensor(PhysicsEngine *engine, const char *name, const char *body_name, const float *position);
PYHELIOS_API void physicsEngineBindObjectToLink(PhysicsEngine *engine, unsigned int objID, unsigned int articulationID, unsigned int link_index);
PYHELIOS_API void physicsEngineBindObjectToBody(PhysicsEngine *engine, unsigned int objID, const char *body_name);
PYHELIOS_API void physicsEngineBindPolymeshVerticesToLinks(PhysicsEngine *engine, unsigned int objID, unsigned int articulationID, const unsigned int *vertex_link_indices, unsigned int count);
PYHELIOS_API void physicsEngineBindTubeNodesToLinks(PhysicsEngine *engine, unsigned int objID, unsigned int articulationID, const unsigned int *node_link_indices, unsigned int count);

// ---------------------------------------------------------------- simulation and instances
PYHELIOS_API void physicsEngineInitialize(PhysicsEngine *engine, const PyHeliosPhysicsEngineParameters *parameters);
PYHELIOS_API unsigned int physicsEngineCreateInstance(PhysicsEngine *engine);
PYHELIOS_API unsigned int physicsEngineGetInstanceCount(PhysicsEngine *engine);
PYHELIOS_API void physicsEngineResetInstance(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API void physicsEngineSetResetPose(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API void physicsEngineClearResetPose(PhysicsEngine *engine);
PYHELIOS_API void physicsEngineStep(PhysicsEngine *engine, unsigned int step_count, unsigned int instance);
PYHELIOS_API void physicsEngineStepInstances(PhysicsEngine *engine, unsigned int step_count, unsigned int thread_count);

// ---------------------------------------------------------------- detachable links and kinematic boxes
PYHELIOS_API void physicsEngineDetachLink(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance);
PYHELIOS_API int physicsEngineIsLinkDetached(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance);
PYHELIOS_API float physicsEngineGetDetachableLinkLoad(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance);
PYHELIOS_API void physicsEngineSetDetachForce(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, float force, unsigned int instance);
PYHELIOS_API void physicsEngineClearDetachForces(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API unsigned int physicsEngineGetLoadDetachmentCount(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API void physicsEngineSplitTubesAtLink(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index);
PYHELIOS_API void physicsEngineSetKinematicBoxPosition(PhysicsEngine *engine, unsigned int boxID, const float *center, const float *velocity, unsigned int instance);

// ---------------------------------------------------------------- Context geometry and display
PYHELIOS_API void physicsEngineUpdateContextGeometry(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API void physicsEngineSetContextUpdateTolerance(PhysicsEngine *engine, float tolerance);
PYHELIOS_API unsigned int physicsEngineGetDisplayBodyCount(PhysicsEngine *engine);
// Writes the names, each followed by a NUL, if they fit in capacity bytes; returns the bytes they need either way
PYHELIOS_API unsigned int physicsEngineGetDisplayBodyNames(PhysicsEngine *engine, char *buffer, unsigned int capacity);
// Poses are 7 values per display body (x, y, z, qw, qx, qy, qz); pose_values must be 7 * getDisplayBodyCount()
PYHELIOS_API void physicsEngineGetDisplayBodyPoses(PhysicsEngine *engine, float *poses, unsigned int pose_values, unsigned int instance);
PYHELIOS_API void physicsEngineShowDisplayBodyPoses(PhysicsEngine *engine, const float *poses, unsigned int pose_values, unsigned int instance);
PYHELIOS_API void physicsEngineWriteMJCF(PhysicsEngine *engine, const char *filename);

// ---------------------------------------------------------------- queries
PYHELIOS_API float physicsEngineGetSimulationTime(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API float physicsEngineGetTimestep(PhysicsEngine *engine);
PYHELIOS_API unsigned int physicsEngineGetLinkCount(PhysicsEngine *engine);
PYHELIOS_API unsigned int physicsEngineGetArticulationCount(PhysicsEngine *engine);
PYHELIOS_API unsigned int physicsEngineGetArticulationLinkCount(PhysicsEngine *engine, unsigned int articulationID);
PYHELIOS_API unsigned int physicsEngineGetLinkLabel(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, char *buffer, unsigned int capacity);
PYHELIOS_API int physicsEngineGetLinkBodyID(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index);
PYHELIOS_API int physicsEngineHasOwnBody(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index);
// helios-core v1.3.101+: 1 and the link when a MuJoCo geom belongs to an articulation link, 0 when it does not; an out-of-range geom raises
PYHELIOS_API int physicsEngineGetGeomLink(PhysicsEngine *engine, int geom_ID, unsigned int *articulationID, unsigned int *link_index);
PYHELIOS_API void physicsEngineGetLinkPosition(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance, float *position);
PYHELIOS_API void physicsEngineGetLinkPositions(PhysicsEngine *engine, unsigned int articulationID, const unsigned int *link_indices, unsigned int count, unsigned int instance, float *positions);
// Joint breakage (PhysicsLink::rupture_moment)
PYHELIOS_API int physicsEngineIsLinkBroken(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance);
PYHELIOS_API unsigned int physicsEngineGetBrokenLinkCount(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API float physicsEngineGetSoftContactForce(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API float physicsEngineGetLinkRuptureMoment(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index);
PYHELIOS_API void physicsEngineSetBreakageEnabled(PhysicsEngine *engine, int enabled);
PYHELIOS_API int physicsEngineIsBreakageEnabled(PhysicsEngine *engine);
// Current position of a point fixed to a link, given where the point is when the link is in its rest pose
PYHELIOS_API void physicsEngineGetLinkPointPosition(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, const float *rest_point, unsigned int instance, float *position);
PYHELIOS_API void physicsEngineGetExternalContactForce(PhysicsEngine *engine, unsigned int articulationID, unsigned int instance, float *force);
PYHELIOS_API unsigned int physicsEngineGetContactCount(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API float physicsEngineGetMaxLinkDisplacement(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API float physicsEngineGetMaxLinkSpeed(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API float physicsEngineGetMaxKinematicBoxPenetration(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API unsigned int physicsEngineGetLinkOverlapCount(PhysicsEngine *engine, float min_depth, unsigned int instance);
PYHELIOS_API float physicsEngineGetMaxLinkOverlapDepth(PhysicsEngine *engine, unsigned int instance);
PYHELIOS_API unsigned int physicsEngineGetExcludedInitialOverlapCount(PhysicsEngine *engine);
PYHELIOS_API void physicsEngineDisableMessages(PhysicsEngine *engine);
PYHELIOS_API void physicsEngineEnableMessages(PhysicsEngine *engine);

// ---------------------------------------------------------------- ContactSensor
PYHELIOS_API ContactSensor *createContactSensor(PhysicsEngine *engine, const char *body_name);
PYHELIOS_API void destroyContactSensor(ContactSensor *sensor);
PYHELIOS_API void contactSensorPrepareInstances(ContactSensor *sensor);
PYHELIOS_API unsigned int contactSensorGetPreparedInstanceCount(ContactSensor *sensor);
PYHELIOS_API void contactSensorSetTargetLink(ContactSensor *sensor, unsigned int articulationID, unsigned int link_index, unsigned int instance);
PYHELIOS_API void contactSensorClearTargetLink(ContactSensor *sensor, unsigned int instance);
PYHELIOS_API unsigned int contactSensorGetPartnerCount(ContactSensor *sensor);
PYHELIOS_API unsigned int contactSensorGetPartnerNames(ContactSensor *sensor, char *buffer, unsigned int capacity);
// forces holds 3 values per partner, in the order of the partner names
PYHELIOS_API void contactSensorGetForces(ContactSensor *sensor, unsigned int instance, float *forces, unsigned int force_values);
PYHELIOS_API void contactSensorGetForce(ContactSensor *sensor, const char *partner, unsigned int instance, float *force);
PYHELIOS_API void contactSensorGetTotalForce(ContactSensor *sensor, const char *const *excluded_partners, unsigned int excluded_count, unsigned int instance, float *force);
PYHELIOS_API int contactSensorIsPenetrating(ContactSensor *sensor, const char *const *excluded_partners, unsigned int excluded_count, unsigned int instance);

#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE

// ---------------------------------------------------------------- plants (PlantPhysics.h)
PYHELIOS_API void getDefaultUSDExportParameters(PyHeliosUSDExportParameters *parameters);
// Fills the scalar fields; the link lists are left empty
PYHELIOS_API void getDefaultPlantPhysicsParameters(PyHeliosPlantPhysicsParameters *parameters);
PYHELIOS_API unsigned int physicsEngineAddPlant(PhysicsEngine *engine, helios::Context *context, PlantArchitecture *plantarchitecture, unsigned int plantID, const PyHeliosUSDExportParameters *plant_physics,
                                                const PyHeliosPlantPhysicsParameters *parameters);
PYHELIOS_API unsigned int physicsEnginePlantLinkLabel(int link_type, char *buffer, unsigned int capacity);

// A PlantArticulation, as PlantArchitecture::getPlantArticulation() gives it, held natively
PYHELIOS_API PlantArticulation *createPlantArticulation(PlantArchitecture *plantarchitecture, unsigned int plantID, const PyHeliosUSDExportParameters *parameters);
PYHELIOS_API void destroyPlantArticulation(PlantArticulation *articulation);
PYHELIOS_API unsigned int plantArticulationGetLinkCount(PlantArticulation *articulation);
PYHELIOS_API unsigned int plantArticulationGetLinkNames(PlantArticulation *articulation, char *buffer, unsigned int capacity);
// Per-link arrays of link_count values (types are PlantArticulationLinkType values), or 3 or 4 per link for positions and orientations
PYHELIOS_API void plantArticulationGetLinkTypes(PlantArticulation *articulation, int *types, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkParents(PlantArticulation *articulation, int *parents, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkPositions(PlantArticulation *articulation, float *positions, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkOrientations(PlantArticulation *articulation, float *orientations, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkRadii(PlantArticulation *articulation, float *radii, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkHalfLengths(PlantArticulation *articulation, float *half_lengths, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkMasses(PlantArticulation *articulation, float *masses, unsigned int count);
// Which segment of a divided leaf each link is, and how many segments that leaf has (0 and 1 for any other link)
PYHELIOS_API void plantArticulationGetLinkLeafSegments(PlantArticulation *articulation, unsigned int *segments, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkLeafSegmentCounts(PlantArticulation *articulation, unsigned int *segment_counts, unsigned int count);
PYHELIOS_API void plantArticulationGetLinkObjectIDs(PlantArticulation *articulation, unsigned int *objIDs, unsigned int count);
PYHELIOS_API unsigned int plantArticulationGetJointCount(PlantArticulation *articulation);
PYHELIOS_API void plantArticulationGetJoints(PlantArticulation *articulation, int *parents, int *children, float *stiffnesses, float *dampings, unsigned int count);
// Results are returned in a thread-local buffer valid until the next call on the same thread
PYHELIOS_API unsigned int *plantArticulationFindLinksInBox(PlantArticulation *articulation, int link_type, const float *box_min, const float *box_max, unsigned int *count);
PYHELIOS_API unsigned int plantArticulationFindBearingInternode(PlantArticulation *articulation, unsigned int link_index);
PYHELIOS_API unsigned int *plantArticulationFindSupportingInternodes(PlantArticulation *articulation, unsigned int link_index, unsigned int internode_count, unsigned int *count);

PYHELIOS_API NearestPlantOrgan *createNearestPlantOrgan(PlantArticulation *articulation, int link_type);
PYHELIOS_API void destroyNearestPlantOrgan(NearestPlantOrgan *finder);
// For each of count points (3 values each): the nearest organ's link, the offset from the point to its axis (3) and the distance to its surface
PYHELIOS_API void nearestPlantOrganFind(NearestPlantOrgan *finder, const float *points, unsigned int count, unsigned int *link_indices, float *axis_offsets, float *surface_distances);
// The same, with the organs where they are now in one instance of a simulation
PYHELIOS_API void nearestPlantOrganFindLive(NearestPlantOrgan *finder, PhysicsEngine *engine, unsigned int articulationID, unsigned int instance, const float *points, unsigned int count, unsigned int *link_indices, float *axis_offsets,
                                            float *surface_distances);

#endif // PLANTARCHITECTURE_PLUGIN_AVAILABLE

#ifdef __cplusplus
}
#endif

#endif // PHYSICSENGINE_PLUGIN_AVAILABLE

#endif // PYHELIOS_WRAPPER_PHYSICSENGINE_H
