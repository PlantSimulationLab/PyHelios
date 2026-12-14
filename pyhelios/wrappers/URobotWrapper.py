"""
Ctypes wrapper for the robots, components, control loops and parallel robot simulations of the Helios robotics plug-in.

Sets the prototypes of native/include/pyhelios_wrapper_robot.h. The high-level classes in pyhelios/Robotics.py call the
prototyped functions through `lib`. Components are passed to control loops and simulations through their base pointers
(RobotComponent*, RobotAction*), which the native ...AsComponent() and ...AsAction() functions give.
"""

import ctypes

from ..plugins import helios_lib
from ..exceptions import check_helios_error
from .UContextWrapper import UContext
from .UPhysicsEngineWrapper import UPhysicsEngine, UContactSensor
from .URoboticsWrapper import CVacuumCupParameters

lib = helios_lib


def _opaque(name):
    return type(name, (ctypes.Structure,), {"__doc__": f"Opaque structure for the {name[1:]} C++ class"})


URobot = _opaque("URobot")
URobotComponent = _opaque("URobotComponent")
URobotAction = _opaque("URobotAction")
UVacuumCup = _opaque("UVacuumCup")
UVacuumCupGripAction = _opaque("UVacuumCupGripAction")
UParallelGripper = _opaque("UParallelGripper")
UParallelGripperAction = _opaque("UParallelGripperAction")
UToolVelocityAction = _opaque("UToolVelocityAction")
UProtectiveStop = _opaque("UProtectiveStop")
UJointPositionAction = _opaque("UJointPositionAction")
UJointVelocityAction = _opaque("UJointVelocityAction")
UBaseVelocityAction = _opaque("UBaseVelocityAction")
UControlLoop = _opaque("UControlLoop")
UParallelRobotSimulations = _opaque("UParallelRobotSimulations")
URobotCamera = _opaque("URobotCamera")


class CParallelGripperParameters(ctypes.Structure):
    _fields_ = [
        ("capture_radius", ctypes.c_float),
        ("open_position", ctypes.c_float),
        ("stiffness", ctypes.c_float),
        ("damping", ctypes.c_float),
        ("ramp_seconds", ctypes.c_float),
        ("slip_force", ctypes.c_float),
        ("slip_moment", ctypes.c_float),
    ]


class CRobotCameraParameters(ctypes.Structure):
    _fields_ = [
        ("field_of_view", ctypes.c_float),
        ("antialiasing_samples", ctypes.c_int),
        ("background", ctypes.c_float * 3),
        ("light_direction", ctypes.c_float * 3),
        ("shadows", ctypes.c_int),
    ]


def _check_error(result, func, args):
    """Automatic error checking for all robot functions"""
    check_helios_error(helios_lib.getLastErrorCode, helios_lib.getLastErrorMessage, helios_lib.clearError)
    return result


P = ctypes.POINTER
_E = P(UPhysicsEngine)
_CS = P(UContactSensor)
_R = P(URobot)
_RC = P(URobotComponent)
_RA = P(URobotAction)
_VC = P(UVacuumCup)
_VG = P(UVacuumCupGripAction)
_PG = P(UParallelGripper)
_PGA = P(UParallelGripperAction)
_TV = P(UToolVelocityAction)
_PS = P(UProtectiveStop)
_JP = P(UJointPositionAction)
_JV = P(UJointVelocityAction)
_BV = P(UBaseVelocityAction)
_L = P(UControlLoop)
_S = P(UParallelRobotSimulations)
_CAM = P(URobotCamera)
_F = ctypes.c_float
_U = ctypes.c_uint
_I = ctypes.c_int
_U64 = ctypes.c_ulonglong
_FP = P(ctypes.c_float)
_IP = P(ctypes.c_int)
_UP = P(ctypes.c_uint)
_BP = P(ctypes.c_ubyte)
_STR = ctypes.c_char_p
_BUF = ctypes.c_char_p
_STRS = P(ctypes.c_char_p)

_PROTOTYPES = {
    # Robot
    "createRobot": ([_E, _STR, _STR, _FP, _F], _R),
    "robotAddJointServo": ([_R, _STR, _F, _F, _F, _F], None),
    "robotSetTool": ([_R, _STR, _FP, _FP], None),
    "robotInitialize": ([_R], None),
    "robotPrepareInstances": ([_R], None),
    "robotSetHomePose": ([_R, _FP, _U], None),
    "robotResetInstance": ([_R, _U], None),
    "robotGetJointCount": ([_R], _U),
    "robotGetJointNames": ([_R, _BUF, _U], _U),
    "robotGetJointRange": ([_R, _STR, _FP], None),
    "robotGetName": ([_R, _BUF, _U], _U),
    "robotGetBasePosition": ([_R, _FP], None),
    "robotGetBaseYaw": ([_R], _F),
    "robotSetJointTargets": ([_R, _FP, _U, _U], None),
    "robotSetJointTarget": ([_R, _STR, _F, _U], None),
    "robotSetJointPositions": ([_R, _FP, _U, _U], None),
    "robotGetJointPositions": ([_R, _U, _FP, _U], None),
    "robotGetToolPosition": ([_R, _U, _FP], None),
    "robotGetToolAxis": ([_R, _U, _FP], None),
    "robotGetToolForce": ([_R, _U, _FP], None),
    "robotSolveInverseKinematics": ([_R, _FP, _FP, _STRS, _U, _U, _FP, _U, _FP, _FP], _I),
    # components
    "robotComponentPrepareInstances": ([_RC], None),
    "robotComponentResetInstance": ([_RC, _U], None),
    "robotActionGetActionSize": ([_RA], _U),
    "getDefaultRobotVacuumCupParameters": ([P(CVacuumCupParameters)], None),
    "createVacuumCup": ([_R, _STR, _FP, _FP, P(CVacuumCupParameters)], _VC),
    "vacuumCupSetTarget": ([_VC, _U, _U, _U], None),
    "vacuumCupGrip": ([_VC, _U], _I),
    "vacuumCupRelease": ([_VC, _U], None),
    "vacuumCupIsGripped": ([_VC, _U], _I),
    "vacuumCupIsSealBroken": ([_VC, _U], _I),
    "vacuumCupIsSealOverloaded": ([_VC, _U], _I),
    "vacuumCupGetSealLoad": ([_VC, _U], _F),
    "vacuumCupGetPullForce": ([_VC, _U], _F),
    "vacuumCupGetSealGap": ([_VC, _U], _F),
    "vacuumCupGetSeatDistance": ([_VC, _U], _F),
    "vacuumCupGetForceOnTarget": ([_VC, _U, _FP], None),
    "vacuumCupGetFacePosition": ([_VC, _U, _FP], None),
    "vacuumCupGetAxis": ([_VC, _U, _FP], None),
    "vacuumCupGetTargetPosition": ([_VC, _U, _FP], None),
    "vacuumCupGetOffAxis": ([_VC, _U, _FP], None),
    "createVacuumCupGripAction": ([_VC, _I], _VG),
    "getDefaultParallelGripperParameters": ([P(CParallelGripperParameters)], None),
    "createParallelGripper": ([_R, _STR, _FP, _FP, _STRS, _U, P(CParallelGripperParameters)], _PG),
    "parallelGripperSetTarget": ([_PG, _U, _U, _U], None),
    "parallelGripperGrasp": ([_PG, _U], _I),
    "parallelGripperRelease": ([_PG, _U], None),
    "parallelGripperIsHolding": ([_PG, _U], _I),
    "parallelGripperHasSlipped": ([_PG, _U], _I),
    "parallelGripperGetGripLoad": ([_PG, _U], _F),
    "parallelGripperGetPullForce": ([_PG, _U], _F),
    "parallelGripperGetTargetDistance": ([_PG, _U], _F),
    "parallelGripperGetTargetRadius": ([_PG, _U], _F),
    "parallelGripperGetFingerTarget": ([_PG, _U], _F),
    "parallelGripperGetForceOnTarget": ([_PG, _U, _FP], None),
    "parallelGripperGetGraspPosition": ([_PG, _U, _FP], None),
    "parallelGripperGetAxis": ([_PG, _U, _FP], None),
    "parallelGripperGetTargetPosition": ([_PG, _U, _FP], None),
    "createParallelGripperAction": ([_PG, _I], _PGA),
    "createToolVelocityAction": ([_R, _F, _F], _TV),
    "toolVelocityActionSetLockedJoints": ([_TV, _STRS, _U], None),
    "toolVelocityActionSetToolAxis": ([_TV, _FP], None),
    "toolVelocityActionSetToolAxisAwayFromPivot": ([_TV, _FP, _STR, _F], None),
    "toolVelocityActionApply": ([_TV, _FP, _F, _U], None),
    "toolVelocityActionGetTarget": ([_TV, _U, _FP], None),
    "createProtectiveStop": ([_CS, _F, _STRS, _U], _PS),
    "protectiveStopGetPeakForce": ([_PS, _U], _F),
    "protectiveStopUpdate": ([_PS, _U], _F),
    "protectiveStopMeasureForce": ([_PS, _U], _F),
    "protectiveStopIsStopped": ([_PS, _U], _I),
    "protectiveStopGetForceLimit": ([_PS], _F),
    "createJointPositionAction": ([_R, _STRS, _U, _FP], _JP),
    "createJointVelocityAction": ([_R, _STRS, _U, _FP, _FP], _JV),
    "createBaseVelocityAction": ([_R, _STR, _STR, _STR, _F, _F, _F, _F, _F], _BV),
    "baseVelocityActionGetTargets": ([_BV, _U, _FP], None),
    "jointVelocityActionGetTargets": ([_JV, _U, _FP, _U], None),
    # control loop
    "createControlLoop": ([_E, _U], _L),
    "controlLoopAddComponent": ([_L, _RC], None),
    "controlLoopGetPhysicsStepsPerControl": ([_L], _U),
    "controlLoopGetControlPeriod": ([_L], _F),
    "controlLoopPrepareInstances": ([_L], None),
    "controlLoopResetInstance": ([_L, _U], None),
    "controlLoopStep": ([_L, _U, _UP, _IP], None),
    # parallel simulations
    "createParallelRobotSimulations": ([_U], _S),
    "parallelRobotSimulationsAddVariant": ([_S, _E, _L, P(_RA), _U], _U),
    "parallelRobotSimulationsGetCopyCount": ([_S], _U),
    "parallelRobotSimulationsGetVariantCount": ([_S], _U),
    "parallelRobotSimulationsGetActionSize": ([_S], _U),
    "parallelRobotSimulationsGetThreadCount": ([_S], _U),
    "parallelRobotSimulationsGetCopies": ([_S, _UP, _UP, _U], None),
    "parallelRobotSimulationsStep": ([_S, _FP, _UP, _IP], None),
    "parallelRobotSimulationsResetCopy": ([_S, _U], None),
    "parallelRobotSimulationsReset": ([_S, _UP, _U], None),
    # every copy at once
    "robotGetJointPositionsAll": ([_S, P(_R), _FP, _U], None),
    "robotGetToolPositionAll": ([_S, P(_R), _FP], None),
    "robotGetToolAxisAll": ([_S, P(_R), _FP], None),
    "robotGetToolForceAll": ([_S, P(_R), _FP], None),
    "robotSetJointPositionsFor": ([_S, P(_R), _UP, _U, _FP, _U], None),
    "parallelGripperIsHoldingAll": ([_S, P(_PG), _IP], None),
    "parallelGripperHasSlippedAll": ([_S, P(_PG), _IP], None),
    "parallelGripperGetGripLoadAll": ([_S, P(_PG), _FP], None),
    "parallelGripperGetPullForceAll": ([_S, P(_PG), _FP], None),
    "parallelGripperGetTargetDistanceAll": ([_S, P(_PG), _FP], None),
    "parallelGripperGetGraspPositionAll": ([_S, P(_PG), _FP], None),
    "parallelGripperGetAxisAll": ([_S, P(_PG), _FP], None),
    "parallelGripperSetTargetFor": ([_S, P(_PG), _UP, _U, _UP, _UP], None),
    "vacuumCupIsGrippedAll": ([_S, P(_VC), _IP], None),
    "vacuumCupIsSealBrokenAll": ([_S, P(_VC), _IP], None),
    "vacuumCupGetSealLoadAll": ([_S, P(_VC), _FP], None),
    "vacuumCupGetPullForceAll": ([_S, P(_VC), _FP], None),
    "vacuumCupGetSealGapAll": ([_S, P(_VC), _FP], None),
    "vacuumCupGetFacePositionAll": ([_S, P(_VC), _FP], None),
    "vacuumCupGetAxisAll": ([_S, P(_VC), _FP], None),
    "vacuumCupGetOffAxisAll": ([_S, P(_VC), _FP], None),
    "vacuumCupSetTargetFor": ([_S, P(_VC), _UP, _U, _UP, _UP], None),
    "contactSensorGetTotalForceAll": ([_S, P(_CS), _STRS, _U, _FP], None),
    "contactSensorSetTargetLinkFor": ([_S, P(_CS), _UP, _U, _UP, _UP], None),
    "protectiveStopGetPeakForceAll": ([_S, P(_PS), _FP], None),
    "protectiveStopIsStoppedAll": ([_S, P(_PS), _IP], None),
    "toolVelocityActionGetTargetAll": ([_S, P(_TV), _FP], None),
    "physicsEngineGetLinkPositionAll": ([_S, _UP, _UP, _FP], None),
    "physicsEngineIsLinkDetachedAll": ([_S, _UP, _UP, _IP], None),
    "physicsEngineGetBrokenLinkCountAll": ([_S, _UP], None),
    "physicsEngineGetDetachableLinkLoadAll": ([_S, _UP, _UP, _FP], None),
    "physicsEngineSetDetachForceFor": ([_S, _UP, _U, _UP, _UP, _FP], None),
}

# Upcasts never fail and set no error, so they get no errcheck
_UPCASTS = {
    "robotActionAsComponent": (_RA, _RC),
    "vacuumCupAsComponent": (_VC, _RC),
    "protectiveStopAsComponent": (_PS, _RC),
    "vacuumCupGripActionAsAction": (_VG, _RA),
    "parallelGripperAsComponent": (_PG, _RC),
    "parallelGripperActionAsAction": (_PGA, _RA),
    "toolVelocityActionAsAction": (_TV, _RA),
    "jointPositionActionAsAction": (_JP, _RA),
    "jointVelocityActionAsAction": (_JV, _RA),
    "baseVelocityActionAsAction": (_BV, _RA),
}

_DESTRUCTORS = {
    "destroyRobot": _R,
    "destroyVacuumCup": _VC,
    "destroyVacuumCupGripAction": _VG,
    "destroyParallelGripper": _PG,
    "destroyParallelGripperAction": _PGA,
    "destroyToolVelocityAction": _TV,
    "destroyProtectiveStop": _PS,
    "destroyJointPositionAction": _JP,
    "destroyJointVelocityAction": _JV,
    "destroyBaseVelocityAction": _BV,
    "destroyControlLoop": _L,
    "destroyParallelRobotSimulations": _S,
}

_CAMERA_PROTOTYPES = {
    "getDefaultRobotCameraParameters": ([P(CRobotCameraParameters)], None),
    "createRobotCamera": ([_E, P(UContext), _U, _U, P(CRobotCameraParameters)], _CAM),
    "robotCameraSetPose": ([_CAM, _FP, _FP], None),
    "robotCameraMountOnBody": ([_CAM, _STR, _FP, _FP], None),
    "robotCameraSetFieldOfView": ([_CAM, _F], None),
    "robotCameraGetPose": ([_CAM, _U, _FP, _FP], None),
    "robotCameraPrepare": ([_CAM, _U], None),
    "robotCameraDraw": ([_CAM], None),
    "robotCameraRender": ([_CAM, _U], None),
    "robotCameraGetWidth": ([_CAM], _U),
    "robotCameraGetHeight": ([_CAM], _U),
    "robotCameraGetColorImage": ([_CAM, _BP, _U64], None),
    "robotCameraGetDepthImage": ([_CAM, _FP, _U64], None),
    "robotCameraGetPrimitiveImage": ([_CAM, _UP, _U64], None),
    "robotCameraGetObjectImage": ([_CAM, _UP, _U64], None),
    "robotCameraSaveImage": ([_CAM, _STR, _STR], None),
    "robotCameraRenderAll": ([_S, P(_CAM), _BP, _U64], None),
}


def _set_prototypes() -> bool:
    try:
        for name, (argtypes, restype) in _PROTOTYPES.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = argtypes
            fn.restype = restype
            fn.errcheck = _check_error
        for name, (argtype, restype) in _UPCASTS.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = [argtype]
            fn.restype = restype
        for name, argtype in _DESTRUCTORS.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = [argtype]
            fn.restype = None
        return True
    except AttributeError:
        return False


#: Compiled only when the plantarchitecture plug-in is in the build
_PLANT_PROTOTYPES = {
    "nearestPlantOrganFindLiveAll": ([_S, P(ctypes.c_void_p), _UP, _FP, _UP, _FP, _FP], None),
}


def _set_plant_prototypes() -> bool:
    try:
        for name, (argtypes, restype) in _PLANT_PROTOTYPES.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = argtypes
            fn.restype = restype
            fn.errcheck = _check_error
        return True
    except AttributeError:
        return False


def _set_camera_prototypes() -> bool:
    try:
        for name, (argtypes, restype) in _CAMERA_PROTOTYPES.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = argtypes
            fn.restype = restype
            fn.errcheck = _check_error
        helios_lib.destroyRobotCamera.argtypes = [_CAM]
        helios_lib.destroyRobotCamera.restype = None
        return True
    except AttributeError:
        return False


_ROBOT_FUNCTIONS_AVAILABLE = _set_prototypes()


#: Added in helios-core v1.3.101; prototyped separately so a library without them keeps the rest of the plug-in
_APPLY_FORCES_PROTOTYPES = {
    "vacuumCupApplyForces": ([_VC, _F, _U], None),
    "parallelGripperApplyForces": ([_PG, _F, _U], None),
}


def _set_apply_forces_prototypes() -> bool:
    try:
        for name, (argtypes, restype) in _APPLY_FORCES_PROTOTYPES.items():
            fn = getattr(helios_lib, name)
            fn.argtypes = argtypes
            fn.restype = restype
            fn.errcheck = _check_error
        return True
    except AttributeError:
        return False


_APPLY_FORCES_FUNCTIONS_AVAILABLE = _ROBOT_FUNCTIONS_AVAILABLE and _set_apply_forces_prototypes()
# RobotCamera is compiled only when the visualizer plug-in is in the build, and plant queries only with plantarchitecture
_ROBOT_CAMERA_FUNCTIONS_AVAILABLE = _ROBOT_FUNCTIONS_AVAILABLE and _set_camera_prototypes()
_ROBOT_PLANT_FUNCTIONS_AVAILABLE = _ROBOT_FUNCTIONS_AVAILABLE and _set_plant_prototypes()


def require_available() -> None:
    if not _ROBOT_FUNCTIONS_AVAILABLE:
        raise NotImplementedError(
            "Robotics functions not available in current Helios library. "
            "Rebuild PyHelios with the 'robotics' plug-in enabled:\n"
            "  build_scripts/build_helios\n"
            "System requirements:\n"
            "  - Platforms: Windows, Linux, macOS\n"
            "  - Network access at build time to download MuJoCo 3.16.0 for the physics engine it builds on")


def require_apply_forces() -> None:
    require_available()
    if not _APPLY_FORCES_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("VacuumCup.applyForces() and ParallelGripper.applyForces() require helios-core v1.3.101 or newer. "
                                  "Rebuild PyHelios with: build_scripts/build_helios --clean")


def require_camera() -> None:
    require_available()
    if not _ROBOT_CAMERA_FUNCTIONS_AVAILABLE:
        raise NotImplementedError("RobotCamera needs the 'visualizer' plug-in in the same build. Rebuild PyHelios with: build_scripts/build_helios")


def pointer_array(pointer_type, handles):
    """A ctypes array of native pointers, for the per-variant and per-action arguments"""
    return (pointer_type * max(len(handles), 1))(*handles)
