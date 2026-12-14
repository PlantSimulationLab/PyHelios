// PyHelios C Interface - Robot, components, control loops and parallel robot simulations (robotics plug-in)

#ifndef PYHELIOS_WRAPPER_ROBOT_H
#define PYHELIOS_WRAPPER_ROBOT_H

#ifdef ROBOTICS_PLUGIN_AVAILABLE

#include "pyhelios_wrapper_common.h"
#include "Robot.h"
#include "RobotComponent.h"
#include "VacuumCup.h"
#include "ParallelGripper.h"
#include "ToolVelocityAction.h"
#include "ProtectiveStop.h"
#include "JointActions.h"
#include "ControlLoop.h"
#include "ParallelRobotSimulations.h"
#include "ContactSensor.h"
#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE
#include "PlantPhysics.h"
#endif
#ifdef HELIOS_ROBOTICS_CAMERA
#include "RobotCamera.h"
#endif

// Mirror of VacuumCupParameters (VacuumCup.h); the same layout as in pyhelios_wrapper_robotics.h
typedef struct {
    float lip_radius;
    float lip_thickness;
    float seal_reach;
    float stiffness;
    float damping;
    float ramp_seconds;
    float pull_limit;
    float shear_limit;
    float moment_limit;
} PyHeliosRobotVacuumCupParameters;

// Mirror of ParallelGripperParameters (ParallelGripper.h)
typedef struct {
    float capture_radius;
    float open_position;
    float stiffness;
    float damping;
    float ramp_seconds;
    float slip_force;
    float slip_moment;
} PyHeliosParallelGripperParameters;

// Mirror of RobotCameraParameters (RobotCamera.h)
typedef struct {
    float field_of_view;
    int antialiasing_samples;
    float background[3];
    float light_direction[3];
    int shadows;
} PyHeliosRobotCameraParameters;

#ifdef __cplusplus
extern "C" {
#endif

// ---------------------------------------------------------------- Robot
PYHELIOS_API Robot *createRobot(PhysicsEngine *engine, const char *model_file, const char *name, const float *position, float yaw_degrees);
PYHELIOS_API void destroyRobot(Robot *robot);
PYHELIOS_API void robotAddJointServo(Robot *robot, const char *joint_name, float stiffness, float damping, float force_limit, float armature);
PYHELIOS_API void robotSetTool(Robot *robot, const char *body_name, const float *point, const float *axis);
PYHELIOS_API void robotInitialize(Robot *robot);
PYHELIOS_API void robotPrepareInstances(Robot *robot);
PYHELIOS_API void robotSetHomePose(Robot *robot, const float *positions, unsigned int count);
PYHELIOS_API void robotResetInstance(Robot *robot, unsigned int instance);
PYHELIOS_API unsigned int robotGetJointCount(Robot *robot);
PYHELIOS_API unsigned int robotGetJointNames(Robot *robot, char *buffer, unsigned int capacity);
PYHELIOS_API void robotGetJointRange(Robot *robot, const char *joint_name, float *range);
PYHELIOS_API unsigned int robotGetName(Robot *robot, char *buffer, unsigned int capacity);
PYHELIOS_API void robotGetBasePosition(Robot *robot, float *position);
PYHELIOS_API float robotGetBaseYaw(Robot *robot);
PYHELIOS_API void robotSetJointTargets(Robot *robot, const float *targets, unsigned int count, unsigned int instance);
PYHELIOS_API void robotSetJointTarget(Robot *robot, const char *joint_name, float target, unsigned int instance);
PYHELIOS_API void robotSetJointPositions(Robot *robot, const float *positions, unsigned int count, unsigned int instance);
PYHELIOS_API void robotGetJointPositions(Robot *robot, unsigned int instance, float *positions, unsigned int count);
PYHELIOS_API void robotGetToolPosition(Robot *robot, unsigned int instance, float *position);
PYHELIOS_API void robotGetToolAxis(Robot *robot, unsigned int instance, float *axis);
PYHELIOS_API void robotGetToolForce(Robot *robot, unsigned int instance, float *force);
// joint_positions has room for robotGetJointCount() values
PYHELIOS_API int robotSolveInverseKinematics(Robot *robot, const float *target_position, const float *target_axis, const char *const *locked_joints, unsigned int locked_count, unsigned int instance,
                                             float *joint_positions, unsigned int joint_count, float *position_error, float *axis_error_degrees);

// ---------------------------------------------------------------- components (generic)
PYHELIOS_API void robotComponentPrepareInstances(RobotComponent *component);
PYHELIOS_API void robotComponentResetInstance(RobotComponent *component, unsigned int instance);
PYHELIOS_API unsigned int robotActionGetActionSize(RobotAction *action);
PYHELIOS_API RobotComponent *robotActionAsComponent(RobotAction *action);

// ---------------------------------------------------------------- VacuumCup
PYHELIOS_API void getDefaultRobotVacuumCupParameters(PyHeliosRobotVacuumCupParameters *parameters);
PYHELIOS_API VacuumCup *createVacuumCup(Robot *robot, const char *body_name, const float *face_center, const float *face_normal, const PyHeliosRobotVacuumCupParameters *parameters);
PYHELIOS_API void destroyVacuumCup(VacuumCup *cup);
PYHELIOS_API RobotComponent *vacuumCupAsComponent(VacuumCup *cup);
PYHELIOS_API void vacuumCupSetTarget(VacuumCup *cup, unsigned int articulationID, unsigned int link_index, unsigned int instance);
PYHELIOS_API int vacuumCupGrip(VacuumCup *cup, unsigned int instance);
PYHELIOS_API void vacuumCupRelease(VacuumCup *cup, unsigned int instance);
// helios-core v1.3.101+: apply the grip for one physics step; call before every step when stepping outside a ControlLoop
PYHELIOS_API void vacuumCupApplyForces(VacuumCup *cup, float dt, unsigned int instance);
PYHELIOS_API int vacuumCupIsGripped(VacuumCup *cup, unsigned int instance);
PYHELIOS_API int vacuumCupIsSealBroken(VacuumCup *cup, unsigned int instance);
PYHELIOS_API int vacuumCupIsSealOverloaded(VacuumCup *cup, unsigned int instance);
PYHELIOS_API float vacuumCupGetSealLoad(VacuumCup *cup, unsigned int instance);
PYHELIOS_API float vacuumCupGetPullForce(VacuumCup *cup, unsigned int instance);
PYHELIOS_API float vacuumCupGetSealGap(VacuumCup *cup, unsigned int instance);
PYHELIOS_API float vacuumCupGetSeatDistance(VacuumCup *cup, unsigned int instance);
PYHELIOS_API void vacuumCupGetForceOnTarget(VacuumCup *cup, unsigned int instance, float *force);
PYHELIOS_API void vacuumCupGetFacePosition(VacuumCup *cup, unsigned int instance, float *position);
PYHELIOS_API void vacuumCupGetAxis(VacuumCup *cup, unsigned int instance, float *axis);
PYHELIOS_API void vacuumCupGetTargetPosition(VacuumCup *cup, unsigned int instance, float *position);
PYHELIOS_API void vacuumCupGetOffAxis(VacuumCup *cup, unsigned int instance, float *offset);
PYHELIOS_API VacuumCupGripAction *createVacuumCupGripAction(VacuumCup *cup, int release_unless_positive);
PYHELIOS_API void destroyVacuumCupGripAction(VacuumCupGripAction *action);
PYHELIOS_API RobotAction *vacuumCupGripActionAsAction(VacuumCupGripAction *action);

// ---------------------------------------------------------------- ParallelGripper
PYHELIOS_API void getDefaultParallelGripperParameters(PyHeliosParallelGripperParameters *parameters);
PYHELIOS_API ParallelGripper *createParallelGripper(Robot *robot, const char *body_name, const float *grasp_point, const float *approach_axis, const char *const *finger_joints, unsigned int finger_count,
                                                    const PyHeliosParallelGripperParameters *parameters);
PYHELIOS_API void destroyParallelGripper(ParallelGripper *gripper);
PYHELIOS_API RobotComponent *parallelGripperAsComponent(ParallelGripper *gripper);
PYHELIOS_API void parallelGripperSetTarget(ParallelGripper *gripper, unsigned int articulationID, unsigned int link_index, unsigned int instance);
PYHELIOS_API int parallelGripperGrasp(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API void parallelGripperRelease(ParallelGripper *gripper, unsigned int instance);
// helios-core v1.3.101+: drive the fingers and apply the grip for one physics step; call before every step when stepping outside a ControlLoop
PYHELIOS_API void parallelGripperApplyForces(ParallelGripper *gripper, float dt, unsigned int instance);
PYHELIOS_API int parallelGripperIsHolding(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API int parallelGripperHasSlipped(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API float parallelGripperGetGripLoad(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API float parallelGripperGetPullForce(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API float parallelGripperGetTargetDistance(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API float parallelGripperGetTargetRadius(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API float parallelGripperGetFingerTarget(ParallelGripper *gripper, unsigned int instance);
PYHELIOS_API void parallelGripperGetForceOnTarget(ParallelGripper *gripper, unsigned int instance, float *force);
PYHELIOS_API void parallelGripperGetGraspPosition(ParallelGripper *gripper, unsigned int instance, float *position);
PYHELIOS_API void parallelGripperGetAxis(ParallelGripper *gripper, unsigned int instance, float *axis);
PYHELIOS_API void parallelGripperGetTargetPosition(ParallelGripper *gripper, unsigned int instance, float *position);
PYHELIOS_API ParallelGripperAction *createParallelGripperAction(ParallelGripper *gripper, int release_unless_positive);
PYHELIOS_API void destroyParallelGripperAction(ParallelGripperAction *action);
PYHELIOS_API RobotAction *parallelGripperActionAsAction(ParallelGripperAction *action);

// ---------------------------------------------------------------- ToolVelocityAction
PYHELIOS_API ToolVelocityAction *createToolVelocityAction(Robot *robot, float max_speed, float max_lead);
PYHELIOS_API void destroyToolVelocityAction(ToolVelocityAction *action);
PYHELIOS_API RobotAction *toolVelocityActionAsAction(ToolVelocityAction *action);
PYHELIOS_API void toolVelocityActionSetLockedJoints(ToolVelocityAction *action, const char *const *joint_names, unsigned int count);
PYHELIOS_API void toolVelocityActionSetToolAxis(ToolVelocityAction *action, const float *axis);
PYHELIOS_API void toolVelocityActionSetToolAxisAwayFromPivot(ToolVelocityAction *action, const float *pivot, const char *slide_joint, float min_distance);
PYHELIOS_API void toolVelocityActionApply(ToolVelocityAction *action, const float *command, float dt, unsigned int instance);
PYHELIOS_API void toolVelocityActionGetTarget(ToolVelocityAction *action, unsigned int instance, float *target);

// ---------------------------------------------------------------- ProtectiveStop
PYHELIOS_API ProtectiveStop *createProtectiveStop(ContactSensor *sensor, float force_limit, const char *const *ignored_partners, unsigned int ignored_count);
PYHELIOS_API void destroyProtectiveStop(ProtectiveStop *stop);
PYHELIOS_API RobotComponent *protectiveStopAsComponent(ProtectiveStop *stop);
PYHELIOS_API float protectiveStopGetPeakForce(ProtectiveStop *stop, unsigned int instance);
PYHELIOS_API float protectiveStopUpdate(ProtectiveStop *stop, unsigned int instance);
PYHELIOS_API float protectiveStopMeasureForce(ProtectiveStop *stop, unsigned int instance);
PYHELIOS_API int protectiveStopIsStopped(ProtectiveStop *stop, unsigned int instance);
PYHELIOS_API float protectiveStopGetForceLimit(ProtectiveStop *stop);

// ---------------------------------------------------------------- joint actions
// ranges holds 2 values (low, high) per joint, or is null for each joint's range in the model
PYHELIOS_API JointPositionAction *createJointPositionAction(Robot *robot, const char *const *joint_names, unsigned int count, const float *ranges);
PYHELIOS_API void destroyJointPositionAction(JointPositionAction *action);
PYHELIOS_API RobotAction *jointPositionActionAsAction(JointPositionAction *action);
PYHELIOS_API JointVelocityAction *createJointVelocityAction(Robot *robot, const char *const *joint_names, unsigned int count, const float *max_speeds, const float *max_leads);
PYHELIOS_API void destroyJointVelocityAction(JointVelocityAction *action);
PYHELIOS_API RobotAction *jointVelocityActionAsAction(JointVelocityAction *action);
PYHELIOS_API void jointVelocityActionGetTargets(JointVelocityAction *action, unsigned int instance, float *targets, unsigned int count);
PYHELIOS_API BaseVelocityAction *createBaseVelocityAction(Robot *robot, const char *x_joint, const char *y_joint, const char *yaw_joint, float max_speed, float max_lateral_speed, float max_turn_rate,
                                                          float max_lead, float max_turn_lead);
PYHELIOS_API void destroyBaseVelocityAction(BaseVelocityAction *action);
PYHELIOS_API RobotAction *baseVelocityActionAsAction(BaseVelocityAction *action);
PYHELIOS_API void baseVelocityActionGetTargets(BaseVelocityAction *action, unsigned int instance, float *targets);

// ---------------------------------------------------------------- ControlLoop
PYHELIOS_API ControlLoop *createControlLoop(PhysicsEngine *engine, unsigned int physics_steps_per_control);
PYHELIOS_API void destroyControlLoop(ControlLoop *loop);
PYHELIOS_API void controlLoopAddComponent(ControlLoop *loop, RobotComponent *component);
PYHELIOS_API unsigned int controlLoopGetPhysicsStepsPerControl(ControlLoop *loop);
PYHELIOS_API float controlLoopGetControlPeriod(ControlLoop *loop);
PYHELIOS_API void controlLoopPrepareInstances(ControlLoop *loop);
PYHELIOS_API void controlLoopResetInstance(ControlLoop *loop, unsigned int instance);
PYHELIOS_API void controlLoopStep(ControlLoop *loop, unsigned int instance, unsigned int *physics_steps, int *event);

// ---------------------------------------------------------------- ParallelRobotSimulations
PYHELIOS_API ParallelRobotSimulations *createParallelRobotSimulations(unsigned int thread_count);
PYHELIOS_API void destroyParallelRobotSimulations(ParallelRobotSimulations *simulations);
PYHELIOS_API unsigned int parallelRobotSimulationsAddVariant(ParallelRobotSimulations *simulations, PhysicsEngine *engine, ControlLoop *loop, RobotAction *const *actions, unsigned int action_count);
PYHELIOS_API unsigned int parallelRobotSimulationsGetCopyCount(ParallelRobotSimulations *simulations);
PYHELIOS_API unsigned int parallelRobotSimulationsGetVariantCount(ParallelRobotSimulations *simulations);
PYHELIOS_API unsigned int parallelRobotSimulationsGetActionSize(ParallelRobotSimulations *simulations);
PYHELIOS_API unsigned int parallelRobotSimulationsGetThreadCount(ParallelRobotSimulations *simulations);
// The variant and instance of every copy, getCopyCount() values each
PYHELIOS_API void parallelRobotSimulationsGetCopies(ParallelRobotSimulations *simulations, unsigned int *variants, unsigned int *instances, unsigned int count);
// actions: getCopyCount() rows of getActionSize(); physics_steps and events: getCopyCount() values each, or null
PYHELIOS_API void parallelRobotSimulationsStep(ParallelRobotSimulations *simulations, const float *actions, unsigned int *physics_steps, int *events);
PYHELIOS_API void parallelRobotSimulationsResetCopy(ParallelRobotSimulations *simulations, unsigned int copy);
PYHELIOS_API void parallelRobotSimulationsReset(ParallelRobotSimulations *simulations, const unsigned int *copies, unsigned int count);

// ---------------------------------------------------------------- reading and setting every copy at once
// Each takes one handle per variant (per_variant[getVariantCount()]) and fills one row per copy.
PYHELIOS_API void robotGetJointPositionsAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *positions, unsigned int joints_per_copy);
PYHELIOS_API void robotGetToolPositionAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *positions);
PYHELIOS_API void robotGetToolAxisAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *axes);
PYHELIOS_API void robotGetToolForceAll(ParallelRobotSimulations *simulations, Robot *const *per_variant, float *forces);
PYHELIOS_API void robotSetJointPositionsFor(ParallelRobotSimulations *simulations, Robot *const *per_variant, const unsigned int *copies, unsigned int count, const float *positions, unsigned int joints_per_copy);
PYHELIOS_API void parallelGripperIsHoldingAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, int *holding);
PYHELIOS_API void parallelGripperHasSlippedAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, int *slipped);
PYHELIOS_API void parallelGripperGetGripLoadAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *loads);
PYHELIOS_API void parallelGripperGetPullForceAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *forces);
PYHELIOS_API void parallelGripperGetTargetDistanceAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *distances);
PYHELIOS_API void parallelGripperGetGraspPositionAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *positions);
PYHELIOS_API void parallelGripperGetAxisAll(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, float *axes);
PYHELIOS_API void parallelGripperSetTargetFor(ParallelRobotSimulations *simulations, ParallelGripper *const *per_variant, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs,
                                              const unsigned int *link_indices);
PYHELIOS_API void vacuumCupIsGrippedAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, int *gripped);
PYHELIOS_API void vacuumCupIsSealBrokenAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, int *broken);
PYHELIOS_API void vacuumCupGetSealLoadAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *loads);
PYHELIOS_API void vacuumCupGetPullForceAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *forces);
PYHELIOS_API void vacuumCupGetSealGapAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *gaps);
PYHELIOS_API void vacuumCupGetFacePositionAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *positions);
PYHELIOS_API void vacuumCupGetAxisAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *axes);
PYHELIOS_API void vacuumCupGetOffAxisAll(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, float *offsets);
PYHELIOS_API void vacuumCupSetTargetFor(ParallelRobotSimulations *simulations, VacuumCup *const *per_variant, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs,
                                        const unsigned int *link_indices);
PYHELIOS_API void contactSensorGetTotalForceAll(ParallelRobotSimulations *simulations, ContactSensor *const *per_variant, const char *const *excluded_partners, unsigned int excluded_count, float *forces);
PYHELIOS_API void contactSensorSetTargetLinkFor(ParallelRobotSimulations *simulations, ContactSensor *const *per_variant, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs,
                                                const unsigned int *link_indices);
PYHELIOS_API void protectiveStopGetPeakForceAll(ParallelRobotSimulations *simulations, ProtectiveStop *const *per_variant, float *forces);
PYHELIOS_API void protectiveStopIsStoppedAll(ParallelRobotSimulations *simulations, ProtectiveStop *const *per_variant, int *stopped);
PYHELIOS_API void toolVelocityActionGetTargetAll(ParallelRobotSimulations *simulations, ToolVelocityAction *const *per_variant, float *targets);
// One articulation and link per copy, in each copy's own physics engine
PYHELIOS_API void physicsEngineGetLinkPositionAll(ParallelRobotSimulations *simulations, const unsigned int *articulationIDs, const unsigned int *link_indices, float *positions);
// Joints broken in each copy since it was last reset (PhysicsEngine::getBrokenLinkCount)
PYHELIOS_API void physicsEngineGetBrokenLinkCountAll(ParallelRobotSimulations *simulations, unsigned int *counts);
#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE
// For each copy, the organ nearest its point with the plant where it is now in that copy: finders, articulation IDs and points are one per copy
PYHELIOS_API void nearestPlantOrganFindLiveAll(ParallelRobotSimulations *simulations, NearestPlantOrgan *const *finders, const unsigned int *articulationIDs, const float *points, unsigned int *link_indices, float *axis_offsets,
                                               float *surface_distances);
#endif
PYHELIOS_API void physicsEngineIsLinkDetachedAll(ParallelRobotSimulations *simulations, const unsigned int *articulationIDs, const unsigned int *link_indices, int *detached);
PYHELIOS_API void physicsEngineGetDetachableLinkLoadAll(ParallelRobotSimulations *simulations, const unsigned int *articulationIDs, const unsigned int *link_indices, float *loads);
PYHELIOS_API void physicsEngineSetDetachForceFor(ParallelRobotSimulations *simulations, const unsigned int *copies, unsigned int count, const unsigned int *articulationIDs, const unsigned int *link_indices,
                                                 const float *forces);

#ifdef HELIOS_ROBOTICS_CAMERA
// ---------------------------------------------------------------- RobotCamera (needs the visualizer plug-in)
PYHELIOS_API void getDefaultRobotCameraParameters(PyHeliosRobotCameraParameters *parameters);
PYHELIOS_API RobotCamera *createRobotCamera(PhysicsEngine *engine, helios::Context *context, unsigned int width, unsigned int height, const PyHeliosRobotCameraParameters *parameters);
PYHELIOS_API void destroyRobotCamera(RobotCamera *camera);
PYHELIOS_API void robotCameraSetPose(RobotCamera *camera, const float *eye, const float *look_at);
PYHELIOS_API void robotCameraMountOnBody(RobotCamera *camera, const char *body_name, const float *eye, const float *look_at);
PYHELIOS_API void robotCameraSetFieldOfView(RobotCamera *camera, float degrees);
PYHELIOS_API void robotCameraGetPose(RobotCamera *camera, unsigned int instance, float *eye, float *look_at);
PYHELIOS_API void robotCameraPrepare(RobotCamera *camera, unsigned int instance);
PYHELIOS_API void robotCameraDraw(RobotCamera *camera);
PYHELIOS_API void robotCameraRender(RobotCamera *camera, unsigned int instance);
PYHELIOS_API unsigned int robotCameraGetWidth(RobotCamera *camera);
PYHELIOS_API unsigned int robotCameraGetHeight(RobotCamera *camera);
// Image buffers hold getHeight() rows of getWidth() pixels: 3 bytes each for color, one value for the others
PYHELIOS_API void robotCameraGetColorImage(RobotCamera *camera, unsigned char *rgb, unsigned long long byte_count);
PYHELIOS_API void robotCameraGetDepthImage(RobotCamera *camera, float *depth, unsigned long long count);
PYHELIOS_API void robotCameraGetPrimitiveImage(RobotCamera *camera, unsigned int *primitive_UUIDs, unsigned long long count);
PYHELIOS_API void robotCameraGetObjectImage(RobotCamera *camera, unsigned int *objIDs, unsigned long long count);
PYHELIOS_API void robotCameraSaveImage(RobotCamera *camera, const char *filename, const char *format);
// Render every copy with its variant's camera, one after another, into images: getCopyCount() color images of the cameras' common size
PYHELIOS_API void robotCameraRenderAll(ParallelRobotSimulations *simulations, RobotCamera *const *per_variant, unsigned char *images, unsigned long long byte_count);
#endif // HELIOS_ROBOTICS_CAMERA

#ifdef __cplusplus
}
#endif

#endif // ROBOTICS_PLUGIN_AVAILABLE

#endif // PYHELIOS_WRAPPER_ROBOT_H
