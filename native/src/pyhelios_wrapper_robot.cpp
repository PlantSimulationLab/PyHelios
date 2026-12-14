// PyHelios C Interface - Robot, components, control loops and parallel robot simulations (robotics plug-in)

#include "../include/pyhelios_wrapper_common.h"
#include "../include/pyhelios_wrapper_guarded.h"
#include "Context.h"

#ifdef ROBOTICS_PLUGIN_AVAILABLE
#include "../include/pyhelios_wrapper_robot.h"

using namespace pyhelios_guarded;

namespace {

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

    std::vector<float> toFloats(const float *values, unsigned int count, const char *name) {
        if (count > 0) {
            requirePointer(values, name);
        }
        return std::vector<float>(values, values + count);
    }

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

    Robot *requireRobot(Robot *robot) {
        return requirePointer(robot, "Robot");
    }

    VacuumCup *requireCup(VacuumCup *cup) {
        return requirePointer(cup, "VacuumCup");
    }

    ParallelGripper *requireGripper(ParallelGripper *gripper) {
        return requirePointer(gripper, "ParallelGripper");
    }

    ParallelRobotSimulations *requireSimulations(ParallelRobotSimulations *simulations) {
        return requirePointer(simulations, "ParallelRobotSimulations");
    }

    //! Run function(copy, handle of the copy's variant, instance) for every copy, in order
    template<typename H, typename F>
    void forEveryCopy(ParallelRobotSimulations *simulations, H *const *per_variant, const char *name, F function) {
        requireSimulations(simulations);
        requirePointer(per_variant, name);
        const uint variants = simulations->getVariantCount();
        for (uint v = 0; v < variants; v++) {
            requirePointer(per_variant[v], name);
        }
        const uint copies = simulations->getCopyCount();
        for (uint copy = 0; copy < copies; copy++) {
            function(copy, per_variant[simulations->getVariant(copy)], simulations->getInstance(copy));
        }
    }

    //! Run function(index, handle of the copy's variant, instance) for each listed copy
    template<typename H, typename F>
    void forListedCopies(ParallelRobotSimulations *simulations, H *const *per_variant, const unsigned int *copies, unsigned int count, const char *name, F function) {
        requireSimulations(simulations);
        if (count == 0) {
            return;
        }
        requirePointer(copies, "copies");
        requirePointer(per_variant, name);
        const uint copy_count = simulations->getCopyCount();
        for (unsigned int i = 0; i < count; i++) {
            if (copies[i] >= copy_count) {
                throw std::invalid_argument("copy " + std::to_string(copies[i]) + " does not exist; there are " + std::to_string(copy_count) + " copies");
            }
            H *handle = requirePointer(per_variant[simulations->getVariant(copies[i])], name);
            function(i, handle, simulations->getInstance(copies[i]));
        }
    }

    template<typename H, typename F>
    void gatherVec3(ParallelRobotSimulations *simulations, H *const *per_variant, float *out, const char *name, F value) {
        requirePointer(out, "output");
        forEveryCopy(simulations, per_variant, name, [&](uint copy, H *handle, uint instance) { fromVec3(value(handle, instance), out + 3 * copy, "output"); });
    }

    template<typename T, typename H, typename F>
    void gatherScalar(ParallelRobotSimulations *simulations, H *const *per_variant, T *out, const char *name, F value) {
        requirePointer(out, "output");
        forEveryCopy(simulations, per_variant, name, [&](uint copy, H *handle, uint instance) { out[copy] = static_cast<T>(value(handle, instance)); });
    }

    VacuumCupParameters fromC(const PyHeliosRobotVacuumCupParameters *p) {
        requirePointer(p, "VacuumCupParameters");
        VacuumCupParameters cup;
        cup.lip_radius = p->lip_radius;
        cup.lip_thickness = p->lip_thickness;
        cup.seal_reach = p->seal_reach;
        cup.stiffness = p->stiffness;
        cup.damping = p->damping;
        cup.ramp_seconds = p->ramp_seconds;
        cup.pull_limit = p->pull_limit;
        cup.shear_limit = p->shear_limit;
        cup.moment_limit = p->moment_limit;
        return cup;
    }

    ParallelGripperParameters fromC(const PyHeliosParallelGripperParameters *p) {
        requirePointer(p, "ParallelGripperParameters");
        ParallelGripperParameters gripper;
        gripper.capture_radius = p->capture_radius;
        gripper.open_position = p->open_position;
        gripper.stiffness = p->stiffness;
        gripper.damping = p->damping;
        gripper.ramp_seconds = p->ramp_seconds;
        gripper.slip_force = p->slip_force;
        gripper.slip_moment = p->slip_moment;
        return gripper;
    }

#ifdef HELIOS_ROBOTICS_CAMERA
    void requireImageSize(RobotCamera *camera, unsigned long long count, unsigned int values_per_pixel, const char *name) {
        const unsigned long long expected = static_cast<unsigned long long>(camera->getWidth()) * camera->getHeight() * values_per_pixel;
        if (count != expected) {
            throw std::invalid_argument(std::string(name) + " has room for " + std::to_string(count) + " values, but the image has " + std::to_string(expected));
        }
    }
#endif

} // namespace

extern "C" {

    // ---------------------------------------------------------------- Robot

    PYHELIOS_API Robot *createRobot(PhysicsEngine *engine, const char *model_file, const char *name, const float *position, float yaw_degrees) {
        return guarded<Robot *>("createRobot", nullptr, [&]() {
            return new Robot(requirePointer(engine, "PhysicsEngine"), requirePointer(model_file, "model_file"), requirePointer(name, "name"), toVec3(position, "position"), yaw_degrees);
        });
    }

    PYHELIOS_API void destroyRobot(Robot *robot) {
        delete robot;
    }

    PYHELIOS_API void robotAddJointServo(Robot *robot, const char *joint_name, float stiffness, float damping, float force_limit, float armature) {
        guardedVoid("robotAddJointServo", [&]() { requireRobot(robot)->addJointServo(requirePointer(joint_name, "joint_name"), stiffness, damping, force_limit, armature); });
    }

    PYHELIOS_API void robotSetTool(Robot *robot, const char *body_name, const float *point, const float *axis) {
        guardedVoid("robotSetTool", [&]() { requireRobot(robot)->setTool(requirePointer(body_name, "body_name"), toVec3(point, "point"), toVec3(axis, "axis")); });
    }

    PYHELIOS_API void robotInitialize(Robot *robot) {
        guardedVoid("robotInitialize", [&]() { requireRobot(robot)->initialize(); });
    }

    PYHELIOS_API void robotPrepareInstances(Robot *robot) {
        guardedVoid("robotPrepareInstances", [&]() { requireRobot(robot)->prepareInstances(); });
    }

    PYHELIOS_API void robotSetHomePose(Robot *robot, const float *positions, unsigned int count) {
        guardedVoid("robotSetHomePose", [&]() { requireRobot(robot)->setHomePose(toFloats(positions, count, "positions")); });
    }

    PYHELIOS_API void robotResetInstance(Robot *robot, unsigned int instance) {
        guardedVoid("robotResetInstance", [&]() { requireRobot(robot)->resetInstance(instance); });
    }

    PYHELIOS_API unsigned int robotGetJointCount(Robot *robot) {
        return guarded<unsigned int>("robotGetJointCount", 0u, [&]() { return static_cast<unsigned int>(requireRobot(robot)->getJointNames().size()); });
    }

    PYHELIOS_API unsigned int robotGetJointNames(Robot *robot, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("robotGetJointNames", 0u, [&]() { return joinStrings(requireRobot(robot)->getJointNames(), buffer, capacity); });
    }

    PYHELIOS_API void robotGetJointRange(Robot *robot, const char *joint_name, float *range) {
        guardedVoid("robotGetJointRange", [&]() {
            requirePointer(range, "range");
            const helios::vec2 r = requireRobot(robot)->getJointRange(requirePointer(joint_name, "joint_name"));
            range[0] = r.x;
            range[1] = r.y;
        });
    }

    PYHELIOS_API unsigned int robotGetName(Robot *robot, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("robotGetName", 0u, [&]() { return joinStrings({requireRobot(robot)->getName()}, buffer, capacity); });
    }

    PYHELIOS_API void robotGetBasePosition(Robot *robot, float *position) {
        guardedVoid("robotGetBasePosition", [&]() { fromVec3(requireRobot(robot)->getBasePosition(), position, "position"); });
    }

    PYHELIOS_API float robotGetBaseYaw(Robot *robot) {
        return guarded<float>("robotGetBaseYaw", 0.f, [&]() { return requireRobot(robot)->getBaseYaw(); });
    }

    PYHELIOS_API void robotSetJointTargets(Robot *robot, const float *targets, unsigned int count, unsigned int instance) {
        guardedVoid("robotSetJointTargets", [&]() { requireRobot(robot)->setJointTargets(toFloats(targets, count, "targets"), instance); });
    }

    PYHELIOS_API void robotSetJointTarget(Robot *robot, const char *joint_name, float target, unsigned int instance) {
        guardedVoid("robotSetJointTarget", [&]() { requireRobot(robot)->setJointTarget(requirePointer(joint_name, "joint_name"), target, instance); });
    }

    PYHELIOS_API void robotSetJointPositions(Robot *robot, const float *positions, unsigned int count, unsigned int instance) {
        guardedVoid("robotSetJointPositions", [&]() { requireRobot(robot)->setJointPositions(toFloats(positions, count, "positions"), instance); });
    }

    PYHELIOS_API void robotGetJointPositions(Robot *robot, unsigned int instance, float *positions, unsigned int count) {
        guardedVoid("robotGetJointPositions", [&]() { copyOut(requireRobot(robot)->getJointPositions(instance), positions, count, "positions"); });
    }

    PYHELIOS_API void robotGetToolPosition(Robot *robot, unsigned int instance, float *position) {
        guardedVoid("robotGetToolPosition", [&]() { fromVec3(requireRobot(robot)->getToolPosition(instance), position, "position"); });
    }

    PYHELIOS_API void robotGetToolAxis(Robot *robot, unsigned int instance, float *axis) {
        guardedVoid("robotGetToolAxis", [&]() { fromVec3(requireRobot(robot)->getToolAxis(instance), axis, "axis"); });
    }

    PYHELIOS_API void robotGetToolForce(Robot *robot, unsigned int instance, float *force) {
        guardedVoid("robotGetToolForce", [&]() { fromVec3(requireRobot(robot)->getToolForce(instance), force, "force"); });
    }

    PYHELIOS_API int robotSolveInverseKinematics(Robot *robot, const float *target_position, const float *target_axis, const char *const *locked_joints, unsigned int locked_count, unsigned int instance,
                                                 float *joint_positions, unsigned int joint_count, float *position_error, float *axis_error_degrees) {
        return guarded<int>("robotSolveInverseKinematics", 0, [&]() {
            const RobotInverseKinematicsResult result =
                    requireRobot(robot)->solveInverseKinematics(toVec3(target_position, "target_position"), toVec3(target_axis, "target_axis"), toStrings(locked_joints, locked_count, "locked_joints"), instance);
            copyOut(result.joint_positions, joint_positions, joint_count, "joint_positions");
            *requirePointer(position_error, "position_error") = result.position_error;
            *requirePointer(axis_error_degrees, "axis_error_degrees") = result.axis_error_degrees;
            return result.converged ? 1 : 0;
        });
    }

    // ---------------------------------------------------------------- components (generic)

    PYHELIOS_API void robotComponentPrepareInstances(RobotComponent *component) {
        guardedVoid("robotComponentPrepareInstances", [&]() { requirePointer(component, "RobotComponent")->prepareInstances(); });
    }

    PYHELIOS_API void robotComponentResetInstance(RobotComponent *component, unsigned int instance) {
        guardedVoid("robotComponentResetInstance", [&]() { requirePointer(component, "RobotComponent")->resetInstance(instance); });
    }

    PYHELIOS_API unsigned int robotActionGetActionSize(RobotAction *action) {
        return guarded<unsigned int>("robotActionGetActionSize", 0u, [&]() { return requirePointer(action, "RobotAction")->getActionSize(); });
    }

    PYHELIOS_API RobotComponent *robotActionAsComponent(RobotAction *action) {
        return static_cast<RobotComponent *>(action);
    }

    // ---------------------------------------------------------------- VacuumCup

    PYHELIOS_API void getDefaultRobotVacuumCupParameters(PyHeliosRobotVacuumCupParameters *parameters) {
        guardedVoid("getDefaultRobotVacuumCupParameters", [&]() {
            requirePointer(parameters, "VacuumCupParameters");
            const VacuumCupParameters cup;
            parameters->lip_radius = cup.lip_radius;
            parameters->lip_thickness = cup.lip_thickness;
            parameters->seal_reach = cup.seal_reach;
            parameters->stiffness = cup.stiffness;
            parameters->damping = cup.damping;
            parameters->ramp_seconds = cup.ramp_seconds;
            parameters->pull_limit = cup.pull_limit;
            parameters->shear_limit = cup.shear_limit;
            parameters->moment_limit = cup.moment_limit;
        });
    }

    PYHELIOS_API VacuumCup *createVacuumCup(Robot *robot, const char *body_name, const float *face_center, const float *face_normal, const PyHeliosRobotVacuumCupParameters *parameters) {
        return guarded<VacuumCup *>("createVacuumCup", nullptr, [&]() {
            return new VacuumCup(requireRobot(robot), requirePointer(body_name, "body_name"), toVec3(face_center, "face_center"), toVec3(face_normal, "face_normal"), fromC(parameters));
        });
    }

    PYHELIOS_API void destroyVacuumCup(VacuumCup *cup) {
        delete cup;
    }

    PYHELIOS_API RobotComponent *vacuumCupAsComponent(VacuumCup *cup) {
        return static_cast<RobotComponent *>(cup);
    }

    PYHELIOS_API void vacuumCupSetTarget(VacuumCup *cup, unsigned int articulationID, unsigned int link_index, unsigned int instance) {
        guardedVoid("vacuumCupSetTarget", [&]() { requireCup(cup)->setTarget(articulationID, link_index, instance); });
    }

    PYHELIOS_API int vacuumCupGrip(VacuumCup *cup, unsigned int instance) {
        return guarded<int>("vacuumCupGrip", 0, [&]() { return requireCup(cup)->grip(instance) ? 1 : 0; });
    }

    PYHELIOS_API void vacuumCupRelease(VacuumCup *cup, unsigned int instance) {
        guardedVoid("vacuumCupRelease", [&]() { requireCup(cup)->release(instance); });
    }

    // helios-core v1.3.101+
    PYHELIOS_API void vacuumCupApplyForces(VacuumCup *cup, float dt, unsigned int instance) {
        guardedVoid("vacuumCupApplyForces", [&]() { requireCup(cup)->applyForces(dt, instance); });
    }

    PYHELIOS_API int vacuumCupIsGripped(VacuumCup *cup, unsigned int instance) {
        return guarded<int>("vacuumCupIsGripped", 0, [&]() { return requireCup(cup)->isGripped(instance) ? 1 : 0; });
    }

    PYHELIOS_API int vacuumCupIsSealBroken(VacuumCup *cup, unsigned int instance) {
        return guarded<int>("vacuumCupIsSealBroken", 0, [&]() { return requireCup(cup)->isSealBroken(instance) ? 1 : 0; });
    }

    PYHELIOS_API int vacuumCupIsSealOverloaded(VacuumCup *cup, unsigned int instance) {
        return guarded<int>("vacuumCupIsSealOverloaded", 0, [&]() { return requireCup(cup)->isSealOverloaded(instance) ? 1 : 0; });
    }

    PYHELIOS_API float vacuumCupGetSealLoad(VacuumCup *cup, unsigned int instance) {
        return guarded<float>("vacuumCupGetSealLoad", 0.f, [&]() { return requireCup(cup)->getSealLoad(instance); });
    }

    PYHELIOS_API float vacuumCupGetPullForce(VacuumCup *cup, unsigned int instance) {
        return guarded<float>("vacuumCupGetPullForce", 0.f, [&]() { return requireCup(cup)->getPullForce(instance); });
    }

    PYHELIOS_API float vacuumCupGetSealGap(VacuumCup *cup, unsigned int instance) {
        return guarded<float>("vacuumCupGetSealGap", 0.f, [&]() { return requireCup(cup)->getSealGap(instance); });
    }

    PYHELIOS_API float vacuumCupGetSeatDistance(VacuumCup *cup, unsigned int instance) {
        return guarded<float>("vacuumCupGetSeatDistance", 0.f, [&]() { return requireCup(cup)->getSeatDistance(instance); });
    }

    PYHELIOS_API void vacuumCupGetForceOnTarget(VacuumCup *cup, unsigned int instance, float *force) {
        guardedVoid("vacuumCupGetForceOnTarget", [&]() { fromVec3(requireCup(cup)->getForceOnTarget(instance), force, "force"); });
    }

    PYHELIOS_API void vacuumCupGetFacePosition(VacuumCup *cup, unsigned int instance, float *position) {
        guardedVoid("vacuumCupGetFacePosition", [&]() { fromVec3(requireCup(cup)->getFacePosition(instance), position, "position"); });
    }

    PYHELIOS_API void vacuumCupGetAxis(VacuumCup *cup, unsigned int instance, float *axis) {
        guardedVoid("vacuumCupGetAxis", [&]() { fromVec3(requireCup(cup)->getAxis(instance), axis, "axis"); });
    }

    PYHELIOS_API void vacuumCupGetTargetPosition(VacuumCup *cup, unsigned int instance, float *position) {
        guardedVoid("vacuumCupGetTargetPosition", [&]() { fromVec3(requireCup(cup)->getTargetPosition(instance), position, "position"); });
    }

    PYHELIOS_API void vacuumCupGetOffAxis(VacuumCup *cup, unsigned int instance, float *offset) {
        guardedVoid("vacuumCupGetOffAxis", [&]() { fromVec3(requireCup(cup)->getOffAxis(instance), offset, "offset"); });
    }

    PYHELIOS_API VacuumCupGripAction *createVacuumCupGripAction(VacuumCup *cup, int release_unless_positive) {
        return guarded<VacuumCupGripAction *>("createVacuumCupGripAction", nullptr, [&]() { return new VacuumCupGripAction(requireCup(cup), release_unless_positive != 0); });
    }

    PYHELIOS_API void destroyVacuumCupGripAction(VacuumCupGripAction *action) {
        delete action;
    }

    PYHELIOS_API RobotAction *vacuumCupGripActionAsAction(VacuumCupGripAction *action) {
        return static_cast<RobotAction *>(action);
    }

    // ---------------------------------------------------------------- ParallelGripper

    PYHELIOS_API void getDefaultParallelGripperParameters(PyHeliosParallelGripperParameters *parameters) {
        guardedVoid("getDefaultParallelGripperParameters", [&]() {
            requirePointer(parameters, "ParallelGripperParameters");
            const ParallelGripperParameters gripper;
            parameters->capture_radius = gripper.capture_radius;
            parameters->open_position = gripper.open_position;
            parameters->stiffness = gripper.stiffness;
            parameters->damping = gripper.damping;
            parameters->ramp_seconds = gripper.ramp_seconds;
            parameters->slip_force = gripper.slip_force;
            parameters->slip_moment = gripper.slip_moment;
        });
    }

    PYHELIOS_API ParallelGripper *createParallelGripper(Robot *robot, const char *body_name, const float *grasp_point, const float *approach_axis, const char *const *finger_joints, unsigned int finger_count,
                                                        const PyHeliosParallelGripperParameters *parameters) {
        return guarded<ParallelGripper *>("createParallelGripper", nullptr, [&]() {
            return new ParallelGripper(requireRobot(robot), requirePointer(body_name, "body_name"), toVec3(grasp_point, "grasp_point"), toVec3(approach_axis, "approach_axis"),
                                       toStrings(finger_joints, finger_count, "finger_joints"), fromC(parameters));
        });
    }

    PYHELIOS_API void destroyParallelGripper(ParallelGripper *gripper) {
        delete gripper;
    }

    PYHELIOS_API RobotComponent *parallelGripperAsComponent(ParallelGripper *gripper) {
        return static_cast<RobotComponent *>(gripper);
    }

    PYHELIOS_API void parallelGripperSetTarget(ParallelGripper *gripper, unsigned int articulationID, unsigned int link_index, unsigned int instance) {
        guardedVoid("parallelGripperSetTarget", [&]() { requireGripper(gripper)->setTarget(articulationID, link_index, instance); });
    }

    PYHELIOS_API int parallelGripperGrasp(ParallelGripper *gripper, unsigned int instance) {
        return guarded<int>("parallelGripperGrasp", 0, [&]() { return requireGripper(gripper)->grasp(instance) ? 1 : 0; });
    }

    PYHELIOS_API void parallelGripperRelease(ParallelGripper *gripper, unsigned int instance) {
        guardedVoid("parallelGripperRelease", [&]() { requireGripper(gripper)->release(instance); });
    }

    // helios-core v1.3.101+
    PYHELIOS_API void parallelGripperApplyForces(ParallelGripper *gripper, float dt, unsigned int instance) {
        guardedVoid("parallelGripperApplyForces", [&]() { requireGripper(gripper)->applyForces(dt, instance); });
    }

    PYHELIOS_API int parallelGripperIsHolding(ParallelGripper *gripper, unsigned int instance) {
        return guarded<int>("parallelGripperIsHolding", 0, [&]() { return requireGripper(gripper)->isHolding(instance) ? 1 : 0; });
    }

    PYHELIOS_API int parallelGripperHasSlipped(ParallelGripper *gripper, unsigned int instance) {
        return guarded<int>("parallelGripperHasSlipped", 0, [&]() { return requireGripper(gripper)->hasSlipped(instance) ? 1 : 0; });
    }

    PYHELIOS_API float parallelGripperGetGripLoad(ParallelGripper *gripper, unsigned int instance) {
        return guarded<float>("parallelGripperGetGripLoad", 0.f, [&]() { return requireGripper(gripper)->getGripLoad(instance); });
    }

    PYHELIOS_API float parallelGripperGetPullForce(ParallelGripper *gripper, unsigned int instance) {
        return guarded<float>("parallelGripperGetPullForce", 0.f, [&]() { return requireGripper(gripper)->getPullForce(instance); });
    }

    PYHELIOS_API float parallelGripperGetTargetDistance(ParallelGripper *gripper, unsigned int instance) {
        return guarded<float>("parallelGripperGetTargetDistance", 0.f, [&]() { return requireGripper(gripper)->getTargetDistance(instance); });
    }

    PYHELIOS_API float parallelGripperGetTargetRadius(ParallelGripper *gripper, unsigned int instance) {
        return guarded<float>("parallelGripperGetTargetRadius", 0.f, [&]() { return requireGripper(gripper)->getTargetRadius(instance); });
    }

    PYHELIOS_API float parallelGripperGetFingerTarget(ParallelGripper *gripper, unsigned int instance) {
        return guarded<float>("parallelGripperGetFingerTarget", 0.f, [&]() { return requireGripper(gripper)->getFingerTarget(instance); });
    }

    PYHELIOS_API void parallelGripperGetForceOnTarget(ParallelGripper *gripper, unsigned int instance, float *force) {
        guardedVoid("parallelGripperGetForceOnTarget", [&]() { fromVec3(requireGripper(gripper)->getForceOnTarget(instance), force, "force"); });
    }

    PYHELIOS_API void parallelGripperGetGraspPosition(ParallelGripper *gripper, unsigned int instance, float *position) {
        guardedVoid("parallelGripperGetGraspPosition", [&]() { fromVec3(requireGripper(gripper)->getGraspPosition(instance), position, "position"); });
    }

    PYHELIOS_API void parallelGripperGetAxis(ParallelGripper *gripper, unsigned int instance, float *axis) {
        guardedVoid("parallelGripperGetAxis", [&]() { fromVec3(requireGripper(gripper)->getAxis(instance), axis, "axis"); });
    }

    PYHELIOS_API void parallelGripperGetTargetPosition(ParallelGripper *gripper, unsigned int instance, float *position) {
        guardedVoid("parallelGripperGetTargetPosition", [&]() { fromVec3(requireGripper(gripper)->getTargetPosition(instance), position, "position"); });
    }

    PYHELIOS_API ParallelGripperAction *createParallelGripperAction(ParallelGripper *gripper, int release_unless_positive) {
        return guarded<ParallelGripperAction *>("createParallelGripperAction", nullptr, [&]() { return new ParallelGripperAction(requireGripper(gripper), release_unless_positive != 0); });
    }

    PYHELIOS_API void destroyParallelGripperAction(ParallelGripperAction *action) {
        delete action;
    }

    PYHELIOS_API RobotAction *parallelGripperActionAsAction(ParallelGripperAction *action) {
        return static_cast<RobotAction *>(action);
    }

    // ---------------------------------------------------------------- ToolVelocityAction

    PYHELIOS_API ToolVelocityAction *createToolVelocityAction(Robot *robot, float max_speed, float max_lead) {
        return guarded<ToolVelocityAction *>("createToolVelocityAction", nullptr, [&]() { return new ToolVelocityAction(requireRobot(robot), max_speed, max_lead); });
    }

    PYHELIOS_API void destroyToolVelocityAction(ToolVelocityAction *action) {
        delete action;
    }

    PYHELIOS_API RobotAction *toolVelocityActionAsAction(ToolVelocityAction *action) {
        return static_cast<RobotAction *>(action);
    }

    PYHELIOS_API void toolVelocityActionSetLockedJoints(ToolVelocityAction *action, const char *const *joint_names, unsigned int count) {
        guardedVoid("toolVelocityActionSetLockedJoints", [&]() { requirePointer(action, "ToolVelocityAction")->setLockedJoints(toStrings(joint_names, count, "joint_names")); });
    }

    PYHELIOS_API void toolVelocityActionSetToolAxis(ToolVelocityAction *action, const float *axis) {
        guardedVoid("toolVelocityActionSetToolAxis", [&]() { requirePointer(action, "ToolVelocityAction")->setToolAxis(toVec3(axis, "axis")); });
    }

    PYHELIOS_API void toolVelocityActionSetToolAxisAwayFromPivot(ToolVelocityAction *action, const float *pivot, const char *slide_joint, float min_distance) {
        guardedVoid("toolVelocityActionSetToolAxisAwayFromPivot",
                    [&]() { requirePointer(action, "ToolVelocityAction")->setToolAxisAwayFromPivot(toVec3(pivot, "pivot"), requirePointer(slide_joint, "slide_joint"), min_distance); });
    }

    PYHELIOS_API void toolVelocityActionApply(ToolVelocityAction *action, const float *command, float dt, unsigned int instance) {
        guardedVoid("toolVelocityActionApply", [&]() { requirePointer(action, "ToolVelocityAction")->apply(toVec3(command, "command"), dt, instance); });
    }

    PYHELIOS_API void toolVelocityActionGetTarget(ToolVelocityAction *action, unsigned int instance, float *target) {
        guardedVoid("toolVelocityActionGetTarget", [&]() { fromVec3(requirePointer(action, "ToolVelocityAction")->getTarget(instance), target, "target"); });
    }

    // ---------------------------------------------------------------- ProtectiveStop

    PYHELIOS_API ProtectiveStop *createProtectiveStop(ContactSensor *sensor, float force_limit, const char *const *ignored_partners, unsigned int ignored_count) {
        return guarded<ProtectiveStop *>("createProtectiveStop", nullptr,
                                         [&]() { return new ProtectiveStop(requirePointer(sensor, "ContactSensor"), force_limit, toStrings(ignored_partners, ignored_count, "ignored_partners")); });
    }

    PYHELIOS_API void destroyProtectiveStop(ProtectiveStop *stop) {
        delete stop;
    }

    PYHELIOS_API RobotComponent *protectiveStopAsComponent(ProtectiveStop *stop) {
        return static_cast<RobotComponent *>(stop);
    }

    PYHELIOS_API float protectiveStopGetPeakForce(ProtectiveStop *stop, unsigned int instance) {
        return guarded<float>("protectiveStopGetPeakForce", 0.f, [&]() { return requirePointer(stop, "ProtectiveStop")->getPeakForce(instance); });
    }

    PYHELIOS_API float protectiveStopUpdate(ProtectiveStop *stop, unsigned int instance) {
        return guarded<float>("protectiveStopUpdate", 0.f, [&]() { return requirePointer(stop, "ProtectiveStop")->update(instance); });
    }

    PYHELIOS_API float protectiveStopMeasureForce(ProtectiveStop *stop, unsigned int instance) {
        return guarded<float>("protectiveStopMeasureForce", 0.f, [&]() { return requirePointer(stop, "ProtectiveStop")->measureForce(instance); });
    }

    PYHELIOS_API int protectiveStopIsStopped(ProtectiveStop *stop, unsigned int instance) {
        return guarded<int>("protectiveStopIsStopped", 0, [&]() { return requirePointer(stop, "ProtectiveStop")->isStopped(instance) ? 1 : 0; });
    }

    PYHELIOS_API float protectiveStopGetForceLimit(ProtectiveStop *stop) {
        return guarded<float>("protectiveStopGetForceLimit", 0.f, [&]() { return requirePointer(stop, "ProtectiveStop")->getForceLimit(); });
    }

    // ---------------------------------------------------------------- joint actions

    PYHELIOS_API JointPositionAction *createJointPositionAction(Robot *robot, const char *const *joint_names, unsigned int count, const float *ranges) {
        return guarded<JointPositionAction *>("createJointPositionAction", nullptr, [&]() {
            std::vector<helios::vec2> range_list;
            if (ranges != nullptr) {
                for (unsigned int i = 0; i < count; i++) {
                    range_list.push_back(helios::make_vec2(ranges[2 * i], ranges[2 * i + 1]));
                }
            }
            return new JointPositionAction(requireRobot(robot), toStrings(joint_names, count, "joint_names"), range_list);
        });
    }

    PYHELIOS_API void destroyJointPositionAction(JointPositionAction *action) {
        delete action;
    }

    PYHELIOS_API RobotAction *jointPositionActionAsAction(JointPositionAction *action) {
        return static_cast<RobotAction *>(action);
    }

    PYHELIOS_API JointVelocityAction *createJointVelocityAction(Robot *robot, const char *const *joint_names, unsigned int count, const float *max_speeds, const float *max_leads) {
        return guarded<JointVelocityAction *>("createJointVelocityAction", nullptr, [&]() {
            return new JointVelocityAction(requireRobot(robot), toStrings(joint_names, count, "joint_names"), toFloats(max_speeds, count, "max_speeds"), toFloats(max_leads, count, "max_leads"));
        });
    }

    PYHELIOS_API void destroyJointVelocityAction(JointVelocityAction *action) {
        delete action;
    }

    PYHELIOS_API RobotAction *jointVelocityActionAsAction(JointVelocityAction *action) {
        return static_cast<RobotAction *>(action);
    }

    PYHELIOS_API void jointVelocityActionGetTargets(JointVelocityAction *action, unsigned int instance, float *targets, unsigned int count) {
        guardedVoid("jointVelocityActionGetTargets", [&]() { copyOut(requirePointer(action, "JointVelocityAction")->getTargets(instance), targets, count, "targets"); });
    }

    PYHELIOS_API BaseVelocityAction *createBaseVelocityAction(Robot *robot, const char *x_joint, const char *y_joint, const char *yaw_joint, float max_speed, float max_lateral_speed, float max_turn_rate,
                                                              float max_lead, float max_turn_lead) {
        return guarded<BaseVelocityAction *>("createBaseVelocityAction", nullptr, [&]() {
            return new BaseVelocityAction(requireRobot(robot), requirePointer(x_joint, "x_joint"), requirePointer(y_joint, "y_joint"), requirePointer(yaw_joint, "yaw_joint"), max_speed, max_lateral_speed,
                                          max_turn_rate, max_lead, max_turn_lead);
        });
    }

    PYHELIOS_API void destroyBaseVelocityAction(BaseVelocityAction *action) {
        delete action;
    }

    PYHELIOS_API RobotAction *baseVelocityActionAsAction(BaseVelocityAction *action) {
        return static_cast<RobotAction *>(action);
    }

    PYHELIOS_API void baseVelocityActionGetTargets(BaseVelocityAction *action, unsigned int instance, float *targets) {
        guardedVoid("baseVelocityActionGetTargets", [&]() { fromVec3(requirePointer(action, "BaseVelocityAction")->getTargets(instance), targets, "targets"); });
    }

    // ---------------------------------------------------------------- ControlLoop

    PYHELIOS_API ControlLoop *createControlLoop(PhysicsEngine *engine, unsigned int physics_steps_per_control) {
        return guarded<ControlLoop *>("createControlLoop", nullptr, [&]() { return new ControlLoop(requirePointer(engine, "PhysicsEngine"), physics_steps_per_control); });
    }

    PYHELIOS_API void destroyControlLoop(ControlLoop *loop) {
        delete loop;
    }

    PYHELIOS_API void controlLoopAddComponent(ControlLoop *loop, RobotComponent *component) {
        guardedVoid("controlLoopAddComponent", [&]() { requirePointer(loop, "ControlLoop")->addComponent(requirePointer(component, "RobotComponent")); });
    }

    PYHELIOS_API unsigned int controlLoopGetPhysicsStepsPerControl(ControlLoop *loop) {
        return guarded<unsigned int>("controlLoopGetPhysicsStepsPerControl", 0u, [&]() { return requirePointer(loop, "ControlLoop")->getPhysicsStepsPerControl(); });
    }

    PYHELIOS_API float controlLoopGetControlPeriod(ControlLoop *loop) {
        return guarded<float>("controlLoopGetControlPeriod", 0.f, [&]() { return requirePointer(loop, "ControlLoop")->getControlPeriod(); });
    }

    PYHELIOS_API void controlLoopPrepareInstances(ControlLoop *loop) {
        guardedVoid("controlLoopPrepareInstances", [&]() { requirePointer(loop, "ControlLoop")->prepareInstances(); });
    }

    PYHELIOS_API void controlLoopResetInstance(ControlLoop *loop, unsigned int instance) {
        guardedVoid("controlLoopResetInstance", [&]() { requirePointer(loop, "ControlLoop")->resetInstance(instance); });
    }

    PYHELIOS_API void controlLoopStep(ControlLoop *loop, unsigned int instance, unsigned int *physics_steps, int *event) {
        guardedVoid("controlLoopStep", [&]() {
            const ControlStepResult result = requirePointer(loop, "ControlLoop")->step(instance);
            *requirePointer(physics_steps, "physics_steps") = result.physics_steps;
            *requirePointer(event, "event") = result.event ? 1 : 0;
        });
    }

    // ---------------------------------------------------------------- ParallelRobotSimulations

    PYHELIOS_API ParallelRobotSimulations *createParallelRobotSimulations(unsigned int thread_count) {
        return guarded<ParallelRobotSimulations *>("createParallelRobotSimulations", nullptr, [&]() { return new ParallelRobotSimulations(thread_count); });
    }

    PYHELIOS_API void destroyParallelRobotSimulations(ParallelRobotSimulations *simulations) {
        delete simulations;
    }

    PYHELIOS_API unsigned int parallelRobotSimulationsAddVariant(ParallelRobotSimulations *simulations, PhysicsEngine *engine, ControlLoop *loop, RobotAction *const *actions, unsigned int action_count) {
        return guarded<unsigned int>("parallelRobotSimulationsAddVariant", 0u, [&]() {
            std::vector<RobotAction *> action_list;
            if (action_count > 0) {
                requirePointer(actions, "actions");
            }
            for (unsigned int i = 0; i < action_count; i++) {
                action_list.push_back(requirePointer(actions[i], "actions"));
            }
            return requireSimulations(simulations)->addVariant(requirePointer(engine, "PhysicsEngine"), requirePointer(loop, "ControlLoop"), action_list);
        });
    }

    PYHELIOS_API unsigned int parallelRobotSimulationsGetCopyCount(ParallelRobotSimulations *simulations) {
        return guarded<unsigned int>("parallelRobotSimulationsGetCopyCount", 0u, [&]() { return requireSimulations(simulations)->getCopyCount(); });
    }

    PYHELIOS_API unsigned int parallelRobotSimulationsGetVariantCount(ParallelRobotSimulations *simulations) {
        return guarded<unsigned int>("parallelRobotSimulationsGetVariantCount", 0u, [&]() { return requireSimulations(simulations)->getVariantCount(); });
    }

    PYHELIOS_API unsigned int parallelRobotSimulationsGetActionSize(ParallelRobotSimulations *simulations) {
        return guarded<unsigned int>("parallelRobotSimulationsGetActionSize", 0u, [&]() { return requireSimulations(simulations)->getActionSize(); });
    }

    PYHELIOS_API unsigned int parallelRobotSimulationsGetThreadCount(ParallelRobotSimulations *simulations) {
        return guarded<unsigned int>("parallelRobotSimulationsGetThreadCount", 0u, [&]() { return requireSimulations(simulations)->getThreadCount(); });
    }

    PYHELIOS_API void parallelRobotSimulationsGetCopies(ParallelRobotSimulations *simulations, unsigned int *variants, unsigned int *instances, unsigned int count) {
        guardedVoid("parallelRobotSimulationsGetCopies", [&]() {
            const uint copies = requireSimulations(simulations)->getCopyCount();
            if (count != copies) {
                throw std::invalid_argument("arrays have room for " + std::to_string(count) + " copies, but there are " + std::to_string(copies));
            }
            if (copies > 0) {
                requirePointer(variants, "variants");
                requirePointer(instances, "instances");
            }
            for (uint copy = 0; copy < copies; copy++) {
                variants[copy] = simulations->getVariant(copy);
                instances[copy] = simulations->getInstance(copy);
            }
        });
    }

    PYHELIOS_API void parallelRobotSimulationsStep(ParallelRobotSimulations *simulations, const float *actions, unsigned int *physics_steps, int *events) {
        guardedVoid("parallelRobotSimulationsStep", [&]() {
            requireSimulations(simulations);
            const uint copies = simulations->getCopyCount();
            if (copies > 0 && simulations->getActionSize() > 0) {
                requirePointer(actions, "actions");
            }
            std::vector<ControlStepResult> results(copies);
            simulations->step(actions, results.data());
            for (uint copy = 0; copy < copies; copy++) {
                if (physics_steps != nullptr) {
                    physics_steps[copy] = results[copy].physics_steps;
                }
                if (events != nullptr) {
                    events[copy] = results[copy].event ? 1 : 0;
                }
            }
        });
    }

    PYHELIOS_API void parallelRobotSimulationsResetCopy(ParallelRobotSimulations *simulations, unsigned int copy) {
        guardedVoid("parallelRobotSimulationsResetCopy", [&]() { requireSimulations(simulations)->resetCopy(copy); });
    }

    PYHELIOS_API void parallelRobotSimulationsReset(ParallelRobotSimulations *simulations, const unsigned int *copies, unsigned int count) {
        guardedVoid("parallelRobotSimulationsReset", [&]() {
            if (count > 0) {
                requirePointer(copies, "copies");
            }
            requireSimulations(simulations)->reset(std::vector<uint>(copies, copies + count));
        });
    }

    // ---------------------------------------------------------------- reading and setting every copy at once

    PYHELIOS_API void robotGetJointPositionsAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *positions, unsigned int joints_per_copy) {
        guardedVoid("robotGetJointPositionsAll", [&]() {
            requirePointer(positions, "positions");
            forEveryCopy(simulations, per_variant, "robots", [&](uint copy, Robot *robot, uint instance) {
                copyOut(robot->getJointPositions(instance), positions + size_t(joints_per_copy) * copy, joints_per_copy, "positions");
            });
        });
    }

    PYHELIOS_API void robotGetToolPositionAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *positions) {
        guardedVoid("robotGetToolPositionAll", [&]() { gatherVec3(simulations, per_variant, positions, "robots", [](Robot *r, uint i) { return r->getToolPosition(i); }); });
    }

    PYHELIOS_API void robotGetToolAxisAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *axes) {
        guardedVoid("robotGetToolAxisAll", [&]() { gatherVec3(simulations, per_variant, axes, "robots", [](Robot *r, uint i) { return r->getToolAxis(i); }); });
    }

    PYHELIOS_API void robotGetToolForceAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *forces) {
        guardedVoid("robotGetToolForceAll", [&]() { gatherVec3(simulations, per_variant, forces, "robots", [](Robot *r, uint i) { return r->getToolForce(i); }); });
    }

    PYHELIOS_API void robotSetJointPositionsFor(ParallelRobotSimulations *simulations, Robot *const *per_variant, const unsigned int *copies, unsigned int count, const float *positions, unsigned int joints_per_copy) {
        guardedVoid("robotSetJointPositionsFor", [&]() {
            if (count > 0) {
                requirePointer(positions, "positions");
            }
            forListedCopies(simulations, per_variant, copies, count, "robots", [&](unsigned int i, Robot *robot, uint instance) {
                const float *row = positions + size_t(joints_per_copy) * i;
                robot->setJointPositions(std::vector<float>(row, row + joints_per_copy), instance);
            });
        });
    }

    PYHELIOS_API void parallelGripperIsHoldingAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, int *holding) {
        guardedVoid("parallelGripperIsHoldingAll", [&]() { gatherScalar(simulations, per_variant, holding, "grippers", [](ParallelGripper *g, uint i) { return g->isHolding(i) ? 1 : 0; }); });
    }

    PYHELIOS_API void parallelGripperHasSlippedAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, int *slipped) {
        guardedVoid("parallelGripperHasSlippedAll", [&]() { gatherScalar(simulations, per_variant, slipped, "grippers", [](ParallelGripper *g, uint i) { return g->hasSlipped(i) ? 1 : 0; }); });
    }

    PYHELIOS_API void parallelGripperGetGripLoadAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *loads) {
        guardedVoid("parallelGripperGetGripLoadAll", [&]() { gatherScalar(simulations, per_variant, loads, "grippers", [](ParallelGripper *g, uint i) { return g->getGripLoad(i); }); });
    }

    PYHELIOS_API void parallelGripperGetPullForceAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *forces) {
        guardedVoid("parallelGripperGetPullForceAll", [&]() { gatherScalar(simulations, per_variant, forces, "grippers", [](ParallelGripper *g, uint i) { return g->getPullForce(i); }); });
    }

    PYHELIOS_API void parallelGripperGetTargetDistanceAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *distances) {
        guardedVoid("parallelGripperGetTargetDistanceAll", [&]() { gatherScalar(simulations, per_variant, distances, "grippers", [](ParallelGripper *g, uint i) { return g->getTargetDistance(i); }); });
    }

    PYHELIOS_API void parallelGripperGetGraspPositionAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *positions) {
        guardedVoid("parallelGripperGetGraspPositionAll", [&]() { gatherVec3(simulations, per_variant, positions, "grippers", [](ParallelGripper *g, uint i) { return g->getGraspPosition(i); }); });
    }

    PYHELIOS_API void parallelGripperGetAxisAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *axes) {
        guardedVoid("parallelGripperGetAxisAll", [&]() { gatherVec3(simulations, per_variant, axes, "grippers", [](ParallelGripper *g, uint i) { return g->getAxis(i); }); });
    }

    PYHELIOS_API void parallelGripperSetTargetFor(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs,
                                                  const unsigned int *link_indices) {
        guardedVoid("parallelGripperSetTargetFor", [&]() {
            if (count > 0) {
                requirePointer(articulationIDs, "articulationIDs");
                requirePointer(link_indices, "link_indices");
            }
            forListedCopies(simulations, per_variant, copies, count, "grippers", [&](unsigned int i, ParallelGripper *gripper, uint instance) { gripper->setTarget(articulationIDs[i], link_indices[i], instance); });
        });
    }

    PYHELIOS_API void vacuumCupIsGrippedAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, int *gripped) {
        guardedVoid("vacuumCupIsGrippedAll", [&]() { gatherScalar(simulations, per_variant, gripped, "cups", [](VacuumCup *c, uint i) { return c->isGripped(i) ? 1 : 0; }); });
    }

    PYHELIOS_API void vacuumCupIsSealBrokenAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, int *broken) {
        guardedVoid("vacuumCupIsSealBrokenAll", [&]() { gatherScalar(simulations, per_variant, broken, "cups", [](VacuumCup *c, uint i) { return c->isSealBroken(i) ? 1 : 0; }); });
    }

    PYHELIOS_API void vacuumCupGetSealLoadAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *loads) {
        guardedVoid("vacuumCupGetSealLoadAll", [&]() { gatherScalar(simulations, per_variant, loads, "cups", [](VacuumCup *c, uint i) { return c->getSealLoad(i); }); });
    }

    PYHELIOS_API void vacuumCupGetPullForceAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *forces) {
        guardedVoid("vacuumCupGetPullForceAll", [&]() { gatherScalar(simulations, per_variant, forces, "cups", [](VacuumCup *c, uint i) { return c->getPullForce(i); }); });
    }

    PYHELIOS_API void vacuumCupGetSealGapAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *gaps) {
        guardedVoid("vacuumCupGetSealGapAll", [&]() { gatherScalar(simulations, per_variant, gaps, "cups", [](VacuumCup *c, uint i) { return c->getSealGap(i); }); });
    }

    PYHELIOS_API void vacuumCupGetFacePositionAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *positions) {
        guardedVoid("vacuumCupGetFacePositionAll", [&]() { gatherVec3(simulations, per_variant, positions, "cups", [](VacuumCup *c, uint i) { return c->getFacePosition(i); }); });
    }

    PYHELIOS_API void vacuumCupGetAxisAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *axes) {
        guardedVoid("vacuumCupGetAxisAll", [&]() { gatherVec3(simulations, per_variant, axes, "cups", [](VacuumCup *c, uint i) { return c->getAxis(i); }); });
    }

    PYHELIOS_API void vacuumCupGetOffAxisAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *offsets) {
        guardedVoid("vacuumCupGetOffAxisAll", [&]() { gatherVec3(simulations, per_variant, offsets, "cups", [](VacuumCup *c, uint i) { return c->getOffAxis(i); }); });
    }

    PYHELIOS_API void vacuumCupSetTargetFor(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs,
                                            const unsigned int *link_indices) {
        guardedVoid("vacuumCupSetTargetFor", [&]() {
            if (count > 0) {
                requirePointer(articulationIDs, "articulationIDs");
                requirePointer(link_indices, "link_indices");
            }
            forListedCopies(simulations, per_variant, copies, count, "cups", [&](unsigned int i, VacuumCup *cup, uint instance) { cup->setTarget(articulationIDs[i], link_indices[i], instance); });
        });
    }

    PYHELIOS_API void contactSensorGetTotalForceAll(ParallelRobotSimulations *simulations, ContactSensor *const *per_variant, const char *const *excluded_partners, unsigned int excluded_count, float *forces) {
        guardedVoid("contactSensorGetTotalForceAll", [&]() {
            const std::vector<std::string> excluded = toStrings(excluded_partners, excluded_count, "excluded_partners");
            gatherVec3(simulations, per_variant, forces, "sensors", [&](ContactSensor *s, uint i) { return s->getTotalForce(excluded, i); });
        });
    }

    PYHELIOS_API void contactSensorSetTargetLinkFor(ParallelRobotSimulations *simulations, ContactSensor *const *per_variant, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs,
                                                    const unsigned int *link_indices) {
        guardedVoid("contactSensorSetTargetLinkFor", [&]() {
            if (count > 0) {
                requirePointer(articulationIDs, "articulationIDs");
                requirePointer(link_indices, "link_indices");
            }
            forListedCopies(simulations, per_variant, copies, count, "sensors",
                            [&](unsigned int i, ContactSensor *sensor, uint instance) { sensor->setTargetLink(articulationIDs[i], link_indices[i], instance); });
        });
    }

    PYHELIOS_API void protectiveStopGetPeakForceAll(ParallelRobotSimulations *simulations, ProtectiveStop *const *per_variant, float *forces) {
        guardedVoid("protectiveStopGetPeakForceAll", [&]() { gatherScalar(simulations, per_variant, forces, "stops", [](ProtectiveStop *s, uint i) { return s->getPeakForce(i); }); });
    }

    PYHELIOS_API void protectiveStopIsStoppedAll(ParallelRobotSimulations *simulations, ProtectiveStop *const *per_variant, int *stopped) {
        guardedVoid("protectiveStopIsStoppedAll", [&]() { gatherScalar(simulations, per_variant, stopped, "stops", [](ProtectiveStop *s, uint i) { return s->isStopped(i) ? 1 : 0; }); });
    }

    PYHELIOS_API void toolVelocityActionGetTargetAll(ParallelRobotSimulations *simulations, ToolVelocityAction *const *per_variant, float *targets) {
        guardedVoid("toolVelocityActionGetTargetAll", [&]() { gatherVec3(simulations, per_variant, targets, "actions", [](ToolVelocityAction *a, uint i) { return a->getTarget(i); }); });
    }

    PYHELIOS_API void physicsEngineGetLinkPositionAll(ParallelRobotSimulations *simulations, const unsigned int *articulationIDs, const unsigned int *link_indices, float *positions) {
        guardedVoid("physicsEngineGetLinkPositionAll", [&]() {
            const uint copies = requireSimulations(simulations)->getCopyCount();
            if (copies > 0) {
                requirePointer(articulationIDs, "articulationIDs");
                requirePointer(link_indices, "link_indices");
                requirePointer(positions, "positions");
            }
            for (uint copy = 0; copy < copies; copy++) {
                PhysicsEngine *engine = simulations->getPhysicsEngine(simulations->getVariant(copy));
                fromVec3(engine->getLinkPosition(articulationIDs[copy], link_indices[copy], simulations->getInstance(copy)), positions + 3 * copy, "positions");
            }
        });
    }

#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE
    PYHELIOS_API void nearestPlantOrganFindLiveAll(ParallelRobotSimulations *simulations, NearestPlantOrgan *const *finders, const unsigned int *articulationIDs, const float *points, unsigned int *link_indices, float *axis_offsets,
                                                   float *surface_distances) {
        guardedVoid("nearestPlantOrganFindLiveAll", [&]() {
            const uint copies = requireSimulations(simulations)->getCopyCount();
            if (copies > 0) {
                requirePointer(finders, "finders");
                requirePointer(articulationIDs, "articulationIDs");
                requirePointer(points, "points");
                requirePointer(link_indices, "link_indices");
                requirePointer(axis_offsets, "axis_offsets");
                requirePointer(surface_distances, "surface_distances");
            }
            for (uint copy = 0; copy < copies; copy++) {
                const NearestPlantOrgan *finder = requirePointer(finders[copy], "NearestPlantOrgan");
                const PhysicsEngine *engine = simulations->getPhysicsEngine(simulations->getVariant(copy));
                const NearestPlantOrganResult result = finder->find(toVec3(points + 3 * copy, "points"), *engine, articulationIDs[copy], simulations->getInstance(copy));
                link_indices[copy] = result.link_index;
                fromVec3(result.axis_offset, axis_offsets + 3 * copy, "axis_offsets");
                surface_distances[copy] = result.surface_distance;
            }
        });
    }
#endif

    PYHELIOS_API void physicsEngineGetBrokenLinkCountAll(ParallelRobotSimulations *simulations, unsigned int *counts) {
        guardedVoid("physicsEngineGetBrokenLinkCountAll", [&]() {
            const uint copies = requireSimulations(simulations)->getCopyCount();
            if (copies > 0) {
                requirePointer(counts, "counts");
            }
            for (uint copy = 0; copy < copies; copy++) {
                counts[copy] = simulations->getPhysicsEngine(simulations->getVariant(copy))->getBrokenLinkCount(simulations->getInstance(copy));
            }
        });
    }

    PYHELIOS_API void physicsEngineIsLinkDetachedAll(ParallelRobotSimulations *simulations, const unsigned int *articulationIDs, const unsigned int *link_indices, int *detached) {
        guardedVoid("physicsEngineIsLinkDetachedAll", [&]() {
            const uint copies = requireSimulations(simulations)->getCopyCount();
            if (copies > 0) {
                requirePointer(articulationIDs, "articulationIDs");
                requirePointer(link_indices, "link_indices");
                requirePointer(detached, "detached");
            }
            for (uint copy = 0; copy < copies; copy++) {
                PhysicsEngine *engine = simulations->getPhysicsEngine(simulations->getVariant(copy));
                detached[copy] = engine->isLinkDetached(articulationIDs[copy], link_indices[copy], simulations->getInstance(copy)) ? 1 : 0;
            }
        });
    }

    PYHELIOS_API void physicsEngineGetDetachableLinkLoadAll(ParallelRobotSimulations *simulations, const unsigned int *articulationIDs, const unsigned int *link_indices, float *loads) {
        guardedVoid("physicsEngineGetDetachableLinkLoadAll", [&]() {
            const uint copies = requireSimulations(simulations)->getCopyCount();
            if (copies > 0) {
                requirePointer(articulationIDs, "articulationIDs");
                requirePointer(link_indices, "link_indices");
                requirePointer(loads, "loads");
            }
            for (uint copy = 0; copy < copies; copy++) {
                PhysicsEngine *engine = simulations->getPhysicsEngine(simulations->getVariant(copy));
                loads[copy] = engine->getDetachableLinkLoad(articulationIDs[copy], link_indices[copy], simulations->getInstance(copy));
            }
        });
    }

    PYHELIOS_API void physicsEngineSetDetachForceFor(ParallelRobotSimulations *simulations, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs, const unsigned int *link_indices,
                                                     const float *forces) {
        guardedVoid("physicsEngineSetDetachForceFor", [&]() {
            requireSimulations(simulations);
            if (count == 0) {
                return;
            }
            requirePointer(copies, "copies");
            requirePointer(articulationIDs, "articulationIDs");
            requirePointer(link_indices, "link_indices");
            requirePointer(forces, "forces");
            const uint copy_count = simulations->getCopyCount();
            for (unsigned int i = 0; i < count; i++) {
                if (copies[i] >= copy_count) {
                    throw std::invalid_argument("copy " + std::to_string(copies[i]) + " does not exist; there are " + std::to_string(copy_count) + " copies");
                }
                PhysicsEngine *engine = simulations->getPhysicsEngine(simulations->getVariant(copies[i]));
                engine->setDetachForce(articulationIDs[i], link_indices[i], forces[i], simulations->getInstance(copies[i]));
            }
        });
    }

#ifdef HELIOS_ROBOTICS_CAMERA

    // ---------------------------------------------------------------- RobotCamera

    PYHELIOS_API void getDefaultRobotCameraParameters(PyHeliosRobotCameraParameters *parameters) {
        guardedVoid("getDefaultRobotCameraParameters", [&]() {
            requirePointer(parameters, "RobotCameraParameters");
            const RobotCameraParameters p;
            parameters->field_of_view = p.field_of_view;
            parameters->antialiasing_samples = p.antialiasing_samples;
            parameters->background[0] = p.background.r;
            parameters->background[1] = p.background.g;
            parameters->background[2] = p.background.b;
            fromVec3(p.light_direction, parameters->light_direction, "light_direction");
            parameters->shadows = p.shadows ? 1 : 0;
        });
    }

    PYHELIOS_API RobotCamera *createRobotCamera(PhysicsEngine *engine, helios::Context *context, unsigned int width, unsigned int height, const PyHeliosRobotCameraParameters *parameters) {
        return guarded<RobotCamera *>("createRobotCamera", nullptr, [&]() {
            requirePointer(parameters, "RobotCameraParameters");
            RobotCameraParameters p;
            p.field_of_view = parameters->field_of_view;
            p.antialiasing_samples = parameters->antialiasing_samples;
            p.background = helios::make_RGBcolor(parameters->background[0], parameters->background[1], parameters->background[2]);
            p.light_direction = toVec3(parameters->light_direction, "light_direction");
            p.shadows = parameters->shadows != 0;
            return new RobotCamera(requirePointer(engine, "PhysicsEngine"), requirePointer(context, "Context"), width, height, p);
        });
    }

    PYHELIOS_API void destroyRobotCamera(RobotCamera *camera) {
        delete camera;
    }

    PYHELIOS_API void robotCameraSetPose(RobotCamera *camera, const float *eye, const float *look_at) {
        guardedVoid("robotCameraSetPose", [&]() { requirePointer(camera, "RobotCamera")->setPose(toVec3(eye, "eye"), toVec3(look_at, "look_at")); });
    }

    PYHELIOS_API void robotCameraMountOnBody(RobotCamera *camera, const char *body_name, const float *eye, const float *look_at) {
        guardedVoid("robotCameraMountOnBody", [&]() { requirePointer(camera, "RobotCamera")->mountOnBody(requirePointer(body_name, "body_name"), toVec3(eye, "eye"), toVec3(look_at, "look_at")); });
    }

    PYHELIOS_API void robotCameraSetFieldOfView(RobotCamera *camera, float degrees) {
        guardedVoid("robotCameraSetFieldOfView", [&]() { requirePointer(camera, "RobotCamera")->setFieldOfView(degrees); });
    }

    PYHELIOS_API void robotCameraGetPose(RobotCamera *camera, unsigned int instance, float *eye, float *look_at) {
        guardedVoid("robotCameraGetPose", [&]() {
            helios::vec3 e, l;
            requirePointer(camera, "RobotCamera")->getPose(instance, e, l);
            fromVec3(e, eye, "eye");
            fromVec3(l, look_at, "look_at");
        });
    }

    PYHELIOS_API void robotCameraPrepare(RobotCamera *camera, unsigned int instance) {
        guardedVoid("robotCameraPrepare", [&]() { requirePointer(camera, "RobotCamera")->prepare(instance); });
    }

    PYHELIOS_API void robotCameraDraw(RobotCamera *camera) {
        guardedVoid("robotCameraDraw", [&]() { requirePointer(camera, "RobotCamera")->draw(); });
    }

    PYHELIOS_API void robotCameraRender(RobotCamera *camera, unsigned int instance) {
        guardedVoid("robotCameraRender", [&]() { requirePointer(camera, "RobotCamera")->render(instance); });
    }

    PYHELIOS_API unsigned int robotCameraGetWidth(RobotCamera *camera) {
        return guarded<unsigned int>("robotCameraGetWidth", 0u, [&]() { return requirePointer(camera, "RobotCamera")->getWidth(); });
    }

    PYHELIOS_API unsigned int robotCameraGetHeight(RobotCamera *camera) {
        return guarded<unsigned int>("robotCameraGetHeight", 0u, [&]() { return requirePointer(camera, "RobotCamera")->getHeight(); });
    }

    PYHELIOS_API void robotCameraGetColorImage(RobotCamera *camera, unsigned char *rgb, unsigned long long byte_count) {
        guardedVoid("robotCameraGetColorImage", [&]() {
            requireImageSize(requirePointer(camera, "RobotCamera"), byte_count, 3, "rgb");
            camera->getColorImage(requirePointer(rgb, "rgb"));
        });
    }

    PYHELIOS_API void robotCameraGetDepthImage(RobotCamera *camera, float *depth, unsigned long long count) {
        guardedVoid("robotCameraGetDepthImage", [&]() {
            requireImageSize(requirePointer(camera, "RobotCamera"), count, 1, "depth");
            camera->getDepthImage(requirePointer(depth, "depth"));
        });
    }

    PYHELIOS_API void robotCameraGetPrimitiveImage(RobotCamera *camera, unsigned int *primitive_UUIDs, unsigned long long count) {
        guardedVoid("robotCameraGetPrimitiveImage", [&]() {
            requireImageSize(requirePointer(camera, "RobotCamera"), count, 1, "primitive_UUIDs");
            camera->getPrimitiveImage(requirePointer(primitive_UUIDs, "primitive_UUIDs"));
        });
    }

    PYHELIOS_API void robotCameraGetObjectImage(RobotCamera *camera, unsigned int *objIDs, unsigned long long count) {
        guardedVoid("robotCameraGetObjectImage", [&]() {
            requireImageSize(requirePointer(camera, "RobotCamera"), count, 1, "objIDs");
            camera->getObjectImage(requirePointer(objIDs, "objIDs"));
        });
    }

    PYHELIOS_API void robotCameraSaveImage(RobotCamera *camera, const char *filename, const char *format) {
        guardedVoid("robotCameraSaveImage", [&]() { requirePointer(camera, "RobotCamera")->saveImage(requirePointer(filename, "filename"), requirePointer(format, "format")); });
    }

    PYHELIOS_API void robotCameraRenderAll(ParallelRobotSimulations *simulations, RobotCamera *const *per_variant, unsigned char *images, unsigned long long byte_count) {
        guardedVoid("robotCameraRenderAll", [&]() {
            requireSimulations(simulations);
            requirePointer(images, "images");
            requirePointer(per_variant, "cameras");
            const uint variants = simulations->getVariantCount();
            unsigned long long image_bytes = 0;
            for (uint v = 0; v < variants; v++) {
                RobotCamera *camera = requirePointer(per_variant[v], "cameras");
                const unsigned long long bytes = 3ull * camera->getWidth() * camera->getHeight();
                if (v > 0 && bytes != image_bytes) {
                    throw std::invalid_argument("the cameras of the variants have different image sizes");
                }
                image_bytes = bytes;
            }
            if (byte_count != image_bytes * simulations->getCopyCount()) {
                throw std::invalid_argument("images has room for " + std::to_string(byte_count) + " bytes, but the copies' images take " + std::to_string(image_bytes * simulations->getCopyCount()));
            }
            forEveryCopy(simulations, per_variant, "cameras", [&](uint copy, RobotCamera *camera, uint instance) {
                camera->render(instance);
                camera->getColorImage(images + image_bytes * copy);
            });
        });
    }

#endif // HELIOS_ROBOTICS_CAMERA

} // extern "C"

#endif // ROBOTICS_PLUGIN_AVAILABLE
