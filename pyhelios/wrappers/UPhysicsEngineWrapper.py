"""
Ctypes wrapper for the Helios physics engine plug-in.

Sets the prototypes of the physics engine's C interface (native/include/pyhelios_wrapper_physicsengine.h) and
provides the ctypes mirrors of its structs and helpers for passing arrays and strings. The high-level classes in
pyhelios/PhysicsEngine.py call the prototyped functions through `lib`.
"""

import ctypes
import os
from typing import List, Sequence

import numpy as np

from ..plugins import helios_lib
from ..exceptions import check_helios_error
from .UContextWrapper import UContext

lib = helios_lib

NAME_CAPACITY = 32


class UPhysicsEngine(ctypes.Structure):
    """Opaque structure for the PhysicsEngine C++ class"""
    pass


class UContactSensor(ctypes.Structure):
    """Opaque structure for the ContactSensor C++ class"""
    pass


class UPlantArticulation(ctypes.Structure):
    """Opaque structure for the PlantArticulation C++ struct"""
    pass


class UNearestPlantOrgan(ctypes.Structure):
    """Opaque structure for the NearestPlantOrgan C++ class"""
    pass


class CPhysicsEngineParameters(ctypes.Structure):
    _fields_ = [
        ("timestep", ctypes.c_float),
        ("integrator", ctypes.c_char * NAME_CAPACITY),
        ("solver", ctypes.c_char * NAME_CAPACITY),
        ("contact_time_constant", ctypes.c_float),
        ("articulation_collisions", ctypes.c_int),
        ("articulation_collision_margin", ctypes.c_float),
        ("keep_initial_link_overlaps", ctypes.c_int),
        ("ground_collisions", ctypes.c_int),
        ("friction", ctypes.c_float),
        ("gravity", ctypes.c_int),
        ("merge_welded_links", ctypes.c_int),
        ("memory_arena_megabytes", ctypes.c_float),
        ("ground_friction", ctypes.c_float),
        ("ground_rolling_friction", ctypes.c_float),
        ("rupture_persistence_steps", ctypes.c_int),
        ("broken_joint_damping_fraction", ctypes.c_float),
        ("soft_contact_radius", ctypes.c_float),
        ("soft_contact_stiffness", ctypes.c_float),
        ("soft_contact_damping", ctypes.c_float),
        ("soft_contact_max_force", ctypes.c_float),
    ]


_FP = ctypes.POINTER(ctypes.c_float)
_IP = ctypes.POINTER(ctypes.c_int)
_UP = ctypes.POINTER(ctypes.c_uint)


class CPhysicsArticulation(ctypes.Structure):
    _fields_ = [
        ("name", ctypes.c_char_p),
        ("link_count", ctypes.c_uint),
        ("link_names", ctypes.c_char_p),
        ("link_labels", ctypes.c_char_p),
        ("parent_indices", _IP),
        ("positions", _FP),
        ("orientations", _FP),
        ("masses", _FP),
        ("inertia_diagonals", _FP),
        ("joint_types", _IP),
        ("anchors_in_parent", _FP),
        ("stiffnesses", _FP),
        ("dampings", _FP),
        ("armatures", _FP),
        ("max_rotations", _FP),
        ("rupture_moments", _FP),
        ("shape_count", ctypes.c_uint),
        ("shape_links", _UP),
        ("shape_types", _IP),
        ("shape_sizes", _FP),
        ("shape_positions", _FP),
        ("shape_orientations", _FP),
        ("shape_colors", _FP),
        ("shape_vertex_counts", _UP),
        ("mesh_vertices", _FP),
        ("contact_exclusion_count", ctypes.c_uint),
        ("contact_exclusions", _UP),
    ]


class CUSDExportParameters(ctypes.Structure):
    _fields_ = [
        ("elastic_modulus", ctypes.c_float),
        ("wood_density", ctypes.c_float),
        ("damping_time_constant", ctypes.c_float),
        ("armature_stability_ratio", ctypes.c_float),
        ("physics_steps_per_second", ctypes.c_float),
        ("static_friction", ctypes.c_float),
        ("dynamic_friction", ctypes.c_float),
        ("restitution", ctypes.c_float),
        ("organ_spring_stiffness", ctypes.c_float),
        ("organ_spring_damping", ctypes.c_float),
        ("leaf_mass_per_area", ctypes.c_float),
        ("fruit_mass", ctypes.c_float),
        ("flower_mass", ctypes.c_float),
        ("solver_position_iterations", ctypes.c_uint),
        ("min_segment_length", ctypes.c_float),
    ]


class CPlantPhysicsParameters(ctypes.Structure):
    _fields_ = [
        ("apply_joint_armature", ctypes.c_int),
        ("max_joint_bend_degrees", ctypes.c_float),
        ("leaf_collisions", ctypes.c_int),
        ("leaf_collision_thickness", ctypes.c_float),
        ("leaf_collision_shape", ctypes.c_char * NAME_CAPACITY),
        ("rigid_internodes", ctypes.c_int),
        ("rigid_leaves", ctypes.c_int),
        ("flexible_links", _UP),
        ("flexible_link_count", ctypes.c_uint),
        ("detachable_links", _UP),
        ("detachable_link_count", ctypes.c_uint),
        ("stiffness_scaled_links", _UP),
        ("stiffness_scales", _FP),
        ("stiffness_scaled_link_count", ctypes.c_uint),
        ("modulus_of_rupture", ctypes.c_float),
    ]


def _check_error(result, func, args):
    """Automatic error checking for all physics engine functions"""
    check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)
    return result


_E = ctypes.POINTER(UPhysicsEngine)
_S = ctypes.POINTER(UContactSensor)
_A = ctypes.POINTER(UPlantArticulation)
_N = ctypes.POINTER(UNearestPlantOrgan)
_C = ctypes.POINTER(UContext)
_F = ctypes.c_float
_U = ctypes.c_uint
_I = ctypes.c_int
_STR = ctypes.c_char_p
_BUF = ctypes.c_char_p
_STRS = ctypes.POINTER(ctypes.c_char_p)

_PROTOTYPES = {
    "getDefaultPhysicsEngineParameters": ([ctypes.POINTER(CPhysicsEngineParameters)], None),
    "createPhysicsEngine": ([_C], _E),
    "physicsEngineAddArticulation": ([_E, ctypes.POINTER(CPhysicsArticulation)], _U),
    "physicsEngineAddKinematicBox": ([_E, _FP, _FP, _FP], _U),
    "physicsEngineAddModelFile": ([_E, _STR, _STR, _FP, _F, _I], None),
    "physicsEngineAddPositionServo": ([_E, _STR, _F, _F, _F, _F], None),
    "physicsEngineAddForceTorqueSensor": ([_E, _STR, _STR, _FP], None),
    "physicsEngineBindObjectToLink": ([_E, _U, _U, _U], None),
    "physicsEngineBindObjectToBody": ([_E, _U, _STR], None),
    "physicsEngineBindTubeNodesToLinks": ([_E, _U, _U, _UP, _U], None),
    "physicsEngineInitialize": ([_E, ctypes.POINTER(CPhysicsEngineParameters)], None),
    "physicsEngineCreateInstance": ([_E], _U),
    "physicsEngineGetInstanceCount": ([_E], _U),
    "physicsEngineResetInstance": ([_E, _U], None),
    "physicsEngineSetResetPose": ([_E, _U], None),
    "physicsEngineClearResetPose": ([_E], None),
    "physicsEngineStep": ([_E, _U, _U], None),
    "physicsEngineStepInstances": ([_E, _U, _U], None),
    "physicsEngineDetachLink": ([_E, _U, _U, _U], None),
    "physicsEngineIsLinkDetached": ([_E, _U, _U, _U], _I),
    "physicsEngineGetDetachableLinkLoad": ([_E, _U, _U, _U], _F),
    "physicsEngineSetDetachForce": ([_E, _U, _U, _F, _U], None),
    "physicsEngineClearDetachForces": ([_E, _U], None),
    "physicsEngineGetLoadDetachmentCount": ([_E, _U], _U),
    "physicsEngineSplitTubesAtLink": ([_E, _U, _U], None),
    "physicsEngineSetKinematicBoxPosition": ([_E, _U, _FP, _FP, _U], None),
    "physicsEngineUpdateContextGeometry": ([_E, _U], None),
    "physicsEngineSetContextUpdateTolerance": ([_E, _F], None),
    "physicsEngineGetDisplayBodyCount": ([_E], _U),
    "physicsEngineGetDisplayBodyNames": ([_E, _BUF, _U], _U),
    "physicsEngineGetDisplayBodyPoses": ([_E, _FP, _U, _U], None),
    "physicsEngineShowDisplayBodyPoses": ([_E, _FP, _U, _U], None),
    "physicsEngineWriteMJCF": ([_E, _STR], None),
    "physicsEngineGetSimulationTime": ([_E, _U], _F),
    "physicsEngineGetTimestep": ([_E], _F),
    "physicsEngineGetLinkCount": ([_E], _U),
    "physicsEngineGetArticulationCount": ([_E], _U),
    "physicsEngineGetArticulationLinkCount": ([_E, _U], _U),
    "physicsEngineGetLinkLabel": ([_E, _U, _U, _BUF, _U], _U),
    "physicsEngineGetLinkBodyID": ([_E, _U, _U], _I),
    "physicsEngineHasOwnBody": ([_E, _U, _U], _I),
    "physicsEngineGetLinkPosition": ([_E, _U, _U, _U, _FP], None),
    "physicsEngineGetLinkPositions": ([_E, _U, _UP, _U, _U, _FP], None),
    "physicsEngineGetLinkPointPosition": ([_E, _U, _U, _FP, _U, _FP], None),
    "physicsEngineIsLinkBroken": ([_E, _U, _U, _U], _I),
    "physicsEngineGetBrokenLinkCount": ([_E, _U], _U),
    "physicsEngineGetSoftContactForce": ([_E, _U], ctypes.c_float),
    "physicsEngineGetLinkRuptureMoment": ([_E, _U, _U], _F),
    "physicsEngineSetBreakageEnabled": ([_E, _I], None),
    "physicsEngineIsBreakageEnabled": ([_E], _I),
    "physicsEngineGetExternalContactForce": ([_E, _U, _U, _FP], None),
    "physicsEngineGetContactCount": ([_E, _U], _U),
    "physicsEngineGetMaxLinkDisplacement": ([_E, _U], _F),
    "physicsEngineGetMaxLinkSpeed": ([_E, _U], _F),
    "physicsEngineGetMaxKinematicBoxPenetration": ([_E, _U], _F),
    "physicsEngineGetLinkOverlapCount": ([_E, _F, _U], _U),
    "physicsEngineGetMaxLinkOverlapDepth": ([_E, _U], _F),
    "physicsEngineGetExcludedInitialOverlapCount": ([_E], _U),
    "physicsEngineDisableMessages": ([_E], None),
    "physicsEngineEnableMessages": ([_E], None),
    "createContactSensor": ([_E, _STR], _S),
    "contactSensorPrepareInstances": ([_S], None),
    "contactSensorGetPreparedInstanceCount": ([_S], _U),
    "contactSensorSetTargetLink": ([_S, _U, _U, _U], None),
    "contactSensorClearTargetLink": ([_S, _U], None),
    "contactSensorGetPartnerCount": ([_S], _U),
    "contactSensorGetPartnerNames": ([_S, _BUF, _U], _U),
    "contactSensorGetForces": ([_S, _U, _FP, _U], None),
    "contactSensorGetForce": ([_S, _STR, _U, _FP], None),
    "contactSensorGetTotalForce": ([_S, _STRS, _U, _U, _FP], None),
    "contactSensorIsPenetrating": ([_S, _STRS, _U, _U], _I),
}

_PLANT_PROTOTYPES = {
    "getDefaultUSDExportParameters": ([ctypes.POINTER(CUSDExportParameters)], None),
    "getDefaultPlantPhysicsParameters": ([ctypes.POINTER(CPlantPhysicsParameters)], None),
    "physicsEngineAddPlant": ([_E, _C, ctypes.c_void_p, _U, ctypes.POINTER(CUSDExportParameters), ctypes.POINTER(CPlantPhysicsParameters)], _U),
    "physicsEnginePlantLinkLabel": ([_I, _BUF, _U], _U),
    "createPlantArticulation": ([ctypes.c_void_p, _U, ctypes.POINTER(CUSDExportParameters)], _A),
    "plantArticulationGetLinkCount": ([_A], _U),
    "plantArticulationGetLinkNames": ([_A, _BUF, _U], _U),
    "plantArticulationGetLinkTypes": ([_A, _IP, _U], None),
    "plantArticulationGetLinkParents": ([_A, _IP, _U], None),
    "plantArticulationGetLinkPositions": ([_A, _FP, _U], None),
    "plantArticulationGetLinkOrientations": ([_A, _FP, _U], None),
    "plantArticulationGetLinkRadii": ([_A, _FP, _U], None),
    "plantArticulationGetLinkHalfLengths": ([_A, _FP, _U], None),
    "plantArticulationGetLinkMasses": ([_A, _FP, _U], None),
    "plantArticulationGetLinkObjectIDs": ([_A, _UP, _U], None),
    "plantArticulationGetJointCount": ([_A], _U),
    "plantArticulationGetJoints": ([_A, _IP, _IP, _FP, _FP, _U], None),
    "plantArticulationFindLinksInBox": ([_A, _I, _FP, _FP, _UP], _UP),
    "plantArticulationFindBearingInternode": ([_A, _U], _U),
    "plantArticulationFindSupportingInternodes": ([_A, _U, _U, _UP], _UP),
    "createNearestPlantOrgan": ([_A, _I], _N),
    "nearestPlantOrganFind": ([_N, _FP, _U, _UP, _FP, _FP], None),
    "nearestPlantOrganFindLive": ([_N, _E, _U, _U, _FP, _U, _UP, _FP, _FP], None),
}

_DESTRUCTORS = {
    "destroyPhysicsEngine": _E,
    "destroyContactSensor": _S,
}

_PLANT_DESTRUCTORS = {
    "destroyPlantArticulation": _A,
    "destroyNearestPlantOrgan": _N,
}


def _set_prototypes(prototypes, destructors) -> bool:
    try:
        for name, (argtypes, restype) in prototypes.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = argtypes
            fn.restype = restype
            fn.errcheck = _check_error
        for name, argtype in destructors.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = [argtype]
            fn.restype = None
        return True
    except AttributeError:
        return False


_PHYSICSENGINE_FUNCTIONS_AVAILABLE = _set_prototypes(_PROTOTYPES, _DESTRUCTORS)
#: Added in helios-core v1.3.101; prototyped separately so a library without them keeps the rest of the engine
_GEOM_LINK_PROTOTYPES = {
    "physicsEngineGetGeomLink": ([_E, _I, _UP, _UP], _I),
}
_GEOM_LINK_FUNCTIONS_AVAILABLE = _PHYSICSENGINE_FUNCTIONS_AVAILABLE and _set_prototypes(_GEOM_LINK_PROTOTYPES, {})
# The plant functions are compiled only when plantarchitecture is also in the build
_PLANT_PHYSICS_FUNCTIONS_AVAILABLE = _PHYSICSENGINE_FUNCTIONS_AVAILABLE and _set_prototypes(_PLANT_PROTOTYPES, _PLANT_DESTRUCTORS)


def require_available() -> None:
    if not _PHYSICSENGINE_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "PhysicsEngine functions not available in current Helios library. "
            "Rebuild PyHelios with the 'physicsengine' plug-in enabled:\n"
            "  build_scripts/build_helios\n"
            "System requirements:\n"
            "  - Platforms: Windows, Linux, macOS\n"
            "  - Network access at build time to download MuJoCo 3.16.0 (or -Dmujoco_DIR pointing at an installed copy)")


def require_geom_link() -> None:
    require_available()
    if not _GEOM_LINK_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("PhysicsEngine.getGeomLink() requires helios-core v1.3.101 or newer. Rebuild PyHelios with: build_scripts/build_helios --clean")


def require_plant_physics() -> None:
    require_available()
    if not _PLANT_PHYSICS_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("The physics engine's plant functions need the 'plantarchitecture' plug-in in the same build. Rebuild PyHelios with: build_scripts/build_helios")


# ---------------------------------------------------------------- helpers for arrays and strings

def float_array(values, name: str, count: int = None) -> np.ndarray:
    array = np.ascontiguousarray(values, dtype=np.float32).reshape(-1)
    if count is not None and array.size != count:
        raise ValueError(f"{name} must have {count} values, got {array.size}")
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must hold finite numbers")
    return array


def uint_array(values, name: str, count: int = None) -> np.ndarray:
    array = np.asarray(values)
    if array.size and (not np.issubdtype(array.dtype, np.integer) or array.min() < 0):
        raise ValueError(f"{name} must hold non-negative integers")
    if array.size and array.max() > 2 ** 32 - 1:
        raise ValueError(f"{name} must hold integers below 2^32")
    array = np.ascontiguousarray(array, dtype=np.uint32).reshape(-1)
    if count is not None and array.size != count:
        raise ValueError(f"{name} must have {count} values, got {array.size}")
    return array


def fptr(array: np.ndarray):
    return array.ctypes.data_as(_FP)


def iptr(array: np.ndarray):
    return array.ctypes.data_as(_IP)


def uptr(array: np.ndarray):
    return array.ctypes.data_as(_UP)


def vec3_buffer():
    return (ctypes.c_float * 3)()


def encode(text) -> bytes:
    """A string (or path) for native code, which reads it up to its first NUL: so it must be text, and must not contain one"""
    if isinstance(text, os.PathLike):
        text = os.fspath(text)
    if not isinstance(text, str):
        raise ValueError(f"expected a string, got {type(text).__name__}")
    if "\0" in text:
        raise ValueError(f"{text!r} contains a NUL character, at which native code would cut it")
    return text.encode('utf-8')


def string_array(strings: Sequence[str]):
    """A ctypes array of C strings, and the count, for a const char* const* argument"""
    encoded = [encode(s) for s in strings]
    return (ctypes.c_char_p * max(len(encoded), 1))(*encoded), len(encoded)


def read_strings(fn, *args) -> List[str]:
    """Call a native function that writes NUL-separated strings into a buffer and returns the bytes needed"""
    needed = int(fn(*args, None, 0))
    if needed == 0:
        return []
    buffer = ctypes.create_string_buffer(needed)
    fn(*args, buffer, needed)
    return [s.decode('utf-8') for s in buffer.raw[:needed].split(b'\0')[:-1]]


def read_string(fn, *args) -> str:
    strings = read_strings(fn, *args)
    return strings[0] if strings else ""


def uint_list(ptr, count: ctypes.c_uint) -> List[int]:
    return list(ptr[:count.value]) if ptr and count.value > 0 else []
