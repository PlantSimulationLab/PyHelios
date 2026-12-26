// PyHelios C Interface - conversion of USDExportParameters
// Shared by the plantarchitecture, physicsengine and robotics wrappers, so that a new setting is added in one place

#ifndef PYHELIOS_WRAPPER_USD_PARAMETERS_H
#define PYHELIOS_WRAPPER_USD_PARAMETERS_H

#ifdef PLANTARCHITECTURE_PLUGIN_AVAILABLE

#include "PlantArchitecture.h"
#include "pyhelios_wrapper_plantarchitecture.h"

#include <stdexcept>
#include <string>
#include <vector>

namespace pyhelios_usd {

    inline USDExportParameters fromC(const PyHeliosUSDExportParameters *p) {
        if (!p) {
            throw std::invalid_argument("USDExportParameters pointer is null");
        }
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
        params.leaf_segments = p->leaf_segments;
        params.leaf_bending_stiffness = p->leaf_bending_stiffness;
        params.petiole_elastic_modulus = p->petiole_elastic_modulus;
        params.damping_ratio = p->damping_ratio;
        if (p->physx_solver_type != 0 && p->physx_solver_type != 1) {
            throw std::invalid_argument("physx_solver_type must be 0 (TGS) or 1 (PGS), but " + std::to_string(p->physx_solver_type) + " was given");
        }
        params.physx_solver_type = p->physx_solver_type == 1 ? "PGS" : "TGS";
        params.contact_stiffness = p->contact_stiffness;
        params.contact_damping = p->contact_damping;
        params.max_joint_velocity = p->max_joint_velocity;
        params.gravity_preload = p->gravity_preload != 0;
        if (p->has_segmented_leaf_objIDs != 0) {
            if (p->segmented_leaf_count > 0 && !p->segmented_leaf_objIDs) {
                throw std::invalid_argument("segmented_leaf_objIDs pointer is null");
            }
            params.segmented_leaf_objIDs = std::vector<uint>(p->segmented_leaf_objIDs, p->segmented_leaf_objIDs + p->segmented_leaf_count);
        }
        return params;
    }

    //! The list of leaves is held in a thread-local buffer valid until the next call on the same thread
    inline void toC(const USDExportParameters &params, PyHeliosUSDExportParameters *p) {
        if (!p) {
            throw std::invalid_argument("USDExportParameters pointer is null");
        }
        p->elastic_modulus = params.elastic_modulus;
        p->wood_density = params.wood_density;
        p->damping_time_constant = params.damping_time_constant;
        p->armature_stability_ratio = params.armature_stability_ratio;
        p->physics_steps_per_second = params.physics_steps_per_second;
        p->static_friction = params.static_friction;
        p->dynamic_friction = params.dynamic_friction;
        p->restitution = params.restitution;
        p->organ_spring_stiffness = params.organ_spring_stiffness;
        p->organ_spring_damping = params.organ_spring_damping;
        p->leaf_mass_per_area = params.leaf_mass_per_area;
        p->fruit_mass = params.fruit_mass;
        p->flower_mass = params.flower_mass;
        p->solver_position_iterations = params.solver_position_iterations;
        p->min_segment_length = params.min_segment_length;
        p->leaf_segments = params.leaf_segments;
        p->leaf_bending_stiffness = params.leaf_bending_stiffness;
        p->petiole_elastic_modulus = params.petiole_elastic_modulus;
        p->damping_ratio = params.damping_ratio;
        p->physx_solver_type = params.physx_solver_type == "PGS" ? 1 : 0;
        p->contact_stiffness = params.contact_stiffness;
        p->contact_damping = params.contact_damping;
        p->max_joint_velocity = params.max_joint_velocity;
        p->gravity_preload = params.gravity_preload ? 1 : 0;
        static thread_local std::vector<uint> segmented_leaves;
        segmented_leaves = params.segmented_leaf_objIDs.value_or(std::vector<uint>());
        p->has_segmented_leaf_objIDs = params.segmented_leaf_objIDs.has_value() ? 1 : 0;
        p->segmented_leaf_objIDs = segmented_leaves.data();
        p->segmented_leaf_count = static_cast<unsigned int>(segmented_leaves.size());
    }

} // namespace pyhelios_usd

#endif // PLANTARCHITECTURE_PLUGIN_AVAILABLE

#endif // PYHELIOS_WRAPPER_USD_PARAMETERS_H
