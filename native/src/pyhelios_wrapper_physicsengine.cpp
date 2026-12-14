// PyHelios C Interface - PhysicsEngine Functions
// MuJoCo-based rigid and articulated body simulation of Helios geometry and plants

#include "../include/pyhelios_wrapper_common.h"
#include "../include/pyhelios_wrapper_guarded.h"
#include "Context.h"

#ifdef PHYSICSENGINE_PLUGIN_AVAILABLE
#include "../include/pyhelios_wrapper_physicsengine.h"
#include "PhysicsEngine.h"
#include "ContactSensor.h"

using namespace pyhelios_guarded;

namespace {

    PhysicsEngine *requireEngine(PhysicsEngine *engine) {
        return requirePointer(engine, "PhysicsEngine");
    }

    helios::vec3 toVec3(const float *v, const char *name) {
        requirePointer(v, name);
        return helios::make_vec3(v[0], v[1], v[2]);
    }

    void fromVec3(const helios::vec3 &v, float *out, const char *name) {
        requirePointer(out, name);
        out[0] = v.x;
        out[1] = v.y;
        out[2] = v.z;
    }

    std::string fixedString(const char *value, size_t capacity, const char *name) {
        const size_t length = strnlen(value, capacity);
        if (length == capacity) {
            throw std::invalid_argument(std::string(name) + " is not NUL-terminated within " + std::to_string(capacity) + " characters");
        }
        return std::string(value, length);
    }

    //! Split count NUL-terminated strings that follow one another in buffer
    std::vector<std::string> splitStrings(const char *buffer, size_t count, const char *name) {
        std::vector<std::string> strings;
        strings.reserve(count);
        if (count > 0) {
            requirePointer(buffer, name);
        }
        const char *p = buffer;
        for (size_t i = 0; i < count; i++) {
            strings.emplace_back(p);
            p += strings.back().size() + 1;
        }
        return strings;
    }

    std::vector<std::string> toStrings(const char *const *strings, unsigned int count, const char *name) {
        std::vector<std::string> result;
        result.reserve(count);
        if (count > 0) {
            requirePointer(strings, name);
        }
        for (unsigned int i = 0; i < count; i++) {
            result.emplace_back(requirePointer(strings[i], name));
        }
        return result;
    }

    //! Write strings, each followed by a NUL, into buffer if they fit; return the bytes they need
    unsigned int joinStrings(const std::vector<std::string> &strings, char *buffer, unsigned int capacity) {
        size_t needed = 0;
        for (const auto &s: strings) {
            needed += s.size() + 1;
        }
        if (buffer != nullptr && needed <= capacity) {
            char *out = buffer;
            for (const auto &s: strings) {
                std::memcpy(out, s.c_str(), s.size() + 1);
                out += s.size() + 1;
            }
        }
        return static_cast<unsigned int>(needed);
    }

    template<typename T>
    T *returnVector(const std::vector<T> &values, unsigned int *count) {
        static thread_local std::vector<T> static_result;
        requirePointer(count, "count");
        static_result = values;
        *count = static_cast<unsigned int>(static_result.size());
        return static_result.empty() ? nullptr : static_result.data();
    }

    PhysicsEngineParameters fromC(const PyHeliosPhysicsEngineParameters *p) {
        requirePointer(p, "PhysicsEngineParameters");
        PhysicsEngineParameters params;
        params.timestep = p->timestep;
        params.integrator = fixedString(p->integrator, PYHELIOS_PHYSICS_NAME_CAPACITY, "integrator");
        params.solver = fixedString(p->solver, PYHELIOS_PHYSICS_NAME_CAPACITY, "solver");
        params.contact_time_constant = p->contact_time_constant;
        params.articulation_collisions = p->articulation_collisions != 0;
        params.articulation_collision_margin = p->articulation_collision_margin;
        params.keep_initial_link_overlaps = p->keep_initial_link_overlaps != 0;
        params.ground_collisions = p->ground_collisions != 0;
        params.friction = p->friction;
        params.gravity = p->gravity != 0;
        params.merge_welded_links = p->merge_welded_links != 0;
        params.memory_arena_megabytes = p->memory_arena_megabytes;
        params.ground_friction = p->ground_friction;
        params.ground_rolling_friction = p->ground_rolling_friction;
        params.rupture_persistence_steps = p->rupture_persistence_steps;
        params.broken_joint_damping_fraction = p->broken_joint_damping_fraction;
        params.soft_contact_radius = p->soft_contact_radius;
        params.soft_contact_stiffness = p->soft_contact_stiffness;
        params.soft_contact_damping = p->soft_contact_damping;
        params.soft_contact_max_force = p->soft_contact_max_force;
        return params;
    }

    void toC(const PhysicsEngineParameters &params, PyHeliosPhysicsEngineParameters *p) {
        requirePointer(p, "output PhysicsEngineParameters");
        std::memset(p, 0, sizeof(*p));
        p->timestep = params.timestep;
        copyString(params.integrator, p->integrator, PYHELIOS_PHYSICS_NAME_CAPACITY, "integrator");
        copyString(params.solver, p->solver, PYHELIOS_PHYSICS_NAME_CAPACITY, "solver");
        p->contact_time_constant = params.contact_time_constant;
        p->articulation_collisions = params.articulation_collisions ? 1 : 0;
        p->articulation_collision_margin = params.articulation_collision_margin;
        p->keep_initial_link_overlaps = params.keep_initial_link_overlaps ? 1 : 0;
        p->ground_collisions = params.ground_collisions ? 1 : 0;
        p->friction = params.friction;
        p->gravity = params.gravity ? 1 : 0;
        p->merge_welded_links = params.merge_welded_links ? 1 : 0;
        p->memory_arena_megabytes = params.memory_arena_megabytes;
        p->ground_friction = params.ground_friction;
        p->ground_rolling_friction = params.ground_rolling_friction;
        p->rupture_persistence_steps = params.rupture_persistence_steps;
        p->broken_joint_damping_fraction = params.broken_joint_damping_fraction;
        p->soft_contact_radius = params.soft_contact_radius;
        p->soft_contact_stiffness = params.soft_contact_stiffness;
        p->soft_contact_damping = params.soft_contact_damping;
        p->soft_contact_max_force = params.soft_contact_max_force;
    }

    PhysicsArticulation fromC(const PyHeliosPhysicsArticulation *a) {
        requirePointer(a, "PhysicsArticulation");
        PhysicsArticulation articulation;
        articulation.name = requirePointer(a->name, "name");
        const size_t n = a->link_count;
        const std::vector<std::string> names = splitStrings(a->link_names, n, "link_names");
        const std::vector<std::string> labels = splitStrings(a->link_labels, n, "link_labels");
        if (n > 0) {
            for (const void *p: {static_cast<const void *>(a->parent_indices), static_cast<const void *>(a->positions), static_cast<const void *>(a->orientations), static_cast<const void *>(a->masses),
                                 static_cast<const void *>(a->inertia_diagonals), static_cast<const void *>(a->joint_types), static_cast<const void *>(a->anchors_in_parent),
                                 static_cast<const void *>(a->stiffnesses), static_cast<const void *>(a->dampings), static_cast<const void *>(a->armatures),
                                 static_cast<const void *>(a->max_rotations), static_cast<const void *>(a->rupture_moments)}) {
                requirePointer(p, "link array");
            }
        }
        articulation.links.resize(n);
        for (size_t i = 0; i < n; i++) {
            PhysicsLink &link = articulation.links[i];
            link.name = names[i];
            link.label = labels[i];
            link.parent_index = a->parent_indices[i];
            link.position = toVec3(a->positions + 3 * i, "positions");
            link.qw = a->orientations[4 * i];
            link.qx = a->orientations[4 * i + 1];
            link.qy = a->orientations[4 * i + 2];
            link.qz = a->orientations[4 * i + 3];
            link.mass = a->masses[i];
            link.inertia_diagonal = toVec3(a->inertia_diagonals + 3 * i, "inertia_diagonals");
            const int joint_type = a->joint_types[i];
            if (joint_type < PHYSICS_JOINT_WELDED || joint_type > PHYSICS_JOINT_DETACHABLE) {
                throw std::invalid_argument("link " + std::to_string(i) + " has an invalid joint type " + std::to_string(joint_type));
            }
            link.joint_type = static_cast<PhysicsJointType>(joint_type);
            link.anchor_in_parent = toVec3(a->anchors_in_parent + 3 * i, "anchors_in_parent");
            link.stiffness = a->stiffnesses[i];
            link.damping = a->dampings[i];
            link.armature = a->armatures[i];
            link.max_rotation = a->max_rotations[i];
            link.rupture_moment = a->rupture_moments[i];
        }
        if (a->shape_count > 0) {
            for (const void *p: {static_cast<const void *>(a->shape_links), static_cast<const void *>(a->shape_types), static_cast<const void *>(a->shape_sizes), static_cast<const void *>(a->shape_positions),
                                 static_cast<const void *>(a->shape_orientations), static_cast<const void *>(a->shape_colors), static_cast<const void *>(a->shape_vertex_counts)}) {
                requirePointer(p, "shape array");
            }
        }
        const float *vertex = a->mesh_vertices;
        for (size_t s = 0; s < a->shape_count; s++) {
            const unsigned int link_index = a->shape_links[s];
            if (link_index >= n) {
                throw std::invalid_argument("shape " + std::to_string(s) + " belongs to link " + std::to_string(link_index) + ", but there are only " + std::to_string(n) + " links");
            }
            const int type = a->shape_types[s];
            if (type < PHYSICS_SHAPE_CAPSULE || type > PHYSICS_SHAPE_CONVEX_MESH) {
                throw std::invalid_argument("shape " + std::to_string(s) + " has an invalid type " + std::to_string(type));
            }
            PhysicsCollisionShape shape;
            shape.type = static_cast<PhysicsShapeType>(type);
            shape.size = toVec3(a->shape_sizes + 3 * s, "shape_sizes");
            shape.position = toVec3(a->shape_positions + 3 * s, "shape_positions");
            for (int k = 0; k < 4; k++) {
                shape.orientation[k] = a->shape_orientations[4 * s + k];
            }
            shape.color = helios::make_RGBcolor(a->shape_colors[3 * s], a->shape_colors[3 * s + 1], a->shape_colors[3 * s + 2]);
            const unsigned int vertex_count = a->shape_vertex_counts[s];
            if (vertex_count > 0) {
                requirePointer(a->mesh_vertices, "mesh_vertices");
            }
            for (unsigned int v = 0; v < vertex_count; v++) {
                shape.mesh_vertices.push_back(helios::make_vec3(vertex[0], vertex[1], vertex[2]));
                vertex += 3;
            }
            articulation.links[link_index].shapes.push_back(shape);
        }
        if (a->contact_exclusion_count > 0) {
            requirePointer(a->contact_exclusions, "contact_exclusions");
        }
        for (size_t e = 0; e < a->contact_exclusion_count; e++) {
            articulation.contact_exclusions.emplace_back(a->contact_exclusions[2 * e], a->contact_exclusions[2 * e + 1]);
        }
        return articulation;
    }

} // namespace

extern "C" {

    // ---------------------------------------------------------------- engine management

    PYHELIOS_API void getDefaultPhysicsEngineParameters(PyHeliosPhysicsEngineParameters *parameters) {
        guardedVoid("getDefaultPhysicsEngineParameters", [&]() { toC(PhysicsEngineParameters(), parameters); });
    }

    PYHELIOS_API PhysicsEngine *createPhysicsEngine(helios::Context *context) {
        return guarded<PhysicsEngine *>("createPhysicsEngine", nullptr, [&]() -> PhysicsEngine * {
            requirePointer(context, "Context");
            return new PhysicsEngine(context);
        });
    }

    PYHELIOS_API void destroyPhysicsEngine(PhysicsEngine *engine) {
        delete engine;
    }

    // ---------------------------------------------------------------- building the scene

    PYHELIOS_API unsigned int physicsEngineAddArticulation(PhysicsEngine *engine, const PyHeliosPhysicsArticulation *articulation) {
        return guarded<unsigned int>("physicsEngineAddArticulation", 0u, [&]() { return requireEngine(engine)->addArticulation(fromC(articulation)); });
    }

    PYHELIOS_API unsigned int physicsEngineAddKinematicBox(PhysicsEngine *engine, const float *center, const float *size, const float *color) {
        return guarded<unsigned int>("physicsEngineAddKinematicBox", 0u, [&]() {
            requirePointer(color, "color");
            return requireEngine(engine)->addKinematicBox(toVec3(center, "center"), toVec3(size, "size"), helios::make_RGBcolor(color[0], color[1], color[2]));
        });
    }

    PYHELIOS_API void physicsEngineAddModelFile(PhysicsEngine *engine, const char *filename, const char *prefix, const float *position, float yaw_degrees, int gravity_compensation) {
        guardedVoid("physicsEngineAddModelFile", [&]() {
            requireEngine(engine)->addModelFile(requirePointer(filename, "filename"), requirePointer(prefix, "prefix"), toVec3(position, "position"), yaw_degrees, gravity_compensation != 0);
        });
    }

    PYHELIOS_API void physicsEngineAddPositionServo(PhysicsEngine *engine, const char *joint_name, float stiffness, float damping, float force_limit, float armature) {
        guardedVoid("physicsEngineAddPositionServo", [&]() { requireEngine(engine)->addPositionServo(requirePointer(joint_name, "joint_name"), stiffness, damping, force_limit, armature); });
    }

    PYHELIOS_API void physicsEngineAddForceTorqueSensor(PhysicsEngine *engine, const char *name, const char *body_name, const float *position) {
        guardedVoid("physicsEngineAddForceTorqueSensor",
                    [&]() { requireEngine(engine)->addForceTorqueSensor(requirePointer(name, "name"), requirePointer(body_name, "body_name"), toVec3(position, "position")); });
    }

    PYHELIOS_API void physicsEngineBindObjectToLink(PhysicsEngine *engine, unsigned int objID, unsigned int articulationID, unsigned int link_index) {
        guardedVoid("physicsEngineBindObjectToLink", [&]() { requireEngine(engine)->bindObjectToLink(objID, articulationID, link_index); });
    }

    PYHELIOS_API void physicsEngineBindObjectToBody(PhysicsEngine *engine, unsigned int objID, const char *body_name) {
        guardedVoid("physicsEngineBindObjectToBody", [&]() { requireEngine(engine)->bindObjectToBody(objID, requirePointer(body_name, "body_name")); });
    }

    PYHELIOS_API void physicsEngineBindTubeNodesToLinks(PhysicsEngine *engine, unsigned int objID, unsigned int articulationID, const unsigned int *node_link_indices, unsigned int count) {
        guardedVoid("physicsEngineBindTubeNodesToLinks", [&]() {
            if (count > 0) {
                requirePointer(node_link_indices, "node_link_indices");
            }
            requireEngine(engine)->bindTubeNodesToLinks(objID, articulationID, std::vector<uint>(node_link_indices, node_link_indices + count));
        });
    }

    // ---------------------------------------------------------------- simulation and instances

    PYHELIOS_API void physicsEngineInitialize(PhysicsEngine *engine, const PyHeliosPhysicsEngineParameters *parameters) {
        guardedVoid("physicsEngineInitialize", [&]() { requireEngine(engine)->initialize(fromC(parameters)); });
    }

    PYHELIOS_API unsigned int physicsEngineCreateInstance(PhysicsEngine *engine) {
        return guarded<unsigned int>("physicsEngineCreateInstance", 0u, [&]() { return requireEngine(engine)->createInstance(); });
    }

    PYHELIOS_API unsigned int physicsEngineGetInstanceCount(PhysicsEngine *engine) {
        return guarded<unsigned int>("physicsEngineGetInstanceCount", 0u, [&]() { return requireEngine(engine)->getInstanceCount(); });
    }

    PYHELIOS_API void physicsEngineResetInstance(PhysicsEngine *engine, unsigned int instance) {
        guardedVoid("physicsEngineResetInstance", [&]() { requireEngine(engine)->resetInstance(instance); });
    }

    PYHELIOS_API void physicsEngineSetResetPose(PhysicsEngine *engine, unsigned int instance) {
        guardedVoid("physicsEngineSetResetPose", [&]() { requireEngine(engine)->setResetPose(instance); });
    }

    PYHELIOS_API void physicsEngineClearResetPose(PhysicsEngine *engine) {
        guardedVoid("physicsEngineClearResetPose", [&]() { requireEngine(engine)->clearResetPose(); });
    }

    PYHELIOS_API void physicsEngineStep(PhysicsEngine *engine, unsigned int step_count, unsigned int instance) {
        guardedVoid("physicsEngineStep", [&]() { requireEngine(engine)->step(step_count, instance); });
    }

    PYHELIOS_API void physicsEngineStepInstances(PhysicsEngine *engine, unsigned int step_count, unsigned int thread_count) {
        guardedVoid("physicsEngineStepInstances", [&]() { requireEngine(engine)->stepInstances(step_count, thread_count); });
    }

    // ---------------------------------------------------------------- detachable links and kinematic boxes

    PYHELIOS_API void physicsEngineDetachLink(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance) {
        guardedVoid("physicsEngineDetachLink", [&]() { requireEngine(engine)->detachLink(articulationID, link_index, instance); });
    }

    PYHELIOS_API int physicsEngineIsLinkDetached(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance) {
        return guarded<int>("physicsEngineIsLinkDetached", 0, [&]() { return requireEngine(engine)->isLinkDetached(articulationID, link_index, instance) ? 1 : 0; });
    }

    PYHELIOS_API float physicsEngineGetDetachableLinkLoad(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance) {
        return guarded<float>("physicsEngineGetDetachableLinkLoad", 0.f, [&]() { return requireEngine(engine)->getDetachableLinkLoad(articulationID, link_index, instance); });
    }

    PYHELIOS_API void physicsEngineSetDetachForce(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, float force, unsigned int instance) {
        guardedVoid("physicsEngineSetDetachForce", [&]() { requireEngine(engine)->setDetachForce(articulationID, link_index, force, instance); });
    }

    PYHELIOS_API void physicsEngineClearDetachForces(PhysicsEngine *engine, unsigned int instance) {
        guardedVoid("physicsEngineClearDetachForces", [&]() { requireEngine(engine)->clearDetachForces(instance); });
    }

    PYHELIOS_API unsigned int physicsEngineGetLoadDetachmentCount(PhysicsEngine *engine, unsigned int instance) {
        return guarded<unsigned int>("physicsEngineGetLoadDetachmentCount", 0u, [&]() { return requireEngine(engine)->getLoadDetachmentCount(instance); });
    }

    PYHELIOS_API void physicsEngineSplitTubesAtLink(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index) {
        guardedVoid("physicsEngineSplitTubesAtLink", [&]() { requireEngine(engine)->splitTubesAtLink(articulationID, link_index); });
    }

    PYHELIOS_API void physicsEngineSetKinematicBoxPosition(PhysicsEngine *engine, unsigned int boxID, const float *center, const float *velocity, unsigned int instance) {
        guardedVoid("physicsEngineSetKinematicBoxPosition", [&]() { requireEngine(engine)->setKinematicBoxPosition(boxID, toVec3(center, "center"), toVec3(velocity, "velocity"), instance); });
    }

    // ---------------------------------------------------------------- Context geometry and display

    PYHELIOS_API void physicsEngineUpdateContextGeometry(PhysicsEngine *engine, unsigned int instance) {
        guardedVoid("physicsEngineUpdateContextGeometry", [&]() { requireEngine(engine)->updateContextGeometry(instance); });
    }

    PYHELIOS_API void physicsEngineSetContextUpdateTolerance(PhysicsEngine *engine, float tolerance) {
        guardedVoid("physicsEngineSetContextUpdateTolerance", [&]() { requireEngine(engine)->setContextUpdateTolerance(tolerance); });
    }

    PYHELIOS_API unsigned int physicsEngineGetDisplayBodyCount(PhysicsEngine *engine) {
        return guarded<unsigned int>("physicsEngineGetDisplayBodyCount", 0u, [&]() { return requireEngine(engine)->getDisplayBodyCount(); });
    }

    PYHELIOS_API unsigned int physicsEngineGetDisplayBodyNames(PhysicsEngine *engine, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("physicsEngineGetDisplayBodyNames", 0u, [&]() { return joinStrings(requireEngine(engine)->getDisplayBodyNames(), buffer, capacity); });
    }

    PYHELIOS_API void physicsEngineGetDisplayBodyPoses(PhysicsEngine *engine, float *poses, unsigned int pose_values, unsigned int instance) {
        guardedVoid("physicsEngineGetDisplayBodyPoses", [&]() {
            requireEngine(engine);
            requirePointer(poses, "poses");
            if (pose_values != 7 * engine->getDisplayBodyCount()) {
                throw std::invalid_argument("poses has room for " + std::to_string(pose_values) + " values, but there are " + std::to_string(engine->getDisplayBodyCount()) + " display bodies of 7 values");
            }
            engine->getDisplayBodyPoses(poses, instance);
        });
    }

    PYHELIOS_API void physicsEngineShowDisplayBodyPoses(PhysicsEngine *engine, const float *poses, unsigned int pose_values, unsigned int instance) {
        guardedVoid("physicsEngineShowDisplayBodyPoses", [&]() {
            requireEngine(engine);
            requirePointer(poses, "poses");
            if (pose_values != 7 * engine->getDisplayBodyCount()) {
                throw std::invalid_argument("poses has " + std::to_string(pose_values) + " values, but there are " + std::to_string(engine->getDisplayBodyCount()) + " display bodies of 7 values");
            }
            engine->showDisplayBodyPoses(poses, instance);
        });
    }

    PYHELIOS_API void physicsEngineWriteMJCF(PhysicsEngine *engine, const char *filename) {
        guardedVoid("physicsEngineWriteMJCF", [&]() { requireEngine(engine)->writeMJCF(requirePointer(filename, "filename")); });
    }

    // ---------------------------------------------------------------- queries

    PYHELIOS_API float physicsEngineGetSimulationTime(PhysicsEngine *engine, unsigned int instance) {
        return guarded<float>("physicsEngineGetSimulationTime", 0.f, [&]() { return requireEngine(engine)->getSimulationTime(instance); });
    }

    PYHELIOS_API float physicsEngineGetTimestep(PhysicsEngine *engine) {
        return guarded<float>("physicsEngineGetTimestep", 0.f, [&]() { return requireEngine(engine)->getTimestep(); });
    }

    PYHELIOS_API unsigned int physicsEngineGetLinkCount(PhysicsEngine *engine) {
        return guarded<unsigned int>("physicsEngineGetLinkCount", 0u, [&]() { return requireEngine(engine)->getLinkCount(); });
    }

    PYHELIOS_API unsigned int physicsEngineGetArticulationCount(PhysicsEngine *engine) {
        return guarded<unsigned int>("physicsEngineGetArticulationCount", 0u, [&]() { return requireEngine(engine)->getArticulationCount(); });
    }

    PYHELIOS_API unsigned int physicsEngineGetArticulationLinkCount(PhysicsEngine *engine, unsigned int articulationID) {
        return guarded<unsigned int>("physicsEngineGetArticulationLinkCount", 0u, [&]() { return requireEngine(engine)->getArticulationLinkCount(articulationID); });
    }

    PYHELIOS_API unsigned int physicsEngineGetLinkLabel(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("physicsEngineGetLinkLabel", 0u, [&]() { return joinStrings({requireEngine(engine)->getLinkLabel(articulationID, link_index)}, buffer, capacity); });
    }

    PYHELIOS_API int physicsEngineGetLinkBodyID(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index) {
        return guarded<int>("physicsEngineGetLinkBodyID", -1, [&]() { return requireEngine(engine)->getLinkBodyID(articulationID, link_index); });
    }

    PYHELIOS_API int physicsEngineHasOwnBody(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index) {
        return guarded<int>("physicsEngineHasOwnBody", 0, [&]() { return requireEngine(engine)->hasOwnBody(articulationID, link_index) ? 1 : 0; });
    }

    // helios-core v1.3.101+: returns 1 and writes the link when the geom belongs to an articulation link, 0 when it does not (kinematic boxes, the ground, loaded models)
    PYHELIOS_API int physicsEngineGetGeomLink(PhysicsEngine *engine, int geom_ID, unsigned int *articulationID, unsigned int *link_index) {
        return guarded<int>("physicsEngineGetGeomLink", 0, [&]() {
            requirePointer(articulationID, "articulationID");
            requirePointer(link_index, "link_index");
            uint articulation = 0;
            uint link = 0;
            const bool found = requireEngine(engine)->getGeomLink(geom_ID, articulation, link);
            *articulationID = articulation;
            *link_index = link;
            return found ? 1 : 0;
        });
    }

    PYHELIOS_API void physicsEngineGetLinkPosition(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance, float *position) {
        guardedVoid("physicsEngineGetLinkPosition", [&]() { fromVec3(requireEngine(engine)->getLinkPosition(articulationID, link_index, instance), position, "position"); });
    }

    PYHELIOS_API void physicsEngineGetLinkPositions(PhysicsEngine *engine, unsigned int articulationID, const unsigned int *link_indices, unsigned int count, unsigned int instance, float *positions) {
        guardedVoid("physicsEngineGetLinkPositions", [&]() {
            requireEngine(engine);
            if (count > 0) {
                requirePointer(link_indices, "link_indices");
                requirePointer(positions, "positions");
            }
            for (unsigned int i = 0; i < count; i++) {
                fromVec3(engine->getLinkPosition(articulationID, link_indices[i], instance), positions + 3 * i, "positions");
            }
        });
    }

    PYHELIOS_API int physicsEngineIsLinkBroken(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, unsigned int instance) {
        return guarded<int>("physicsEngineIsLinkBroken", 0, [&]() { return requireEngine(engine)->isLinkBroken(articulationID, link_index, instance) ? 1 : 0; });
    }

    PYHELIOS_API unsigned int physicsEngineGetBrokenLinkCount(PhysicsEngine *engine, unsigned int instance) {
        return guarded<unsigned int>("physicsEngineGetBrokenLinkCount", 0u, [&]() { return requireEngine(engine)->getBrokenLinkCount(instance); });
    }

    PYHELIOS_API float physicsEngineGetSoftContactForce(PhysicsEngine *engine, unsigned int instance) {
        return guarded<float>("physicsEngineGetSoftContactForce", 0.f, [&]() { return requireEngine(engine)->getSoftContactForce(instance); });
    }

    PYHELIOS_API float physicsEngineGetLinkRuptureMoment(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index) {
        return guarded<float>("physicsEngineGetLinkRuptureMoment", 0.f, [&]() { return requireEngine(engine)->getLinkRuptureMoment(articulationID, link_index); });
    }

    PYHELIOS_API void physicsEngineSetBreakageEnabled(PhysicsEngine *engine, int enabled) {
        guardedVoid("physicsEngineSetBreakageEnabled", [&]() { requireEngine(engine)->setBreakageEnabled(enabled != 0); });
    }

    PYHELIOS_API int physicsEngineIsBreakageEnabled(PhysicsEngine *engine) {
        return guarded<int>("physicsEngineIsBreakageEnabled", 0, [&]() { return requireEngine(engine)->isBreakageEnabled() ? 1 : 0; });
    }

    PYHELIOS_API void physicsEngineGetLinkPointPosition(PhysicsEngine *engine, unsigned int articulationID, unsigned int link_index, const float *rest_point, unsigned int instance, float *position) {
        guardedVoid("physicsEngineGetLinkPointPosition", [&]() {
            fromVec3(requireEngine(engine)->getLinkPointPosition(articulationID, link_index, toVec3(rest_point, "rest_point"), instance), position, "position");
        });
    }

    PYHELIOS_API void physicsEngineGetExternalContactForce(PhysicsEngine *engine, unsigned int articulationID, unsigned int instance, float *force) {
        guardedVoid("physicsEngineGetExternalContactForce", [&]() { fromVec3(requireEngine(engine)->getExternalContactForce(articulationID, instance), force, "force"); });
    }

    PYHELIOS_API unsigned int physicsEngineGetContactCount(PhysicsEngine *engine, unsigned int instance) {
        return guarded<unsigned int>("physicsEngineGetContactCount", 0u, [&]() { return requireEngine(engine)->getContactCount(instance); });
    }

    PYHELIOS_API float physicsEngineGetMaxLinkDisplacement(PhysicsEngine *engine, unsigned int instance) {
        return guarded<float>("physicsEngineGetMaxLinkDisplacement", 0.f, [&]() { return requireEngine(engine)->getMaxLinkDisplacement(instance); });
    }

    PYHELIOS_API float physicsEngineGetMaxLinkSpeed(PhysicsEngine *engine, unsigned int instance) {
        return guarded<float>("physicsEngineGetMaxLinkSpeed", 0.f, [&]() { return requireEngine(engine)->getMaxLinkSpeed(instance); });
    }

    PYHELIOS_API float physicsEngineGetMaxKinematicBoxPenetration(PhysicsEngine *engine, unsigned int instance) {
        return guarded<float>("physicsEngineGetMaxKinematicBoxPenetration", 0.f, [&]() { return requireEngine(engine)->getMaxKinematicBoxPenetration(instance); });
    }

    PYHELIOS_API unsigned int physicsEngineGetLinkOverlapCount(PhysicsEngine *engine, float min_depth, unsigned int instance) {
        return guarded<unsigned int>("physicsEngineGetLinkOverlapCount", 0u, [&]() { return requireEngine(engine)->getLinkOverlapCount(min_depth, instance); });
    }

    PYHELIOS_API float physicsEngineGetMaxLinkOverlapDepth(PhysicsEngine *engine, unsigned int instance) {
        return guarded<float>("physicsEngineGetMaxLinkOverlapDepth", 0.f, [&]() { return requireEngine(engine)->getMaxLinkOverlapDepth(instance); });
    }

    PYHELIOS_API unsigned int physicsEngineGetExcludedInitialOverlapCount(PhysicsEngine *engine) {
        return guarded<unsigned int>("physicsEngineGetExcludedInitialOverlapCount", 0u, [&]() { return requireEngine(engine)->getExcludedInitialOverlapCount(); });
    }

    PYHELIOS_API void physicsEngineDisableMessages(PhysicsEngine *engine) {
        guardedVoid("physicsEngineDisableMessages", [&]() { requireEngine(engine)->disableMessages(); });
    }

    PYHELIOS_API void physicsEngineEnableMessages(PhysicsEngine *engine) {
        guardedVoid("physicsEngineEnableMessages", [&]() { requireEngine(engine)->enableMessages(); });
    }

    // ---------------------------------------------------------------- ContactSensor

    PYHELIOS_API ContactSensor *createContactSensor(PhysicsEngine *engine, const char *body_name) {
        return guarded<ContactSensor *>("createContactSensor", nullptr, [&]() { return new ContactSensor(requireEngine(engine), requirePointer(body_name, "body_name")); });
    }

    PYHELIOS_API void destroyContactSensor(ContactSensor *sensor) {
        delete sensor;
    }

    PYHELIOS_API void contactSensorPrepareInstances(ContactSensor *sensor) {
        guardedVoid("contactSensorPrepareInstances", [&]() { requirePointer(sensor, "ContactSensor")->prepareInstances(); });
    }

    PYHELIOS_API unsigned int contactSensorGetPreparedInstanceCount(ContactSensor *sensor) {
        return guarded<unsigned int>("contactSensorGetPreparedInstanceCount", 0u, [&]() { return requirePointer(sensor, "ContactSensor")->getPreparedInstanceCount(); });
    }

    PYHELIOS_API void contactSensorSetTargetLink(ContactSensor *sensor, unsigned int articulationID, unsigned int link_index, unsigned int instance) {
        guardedVoid("contactSensorSetTargetLink", [&]() { requirePointer(sensor, "ContactSensor")->setTargetLink(articulationID, link_index, instance); });
    }

    PYHELIOS_API void contactSensorClearTargetLink(ContactSensor *sensor, unsigned int instance) {
        guardedVoid("contactSensorClearTargetLink", [&]() { requirePointer(sensor, "ContactSensor")->clearTargetLink(instance); });
    }

    PYHELIOS_API unsigned int contactSensorGetPartnerCount(ContactSensor *sensor) {
        return guarded<unsigned int>("contactSensorGetPartnerCount", 0u, [&]() { return static_cast<unsigned int>(requirePointer(sensor, "ContactSensor")->getPartnerNames().size()); });
    }

    PYHELIOS_API unsigned int contactSensorGetPartnerNames(ContactSensor *sensor, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("contactSensorGetPartnerNames", 0u, [&]() { return joinStrings(requirePointer(sensor, "ContactSensor")->getPartnerNames(), buffer, capacity); });
    }

    PYHELIOS_API void contactSensorGetForces(ContactSensor *sensor, unsigned int instance, float *forces, unsigned int force_values) {
        guardedVoid("contactSensorGetForces", [&]() {
            const std::vector<helios::vec3> values = requirePointer(sensor, "ContactSensor")->getForces(instance);
            requirePointer(forces, "forces");
            if (force_values != 3 * values.size()) {
                throw std::invalid_argument("forces has room for " + std::to_string(force_values) + " values, but there are " + std::to_string(values.size()) + " partners of 3 values");
            }
            for (size_t i = 0; i < values.size(); i++) {
                fromVec3(values[i], forces + 3 * i, "forces");
            }
        });
    }

    PYHELIOS_API void contactSensorGetForce(ContactSensor *sensor, const char *partner, unsigned int instance, float *force) {
        guardedVoid("contactSensorGetForce", [&]() { fromVec3(requirePointer(sensor, "ContactSensor")->getForce(requirePointer(partner, "partner"), instance), force, "force"); });
    }

    PYHELIOS_API void contactSensorGetTotalForce(ContactSensor *sensor, const char *const *excluded_partners, unsigned int excluded_count, unsigned int instance, float *force) {
        guardedVoid("contactSensorGetTotalForce", [&]() {
            fromVec3(requirePointer(sensor, "ContactSensor")->getTotalForce(toStrings(excluded_partners, excluded_count, "excluded_partners"), instance), force, "force");
        });
    }

    PYHELIOS_API int contactSensorIsPenetrating(ContactSensor *sensor, const char *const *excluded_partners, unsigned int excluded_count, unsigned int instance) {
        return guarded<int>("contactSensorIsPenetrating", 0, [&]() {
            return requirePointer(sensor, "ContactSensor")->isPenetrating(toStrings(excluded_partners, excluded_count, "excluded_partners"), instance) ? 1 : 0;
        });
    }

} // extern "C"

#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE

namespace {

    USDExportParameters fromC(const PyHeliosUSDExportParameters *p) {
        requirePointer(p, "USDExportParameters");
        USDExportParameters params;
        params.elastic_modulus = p->elastic_modulus;
        params.wood_density = p->wood_density;
        params.damping_time_constant = p->damping_time_constant;
        params.armature_stability_ratio = p->armature_stability_ratio;
        params.physics_steps_per_second = p->physics_steps_per_second;
        params.static_friction = p->static_friction;
        params.dynamic_friction = p->dynamic_friction;
        params.restitution = p->restitution;
        params.organ_spring_stiffness = p->organ_spring_stiffness;
        params.organ_spring_damping = p->organ_spring_damping;
        params.leaf_mass_per_area = p->leaf_mass_per_area;
        params.fruit_mass = p->fruit_mass;
        params.flower_mass = p->flower_mass;
        params.solver_position_iterations = p->solver_position_iterations;
        params.min_segment_length = p->min_segment_length;
        return params;
    }

    PlantPhysicsParameters fromC(const PyHeliosPlantPhysicsParameters *p) {
        requirePointer(p, "PlantPhysicsParameters");
        PlantPhysicsParameters params;
        params.apply_joint_armature = p->apply_joint_armature != 0;
        params.max_joint_bend_degrees = p->max_joint_bend_degrees;
        params.leaf_collisions = p->leaf_collisions != 0;
        params.leaf_collision_thickness = p->leaf_collision_thickness;
        params.leaf_collision_shape = fixedString(p->leaf_collision_shape, PYHELIOS_PHYSICS_NAME_CAPACITY, "leaf_collision_shape");
        params.rigid_internodes = p->rigid_internodes != 0;
        params.rigid_leaves = p->rigid_leaves != 0;
        if (p->flexible_link_count > 0) {
            requirePointer(p->flexible_links, "flexible_links");
        }
        if (p->detachable_link_count > 0) {
            requirePointer(p->detachable_links, "detachable_links");
        }
        params.flexible_links.assign(p->flexible_links, p->flexible_links + p->flexible_link_count);
        params.detachable_links.assign(p->detachable_links, p->detachable_links + p->detachable_link_count);
        if (p->stiffness_scaled_link_count > 0) {
            requirePointer(p->stiffness_scaled_links, "stiffness_scaled_links");
            requirePointer(p->stiffness_scales, "stiffness_scales");
            params.stiffness_scaled_links.assign(p->stiffness_scaled_links, p->stiffness_scaled_links + p->stiffness_scaled_link_count);
            params.stiffness_scales.assign(p->stiffness_scales, p->stiffness_scales + p->stiffness_scaled_link_count);
        }
        params.modulus_of_rupture = p->modulus_of_rupture;
        return params;
    }

    PlantArticulationLinkType toLinkType(int type) {
        if (type < ARTICULATION_LINK_INTERNODE || type > ARTICULATION_LINK_FLOWER) {
            throw std::invalid_argument("invalid PlantArticulationLinkType value " + std::to_string(type));
        }
        return static_cast<PlantArticulationLinkType>(type);
    }

    PlantArticulation *requireArticulation(PlantArticulation *articulation) {
        return requirePointer(articulation, "PlantArticulation");
    }

    template<typename T, typename F>
    void fillPerLink(PlantArticulation *articulation, T *out, unsigned int count, unsigned int values_per_link, const char *name, F value) {
        requireArticulation(articulation);
        const size_t n = articulation->links.size();
        if (count != n * values_per_link) {
            throw std::invalid_argument(std::string(name) + " has room for " + std::to_string(count) + " values, but there are " + std::to_string(n) + " links of " + std::to_string(values_per_link) + " values");
        }
        if (n > 0) {
            requirePointer(out, name);
        }
        for (size_t i = 0; i < n; i++) {
            value(articulation->links[i], out + values_per_link * i);
        }
    }

} // namespace

extern "C" {

    PYHELIOS_API void getDefaultUSDExportParameters(PyHeliosUSDExportParameters *parameters) {
        guardedVoid("getDefaultUSDExportParameters", [&]() {
            requirePointer(parameters, "USDExportParameters");
            const USDExportParameters params;
            parameters->elastic_modulus = params.elastic_modulus;
            parameters->wood_density = params.wood_density;
            parameters->damping_time_constant = params.damping_time_constant;
            parameters->armature_stability_ratio = params.armature_stability_ratio;
            parameters->physics_steps_per_second = params.physics_steps_per_second;
            parameters->static_friction = params.static_friction;
            parameters->dynamic_friction = params.dynamic_friction;
            parameters->restitution = params.restitution;
            parameters->organ_spring_stiffness = params.organ_spring_stiffness;
            parameters->organ_spring_damping = params.organ_spring_damping;
            parameters->leaf_mass_per_area = params.leaf_mass_per_area;
            parameters->fruit_mass = params.fruit_mass;
            parameters->flower_mass = params.flower_mass;
            parameters->solver_position_iterations = params.solver_position_iterations;
            parameters->min_segment_length = params.min_segment_length;
        });
    }

    PYHELIOS_API void getDefaultPlantPhysicsParameters(PyHeliosPlantPhysicsParameters *parameters) {
        guardedVoid("getDefaultPlantPhysicsParameters", [&]() {
            requirePointer(parameters, "PlantPhysicsParameters");
            const PlantPhysicsParameters params;
            std::memset(parameters, 0, sizeof(*parameters));
            parameters->apply_joint_armature = params.apply_joint_armature ? 1 : 0;
            parameters->max_joint_bend_degrees = params.max_joint_bend_degrees;
            parameters->leaf_collisions = params.leaf_collisions ? 1 : 0;
            parameters->leaf_collision_thickness = params.leaf_collision_thickness;
            copyString(params.leaf_collision_shape, parameters->leaf_collision_shape, PYHELIOS_PHYSICS_NAME_CAPACITY, "leaf_collision_shape");
            parameters->rigid_internodes = params.rigid_internodes ? 1 : 0;
            parameters->rigid_leaves = params.rigid_leaves ? 1 : 0;
            parameters->modulus_of_rupture = params.modulus_of_rupture;
        });
    }

    PYHELIOS_API unsigned int physicsEngineAddPlant(PhysicsEngine *engine, helios::Context *context, PlantArchitecture *plantarchitecture, unsigned int plantID, const PyHeliosUSDExportParameters *plant_physics,
                                                    const PyHeliosPlantPhysicsParameters *parameters) {
        return guarded<unsigned int>("physicsEngineAddPlant", 0u, [&]() {
            return addPlantToPhysicsEngine(*requireEngine(engine), *requirePointer(context, "Context"), *requirePointer(plantarchitecture, "PlantArchitecture"), plantID, fromC(plant_physics), fromC(parameters));
        });
    }

    PYHELIOS_API unsigned int physicsEnginePlantLinkLabel(int link_type, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("physicsEnginePlantLinkLabel", 0u, [&]() { return joinStrings({plantLinkLabel(toLinkType(link_type))}, buffer, capacity); });
    }

    PYHELIOS_API PlantArticulation *createPlantArticulation(PlantArchitecture *plantarchitecture, unsigned int plantID, const PyHeliosUSDExportParameters *parameters) {
        return guarded<PlantArticulation *>("createPlantArticulation", nullptr,
                                            [&]() { return new PlantArticulation(requirePointer(plantarchitecture, "PlantArchitecture")->getPlantArticulation(plantID, fromC(parameters))); });
    }

    PYHELIOS_API void destroyPlantArticulation(PlantArticulation *articulation) {
        delete articulation;
    }

    PYHELIOS_API unsigned int plantArticulationGetLinkCount(PlantArticulation *articulation) {
        return guarded<unsigned int>("plantArticulationGetLinkCount", 0u, [&]() { return static_cast<unsigned int>(requireArticulation(articulation)->links.size()); });
    }

    PYHELIOS_API unsigned int plantArticulationGetLinkNames(PlantArticulation *articulation, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("plantArticulationGetLinkNames", 0u, [&]() {
            std::vector<std::string> names;
            for (const auto &link: requireArticulation(articulation)->links) {
                names.push_back(link.name);
            }
            return joinStrings(names, buffer, capacity);
        });
    }

    PYHELIOS_API void plantArticulationGetLinkTypes(PlantArticulation *articulation, int *types, unsigned int count) {
        guardedVoid("plantArticulationGetLinkTypes", [&]() { fillPerLink(articulation, types, count, 1, "types", [](const PlantArticulationLink &l, int *o) { o[0] = static_cast<int>(l.type); }); });
    }

    PYHELIOS_API void plantArticulationGetLinkParents(PlantArticulation *articulation, int *parents, unsigned int count) {
        guardedVoid("plantArticulationGetLinkParents", [&]() { fillPerLink(articulation, parents, count, 1, "parents", [](const PlantArticulationLink &l, int *o) { o[0] = l.parent_index; }); });
    }

    PYHELIOS_API void plantArticulationGetLinkPositions(PlantArticulation *articulation, float *positions, unsigned int count) {
        guardedVoid("plantArticulationGetLinkPositions", [&]() {
            fillPerLink(articulation, positions, count, 3, "positions", [](const PlantArticulationLink &l, float *o) {
                o[0] = l.position.x;
                o[1] = l.position.y;
                o[2] = l.position.z;
            });
        });
    }

    PYHELIOS_API void plantArticulationGetLinkOrientations(PlantArticulation *articulation, float *orientations, unsigned int count) {
        guardedVoid("plantArticulationGetLinkOrientations", [&]() {
            fillPerLink(articulation, orientations, count, 4, "orientations", [](const PlantArticulationLink &l, float *o) {
                o[0] = l.qw;
                o[1] = l.qx;
                o[2] = l.qy;
                o[3] = l.qz;
            });
        });
    }

    PYHELIOS_API void plantArticulationGetLinkRadii(PlantArticulation *articulation, float *radii, unsigned int count) {
        guardedVoid("plantArticulationGetLinkRadii", [&]() { fillPerLink(articulation, radii, count, 1, "radii", [](const PlantArticulationLink &l, float *o) { o[0] = l.radius; }); });
    }

    PYHELIOS_API void plantArticulationGetLinkHalfLengths(PlantArticulation *articulation, float *half_lengths, unsigned int count) {
        guardedVoid("plantArticulationGetLinkHalfLengths",
                    [&]() { fillPerLink(articulation, half_lengths, count, 1, "half_lengths", [](const PlantArticulationLink &l, float *o) { o[0] = l.half_length; }); });
    }

    PYHELIOS_API void plantArticulationGetLinkMasses(PlantArticulation *articulation, float *masses, unsigned int count) {
        guardedVoid("plantArticulationGetLinkMasses", [&]() { fillPerLink(articulation, masses, count, 1, "masses", [](const PlantArticulationLink &l, float *o) { o[0] = l.mass; }); });
    }

    PYHELIOS_API void plantArticulationGetLinkObjectIDs(PlantArticulation *articulation, unsigned int *objIDs, unsigned int count) {
        guardedVoid("plantArticulationGetLinkObjectIDs",
                    [&]() { fillPerLink(articulation, objIDs, count, 1, "objIDs", [](const PlantArticulationLink &l, unsigned int *o) { o[0] = l.source_objID; }); });
    }

    PYHELIOS_API unsigned int plantArticulationGetJointCount(PlantArticulation *articulation) {
        return guarded<unsigned int>("plantArticulationGetJointCount", 0u, [&]() { return static_cast<unsigned int>(requireArticulation(articulation)->joints.size()); });
    }

    PYHELIOS_API void plantArticulationGetJoints(PlantArticulation *articulation, int *parents, int *children, float *stiffnesses, float *dampings, unsigned int count) {
        guardedVoid("plantArticulationGetJoints", [&]() {
            const auto &joints = requireArticulation(articulation)->joints;
            if (count != joints.size()) {
                throw std::invalid_argument("joint arrays have room for " + std::to_string(count) + " joints, but there are " + std::to_string(joints.size()));
            }
            if (count > 0) {
                requirePointer(parents, "parents");
                requirePointer(children, "children");
                requirePointer(stiffnesses, "stiffnesses");
                requirePointer(dampings, "dampings");
            }
            for (size_t i = 0; i < joints.size(); i++) {
                parents[i] = joints[i].parent_index;
                children[i] = joints[i].child_index;
                stiffnesses[i] = joints[i].stiffness;
                dampings[i] = joints[i].damping;
            }
        });
    }

    PYHELIOS_API unsigned int *plantArticulationFindLinksInBox(PlantArticulation *articulation, int link_type, const float *box_min, const float *box_max, unsigned int *count) {
        return guarded<unsigned int *>("plantArticulationFindLinksInBox", nullptr, [&]() {
            requirePointer(count, "count");
            *count = 0;
            return returnVector(findPlantLinksInBox(*requireArticulation(articulation), toLinkType(link_type), toVec3(box_min, "box_min"), toVec3(box_max, "box_max")), count);
        });
    }

    PYHELIOS_API unsigned int plantArticulationFindBearingInternode(PlantArticulation *articulation, unsigned int link_index) {
        return guarded<unsigned int>("plantArticulationFindBearingInternode", 0u, [&]() { return findBearingInternode(*requireArticulation(articulation), link_index); });
    }

    PYHELIOS_API unsigned int *plantArticulationFindSupportingInternodes(PlantArticulation *articulation, unsigned int link_index, unsigned int internode_count, unsigned int *count) {
        return guarded<unsigned int *>("plantArticulationFindSupportingInternodes", nullptr, [&]() {
            requirePointer(count, "count");
            *count = 0;
            return returnVector(findSupportingInternodes(*requireArticulation(articulation), link_index, internode_count), count);
        });
    }

    PYHELIOS_API NearestPlantOrgan *createNearestPlantOrgan(PlantArticulation *articulation, int link_type) {
        return guarded<NearestPlantOrgan *>("createNearestPlantOrgan", nullptr, [&]() { return new NearestPlantOrgan(*requireArticulation(articulation), toLinkType(link_type)); });
    }

    PYHELIOS_API void destroyNearestPlantOrgan(NearestPlantOrgan *finder) {
        delete finder;
    }

    PYHELIOS_API void nearestPlantOrganFind(NearestPlantOrgan *finder, const float *points, unsigned int count, unsigned int *link_indices, float *axis_offsets, float *surface_distances) {
        guardedVoid("nearestPlantOrganFind", [&]() {
            requirePointer(finder, "NearestPlantOrgan");
            if (count > 0) {
                requirePointer(points, "points");
                requirePointer(link_indices, "link_indices");
                requirePointer(axis_offsets, "axis_offsets");
                requirePointer(surface_distances, "surface_distances");
            }
            for (unsigned int i = 0; i < count; i++) {
                const NearestPlantOrganResult result = finder->find(toVec3(points + 3 * i, "points"));
                link_indices[i] = result.link_index;
                fromVec3(result.axis_offset, axis_offsets + 3 * i, "axis_offsets");
                surface_distances[i] = result.surface_distance;
            }
        });
    }

    PYHELIOS_API void nearestPlantOrganFindLive(NearestPlantOrgan *finder, PhysicsEngine *engine, unsigned int articulationID, unsigned int instance, const float *points, unsigned int count, unsigned int *link_indices, float *axis_offsets,
                                                float *surface_distances) {
        guardedVoid("nearestPlantOrganFindLive", [&]() {
            requirePointer(finder, "NearestPlantOrgan");
            requireEngine(engine);
            if (count > 0) {
                requirePointer(points, "points");
                requirePointer(link_indices, "link_indices");
                requirePointer(axis_offsets, "axis_offsets");
                requirePointer(surface_distances, "surface_distances");
            }
            for (unsigned int i = 0; i < count; i++) {
                const NearestPlantOrganResult result = finder->find(toVec3(points + 3 * i, "points"), *engine, articulationID, instance);
                link_indices[i] = result.link_index;
                fromVec3(result.axis_offset, axis_offsets + 3 * i, "axis_offsets");
                surface_distances[i] = result.surface_distance;
            }
        });
    }

} // extern "C"

#endif // PLANTARCHITECTURE_PLUGIN_AVAILABLE

#endif // PHYSICSENGINE_PLUGIN_AVAILABLE
