// PyHelios C Interface - Robotics Functions
// Robot arms, end effectors and reinforcement learning tasks on the physics engine

#include "../include/pyhelios_wrapper_common.h"
#include "../include/pyhelios_wrapper_guarded.h"
#include "Context.h"

#if defined(ROBOTICS_PLUGIN_AVAILABLE) && defined(PLANTARCHITECTURE_PLUGIN_AVAILABLE)
#include "../include/pyhelios_wrapper_robotics.h"
#include "FruitHarvestTask.h"

#include <cmath>

using namespace pyhelios_guarded;

namespace {

    FruitHarvestTask *requireTask(FruitHarvestTask *task) {
        return requirePointer(task, "FruitHarvestTask");
    }

    VacuumCupParameters fromC(const PyHeliosVacuumCupParameters &p) {
        VacuumCupParameters cup;
        cup.lip_radius = p.lip_radius;
        cup.lip_thickness = p.lip_thickness;
        cup.seal_reach = p.seal_reach;
        cup.stiffness = p.stiffness;
        cup.damping = p.damping;
        cup.ramp_seconds = p.ramp_seconds;
        cup.pull_limit = p.pull_limit;
        cup.shear_limit = p.shear_limit;
        cup.moment_limit = p.moment_limit;
        return cup;
    }

    void toC(const VacuumCupParameters &cup, PyHeliosVacuumCupParameters &p) {
        p.lip_radius = cup.lip_radius;
        p.lip_thickness = cup.lip_thickness;
        p.seal_reach = cup.seal_reach;
        p.stiffness = cup.stiffness;
        p.damping = cup.damping;
        p.ramp_seconds = cup.ramp_seconds;
        p.pull_limit = cup.pull_limit;
        p.shear_limit = cup.shear_limit;
        p.moment_limit = cup.moment_limit;
    }

    FruitHarvestTaskParameters fromC(const PyHeliosFruitHarvestTaskParameters *p) {
        requirePointer(p, "FruitHarvestTaskParameters");
        const size_t model_length = strnlen(p->plant_model, PYHELIOS_FRUIT_HARVEST_PLANT_MODEL_CAPACITY);
        if (model_length == PYHELIOS_FRUIT_HARVEST_PLANT_MODEL_CAPACITY) {
            throw std::invalid_argument("plant_model is not NUL-terminated within " + std::to_string(PYHELIOS_FRUIT_HARVEST_PLANT_MODEL_CAPACITY) + " characters");
        }
        if (p->start_pose_count > PYHELIOS_FRUIT_HARVEST_START_POSE_CAPACITY) {
            throw std::invalid_argument("start_pose has " + std::to_string(p->start_pose_count) + " values, more than the " + std::to_string(PYHELIOS_FRUIT_HARVEST_START_POSE_CAPACITY) + " PyHelios can pass");
        }
        FruitHarvestTaskParameters parameters;
        parameters.plant_model = std::string(p->plant_model, model_length);
        parameters.plant_age = p->plant_age;
        parameters.leaves = p->leaves != 0;
        parameters.wood_elastic_modulus = p->wood_elastic_modulus;
        parameters.wood_density = p->wood_density;
        parameters.fruit_mass = p->fruit_mass;
        parameters.min_fruit_height = p->min_fruit_height;
        parameters.max_fruit_height = p->max_fruit_height;
        parameters.candidates_per_tree = p->candidates_per_tree;
        parameters.flexible_internodes_per_candidate = p->flexible_internodes_per_candidate;
        parameters.settling_physics_steps = p->settling_physics_steps;
        parameters.robot_base = helios::make_vec3(p->robot_base[0], p->robot_base[1], p->robot_base[2]);
        // The task checks the length of start_pose itself, so pass exactly what was given
        parameters.start_pose.assign(p->start_pose, p->start_pose + p->start_pose_count);
        parameters.protective_stop_force = p->protective_stop_force;
        parameters.show_arm = p->show_arm != 0;
        parameters.cup = fromC(p->cup);
        parameters.min_detach_force = p->min_detach_force;
        parameters.max_detach_force = p->max_detach_force;
        parameters.physics_steps_per_control = p->physics_steps_per_control;
        parameters.max_control_steps = p->max_control_steps;
        parameters.max_tool_speed = p->max_tool_speed;
        parameters.max_target_lead = p->max_target_lead;
        parameters.start_offset = p->start_offset;
        parameters.memory_arena_megabytes = p->memory_arena_megabytes;
        return parameters;
    }

    void toC(const FruitHarvestTaskParameters &parameters, PyHeliosFruitHarvestTaskParameters *p) {
        requirePointer(p, "output FruitHarvestTaskParameters");
        if (parameters.start_pose.size() > PYHELIOS_FRUIT_HARVEST_START_POSE_CAPACITY) {
            throw std::runtime_error("ERROR (PyHelios): start_pose has more values than PyHelios can pass");
        }
        std::memset(p, 0, sizeof(*p));
        copyString(parameters.plant_model, p->plant_model, PYHELIOS_FRUIT_HARVEST_PLANT_MODEL_CAPACITY, "plant_model");
        p->plant_age = parameters.plant_age;
        p->leaves = parameters.leaves ? 1 : 0;
        p->wood_elastic_modulus = parameters.wood_elastic_modulus;
        p->wood_density = parameters.wood_density;
        p->fruit_mass = parameters.fruit_mass;
        p->min_fruit_height = parameters.min_fruit_height;
        p->max_fruit_height = parameters.max_fruit_height;
        p->candidates_per_tree = parameters.candidates_per_tree;
        p->flexible_internodes_per_candidate = parameters.flexible_internodes_per_candidate;
        p->settling_physics_steps = parameters.settling_physics_steps;
        p->robot_base[0] = parameters.robot_base.x;
        p->robot_base[1] = parameters.robot_base.y;
        p->robot_base[2] = parameters.robot_base.z;
        for (size_t i = 0; i < parameters.start_pose.size(); i++) {
            p->start_pose[i] = parameters.start_pose[i];
        }
        p->start_pose_count = static_cast<unsigned int>(parameters.start_pose.size());
        p->protective_stop_force = parameters.protective_stop_force;
        p->show_arm = parameters.show_arm ? 1 : 0;
        toC(parameters.cup, p->cup);
        p->min_detach_force = parameters.min_detach_force;
        p->max_detach_force = parameters.max_detach_force;
        p->physics_steps_per_control = parameters.physics_steps_per_control;
        p->max_control_steps = parameters.max_control_steps;
        p->max_tool_speed = parameters.max_tool_speed;
        p->max_target_lead = parameters.max_target_lead;
        p->start_offset = parameters.start_offset;
        p->memory_arena_megabytes = parameters.memory_arena_megabytes;
    }

    std::vector<float> toVector(const float *values, unsigned int count, const char *name) {
        if (count > 0) {
            requirePointer(values, name);
        }
        return std::vector<float>(values, values + count);
    }

    helios::vec3 toVec3(const float *v, const char *name) {
        requirePointer(v, name);
        return helios::make_vec3(v[0], v[1], v[2]);
    }

    template<typename T>
    T *returnVector(const std::vector<T> &values, unsigned int *count) {
        static thread_local std::vector<T> static_result;
        requirePointer(count, "count");
        static_result = values;
        *count = static_cast<unsigned int>(static_result.size());
        return static_result.empty() ? nullptr : static_result.data();
    }

    void copyImage(const std::vector<unsigned char> &image, unsigned char *out, unsigned long long image_bytes, const char *name) {
        copyOut(image, out, static_cast<size_t>(image_bytes), name);
    }

} // namespace

extern "C" {

    // ---------------------------------------------------------------- settings

    PYHELIOS_API void getDefaultFruitHarvestTaskParameters(PyHeliosFruitHarvestTaskParameters *parameters) {
        guardedVoid("getDefaultFruitHarvestTaskParameters", [&]() { toC(FruitHarvestTaskParameters(), parameters); });
    }

    PYHELIOS_API int fruitHarvestTaskTreeHasReachableFruit(int tree_seed, const PyHeliosFruitHarvestTaskParameters *parameters) {
        return guarded<int>("fruitHarvestTaskTreeHasReachableFruit", 0, [&]() { return FruitHarvestTask::treeHasReachableFruit(tree_seed, fromC(parameters)) ? 1 : 0; });
    }

    // ---------------------------------------------------------------- static helpers

    PYHELIOS_API unsigned int fruitHarvestTaskGetJointServoCount(void) {
        return guarded<unsigned int>("fruitHarvestTaskGetJointServoCount", 0u, [&]() { return static_cast<unsigned int>(FruitHarvestTask::getJointServos().size()); });
    }

    PYHELIOS_API unsigned int fruitHarvestTaskGetJointServoNames(char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("fruitHarvestTaskGetJointServoNames", 0u, [&]() {
            size_t needed = 0;
            const std::vector<FruitHarvestJointServo> servos = FruitHarvestTask::getJointServos();
            for (const auto &servo: servos) {
                needed += servo.joint.size() + 1;
            }
            if (buffer != nullptr && needed <= capacity) {
                char *out = buffer;
                for (const auto &servo: servos) {
                    std::memcpy(out, servo.joint.c_str(), servo.joint.size() + 1);
                    out += servo.joint.size() + 1;
                }
            }
            return static_cast<unsigned int>(needed);
        });
    }

    PYHELIOS_API void fruitHarvestTaskGetJointServos(float *stiffnesses, float *dampings, float *force_limits, float *armatures, unsigned int count) {
        guardedVoid("fruitHarvestTaskGetJointServos", [&]() {
            const std::vector<FruitHarvestJointServo> servos = FruitHarvestTask::getJointServos();
            if (count != servos.size()) {
                throw std::invalid_argument("arrays have room for " + std::to_string(count) + " servos, but there are " + std::to_string(servos.size()));
            }
            for (size_t i = 0; i < servos.size(); i++) {
                requirePointer(stiffnesses, "stiffnesses")[i] = servos[i].stiffness;
                requirePointer(dampings, "dampings")[i] = servos[i].damping;
                requirePointer(force_limits, "force_limits")[i] = servos[i].force_limit;
                requirePointer(armatures, "armatures")[i] = servos[i].armature;
            }
        });
    }

    PYHELIOS_API void fruitHarvestTaskGetCupFace(float *face) {
        guardedVoid("fruitHarvestTaskGetCupFace", [&]() {
            requirePointer(face, "face");
            const helios::vec3 f = FruitHarvestTask::getCupFace();
            face[0] = f.x;
            face[1] = f.y;
            face[2] = f.z;
        });
    }

    PYHELIOS_API unsigned int *fruitHarvestTaskChooseCandidateFruit(PlantArticulation *articulation, const PyHeliosFruitHarvestTaskParameters *parameters, unsigned int *count) {
        return guarded<unsigned int *>("fruitHarvestTaskChooseCandidateFruit", nullptr, [&]() {
            requirePointer(count, "count");
            *count = 0;
            return returnVector(FruitHarvestTask::chooseCandidateFruit(*requirePointer(articulation, "PlantArticulation"), fromC(parameters)), count);
        });
    }

    PYHELIOS_API unsigned int *fruitHarvestTaskChooseFlexibleInternodes(PlantArticulation *articulation, const unsigned int *candidates, unsigned int candidate_count,
                                                                         const PyHeliosFruitHarvestTaskParameters *parameters, unsigned int *count) {
        return guarded<unsigned int *>("fruitHarvestTaskChooseFlexibleInternodes", nullptr, [&]() {
            requirePointer(count, "count");
            *count = 0;
            if (candidate_count > 0) {
                requirePointer(candidates, "candidates");
            }
            const std::vector<uint> candidate_list(candidates, candidates + candidate_count);
            return returnVector(FruitHarvestTask::chooseFlexibleInternodes(*requirePointer(articulation, "PlantArticulation"), candidate_list, fromC(parameters)), count);
        });
    }

    PYHELIOS_API void fruitHarvestTaskPlantArticulationParameters(const PyHeliosFruitHarvestTaskParameters *parameters, PyHeliosUSDExportParameters *plant_physics) {
        guardedVoid("fruitHarvestTaskPlantArticulationParameters", [&]() {
            requirePointer(plant_physics, "plant_physics");
            const USDExportParameters p = FruitHarvestTask::plantArticulationParameters(fromC(parameters));
            plant_physics->elastic_modulus = p.elastic_modulus;
            plant_physics->wood_density = p.wood_density;
            plant_physics->damping_time_constant = p.damping_time_constant;
            plant_physics->armature_stability_ratio = p.armature_stability_ratio;
            plant_physics->physics_steps_per_second = p.physics_steps_per_second;
            plant_physics->static_friction = p.static_friction;
            plant_physics->dynamic_friction = p.dynamic_friction;
            plant_physics->restitution = p.restitution;
            plant_physics->organ_spring_stiffness = p.organ_spring_stiffness;
            plant_physics->organ_spring_damping = p.organ_spring_damping;
            plant_physics->leaf_mass_per_area = p.leaf_mass_per_area;
            plant_physics->fruit_mass = p.fruit_mass;
            plant_physics->flower_mass = p.flower_mass;
            plant_physics->solver_position_iterations = p.solver_position_iterations;
            plant_physics->min_segment_length = p.min_segment_length;
        });
    }

    // ---------------------------------------------------------------- task management

    PYHELIOS_API FruitHarvestTask *createFruitHarvestTask(const int *tree_seeds, unsigned int tree_count, unsigned int copies_per_tree, unsigned int thread_count, unsigned int seed,
                                                           const PyHeliosFruitHarvestTaskParameters *parameters) {
        return guarded<FruitHarvestTask *>("createFruitHarvestTask", nullptr, [&]() -> FruitHarvestTask * {
            if (tree_count > 0) {
                requirePointer(tree_seeds, "tree_seeds");
            }
            std::vector<int> seeds(tree_seeds, tree_seeds + tree_count);
            return new FruitHarvestTask(seeds, copies_per_tree, thread_count, seed, fromC(parameters));
        });
    }

    PYHELIOS_API void destroyFruitHarvestTask(FruitHarvestTask *task) {
        delete task;
    }

    // ---------------------------------------------------------------- sizes and settings

    PYHELIOS_API unsigned int fruitHarvestTaskGetCopyCount(FruitHarvestTask *task) {
        return guarded<unsigned int>("fruitHarvestTaskGetCopyCount", 0u, [&]() { return requireTask(task)->getCopyCount(); });
    }

    PYHELIOS_API unsigned int fruitHarvestTaskGetObservationSize(void) {
        return guarded<unsigned int>("fruitHarvestTaskGetObservationSize", 0u, [&]() { return FruitHarvestTask::getObservationSize(); });
    }

    PYHELIOS_API unsigned int fruitHarvestTaskGetActionSize(void) {
        return guarded<unsigned int>("fruitHarvestTaskGetActionSize", 0u, [&]() { return FruitHarvestTask::getActionSize(); });
    }

    PYHELIOS_API unsigned int fruitHarvestTaskGetMaxControlSteps(FruitHarvestTask *task) {
        return guarded<unsigned int>("fruitHarvestTaskGetMaxControlSteps", 0u, [&]() { return requireTask(task)->getMaxControlSteps(); });
    }

    PYHELIOS_API void fruitHarvestTaskGetParameters(FruitHarvestTask *task, PyHeliosFruitHarvestTaskParameters *parameters) {
        guardedVoid("fruitHarvestTaskGetParameters", [&]() { toC(requireTask(task)->getParameters(), parameters); });
    }

    // ---------------------------------------------------------------- episodes

    PYHELIOS_API void fruitHarvestTaskReset(FruitHarvestTask *task, float *observations) {
        guardedVoid("fruitHarvestTaskReset", [&]() {
            requireTask(task);
            std::vector<float> obs;
            task->reset(obs);
            copyOut(obs, observations, size_t(task->getCopyCount()) * FruitHarvestTask::getObservationSize(), "observations");
        });
    }

    PYHELIOS_API void fruitHarvestTaskStep(FruitHarvestTask *task, const float *actions, float *observations, float *rewards, int *outcomes, float *terminal_observations) {
        guardedVoid("fruitHarvestTaskStep", [&]() {
            requireTask(task);
            requirePointer(actions, "actions");
            requirePointer(terminal_observations, "terminal_observations");
            const size_t copies = task->getCopyCount();
            const size_t obs_values = copies * FruitHarvestTask::getObservationSize();
            std::vector<float> action_vector(actions, actions + copies * FruitHarvestTask::getActionSize());
            // Rows of copies that go on are left as passed in, so the caller's terminal observations go in first
            std::vector<float> terminal(terminal_observations, terminal_observations + obs_values);
            std::vector<float> obs;
            std::vector<float> reward_vector;
            std::vector<int> outcome_vector;
            task->step(action_vector, obs, reward_vector, outcome_vector, terminal);
            copyOut(obs, observations, obs_values, "observations");
            copyOut(reward_vector, rewards, copies, "rewards");
            copyOut(outcome_vector, outcomes, copies, "outcomes");
            copyOut(terminal, terminal_observations, obs_values, "terminal_observations");
        });
    }

    PYHELIOS_API void fruitHarvestTaskSetNearStartFraction(FruitHarvestTask *task, float fraction) {
        guardedVoid("fruitHarvestTaskSetNearStartFraction", [&]() { requireTask(task)->setNearStartFraction(fraction); });
    }

    PYHELIOS_API void fruitHarvestTaskSetFollowThrough(FruitHarvestTask *task, unsigned int control_steps) {
        guardedVoid("fruitHarvestTaskSetFollowThrough", [&]() { requireTask(task)->setFollowThrough(control_steps); });
    }

    PYHELIOS_API void fruitHarvestTaskGetLastEpisode(FruitHarvestTask *task, unsigned int copy, PyHeliosFruitHarvestEpisodeRecord *record) {
        guardedVoid("fruitHarvestTaskGetLastEpisode", [&]() {
            requirePointer(record, "record");
            const FruitHarvestEpisodeRecord r = requireTask(task)->getLastEpisode(copy);
            record->detach_force = r.detach_force;
            record->final_stem_load = r.final_stem_load;
            record->final_grip_force = r.final_grip_force;
            record->pull_direction[0] = r.pull_direction.x;
            record->pull_direction[1] = r.pull_direction.y;
            record->pull_direction[2] = r.pull_direction.z;
            record->peak_contact_force = r.peak_contact_force;
            record->peak_wood_motion = r.peak_wood_motion;
            record->peak_tool_speed = r.peak_tool_speed;
            record->steps_to_grip = r.steps_to_grip;
            record->steps = r.steps;
        });
    }

    PYHELIOS_API void fruitHarvestTaskGetTargetFruitPosition(FruitHarvestTask *task, unsigned int copy, float *position) {
        guardedVoid("fruitHarvestTaskGetTargetFruitPosition", [&]() {
            requirePointer(position, "position");
            const helios::vec3 p = requireTask(task)->getTargetFruitPosition(copy);
            position[0] = p.x;
            position[1] = p.y;
            position[2] = p.z;
        });
    }

    // ---------------------------------------------------------------- wrist camera

    PYHELIOS_API void fruitHarvestTaskEnableWristCamera(FruitHarvestTask *task, unsigned int width, unsigned int height) {
        guardedVoid("fruitHarvestTaskEnableWristCamera", [&]() { requireTask(task)->enableWristCamera(width, height); });
    }

    PYHELIOS_API void fruitHarvestTaskRenderWristCameras(FruitHarvestTask *task, unsigned char *images, unsigned long long image_bytes) {
        guardedVoid("fruitHarvestTaskRenderWristCameras", [&]() {
            std::vector<unsigned char> rendered;
            requireTask(task)->renderWristCameras(rendered);
            copyImage(rendered, images, image_bytes, "images");
        });
    }

    PYHELIOS_API void fruitHarvestTaskSaveWristCameraImage(FruitHarvestTask *task, unsigned int copy, const char *filename) {
        guardedVoid("fruitHarvestTaskSaveWristCameraImage", [&]() { requireTask(task)->saveWristCameraImage(copy, requirePointer(filename, "filename")); });
    }

    PYHELIOS_API void fruitHarvestTaskMeasureWristCameraView(FruitHarvestTask *task, unsigned int copy, PyHeliosFruitHarvestCameraView *view) {
        guardedVoid("fruitHarvestTaskMeasureWristCameraView", [&]() {
            requirePointer(view, "view");
            const FruitHarvestCameraView v = requireTask(task)->measureWristCameraView(copy);
            view->target_fruit = v.target_fruit;
            view->other_fruit = v.other_fruit;
            view->leaves = v.leaves;
            view->near_leaves = v.near_leaves;
            view->wood = v.wood;
        });
    }

    // ---------------------------------------------------------------- showing simulations from outside

    PYHELIOS_API unsigned int fruitHarvestTaskGetPlantLinkCount(FruitHarvestTask *task, unsigned int copy) {
        return guarded<unsigned int>("fruitHarvestTaskGetPlantLinkCount", 0u, [&]() { return requireTask(task)->getPlantLinkCount(copy); });
    }

    PYHELIOS_API unsigned int fruitHarvestTaskGetPlantLinkNames(FruitHarvestTask *task, unsigned int copy, char *buffer, unsigned int capacity) {
        return guarded<unsigned int>("fruitHarvestTaskGetPlantLinkNames", 0u, [&]() {
            const std::vector<std::string> names = requireTask(task)->getPlantLinkNames(copy);
            size_t needed = 0;
            for (const auto &name: names) {
                needed += name.size() + 1;
            }
            if (buffer != nullptr && needed <= capacity) {
                char *out = buffer;
                for (const auto &name: names) {
                    std::memcpy(out, name.c_str(), name.size() + 1);
                    out += name.size() + 1;
                }
            }
            return static_cast<unsigned int>(needed);
        });
    }

    PYHELIOS_API void fruitHarvestTaskGetRestLinkPoses(FruitHarvestTask *task, unsigned int copy, float *link_poses, unsigned int link_pose_values) {
        guardedVoid("fruitHarvestTaskGetRestLinkPoses", [&]() { copyOut(requireTask(task)->getRestLinkPoses(copy), link_poses, link_pose_values, "link_poses"); });
    }

    PYHELIOS_API void fruitHarvestTaskGetDisplayState(FruitHarvestTask *task, unsigned int copy, int last_episode, float *link_poses, unsigned int link_pose_values, float *robot_joints,
                                                      unsigned int robot_joint_values) {
        guardedVoid("fruitHarvestTaskGetDisplayState", [&]() {
            std::vector<float> poses;
            std::vector<float> joints;
            requireTask(task)->getDisplayState(copy, last_episode != 0, poses, joints);
            copyOut(poses, link_poses, link_pose_values, "link_poses");
            copyOut(joints, robot_joints, robot_joint_values, "robot_joints");
        });
    }

    PYHELIOS_API void fruitHarvestTaskAddMovieScenery(FruitHarvestTask *task, unsigned int neighbors_each_side, int trellis) {
        guardedVoid("fruitHarvestTaskAddMovieScenery", [&]() { requireTask(task)->addMovieScenery(neighbors_each_side, trellis != 0); });
    }

    PYHELIOS_API void fruitHarvestTaskEnableMovieCamera(FruitHarvestTask *task, unsigned int width, unsigned int height) {
        guardedVoid("fruitHarvestTaskEnableMovieCamera", [&]() { requireTask(task)->enableMovieCamera(width, height); });
    }

    PYHELIOS_API void fruitHarvestTaskRenderMovieFrame(FruitHarvestTask *task, unsigned int copy, const float *link_poses, unsigned int link_pose_values, const float *robot_joints,
                                                       unsigned int robot_joint_values, const float *eye, const float *look_at, unsigned char *image, unsigned long long image_bytes) {
        guardedVoid("fruitHarvestTaskRenderMovieFrame", [&]() {
            std::vector<unsigned char> rendered;
            requireTask(task)->renderMovieFrame(copy, toVector(link_poses, link_pose_values, "link_poses"), toVector(robot_joints, robot_joint_values, "robot_joints"), toVec3(eye, "eye"),
                                                toVec3(look_at, "look_at"), rendered);
            copyImage(rendered, image, image_bytes, "image");
        });
    }

    PYHELIOS_API void fruitHarvestTaskRenderWristFrame(FruitHarvestTask *task, unsigned int copy, const float *link_poses, unsigned int link_pose_values, const float *robot_joints,
                                                       unsigned int robot_joint_values, unsigned char *image, unsigned long long image_bytes) {
        guardedVoid("fruitHarvestTaskRenderWristFrame", [&]() {
            std::vector<unsigned char> rendered;
            requireTask(task)->renderWristFrame(copy, toVector(link_poses, link_pose_values, "link_poses"), toVector(robot_joints, robot_joint_values, "robot_joints"), rendered);
            copyImage(rendered, image, image_bytes, "image");
        });
    }

    PYHELIOS_API void fruitHarvestTaskEnableRadiationMovieCameras(FruitHarvestTask *task, unsigned int width, unsigned int height, unsigned int wrist_width, unsigned int wrist_height,
                                                                  unsigned int antialiasing_samples, unsigned int periodic_repeats, unsigned int row_repeats) {
        guardedVoid("fruitHarvestTaskEnableRadiationMovieCameras",
                    [&]() { requireTask(task)->enableRadiationMovieCameras(width, height, wrist_width, wrist_height, antialiasing_samples, periodic_repeats, row_repeats); });
    }

    PYHELIOS_API void fruitHarvestTaskRenderRadiationMovieFrame(FruitHarvestTask *task, unsigned int copy, const float *link_poses, unsigned int link_pose_values, const float *robot_joints,
                                                                unsigned int robot_joint_values, const float *eye, const float *look_at, const char *directory, char *movie_image_file,
                                                                char *wrist_image_file, unsigned int file_name_capacity) {
        guardedVoid("fruitHarvestTaskRenderRadiationMovieFrame", [&]() {
            std::string movie_file;
            std::string wrist_file;
            requireTask(task)->renderRadiationMovieFrame(copy, toVector(link_poses, link_pose_values, "link_poses"), toVector(robot_joints, robot_joint_values, "robot_joints"), toVec3(eye, "eye"),
                                                         toVec3(look_at, "look_at"), requirePointer(directory, "directory"), movie_file, wrist_file);
            copyString(movie_file, movie_image_file, file_name_capacity, "movie_image_file");
            copyString(wrist_file, wrist_image_file, file_name_capacity, "wrist_image_file");
        });
    }

} // extern "C"

#endif // ROBOTICS_PLUGIN_AVAILABLE && PLANTARCHITECTURE_PLUGIN_AVAILABLE
