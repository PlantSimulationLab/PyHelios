"""
Ctypes wrapper for the Helios robotics plug-in.

This module provides low-level ctypes bindings to the robotics plug-in's C interface
(native/include/pyhelios_wrapper_robotics.h). Arrays are numpy buffers allocated by the caller,
with one row per parallel simulation (copy).
"""

import ctypes
from typing import List, Tuple

import numpy as np

from ..plugins import helios_lib
from ..exceptions import check_helios_error
from .UPhysicsEngineWrapper import UPlantArticulation, CUSDExportParameters


class UFruitHarvestTask(ctypes.Structure):
    """Opaque structure for the FruitHarvestTask C++ class"""
    pass


# ctypes mirrors of the structs in native/include/pyhelios_wrapper_robotics.h.
# Field order must match the C declarations exactly.

PLANT_MODEL_CAPACITY = 256
START_POSE_CAPACITY = 16


class CVacuumCupParameters(ctypes.Structure):
    _fields_ = [
        ("lip_radius", ctypes.c_float),
        ("lip_thickness", ctypes.c_float),
        ("seal_reach", ctypes.c_float),
        ("stiffness", ctypes.c_float),
        ("damping", ctypes.c_float),
        ("ramp_seconds", ctypes.c_float),
        ("pull_limit", ctypes.c_float),
        ("shear_limit", ctypes.c_float),
        ("moment_limit", ctypes.c_float),
    ]


class CFruitHarvestTaskParameters(ctypes.Structure):
    _fields_ = [
        ("plant_model", ctypes.c_char * PLANT_MODEL_CAPACITY),
        ("plant_age", ctypes.c_float),
        ("leaves", ctypes.c_int),
        ("wood_elastic_modulus", ctypes.c_float),
        ("wood_density", ctypes.c_float),
        ("fruit_mass", ctypes.c_float),
        ("min_fruit_height", ctypes.c_float),
        ("max_fruit_height", ctypes.c_float),
        ("candidates_per_tree", ctypes.c_uint),
        ("flexible_internodes_per_candidate", ctypes.c_uint),
        ("settling_physics_steps", ctypes.c_uint),
        ("robot_base", ctypes.c_float * 3),
        ("start_pose", ctypes.c_float * START_POSE_CAPACITY),
        ("start_pose_count", ctypes.c_uint),
        ("protective_stop_force", ctypes.c_float),
        ("show_arm", ctypes.c_int),
        ("cup", CVacuumCupParameters),
        ("min_detach_force", ctypes.c_float),
        ("max_detach_force", ctypes.c_float),
        ("physics_steps_per_control", ctypes.c_uint),
        ("max_control_steps", ctypes.c_uint),
        ("max_tool_speed", ctypes.c_float),
        ("max_target_lead", ctypes.c_float),
        ("start_offset", ctypes.c_float),
        ("memory_arena_megabytes", ctypes.c_float),
    ]


class CFruitHarvestEpisodeRecord(ctypes.Structure):
    _fields_ = [
        ("detach_force", ctypes.c_float),
        ("final_stem_load", ctypes.c_float),
        ("final_grip_force", ctypes.c_float),
        ("pull_direction", ctypes.c_float * 3),
        ("peak_contact_force", ctypes.c_float),
        ("peak_wood_motion", ctypes.c_float),
        ("peak_tool_speed", ctypes.c_float),
        ("steps_to_grip", ctypes.c_int),
        ("steps", ctypes.c_int),
    ]


class CFruitHarvestCameraView(ctypes.Structure):
    _fields_ = [
        ("target_fruit", ctypes.c_float),
        ("other_fruit", ctypes.c_float),
        ("leaves", ctypes.c_float),
        ("near_leaves", ctypes.c_float),
        ("wood", ctypes.c_float),
    ]


def _check_error(result, func, args):
    """Automatic error checking for all robotics functions"""
    check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)
    return result


_T = ctypes.POINTER(UFruitHarvestTask)
_F = ctypes.c_float
_U = ctypes.c_uint
_I = ctypes.c_int
_U64 = ctypes.c_ulonglong
_FP = ctypes.POINTER(ctypes.c_float)
_IP = ctypes.POINTER(ctypes.c_int)
_BP = ctypes.POINTER(ctypes.c_ubyte)
_STR = ctypes.c_char_p
_PARAMS = ctypes.POINTER(CFruitHarvestTaskParameters)

# name: (argtypes, restype)
_PROTOTYPES = {
    "getDefaultFruitHarvestTaskParameters": ([_PARAMS], None),
    "fruitHarvestTaskTreeHasReachableFruit": ([_I, _PARAMS], _I),
    "createFruitHarvestTask": ([_IP, _U, _U, _U, _U, _PARAMS], _T),
    "fruitHarvestTaskGetCopyCount": ([_T], _U),
    "fruitHarvestTaskGetObservationSize": ([], _U),
    "fruitHarvestTaskGetActionSize": ([], _U),
    "fruitHarvestTaskGetMaxControlSteps": ([_T], _U),
    "fruitHarvestTaskGetParameters": ([_T, _PARAMS], None),
    "fruitHarvestTaskReset": ([_T, _FP], None),
    "fruitHarvestTaskStep": ([_T, _FP, _FP, _FP, _IP, _FP], None),
    "fruitHarvestTaskSetNearStartFraction": ([_T, _F], None),
    "fruitHarvestTaskSetFollowThrough": ([_T, _U], None),
    "fruitHarvestTaskGetLastEpisode": ([_T, _U, ctypes.POINTER(CFruitHarvestEpisodeRecord)], None),
    "fruitHarvestTaskGetTargetFruitPosition": ([_T, _U, _FP], None),
    "fruitHarvestTaskEnableWristCamera": ([_T, _U, _U], None),
    "fruitHarvestTaskRenderWristCameras": ([_T, _BP, _U64], None),
    "fruitHarvestTaskSaveWristCameraImage": ([_T, _U, _STR], None),
    "fruitHarvestTaskMeasureWristCameraView": ([_T, _U, ctypes.POINTER(CFruitHarvestCameraView)], None),
    "fruitHarvestTaskGetPlantLinkCount": ([_T, _U], _U),
    "fruitHarvestTaskGetPlantLinkNames": ([_T, _U, ctypes.c_char_p, _U], _U),
    "fruitHarvestTaskGetRestLinkPoses": ([_T, _U, _FP, _U], None),
    "fruitHarvestTaskGetDisplayState": ([_T, _U, _I, _FP, _U, _FP, _U], None),
    "fruitHarvestTaskAddMovieScenery": ([_T, _U, _I], None),
    "fruitHarvestTaskEnableMovieCamera": ([_T, _U, _U], None),
    "fruitHarvestTaskRenderMovieFrame": ([_T, _U, _FP, _U, _FP, _U, _FP, _FP, _BP, _U64], None),
    "fruitHarvestTaskRenderWristFrame": ([_T, _U, _FP, _U, _FP, _U, _BP, _U64], None),
    "fruitHarvestTaskEnableRadiationMovieCameras": ([_T, _U, _U, _U, _U, _U, _U, _U], None),
    "fruitHarvestTaskRenderRadiationMovieFrame": ([_T, _U, _FP, _U, _FP, _U, _FP, _FP, _STR, ctypes.c_char_p, ctypes.c_char_p, _U], None),
    "fruitHarvestTaskGetJointServoCount": ([], _U),
    "fruitHarvestTaskGetJointServoNames": ([ctypes.c_char_p, _U], _U),
    "fruitHarvestTaskGetJointServos": ([_FP, _FP, _FP, _FP, _U], None),
    "fruitHarvestTaskGetCupFace": ([_FP], None),
    "fruitHarvestTaskChooseCandidateFruit": ([ctypes.POINTER(UPlantArticulation), _PARAMS, ctypes.POINTER(_U)], ctypes.POINTER(_U)),
    "fruitHarvestTaskChooseFlexibleInternodes": ([ctypes.POINTER(UPlantArticulation), ctypes.POINTER(_U), _U, _PARAMS, ctypes.POINTER(_U)], ctypes.POINTER(_U)),
    "fruitHarvestTaskPlantArticulationParameters": ([_PARAMS, ctypes.POINTER(CUSDExportParameters)], None),
}

try:
    for _name, (_argtypes, _restype) in _PROTOTYPES.items():
        _fn = getattr(helios_lib, _name)
        _fn.argtypes = _argtypes
        _fn.restype = _restype
        _fn.errcheck = _check_error

    helios_lib.destroyFruitHarvestTask.argtypes = [_T]
    helios_lib.destroyFruitHarvestTask.restype = None
    # destroyFruitHarvestTask doesn't need errcheck as it doesn't fail

    _ROBOTICS_FUNCTIONS_AVAILABLE = True
except AttributeError:
    # Robotics functions not available in current native library
    _ROBOTICS_FUNCTIONS_AVAILABLE = False


def _require_available() -> None:
    if not _ROBOTICS_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Robotics functions not available in current Helios library. "
            "Rebuild PyHelios with the 'robotics' plug-in enabled (it brings in 'physicsengine' and 'plantarchitecture'):\n"
            "  build_scripts/build_helios\n"
            "System requirements:\n"
            "  - Platforms: Windows, Linux, macOS\n"
            "  - Network access at build time to download MuJoCo 3.16.0 (or -Dmujoco_DIR pointing at an installed copy)\n"
            "  - Cameras need the 'visualizer' plug-in; radiation movie cameras need 'radiation' and 'leafoptics'"
        )


def _require_task(task) -> None:
    _require_available()
    if not task:
        raise ValueError("FruitHarvestTask instance is None (it may have been destroyed).")


def _fptr(array: np.ndarray):
    return array.ctypes.data_as(_FP)


def _iptr(array: np.ndarray):
    return array.ctypes.data_as(_IP)


def _bptr(array: np.ndarray):
    return array.ctypes.data_as(_BP)


def _float_array(values, name: str, count: int = None) -> np.ndarray:
    array = np.ascontiguousarray(values, dtype=np.float32).reshape(-1)
    if count is not None and array.size != count:
        raise ValueError(f"{name} must have {count} values, got {array.size}")
    return array


def _require_buffer(array: np.ndarray, dtype, size: int, name: str) -> None:
    if not isinstance(array, np.ndarray) or array.dtype != dtype or not array.flags['C_CONTIGUOUS'] or array.size != size:
        raise ValueError(f"{name} must be a C-contiguous numpy array of {size} {np.dtype(dtype).name} values")


def _require_image(image: np.ndarray, name: str) -> None:
    """An image buffer the native code writes into: a C-contiguous uint8 array, since it writes image.size bytes from its start"""
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8 or not image.flags['C_CONTIGUOUS']:
        raise ValueError(f"{name} must be a C-contiguous numpy uint8 array")


# ---------------------------------------------------------------- settings

def getDefaultFruitHarvestTaskParameters() -> CFruitHarvestTaskParameters:
    _require_available()
    parameters = CFruitHarvestTaskParameters()
    helios_lib.getDefaultFruitHarvestTaskParameters(ctypes.byref(parameters))
    return parameters


def treeHasReachableFruit(tree_seed: int, parameters: CFruitHarvestTaskParameters) -> bool:
    _require_available()
    return bool(helios_lib.fruitHarvestTaskTreeHasReachableFruit(int(tree_seed), ctypes.byref(parameters)))


# ---------------------------------------------------------------- static helpers

def getJointServos():
    """(names, stiffnesses, dampings, force limits, armatures) of the harvest arm's joint servos"""
    _require_available()
    count = int(helios_lib.fruitHarvestTaskGetJointServoCount())
    needed = int(helios_lib.fruitHarvestTaskGetJointServoNames(None, 0))
    buffer = ctypes.create_string_buffer(max(needed, 1))
    helios_lib.fruitHarvestTaskGetJointServoNames(buffer, needed)
    names = [n.decode('utf-8') for n in buffer.raw[:needed].split(b'\0')[:-1]]
    values = [np.empty(count, np.float32) for _ in range(4)]
    helios_lib.fruitHarvestTaskGetJointServos(*[_fptr(v) for v in values], count)
    return names, values[0], values[1], values[2], values[3]


def getCupFace() -> Tuple[float, float, float]:
    _require_available()
    face = (ctypes.c_float * 3)()
    helios_lib.fruitHarvestTaskGetCupFace(face)
    return (face[0], face[1], face[2])


def _uint_result(ptr, count) -> List[int]:
    return list(ptr[:count.value]) if ptr and count.value > 0 else []


def chooseCandidateFruit(articulation_ptr, parameters: CFruitHarvestTaskParameters) -> List[int]:
    _require_available()
    count = ctypes.c_uint()
    return _uint_result(helios_lib.fruitHarvestTaskChooseCandidateFruit(articulation_ptr, ctypes.byref(parameters), ctypes.byref(count)), count)


def chooseFlexibleInternodes(articulation_ptr, candidates, parameters: CFruitHarvestTaskParameters) -> List[int]:
    _require_available()
    candidate_array = np.ascontiguousarray(candidates, dtype=np.uint32).reshape(-1)
    count = ctypes.c_uint()
    return _uint_result(helios_lib.fruitHarvestTaskChooseFlexibleInternodes(articulation_ptr, candidate_array.ctypes.data_as(ctypes.POINTER(ctypes.c_uint)), candidate_array.size,
                                                                            ctypes.byref(parameters), ctypes.byref(count)), count)


def plantArticulationParameters(parameters: CFruitHarvestTaskParameters) -> CUSDExportParameters:
    _require_available()
    out = CUSDExportParameters()
    helios_lib.fruitHarvestTaskPlantArticulationParameters(ctypes.byref(parameters), ctypes.byref(out))
    return out


# ---------------------------------------------------------------- task management

def createFruitHarvestTask(tree_seeds, copies_per_tree: int, thread_count: int, seed: int, parameters: CFruitHarvestTaskParameters):
    _require_available()
    seeds = np.ascontiguousarray(tree_seeds, dtype=np.int32).reshape(-1)
    return helios_lib.createFruitHarvestTask(_iptr(seeds), seeds.size, int(copies_per_tree), int(thread_count), int(seed), ctypes.byref(parameters))


def destroyFruitHarvestTask(task) -> None:
    if task and _ROBOTICS_FUNCTIONS_AVAILABLE:
        helios_lib.destroyFruitHarvestTask(task)


# ---------------------------------------------------------------- sizes and settings

def getCopyCount(task) -> int:
    _require_task(task)
    return int(helios_lib.fruitHarvestTaskGetCopyCount(task))


def getObservationSize() -> int:
    _require_available()
    return int(helios_lib.fruitHarvestTaskGetObservationSize())


def getActionSize() -> int:
    _require_available()
    return int(helios_lib.fruitHarvestTaskGetActionSize())


def getMaxControlSteps(task) -> int:
    _require_task(task)
    return int(helios_lib.fruitHarvestTaskGetMaxControlSteps(task))


def getParameters(task) -> CFruitHarvestTaskParameters:
    _require_task(task)
    parameters = CFruitHarvestTaskParameters()
    helios_lib.fruitHarvestTaskGetParameters(task, ctypes.byref(parameters))
    return parameters


# ---------------------------------------------------------------- episodes

def reset(task, observations: np.ndarray, copies: int, observation_size: int) -> None:
    _require_task(task)
    _require_buffer(observations, np.float32, copies * observation_size, "observations")
    helios_lib.fruitHarvestTaskReset(task, _fptr(observations))


def step(task, actions: np.ndarray, observations: np.ndarray, rewards: np.ndarray, outcomes: np.ndarray, terminal_observations: np.ndarray, copies: int, observation_size: int,
         action_size: int) -> None:
    _require_task(task)
    _require_buffer(actions, np.float32, copies * action_size, "actions")
    _require_buffer(observations, np.float32, copies * observation_size, "observations")
    _require_buffer(rewards, np.float32, copies, "rewards")
    _require_buffer(outcomes, np.int32, copies, "outcomes")
    _require_buffer(terminal_observations, np.float32, copies * observation_size, "terminal_observations")
    helios_lib.fruitHarvestTaskStep(task, _fptr(actions), _fptr(observations), _fptr(rewards), _iptr(outcomes), _fptr(terminal_observations))


def setNearStartFraction(task, fraction: float) -> None:
    _require_task(task)
    helios_lib.fruitHarvestTaskSetNearStartFraction(task, float(fraction))


def setFollowThrough(task, control_steps: int) -> None:
    _require_task(task)
    helios_lib.fruitHarvestTaskSetFollowThrough(task, int(control_steps))


def getLastEpisode(task, copy: int) -> CFruitHarvestEpisodeRecord:
    _require_task(task)
    record = CFruitHarvestEpisodeRecord()
    helios_lib.fruitHarvestTaskGetLastEpisode(task, int(copy), ctypes.byref(record))
    return record


def getTargetFruitPosition(task, copy: int) -> Tuple[float, float, float]:
    _require_task(task)
    position = (ctypes.c_float * 3)()
    helios_lib.fruitHarvestTaskGetTargetFruitPosition(task, int(copy), position)
    return (position[0], position[1], position[2])


# ---------------------------------------------------------------- wrist camera

def enableWristCamera(task, width: int, height: int) -> None:
    _require_task(task)
    helios_lib.fruitHarvestTaskEnableWristCamera(task, int(width), int(height))


def renderWristCameras(task, images: np.ndarray) -> None:
    _require_image(images, "images")
    _require_task(task)
    helios_lib.fruitHarvestTaskRenderWristCameras(task, _bptr(images), images.size)


def saveWristCameraImage(task, copy: int, filename: str) -> None:
    _require_task(task)
    helios_lib.fruitHarvestTaskSaveWristCameraImage(task, int(copy), str(filename).encode('utf-8'))


def measureWristCameraView(task, copy: int) -> CFruitHarvestCameraView:
    _require_task(task)
    view = CFruitHarvestCameraView()
    helios_lib.fruitHarvestTaskMeasureWristCameraView(task, int(copy), ctypes.byref(view))
    return view


# ---------------------------------------------------------------- showing simulations from outside

def getPlantLinkCount(task, copy: int) -> int:
    _require_task(task)
    return int(helios_lib.fruitHarvestTaskGetPlantLinkCount(task, int(copy)))


def getPlantLinkNames(task, copy: int) -> List[str]:
    _require_task(task)
    needed = int(helios_lib.fruitHarvestTaskGetPlantLinkNames(task, int(copy), None, 0))
    if needed == 0:
        return []
    buffer = ctypes.create_string_buffer(needed)
    helios_lib.fruitHarvestTaskGetPlantLinkNames(task, int(copy), buffer, needed)
    return [name.decode('utf-8') for name in buffer.raw[:needed].split(b'\0')[:-1]]


def getRestLinkPoses(task, copy: int, link_count: int) -> np.ndarray:
    _require_task(task)
    poses = np.empty((link_count, 7), dtype=np.float32)
    helios_lib.fruitHarvestTaskGetRestLinkPoses(task, int(copy), _fptr(poses), poses.size)
    return poses


def getDisplayState(task, copy: int, last_episode: bool, link_count: int, joint_count: int) -> Tuple[np.ndarray, np.ndarray]:
    _require_task(task)
    poses = np.empty((link_count, 7), dtype=np.float32)
    joints = np.empty(joint_count, dtype=np.float32)
    helios_lib.fruitHarvestTaskGetDisplayState(task, int(copy), 1 if last_episode else 0, _fptr(poses), poses.size, _fptr(joints), joints.size)
    return poses, joints


def addMovieScenery(task, neighbors_each_side: int, trellis: bool) -> None:
    _require_task(task)
    helios_lib.fruitHarvestTaskAddMovieScenery(task, int(neighbors_each_side), 1 if trellis else 0)


def enableMovieCamera(task, width: int, height: int) -> None:
    _require_task(task)
    helios_lib.fruitHarvestTaskEnableMovieCamera(task, int(width), int(height))


def renderMovieFrame(task, copy: int, link_poses, robot_joints, eye, look_at, image: np.ndarray) -> None:
    _require_image(image, "image")
    _require_task(task)
    poses = _float_array(link_poses, "link_poses")
    joints = _float_array(robot_joints, "robot_joints")
    eye_array = _float_array(eye, "eye", 3)
    look_array = _float_array(look_at, "look_at", 3)
    helios_lib.fruitHarvestTaskRenderMovieFrame(task, int(copy), _fptr(poses), poses.size, _fptr(joints), joints.size, _fptr(eye_array), _fptr(look_array), _bptr(image), image.size)


def renderWristFrame(task, copy: int, link_poses, robot_joints, image: np.ndarray) -> None:
    _require_image(image, "image")
    _require_task(task)
    poses = _float_array(link_poses, "link_poses")
    joints = _float_array(robot_joints, "robot_joints")
    helios_lib.fruitHarvestTaskRenderWristFrame(task, int(copy), _fptr(poses), poses.size, _fptr(joints), joints.size, _bptr(image), image.size)


def enableRadiationMovieCameras(task, width: int, height: int, wrist_width: int, wrist_height: int, antialiasing_samples: int, periodic_repeats: int, row_repeats: int) -> None:
    _require_task(task)
    helios_lib.fruitHarvestTaskEnableRadiationMovieCameras(task, int(width), int(height), int(wrist_width), int(wrist_height), int(antialiasing_samples), int(periodic_repeats),
                                                           int(row_repeats))


def renderRadiationMovieFrame(task, copy: int, link_poses, robot_joints, eye, look_at, directory: str) -> Tuple[str, str]:
    _require_task(task)
    poses = _float_array(link_poses, "link_poses")
    joints = _float_array(robot_joints, "robot_joints")
    eye_array = _float_array(eye, "eye", 3)
    look_array = _float_array(look_at, "look_at", 3)
    capacity = 4096
    movie_file = ctypes.create_string_buffer(capacity)
    wrist_file = ctypes.create_string_buffer(capacity)
    helios_lib.fruitHarvestTaskRenderRadiationMovieFrame(task, int(copy), _fptr(poses), poses.size, _fptr(joints), joints.size, _fptr(eye_array), _fptr(look_array),
                                                         str(directory).encode('utf-8'), movie_file, wrist_file, capacity)
    return movie_file.value.decode('utf-8'), wrist_file.value.decode('utf-8')
