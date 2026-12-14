// PyHelios C Interface - Robotics Header
// Robot arms, end effectors and reinforcement learning tasks on the physics engine

#ifndef PYHELIOS_WRAPPER_ROBOTICS_H
#define PYHELIOS_WRAPPER_ROBOTICS_H

// FruitHarvestTask is compiled into the robotics plug-in only when plantarchitecture is in the build
#if defined(ROBOTICS_PLUGIN_AVAILABLE) && defined(PLANTARCHITECTURE_PLUGIN_AVAILABLE)

#include "pyhelios_wrapper_common.h"
#include "pyhelios_wrapper_physicsengine.h"
#include "FruitHarvestTask.h"

// Plain-data mirrors of the plug-in's structs. Field order must match the ctypes Structures in
// pyhelios/wrappers/URoboticsWrapper.py. Booleans travel as int.

#define PYHELIOS_FRUIT_HARVEST_PLANT_MODEL_CAPACITY 256
#define PYHELIOS_FRUIT_HARVEST_START_POSE_CAPACITY 16

// Mirror of VacuumCupParameters (VacuumCup.h)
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
} PyHeliosVacuumCupParameters;

// Mirror of FruitHarvestTaskParameters (FruitHarvestTask.h). start_pose holds start_pose_count values.
typedef struct {
    char plant_model[PYHELIOS_FRUIT_HARVEST_PLANT_MODEL_CAPACITY];
    float plant_age;
    int leaves;
    float wood_elastic_modulus;
    float wood_density;
    float fruit_mass;
    float min_fruit_height;
    float max_fruit_height;
    unsigned int candidates_per_tree;
    unsigned int flexible_internodes_per_candidate;
    unsigned int settling_physics_steps;
    float robot_base[3];
    float start_pose[PYHELIOS_FRUIT_HARVEST_START_POSE_CAPACITY];
    unsigned int start_pose_count;
    float protective_stop_force;
    int show_arm;
    PyHeliosVacuumCupParameters cup;
    float min_detach_force;
    float max_detach_force;
    unsigned int physics_steps_per_control;
    unsigned int max_control_steps;
    float max_tool_speed;
    float max_target_lead;
    float start_offset;
    float memory_arena_megabytes;
} PyHeliosFruitHarvestTaskParameters;

// Mirror of FruitHarvestEpisodeRecord (FruitHarvestTask.h)
typedef struct {
    float detach_force;
    float final_stem_load;
    float final_grip_force;
    float pull_direction[3];
    float peak_contact_force;
    float peak_wood_motion;
    float peak_tool_speed;
    int steps_to_grip;
    int steps;
} PyHeliosFruitHarvestEpisodeRecord;

// Mirror of FruitHarvestCameraView (FruitHarvestTask.h)
typedef struct {
    float target_fruit;
    float other_fruit;
    float leaves;
    float near_leaves;
    float wood;
} PyHeliosFruitHarvestCameraView;

#ifdef __cplusplus
extern "C" {
#endif

// Settings
PYHELIOS_API void getDefaultFruitHarvestTaskParameters(PyHeliosFruitHarvestTaskParameters *parameters);
PYHELIOS_API int fruitHarvestTaskTreeHasReachableFruit(int tree_seed, const PyHeliosFruitHarvestTaskParameters *parameters);

// Static helpers. Joint servos: getJointServoCount() of them, in the order drive, yaw, shoulder, elbow, wrist, roll; names are written
// NUL-separated into buffer if they fit and the bytes needed are returned. Fruit and internode lists are returned in a thread-local
// buffer valid until the next call on the same thread.
PYHELIOS_API unsigned int fruitHarvestTaskGetJointServoCount(void);
PYHELIOS_API unsigned int fruitHarvestTaskGetJointServoNames(char *buffer, unsigned int capacity);
PYHELIOS_API void fruitHarvestTaskGetJointServos(float *stiffnesses, float *dampings, float *force_limits, float *armatures, unsigned int count);
PYHELIOS_API void fruitHarvestTaskGetCupFace(float *face);
PYHELIOS_API unsigned int *fruitHarvestTaskChooseCandidateFruit(PlantArticulation *articulation, const PyHeliosFruitHarvestTaskParameters *parameters, unsigned int *count);
PYHELIOS_API unsigned int *fruitHarvestTaskChooseFlexibleInternodes(PlantArticulation *articulation, const unsigned int *candidates, unsigned int candidate_count,
                                                                     const PyHeliosFruitHarvestTaskParameters *parameters, unsigned int *count);
PYHELIOS_API void fruitHarvestTaskPlantArticulationParameters(const PyHeliosFruitHarvestTaskParameters *parameters, PyHeliosUSDExportParameters *plant_physics);

// Task management
PYHELIOS_API FruitHarvestTask *createFruitHarvestTask(const int *tree_seeds, unsigned int tree_count, unsigned int copies_per_tree, unsigned int thread_count, unsigned int seed,
                                                       const PyHeliosFruitHarvestTaskParameters *parameters);
PYHELIOS_API void destroyFruitHarvestTask(FruitHarvestTask *task);

// Sizes and settings
PYHELIOS_API unsigned int fruitHarvestTaskGetCopyCount(FruitHarvestTask *task);
PYHELIOS_API unsigned int fruitHarvestTaskGetObservationSize(void);
PYHELIOS_API unsigned int fruitHarvestTaskGetActionSize(void);
PYHELIOS_API unsigned int fruitHarvestTaskGetMaxControlSteps(FruitHarvestTask *task);
PYHELIOS_API void fruitHarvestTaskGetParameters(FruitHarvestTask *task, PyHeliosFruitHarvestTaskParameters *parameters);

// Episodes. Arrays hold one row per copy: observations copies*26, actions copies*4, rewards and outcomes copies.
PYHELIOS_API void fruitHarvestTaskReset(FruitHarvestTask *task, float *observations);
PYHELIOS_API void fruitHarvestTaskStep(FruitHarvestTask *task, const float *actions, float *observations, float *rewards, int *outcomes, float *terminal_observations);
PYHELIOS_API void fruitHarvestTaskSetNearStartFraction(FruitHarvestTask *task, float fraction);
PYHELIOS_API void fruitHarvestTaskSetFollowThrough(FruitHarvestTask *task, unsigned int control_steps);
PYHELIOS_API void fruitHarvestTaskGetLastEpisode(FruitHarvestTask *task, unsigned int copy, PyHeliosFruitHarvestEpisodeRecord *record);
PYHELIOS_API void fruitHarvestTaskGetTargetFruitPosition(FruitHarvestTask *task, unsigned int copy, float *position);

// Wrist camera. image_bytes is the size of the caller's buffer, which must match what is rendered.
PYHELIOS_API void fruitHarvestTaskEnableWristCamera(FruitHarvestTask *task, unsigned int width, unsigned int height);
PYHELIOS_API void fruitHarvestTaskRenderWristCameras(FruitHarvestTask *task, unsigned char *images, unsigned long long image_bytes);
PYHELIOS_API void fruitHarvestTaskSaveWristCameraImage(FruitHarvestTask *task, unsigned int copy, const char *filename);
PYHELIOS_API void fruitHarvestTaskMeasureWristCameraView(FruitHarvestTask *task, unsigned int copy, PyHeliosFruitHarvestCameraView *view);

// Showing simulations from outside. Link poses are 7 values per link (x, y, z, qw, qx, qy, qz); robot joints are 6 values.
PYHELIOS_API unsigned int fruitHarvestTaskGetPlantLinkCount(FruitHarvestTask *task, unsigned int copy);
// Writes the link names, each followed by a NUL, if they fit in capacity bytes; returns the bytes they need either way
PYHELIOS_API unsigned int fruitHarvestTaskGetPlantLinkNames(FruitHarvestTask *task, unsigned int copy, char *buffer, unsigned int capacity);
PYHELIOS_API void fruitHarvestTaskGetRestLinkPoses(FruitHarvestTask *task, unsigned int copy, float *link_poses, unsigned int link_pose_values);
PYHELIOS_API void fruitHarvestTaskGetDisplayState(FruitHarvestTask *task, unsigned int copy, int last_episode, float *link_poses, unsigned int link_pose_values, float *robot_joints,
                                                  unsigned int robot_joint_values);
PYHELIOS_API void fruitHarvestTaskAddMovieScenery(FruitHarvestTask *task, unsigned int neighbors_each_side, int trellis);
PYHELIOS_API void fruitHarvestTaskEnableMovieCamera(FruitHarvestTask *task, unsigned int width, unsigned int height);
PYHELIOS_API void fruitHarvestTaskRenderMovieFrame(FruitHarvestTask *task, unsigned int copy, const float *link_poses, unsigned int link_pose_values, const float *robot_joints,
                                                   unsigned int robot_joint_values, const float *eye, const float *look_at, unsigned char *image, unsigned long long image_bytes);
PYHELIOS_API void fruitHarvestTaskRenderWristFrame(FruitHarvestTask *task, unsigned int copy, const float *link_poses, unsigned int link_pose_values, const float *robot_joints,
                                                   unsigned int robot_joint_values, unsigned char *image, unsigned long long image_bytes);
PYHELIOS_API void fruitHarvestTaskEnableRadiationMovieCameras(FruitHarvestTask *task, unsigned int width, unsigned int height, unsigned int wrist_width, unsigned int wrist_height,
                                                              unsigned int antialiasing_samples, unsigned int periodic_repeats, unsigned int row_repeats);
PYHELIOS_API void fruitHarvestTaskRenderRadiationMovieFrame(FruitHarvestTask *task, unsigned int copy, const float *link_poses, unsigned int link_pose_values, const float *robot_joints,
                                                            unsigned int robot_joint_values, const float *eye, const float *look_at, const char *directory, char *movie_image_file,
                                                            char *wrist_image_file, unsigned int file_name_capacity);

#ifdef __cplusplus
}
#endif

#endif // ROBOTICS_PLUGIN_AVAILABLE && PLANTARCHITECTURE_PLUGIN_AVAILABLE

#endif // PYHELIOS_WRAPPER_ROBOTICS_H
