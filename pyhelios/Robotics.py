"""
High-level interface to the robots and components of the Helios robotics plug-in.

A Robot is a model (URDF or MJCF) loaded into a PhysicsEngine, with servos on its joints and a tool. Components act on it every
physics step in native code: actions turn each control step's numbers into motion (ToolVelocityAction, JointPositionAction,
JointVelocityAction, VacuumCupGripAction, ParallelGripperAction), and other components hold, sense or stop (VacuumCup, ParallelGripper,
ProtectiveStop). A ControlLoop runs
a scene's components through a control step; ParallelRobotSimulations steps every instance (copy) of several scenes (variants)
together, on worker threads, from one array of actions.

Methods ending in All read or set every copy of a ParallelRobotSimulations in one call, from one component per variant, so a Python
task needs a few native calls per control step whatever the number of copies.

The native objects hold raw pointers to what they were built from (a component to its robot, a control loop to its components,
simulations to their engines, control loops and actions). Each Python object keeps references to those, so they stay alive as long
as anything built on them.
"""

import ctypes
import math
import numbers
import threading
from dataclasses import dataclass, field, fields
from typing import List, Optional, Sequence, Tuple

import numpy as np

from .plugins.registry import get_plugin_registry
from .wrappers import URobotWrapper as rw
from .wrappers import UPhysicsEngineWrapper as pe
from .wrappers.DataTypes import vec2, vec3, RGBcolor
from .Context import Context, check_context_alive
from .exceptions import HeliosError
from .PhysicsEngine import PhysicsEngine, ContactSensor, NearestPlantOrgan
from .FruitHarvestTask import VacuumCupParameters, _check_number


class RoboticsError(HeliosError):
    """Raised when a robotics operation fails."""
    pass


def _require_plugin() -> None:
    if not get_plugin_registry().is_plugin_available('robotics'):
        raise RoboticsError(
            "This requires the 'robotics' plug-in, which is not available.\n\n"
            "The robotics plug-in simulates robot arms, end effectors and parallel robot simulations on the physics engine.\n\n"
            "To enable it, build PyHelios with all plug-ins:\n"
            "   build_scripts/build_helios\n\n"
            "System requirements:\n"
            "  - Platforms: Windows, Linux, macOS\n"
            "  - Network access at build time to download MuJoCo 3.16.0")
    rw.require_available()


def _index(value, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral) or not 0 <= value <= 2 ** 32 - 1:
        raise ValueError(f"{name} must be an integer from 0 to 2^32 - 1, got {value!r}")
    return int(value)


def _number(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ValueError(f"{name} must be a number, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}")
    return float(value)


def _positive_dt(value) -> float:
    dt = _number(value, "dt")
    if dt <= 0:
        raise ValueError(f"dt must be positive, got {dt}")
    return dt


def _vec3_arg(value, name: str):
    if not isinstance(value, vec3):
        raise ValueError(f"{name} must be a vec3, got {type(value).__name__}")
    return (ctypes.c_float * 3)(value.x, value.y, value.z)


def _vec3_out():
    return (ctypes.c_float * 3)()


def _to_vec3(buffer) -> vec3:
    return vec3(buffer[0], buffer[1], buffer[2])


def _names(values: Sequence[str], name: str):
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of strings, not a single string")
    values = list(values)
    for v in values:
        if not isinstance(v, str):
            raise ValueError(f"{name} must hold strings, got {type(v).__name__}")
    return pe.string_array(values)


def _dependencies_of(obj) -> list:
    deps = getattr(obj, "_dependencies", None)
    if deps is not None:
        return deps
    if isinstance(obj, ContactSensor):
        return [obj.engine]
    return []


def _require_alive(obj, owner: str, method_name: str) -> None:
    """Raise if obj, or anything it was built on, has been destroyed: the native object would use freed memory"""
    if obj.getNativePtr() is None:
        what = "it" if obj.__class__.__name__ == owner else f"the {obj.__class__.__name__} it was built on"
        raise RoboticsError(f"{owner}.{method_name}: {what} has been destroyed.")
    for dependency in _dependencies_of(obj):
        _require_alive(dependency, owner, method_name)


class _NativeObject:
    """A native robotics object: checks it and what it was built on are alive, translates native errors, and frees it once"""

    _destructor = None
    _kind = "object"

    def __init__(self, engine: Optional[PhysicsEngine], *dependencies):
        self._ptr = None
        self._engine = engine
        self._dependencies = [d for d in (engine,) + dependencies if d is not None]

    def _set(self, ptr):
        if not ptr:
            raise RoboticsError(f"Failed to create {self._kind}: the native library returned nothing.")
        self._ptr = ptr

    def _call(self, method_name: str, fn, *args):
        _require_alive(self, self._kind, method_name)
        if self._engine is not None:
            check_context_alive(self._engine.context, self._kind)
        try:
            return fn(self._ptr, *args)
        except (NotImplementedError, ValueError):
            raise
        except Exception as e:
            raise RoboticsError(f"{self._kind}.{method_name} failed: {e}") from e

    def getNativePtr(self):
        return self._ptr

    def destroy(self) -> None:
        if self._ptr is not None:
            getattr(rw.lib, self._destructor)(self._ptr)
            self._ptr = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.destroy()

    def __del__(self):
        if getattr(self, "_ptr", None) is not None:
            try:
                self.destroy()
            except Exception:
                pass


def _create(kind: str, fn, *args):
    try:
        return fn(*args)
    except (NotImplementedError, ValueError):
        raise
    except Exception as e:
        raise RoboticsError(f"{kind}() failed: {e}") from e


class Robot(_NativeObject):
    """
    A robot model loaded into a physics engine.

    Create it before PhysicsEngine.initialize() and add its servos and tool then; call initialize() after the engine is initialized,
    and prepareInstances() after every instance has been created.
    """

    _destructor = "destroyRobot"
    _kind = "Robot"

    def __init__(self, engine: PhysicsEngine, model_file: str, name: str, position: vec3 = None, yaw_degrees: float = 0.0):
        if not isinstance(engine, PhysicsEngine):
            raise ValueError(f"engine must be a PhysicsEngine, got {type(engine).__name__}")
        super().__init__(engine)
        _require_plugin()
        position = position if position is not None else vec3(0, 0, 0)
        self._set(engine._call("Robot()", lambda e: rw.lib.createRobot(ctypes.cast(e, ctypes.POINTER(rw.UPhysicsEngine)), pe.encode(model_file), pe.encode(name),
                                                                       _vec3_arg(position, "position"), _number(yaw_degrees, "yaw_degrees"))))
        self.engine = engine

    def addJointServo(self, joint_name: str, stiffness: float, damping: float, force_limit: float = 0.0, armature: float = 0.0) -> None:
        self._call("addJointServo()", rw.lib.robotAddJointServo, pe.encode(joint_name), _number(stiffness, "stiffness"), _number(damping, "damping"), _number(force_limit, "force_limit"),
                   _number(armature, "armature"))

    def setTool(self, body_name: str, point: vec3, axis: vec3) -> None:
        """The tool: a point and axis in the frame of a body of the model"""
        self._call("setTool()", rw.lib.robotSetTool, pe.encode(body_name), _vec3_arg(point, "point"), _vec3_arg(axis, "axis"))

    def initialize(self) -> None:
        self._call("initialize()", rw.lib.robotInitialize)

    def prepareInstances(self) -> None:
        self._call("prepareInstances()", rw.lib.robotPrepareInstances)

    def setHomePose(self, positions: Sequence[float]) -> None:
        values = pe.float_array(positions, "positions")
        self._call("setHomePose()", rw.lib.robotSetHomePose, pe.fptr(values), values.size)

    def resetInstance(self, instance: int = 0) -> None:
        self._call("resetInstance()", rw.lib.robotResetInstance, _index(instance, "instance"))

    def getJointNames(self) -> List[str]:
        return self._call("getJointNames()", lambda p: pe.read_strings(rw.lib.robotGetJointNames, p))

    def getJointCount(self) -> int:
        return self._call("getJointCount()", rw.lib.robotGetJointCount)

    def getJointRange(self, joint_name: str) -> vec2:
        out = (ctypes.c_float * 2)()
        self._call("getJointRange()", rw.lib.robotGetJointRange, pe.encode(joint_name), out)
        return vec2(out[0], out[1])

    def getName(self) -> str:
        return self._call("getName()", lambda p: pe.read_string(rw.lib.robotGetName, p))

    def getBasePosition(self) -> vec3:
        out = _vec3_out()
        self._call("getBasePosition()", rw.lib.robotGetBasePosition, out)
        return _to_vec3(out)

    def getBaseYaw(self) -> float:
        return self._call("getBaseYaw()", rw.lib.robotGetBaseYaw)

    def setJointTargets(self, targets: Sequence[float], instance: int = 0) -> None:
        values = pe.float_array(targets, "targets")
        self._call("setJointTargets()", rw.lib.robotSetJointTargets, pe.fptr(values), values.size, _index(instance, "instance"))

    def setJointTarget(self, joint_name: str, target: float, instance: int = 0) -> None:
        self._call("setJointTarget()", rw.lib.robotSetJointTarget, pe.encode(joint_name), _number(target, "target"), _index(instance, "instance"))

    def setJointPositions(self, positions: Sequence[float], instance: int = 0) -> None:
        values = pe.float_array(positions, "positions")
        self._call("setJointPositions()", rw.lib.robotSetJointPositions, pe.fptr(values), values.size, _index(instance, "instance"))

    def getJointPositions(self, instance: int = 0) -> np.ndarray:
        """Joint positions: meters for sliding joints, degrees for hinges"""
        out = np.empty(self.getJointCount(), np.float32)
        self._call("getJointPositions()", rw.lib.robotGetJointPositions, _index(instance, "instance"), pe.fptr(out), out.size)
        return out

    def getToolPosition(self, instance: int = 0) -> vec3:
        out = _vec3_out()
        self._call("getToolPosition()", rw.lib.robotGetToolPosition, _index(instance, "instance"), out)
        return _to_vec3(out)

    def getToolAxis(self, instance: int = 0) -> vec3:
        out = _vec3_out()
        self._call("getToolAxis()", rw.lib.robotGetToolAxis, _index(instance, "instance"), out)
        return _to_vec3(out)

    def getToolForce(self, instance: int = 0) -> vec3:
        out = _vec3_out()
        self._call("getToolForce()", rw.lib.robotGetToolForce, _index(instance, "instance"), out)
        return _to_vec3(out)

    def solveInverseKinematics(self, target_position: vec3, target_axis: vec3, locked_joints: Sequence[str] = (), instance: int = 0) -> Tuple[bool, np.ndarray, float, float]:
        """
        Joint positions that put the tool at a position pointing along an axis, without moving the simulation.

        Returns:
            (converged, joint positions, position error in meters, axis error in degrees)
        """
        names, count = _names(locked_joints, "locked_joints")
        joints = np.empty(self.getJointCount(), np.float32)
        position_error = ctypes.c_float()
        axis_error = ctypes.c_float()
        converged = self._call("solveInverseKinematics()", rw.lib.robotSolveInverseKinematics, _vec3_arg(target_position, "target_position"), _vec3_arg(target_axis, "target_axis"), names, count,
                               _index(instance, "instance"), pe.fptr(joints), joints.size, ctypes.byref(position_error), ctypes.byref(axis_error))
        return bool(converged), joints, position_error.value, axis_error.value

    @staticmethod
    def getJointPositionsAll(simulations: "ParallelRobotSimulations", robots: Sequence["Robot"]) -> np.ndarray:
        """Joint positions of every copy: shape (copies, joints)"""
        ptrs = simulations._per_variant(robots, Robot, rw._R)
        joints = robots[0].getJointCount()
        out = np.empty((simulations.getCopyCount(), joints), np.float32)
        simulations._call("getJointPositionsAll()", rw.lib.robotGetJointPositionsAll, ptrs, pe.fptr(out), joints)
        return out

    @staticmethod
    def getToolPositionAll(simulations: "ParallelRobotSimulations", robots: Sequence["Robot"]) -> np.ndarray:
        return simulations._gather3("getToolPositionAll()", rw.lib.robotGetToolPositionAll, robots, Robot, rw._R)

    @staticmethod
    def getToolAxisAll(simulations: "ParallelRobotSimulations", robots: Sequence["Robot"]) -> np.ndarray:
        return simulations._gather3("getToolAxisAll()", rw.lib.robotGetToolAxisAll, robots, Robot, rw._R)

    @staticmethod
    def getToolForceAll(simulations: "ParallelRobotSimulations", robots: Sequence["Robot"]) -> np.ndarray:
        return simulations._gather3("getToolForceAll()", rw.lib.robotGetToolForceAll, robots, Robot, rw._R)

    @staticmethod
    def setJointPositionsFor(simulations: "ParallelRobotSimulations", robots: Sequence["Robot"], copies: Sequence[int], positions) -> None:
        """Set the joint positions of the listed copies: positions has one row per listed copy"""
        ptrs = simulations._per_variant(robots, Robot, rw._R)
        copy_array = pe.uint_array(list(copies), "copies")
        values = np.ascontiguousarray(positions, dtype=np.float32).reshape(copy_array.size, -1) if copy_array.size else np.zeros((0, 0), np.float32)
        simulations._call("setJointPositionsFor()", rw.lib.robotSetJointPositionsFor, ptrs, pe.uptr(copy_array), copy_array.size, pe.fptr(values), values.shape[1] if copy_array.size else 0)


class _Component(_NativeObject):
    """A component a ControlLoop runs every physics step"""

    _as_component = None

    def _component_ptr(self):
        return getattr(rw.lib, self._as_component)(self._ptr)

    def prepareInstances(self) -> None:
        self._call("prepareInstances()", lambda p: rw.lib.robotComponentPrepareInstances(self._component_ptr()))

    def resetInstance(self, instance: int = 0) -> None:
        self._call("resetInstance()", lambda p: rw.lib.robotComponentResetInstance(self._component_ptr(), _index(instance, "instance")))


class _Action(_NativeObject):
    """A component that turns numbers of each copy's row of the action array into motion"""

    _as_action = None

    def _action_ptr(self):
        return getattr(rw.lib, self._as_action)(self._ptr)

    def _component_ptr(self):
        return rw.lib.robotActionAsComponent(self._action_ptr())

    def getActionSize(self) -> int:
        return self._call("getActionSize()", lambda p: rw.lib.robotActionGetActionSize(self._action_ptr()))

    def prepareInstances(self) -> None:
        self._call("prepareInstances()", lambda p: rw.lib.robotComponentPrepareInstances(self._component_ptr()))

    def resetInstance(self, instance: int = 0) -> None:
        self._call("resetInstance()", lambda p: rw.lib.robotComponentResetInstance(self._component_ptr(), _index(instance, "instance")))


def _cup_parameters(parameters: Optional[VacuumCupParameters]):
    parameters = parameters if parameters is not None else VacuumCupParameters()
    if not isinstance(parameters, VacuumCupParameters):
        raise ValueError(f"parameters must be a VacuumCupParameters, got {type(parameters).__name__}")
    parameters.validate()
    return parameters._to_c()


class VacuumCup(_Component):
    """
    A vacuum cup on a body of a robot. It seals on its target link when its lip is close enough all round, then holds it with a stiff
    spring until the pull, shear or peel breaks the seal.
    """

    _destructor = "destroyVacuumCup"
    _as_component = "vacuumCupAsComponent"
    _kind = "VacuumCup"

    def __init__(self, robot: Robot, body_name: str, face_center: vec3, face_normal: vec3, parameters: Optional[VacuumCupParameters] = None):
        if not isinstance(robot, Robot):
            raise ValueError(f"robot must be a Robot, got {type(robot).__name__}")
        super().__init__(robot.engine, robot)
        c = _cup_parameters(parameters)
        self._set(robot._call("VacuumCup()", lambda r: rw.lib.createVacuumCup(r, pe.encode(body_name), _vec3_arg(face_center, "face_center"), _vec3_arg(face_normal, "face_normal"), ctypes.byref(c))))
        self.robot = robot

    def setTarget(self, articulationID: int, link_index: int, instance: int = 0) -> None:
        self._call("setTarget()", rw.lib.vacuumCupSetTarget, _index(articulationID, "articulationID"), _index(link_index, "link_index"), _index(instance, "instance"))

    def grip(self, instance: int = 0) -> bool:
        """Seal on the target if the lip is close enough all round; returns whether it holds"""
        return bool(self._call("grip()", rw.lib.vacuumCupGrip, _index(instance, "instance")))

    def release(self, instance: int = 0) -> None:
        self._call("release()", rw.lib.vacuumCupRelease, _index(instance, "instance"))

    def applyForces(self, dt: float, instance: int = 0) -> None:
        """
        Apply the grip's force and torque to the target and, in reaction, to the robot, for one physics step (helios-core v1.3.101+).

        A ControlLoop the cup was added to calls this before every physics step. When stepping the engine yourself with
        PhysicsEngine.step() instead, call it before every step, gripping or not: grip() only seals, and without this call
        the cup applies no force, so the target is not held. It also clears the forces of the last step, so skipping it
        leaves those acting. It does not break the seal: outside a ControlLoop, check isSealOverloaded() after the step and
        call release() yourself.

        Args:
            dt: Physics time step in seconds (PhysicsEngine.getTimestep() for one step), over which the grip builds up after sealing
            instance: ID of the simulation instance

        Raises:
            ValueError: If dt is not a positive finite number or instance is not a valid index
            RoboticsError: If the instance does not exist, or was created after the cup without prepareInstances()
            NotImplementedError: If the native library predates helios-core v1.3.101
        """
        dt = _positive_dt(dt)
        index = _index(instance, "instance")
        rw.require_apply_forces()
        self._call("applyForces()", rw.lib.vacuumCupApplyForces, dt, index)

    def isGripped(self, instance: int = 0) -> bool:
        return bool(self._call("isGripped()", rw.lib.vacuumCupIsGripped, _index(instance, "instance")))

    def isSealBroken(self, instance: int = 0) -> bool:
        return bool(self._call("isSealBroken()", rw.lib.vacuumCupIsSealBroken, _index(instance, "instance")))

    def isSealOverloaded(self, instance: int = 0) -> bool:
        return bool(self._call("isSealOverloaded()", rw.lib.vacuumCupIsSealOverloaded, _index(instance, "instance")))

    def getSealLoad(self, instance: int = 0) -> float:
        """The seal's load as a fraction of what breaks it"""
        return self._call("getSealLoad()", rw.lib.vacuumCupGetSealLoad, _index(instance, "instance"))

    def getPullForce(self, instance: int = 0) -> float:
        return self._call("getPullForce()", rw.lib.vacuumCupGetPullForce, _index(instance, "instance"))

    def getSealGap(self, instance: int = 0) -> float:
        return self._call("getSealGap()", rw.lib.vacuumCupGetSealGap, _index(instance, "instance"))

    def getSeatDistance(self, instance: int = 0) -> float:
        return self._call("getSeatDistance()", rw.lib.vacuumCupGetSeatDistance, _index(instance, "instance"))

    def _vec3(self, method_name, fn, instance):
        out = _vec3_out()
        self._call(method_name, fn, _index(instance, "instance"), out)
        return _to_vec3(out)

    def getForceOnTarget(self, instance: int = 0) -> vec3:
        return self._vec3("getForceOnTarget()", rw.lib.vacuumCupGetForceOnTarget, instance)

    def getFacePosition(self, instance: int = 0) -> vec3:
        return self._vec3("getFacePosition()", rw.lib.vacuumCupGetFacePosition, instance)

    def getAxis(self, instance: int = 0) -> vec3:
        return self._vec3("getAxis()", rw.lib.vacuumCupGetAxis, instance)

    def getTargetPosition(self, instance: int = 0) -> vec3:
        return self._vec3("getTargetPosition()", rw.lib.vacuumCupGetTargetPosition, instance)

    def getOffAxis(self, instance: int = 0) -> vec3:
        return self._vec3("getOffAxis()", rw.lib.vacuumCupGetOffAxis, instance)

    @staticmethod
    def isGrippedAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather_scalar("isGrippedAll()", rw.lib.vacuumCupIsGrippedAll, cups, VacuumCup, rw._VC, np.int32).astype(bool)

    @staticmethod
    def isSealBrokenAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather_scalar("isSealBrokenAll()", rw.lib.vacuumCupIsSealBrokenAll, cups, VacuumCup, rw._VC, np.int32).astype(bool)

    @staticmethod
    def getSealLoadAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather_scalar("getSealLoadAll()", rw.lib.vacuumCupGetSealLoadAll, cups, VacuumCup, rw._VC, np.float32)

    @staticmethod
    def getPullForceAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather_scalar("getPullForceAll()", rw.lib.vacuumCupGetPullForceAll, cups, VacuumCup, rw._VC, np.float32)

    @staticmethod
    def getSealGapAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather_scalar("getSealGapAll()", rw.lib.vacuumCupGetSealGapAll, cups, VacuumCup, rw._VC, np.float32)

    @staticmethod
    def getFacePositionAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather3("getFacePositionAll()", rw.lib.vacuumCupGetFacePositionAll, cups, VacuumCup, rw._VC)

    @staticmethod
    def getAxisAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather3("getAxisAll()", rw.lib.vacuumCupGetAxisAll, cups, VacuumCup, rw._VC)

    @staticmethod
    def getOffAxisAll(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"]) -> np.ndarray:
        return simulations._gather3("getOffAxisAll()", rw.lib.vacuumCupGetOffAxisAll, cups, VacuumCup, rw._VC)

    @staticmethod
    def setTargetFor(simulations: "ParallelRobotSimulations", cups: Sequence["VacuumCup"], copies: Sequence[int], articulationIDs: Sequence[int], link_indices: Sequence[int]) -> None:
        simulations._set_links("setTargetFor()", rw.lib.vacuumCupSetTargetFor, cups, VacuumCup, rw._VC, copies, articulationIDs, link_indices)


class VacuumCupGripAction(_Action):
    """One action number: a positive value seals the cup if it can; with release_unless_positive, anything else releases it"""

    _destructor = "destroyVacuumCupGripAction"
    _as_action = "vacuumCupGripActionAsAction"
    _kind = "VacuumCupGripAction"

    def __init__(self, cup: VacuumCup, release_unless_positive: bool = False):
        if not isinstance(cup, VacuumCup):
            raise ValueError(f"cup must be a VacuumCup, got {type(cup).__name__}")
        super().__init__(cup._engine, cup)
        self._set(cup._call("VacuumCupGripAction()", lambda c: rw.lib.createVacuumCupGripAction(c, int(bool(release_unless_positive)))))
        self.cup = cup


@dataclass
class ParallelGripperParameters:
    """Settings of a parallel gripper. The defaults match ParallelGripperParameters in the robotics plug-in (a Franka hand)."""
    #: The gripper grasps its target only when the target's center is within this distance in meters of the grasp point between the fingers
    capture_radius: float = 0.022
    #: Position of each finger joint when open, in meters for a slide (the Franka hand's fingers open to 0.04 m each)
    open_position: float = 0.04
    #: Stiffness in N/m of the springs that hold a grasped target where the fingers have it
    stiffness: float = 4000.0
    #: Damping in N s/m of those springs
    damping: float = 40.0
    #: Seconds over which the grip builds up after grasping, as the fingers close
    ramp_seconds: float = 0.2
    #: Load in newtons on the grip above which the target slips out of the fingers
    slip_force: float = 110.0
    #: Moment in N m about the grasp point above which the target turns out of the fingers
    slip_moment: float = 2.0

    def validate(self) -> None:
        for f in fields(self):
            _check_number("ParallelGripperParameters", f.name, getattr(self, f.name), minimum=0)
        for name in ("capture_radius", "stiffness", "slip_force", "slip_moment"):
            if not getattr(self, name) > 0:
                raise ValueError(f"ParallelGripperParameters.{name} must be positive, got {getattr(self, name)}")

    def _to_c(self) -> rw.CParallelGripperParameters:
        return rw.CParallelGripperParameters(*(float(getattr(self, f.name)) for f in fields(self)))

    @classmethod
    def _from_c(cls, c: rw.CParallelGripperParameters) -> "ParallelGripperParameters":
        return cls(**{f.name: float(getattr(c, f.name)) for f in fields(cls)})


class ParallelGripper(_Component):
    """
    A two-finger gripper on a body of a robot, such as a Franka hand. It grasps its target link (a sphere, such as a fruit) only when the
    target's center is within the capture radius of the grasp point between the fingers, closes its servo-driven fingers on it, and holds it
    where it grasped it with springs until the load passes its slip limits. This is how OrchardBench models a Franka hand's grasp.
    """

    _destructor = "destroyParallelGripper"
    _as_component = "parallelGripperAsComponent"
    _kind = "ParallelGripper"

    def __init__(self, robot: Robot, body_name: str, grasp_point: vec3, approach_axis: vec3, finger_joints: Sequence[str] = (),
                 parameters: Optional[ParallelGripperParameters] = None):
        if not isinstance(robot, Robot):
            raise ValueError(f"robot must be a Robot, got {type(robot).__name__}")
        parameters = parameters if parameters is not None else ParallelGripperParameters()
        if not isinstance(parameters, ParallelGripperParameters):
            raise ValueError(f"parameters must be a ParallelGripperParameters, got {type(parameters).__name__}")
        parameters.validate()
        super().__init__(robot.engine, robot)
        c = parameters._to_c()
        names, count = _names(finger_joints, "finger_joints")
        self._set(robot._call("ParallelGripper()", lambda r: rw.lib.createParallelGripper(r, pe.encode(body_name), _vec3_arg(grasp_point, "grasp_point"), _vec3_arg(approach_axis, "approach_axis"),
                                                                                          names, count, ctypes.byref(c))))
        self.robot = robot

    def setTarget(self, articulationID: int, link_index: int, instance: int = 0) -> None:
        self._call("setTarget()", rw.lib.parallelGripperSetTarget, _index(articulationID, "articulationID"), _index(link_index, "link_index"), _index(instance, "instance"))

    def grasp(self, instance: int = 0) -> bool:
        """Close on the target if its center is within the capture radius of the grasp point; returns whether the gripper holds it"""
        return bool(self._call("grasp()", rw.lib.parallelGripperGrasp, _index(instance, "instance")))

    def release(self, instance: int = 0) -> None:
        """Open the fingers and let go of the target"""
        self._call("release()", rw.lib.parallelGripperRelease, _index(instance, "instance"))

    def applyForces(self, dt: float, instance: int = 0) -> None:
        """
        Set the finger servo targets, and apply the grip's force and torque to the target and, in reaction, to the robot, for one
        physics step (helios-core v1.3.101+).

        A ControlLoop the gripper was added to calls this before every physics step. When stepping the engine yourself with
        PhysicsEngine.step() instead, call it before every step, holding or not: grasp() only captures the target, and without
        this call the fingers are not driven and the gripper applies no force, so the target is not held. It also clears the
        forces of the last step, so skipping it leaves those acting. It does not let the target slip: outside a ControlLoop,
        check getGripLoad() > 1 after the step and call release() yourself.

        Args:
            dt: Physics time step in seconds (PhysicsEngine.getTimestep() for one step), over which the grip builds up after grasping
            instance: ID of the simulation instance

        Raises:
            ValueError: If dt is not a positive finite number or instance is not a valid index
            RoboticsError: If the instance does not exist, or was created after the gripper without prepareInstances()
            NotImplementedError: If the native library predates helios-core v1.3.101
        """
        dt = _positive_dt(dt)
        index = _index(instance, "instance")
        rw.require_apply_forces()
        self._call("applyForces()", rw.lib.parallelGripperApplyForces, dt, index)

    def isHolding(self, instance: int = 0) -> bool:
        return bool(self._call("isHolding()", rw.lib.parallelGripperIsHolding, _index(instance, "instance")))

    def hasSlipped(self, instance: int = 0) -> bool:
        """Whether the target slipped out of the fingers under load since the instance was reset or the gripper last grasped"""
        return bool(self._call("hasSlipped()", rw.lib.parallelGripperHasSlipped, _index(instance, "instance")))

    def getGripLoad(self, instance: int = 0) -> float:
        """The grip's load as a fraction of what makes the target slip"""
        return self._call("getGripLoad()", rw.lib.parallelGripperGetGripLoad, _index(instance, "instance"))

    def getPullForce(self, instance: int = 0) -> float:
        """Pull in newtons on the target toward the hand, against the approach axis"""
        return self._call("getPullForce()", rw.lib.parallelGripperGetPullForce, _index(instance, "instance"))

    def getTargetDistance(self, instance: int = 0) -> float:
        """Distance in meters from the grasp point to the target's center"""
        return self._call("getTargetDistance()", rw.lib.parallelGripperGetTargetDistance, _index(instance, "instance"))

    def getTargetRadius(self, instance: int = 0) -> float:
        return self._call("getTargetRadius()", rw.lib.parallelGripperGetTargetRadius, _index(instance, "instance"))

    def getFingerTarget(self, instance: int = 0) -> float:
        """Finger joint position the fingers are driven to: open, or closed on the held target's radius"""
        return self._call("getFingerTarget()", rw.lib.parallelGripperGetFingerTarget, _index(instance, "instance"))

    def _vec3(self, method_name, fn, instance):
        out = _vec3_out()
        self._call(method_name, fn, _index(instance, "instance"), out)
        return _to_vec3(out)

    def getForceOnTarget(self, instance: int = 0) -> vec3:
        return self._vec3("getForceOnTarget()", rw.lib.parallelGripperGetForceOnTarget, instance)

    def getGraspPosition(self, instance: int = 0) -> vec3:
        return self._vec3("getGraspPosition()", rw.lib.parallelGripperGetGraspPosition, instance)

    def getAxis(self, instance: int = 0) -> vec3:
        return self._vec3("getAxis()", rw.lib.parallelGripperGetAxis, instance)

    def getTargetPosition(self, instance: int = 0) -> vec3:
        return self._vec3("getTargetPosition()", rw.lib.parallelGripperGetTargetPosition, instance)

    @staticmethod
    def isHoldingAll(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"]) -> np.ndarray:
        return simulations._gather_scalar("isHoldingAll()", rw.lib.parallelGripperIsHoldingAll, grippers, ParallelGripper, rw._PG, np.int32).astype(bool)

    @staticmethod
    def hasSlippedAll(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"]) -> np.ndarray:
        return simulations._gather_scalar("hasSlippedAll()", rw.lib.parallelGripperHasSlippedAll, grippers, ParallelGripper, rw._PG, np.int32).astype(bool)

    @staticmethod
    def getGripLoadAll(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"]) -> np.ndarray:
        return simulations._gather_scalar("getGripLoadAll()", rw.lib.parallelGripperGetGripLoadAll, grippers, ParallelGripper, rw._PG, np.float32)

    @staticmethod
    def getPullForceAll(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"]) -> np.ndarray:
        return simulations._gather_scalar("getPullForceAll()", rw.lib.parallelGripperGetPullForceAll, grippers, ParallelGripper, rw._PG, np.float32)

    @staticmethod
    def getTargetDistanceAll(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"]) -> np.ndarray:
        return simulations._gather_scalar("getTargetDistanceAll()", rw.lib.parallelGripperGetTargetDistanceAll, grippers, ParallelGripper, rw._PG, np.float32)

    @staticmethod
    def getGraspPositionAll(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"]) -> np.ndarray:
        return simulations._gather3("getGraspPositionAll()", rw.lib.parallelGripperGetGraspPositionAll, grippers, ParallelGripper, rw._PG)

    @staticmethod
    def getAxisAll(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"]) -> np.ndarray:
        return simulations._gather3("getAxisAll()", rw.lib.parallelGripperGetAxisAll, grippers, ParallelGripper, rw._PG)

    @staticmethod
    def setTargetFor(simulations: "ParallelRobotSimulations", grippers: Sequence["ParallelGripper"], copies: Sequence[int], articulationIDs: Sequence[int], link_indices: Sequence[int]) -> None:
        simulations._set_links("setTargetFor()", rw.lib.parallelGripperSetTargetFor, grippers, ParallelGripper, rw._PG, copies, articulationIDs, link_indices)


class ParallelGripperAction(_Action):
    """One action number: a positive value closes the gripper on a centred target; with release_unless_positive (the default), anything else opens it"""

    _destructor = "destroyParallelGripperAction"
    _as_action = "parallelGripperActionAsAction"
    _kind = "ParallelGripperAction"

    def __init__(self, gripper: ParallelGripper, release_unless_positive: bool = True):
        if not isinstance(gripper, ParallelGripper):
            raise ValueError(f"gripper must be a ParallelGripper, got {type(gripper).__name__}")
        super().__init__(gripper._engine, gripper)
        self._set(gripper._call("ParallelGripperAction()", lambda g: rw.lib.createParallelGripperAction(g, int(bool(release_unless_positive)))))
        self.gripper = gripper


class ToolVelocityAction(_Action):
    """Three action numbers in [-1, 1]: the tool's velocity as a fraction of max_speed, reached through inverse kinematics"""

    _destructor = "destroyToolVelocityAction"
    _as_action = "toolVelocityActionAsAction"
    _kind = "ToolVelocityAction"

    def __init__(self, robot: Robot, max_speed: float, max_lead: float):
        if not isinstance(robot, Robot):
            raise ValueError(f"robot must be a Robot, got {type(robot).__name__}")
        super().__init__(robot.engine, robot)
        self._set(robot._call("ToolVelocityAction()", lambda r: rw.lib.createToolVelocityAction(r, _number(max_speed, "max_speed"), _number(max_lead, "max_lead"))))
        self.robot = robot

    def setLockedJoints(self, joint_names: Sequence[str]) -> None:
        names, count = _names(joint_names, "joint_names")
        self._call("setLockedJoints()", rw.lib.toolVelocityActionSetLockedJoints, names, count)

    def setToolAxis(self, axis: vec3) -> None:
        self._call("setToolAxis()", rw.lib.toolVelocityActionSetToolAxis, _vec3_arg(axis, "axis"))

    def setToolAxisAwayFromPivot(self, pivot: vec3, slide_joint: str = "", min_distance: float = 0.05) -> None:
        self._call("setToolAxisAwayFromPivot()", rw.lib.toolVelocityActionSetToolAxisAwayFromPivot, _vec3_arg(pivot, "pivot"), pe.encode(slide_joint), _number(min_distance, "min_distance"))

    def apply(self, command: vec3, dt: float, instance: int = 0) -> None:
        self._call("apply()", rw.lib.toolVelocityActionApply, _vec3_arg(command, "command"), _number(dt, "dt"), _index(instance, "instance"))

    def getTarget(self, instance: int = 0) -> vec3:
        out = _vec3_out()
        self._call("getTarget()", rw.lib.toolVelocityActionGetTarget, _index(instance, "instance"), out)
        return _to_vec3(out)

    @staticmethod
    def getTargetAll(simulations: "ParallelRobotSimulations", actions: Sequence["ToolVelocityAction"]) -> np.ndarray:
        return simulations._gather3("getTargetAll()", rw.lib.toolVelocityActionGetTargetAll, actions, ToolVelocityAction, rw._TV)


class ProtectiveStop(_Component):
    """Ends a copy's control step (an event) when the contact force on anything but the ignored partners exceeds a limit, checked every physics step"""

    _destructor = "destroyProtectiveStop"
    _as_component = "protectiveStopAsComponent"
    _kind = "ProtectiveStop"

    def __init__(self, sensor: ContactSensor, force_limit: float, ignored_partners: Sequence[str] = ("target",)):
        if not isinstance(sensor, ContactSensor):
            raise ValueError(f"sensor must be a ContactSensor, got {type(sensor).__name__}")
        _require_plugin()
        super().__init__(sensor.engine, sensor)
        names, count = _names(ignored_partners, "ignored_partners")
        self._set(sensor._call("ProtectiveStop()", lambda s: rw.lib.createProtectiveStop(ctypes.cast(s, ctypes.POINTER(rw.UContactSensor)), _number(force_limit, "force_limit"), names, count)))
        self.sensor = sensor

    def getPeakForce(self, instance: int = 0) -> float:
        return self._call("getPeakForce()", rw.lib.protectiveStopGetPeakForce, _index(instance, "instance"))

    def update(self, instance: int = 0) -> float:
        return self._call("update()", rw.lib.protectiveStopUpdate, _index(instance, "instance"))

    def measureForce(self, instance: int = 0) -> float:
        return self._call("measureForce()", rw.lib.protectiveStopMeasureForce, _index(instance, "instance"))

    def isStopped(self, instance: int = 0) -> bool:
        return bool(self._call("isStopped()", rw.lib.protectiveStopIsStopped, _index(instance, "instance")))

    def getForceLimit(self) -> float:
        return self._call("getForceLimit()", rw.lib.protectiveStopGetForceLimit)

    @staticmethod
    def getPeakForceAll(simulations: "ParallelRobotSimulations", stops: Sequence["ProtectiveStop"]) -> np.ndarray:
        return simulations._gather_scalar("getPeakForceAll()", rw.lib.protectiveStopGetPeakForceAll, stops, ProtectiveStop, rw._PS, np.float32)

    @staticmethod
    def isStoppedAll(simulations: "ParallelRobotSimulations", stops: Sequence["ProtectiveStop"]) -> np.ndarray:
        return simulations._gather_scalar("isStoppedAll()", rw.lib.protectiveStopIsStoppedAll, stops, ProtectiveStop, rw._PS, np.int32).astype(bool)


class JointPositionAction(_Action):
    """One action number per joint in [-1, 1], scaled to the joint's range (or the given ranges) as its servo target"""

    _destructor = "destroyJointPositionAction"
    _as_action = "jointPositionActionAsAction"
    _kind = "JointPositionAction"

    def __init__(self, robot: Robot, joint_names: Sequence[str], ranges: Optional[Sequence[vec2]] = None):
        if not isinstance(robot, Robot):
            raise ValueError(f"robot must be a Robot, got {type(robot).__name__}")
        super().__init__(robot.engine, robot)
        names, count = _names(joint_names, "joint_names")
        range_array = None
        if ranges is not None:
            for r in ranges:
                if not isinstance(r, vec2):
                    raise ValueError(f"ranges must hold vec2, got {type(r).__name__}")
            range_array = pe.float_array([[r.x, r.y] for r in ranges], "ranges", 2 * count)
        self._set(robot._call("JointPositionAction()", lambda r: rw.lib.createJointPositionAction(r, names, count, pe.fptr(range_array) if range_array is not None else None)))
        self.robot = robot


class JointVelocityAction(_Action):
    """One action number per joint in [-1, 1]: its velocity as a fraction of its max speed, with a target that cannot lead by more than max lead"""

    _destructor = "destroyJointVelocityAction"
    _as_action = "jointVelocityActionAsAction"
    _kind = "JointVelocityAction"

    def __init__(self, robot: Robot, joint_names: Sequence[str], max_speeds: Sequence[float], max_leads: Sequence[float]):
        if not isinstance(robot, Robot):
            raise ValueError(f"robot must be a Robot, got {type(robot).__name__}")
        super().__init__(robot.engine, robot)
        names, count = _names(joint_names, "joint_names")
        speeds = pe.float_array(max_speeds, "max_speeds", count)
        leads = pe.float_array(max_leads, "max_leads", count)
        self._set(robot._call("JointVelocityAction()", lambda r: rw.lib.createJointVelocityAction(r, names, count, pe.fptr(speeds), pe.fptr(leads))))
        self.robot = robot
        self._joint_count = count

    def getTargets(self, instance: int = 0) -> np.ndarray:
        out = np.empty(self._joint_count, np.float32)
        self._call("getTargets()", rw.lib.jointVelocityActionGetTargets, _index(instance, "instance"), pe.fptr(out), out.size)
        return out


class BaseVelocityAction(_Action):
    """
    Three action numbers in [-1, 1]: forward speed, sideways speed (to the base's left) and turn rate of a mobile base on planar joints, as
    fractions of their maximums, in the base's own frame. The slides' and yaw joint's servo targets follow, each leading its joint by at
    most max_lead (meters) or max_turn_lead (degrees), so a blocked base pushes with its servos' force limits instead of winding up.
    """

    _destructor = "destroyBaseVelocityAction"
    _as_action = "baseVelocityActionAsAction"
    _kind = "BaseVelocityAction"

    def __init__(self, robot: Robot, x_joint: str, y_joint: str, yaw_joint: str, max_speed: float, max_lateral_speed: float, max_turn_rate: float, max_lead: float, max_turn_lead: float):
        if not isinstance(robot, Robot):
            raise ValueError(f"robot must be a Robot, got {type(robot).__name__}")
        for name, value in (("x_joint", x_joint), ("y_joint", y_joint), ("yaw_joint", yaw_joint)):
            if not isinstance(value, str):
                raise ValueError(f"{name} must be a joint name, got {type(value).__name__}")
        values = {"max_speed": max_speed, "max_lateral_speed": max_lateral_speed, "max_turn_rate": max_turn_rate, "max_lead": max_lead, "max_turn_lead": max_turn_lead}
        for name, value in values.items():
            if isinstance(value, bool) or not isinstance(value, numbers.Real) or not math.isfinite(value):
                raise ValueError(f"{name} must be a finite number, got {value!r}")
        super().__init__(robot.engine, robot)
        self._set(robot._call("BaseVelocityAction()", lambda r: rw.lib.createBaseVelocityAction(r, pe.encode(x_joint), pe.encode(y_joint), pe.encode(yaw_joint), *(float(v) for v in values.values()))))
        self.robot = robot

    def getTargets(self, instance: int = 0) -> vec3:
        """The x and y slides' targets (meters) and the yaw joint's (degrees)"""
        out = _vec3_out()
        self._call("getTargets()", rw.lib.baseVelocityActionGetTargets, _index(instance, "instance"), out)
        return _to_vec3(out)


class ControlLoop(_NativeObject):
    """Runs a scene's components through control steps of physics_steps_per_control physics steps"""

    _destructor = "destroyControlLoop"
    _kind = "ControlLoop"

    def __init__(self, engine: PhysicsEngine, physics_steps_per_control: int):
        if not isinstance(engine, PhysicsEngine):
            raise ValueError(f"engine must be a PhysicsEngine, got {type(engine).__name__}")
        super().__init__(engine)
        _require_plugin()
        self._set(engine._call("ControlLoop()", lambda e: rw.lib.createControlLoop(ctypes.cast(e, ctypes.POINTER(rw.UPhysicsEngine)), _index(physics_steps_per_control, "physics_steps_per_control"))))
        self.engine = engine
        self.components = []

    def addComponent(self, component) -> None:
        """Run a component (an action, a VacuumCup or a ProtectiveStop) every physics step"""
        if not isinstance(component, (_Component, _Action)):
            raise ValueError(f"component must be a robot component or action, got {type(component).__name__}")
        _require_alive(component, "ControlLoop", "addComponent()")
        self._call("addComponent()", lambda p: rw.lib.controlLoopAddComponent(p, component._component_ptr()))
        self.components.append(component)
        self._dependencies.append(component)

    def getPhysicsStepsPerControl(self) -> int:
        return self._call("getPhysicsStepsPerControl()", rw.lib.controlLoopGetPhysicsStepsPerControl)

    def getControlPeriod(self) -> float:
        return self._call("getControlPeriod()", rw.lib.controlLoopGetControlPeriod)

    def prepareInstances(self) -> None:
        self._call("prepareInstances()", rw.lib.controlLoopPrepareInstances)

    def resetInstance(self, instance: int = 0) -> None:
        self._call("resetInstance()", rw.lib.controlLoopResetInstance, _index(instance, "instance"))

    def step(self, instance: int = 0) -> Tuple[int, bool]:
        """Run a control step of an instance; returns (physics steps run, whether a component ended it early)"""
        steps = ctypes.c_uint()
        event = ctypes.c_int()
        self._call("step()", rw.lib.controlLoopStep, _index(instance, "instance"), ctypes.byref(steps), ctypes.byref(event))
        return steps.value, bool(event.value)


class ParallelRobotSimulations(_NativeObject):
    """
    Many copies of the scenes of a robot task, commanded and stepped together, one control step at a time, on worker threads.

    Every instance of a variant's engine that exists when the variant is added becomes a copy. Copies are numbered variant by variant.
    """

    _destructor = "destroyParallelRobotSimulations"
    _kind = "ParallelRobotSimulations"

    def __init__(self, thread_count: int = 0):
        super().__init__(None)
        _require_plugin()
        self._set(_create("ParallelRobotSimulations", rw.lib.createParallelRobotSimulations, _index(thread_count, "thread_count")))
        self.variants = []

    def _call(self, method_name: str, fn, *args):
        for engine, _, _ in self.variants:
            check_context_alive(engine.context, "ParallelRobotSimulations")
        return super()._call(method_name, fn, *args)

    def addVariant(self, engine: PhysicsEngine, control_loop: ControlLoop, actions: Sequence) -> int:
        """Add a scene variant: its engine (initialized, with its instances created), control loop, and actions in the order their numbers appear in a copy's row"""
        if not isinstance(engine, PhysicsEngine):
            raise ValueError(f"engine must be a PhysicsEngine, got {type(engine).__name__}")
        if not isinstance(control_loop, ControlLoop):
            raise ValueError(f"control_loop must be a ControlLoop, got {type(control_loop).__name__}")
        actions = list(actions)
        for a in actions:
            if not isinstance(a, _Action):
                raise ValueError(f"actions must hold robot actions, got {type(a).__name__}")
        ptrs = rw.pointer_array(rw._RA, [a._action_ptr() for a in actions])
        variant = self._call("addVariant()", rw.lib.parallelRobotSimulationsAddVariant, ctypes.cast(engine.getNativePtr(), ctypes.POINTER(rw.UPhysicsEngine)), control_loop.getNativePtr(), ptrs, len(actions))
        self.variants.append((engine, control_loop, actions))
        self._dependencies.extend([engine, control_loop] + actions)
        return variant

    def getCopyCount(self) -> int:
        return self._call("getCopyCount()", rw.lib.parallelRobotSimulationsGetCopyCount)

    def getVariantCount(self) -> int:
        return self._call("getVariantCount()", rw.lib.parallelRobotSimulationsGetVariantCount)

    def getActionSize(self) -> int:
        return self._call("getActionSize()", rw.lib.parallelRobotSimulationsGetActionSize)

    def getThreadCount(self) -> int:
        return self._call("getThreadCount()", rw.lib.parallelRobotSimulationsGetThreadCount)

    def getCopies(self) -> Tuple[np.ndarray, np.ndarray]:
        """The variant and the instance of every copy"""
        n = self.getCopyCount()
        variants = np.empty(n, np.uint32)
        instances = np.empty(n, np.uint32)
        self._call("getCopies()", rw.lib.parallelRobotSimulationsGetCopies, pe.uptr(variants), pe.uptr(instances), n)
        return variants, instances

    def step(self, actions) -> Tuple[np.ndarray, np.ndarray]:
        """
        Apply every copy's actions (shape (copies, getActionSize())) and run one control step of each, in parallel.

        Returns:
            (physics steps each copy ran, whether a component ended each copy's step early)
        """
        n = self.getCopyCount()
        size = self.getActionSize()
        action_array = np.ascontiguousarray(actions, dtype=np.float32)
        if action_array.size != n * size:
            raise ValueError(f"step(): actions must have shape ({n}, {size}), got {np.shape(actions)}")
        steps = np.empty(n, np.uint32)
        events = np.empty(n, np.int32)
        self._call("step()", rw.lib.parallelRobotSimulationsStep, pe.fptr(action_array.reshape(-1)), pe.uptr(steps), pe.iptr(events))
        return steps, events.astype(bool)

    def resetCopy(self, copy: int) -> None:
        self._call("resetCopy()", rw.lib.parallelRobotSimulationsResetCopy, _index(copy, "copy"))

    def reset(self, copies: Sequence[int]) -> None:
        copy_array = pe.uint_array(list(copies), "copies")
        self._call("reset()", rw.lib.parallelRobotSimulationsReset, pe.uptr(copy_array), copy_array.size)

    # ---------------------------------------------------------------- helpers of the All methods

    def _per_variant(self, objects, cls, pointer_type):
        objects = list(objects)
        if len(objects) != len(self.variants):
            raise ValueError(f"expected one {cls.__name__} per variant ({len(self.variants)}), got {len(objects)}")
        for o in objects:
            if not isinstance(o, cls):
                raise ValueError(f"expected {cls.__name__} objects, got {type(o).__name__}")
            _require_alive(o, "ParallelRobotSimulations", f"(a {cls.__name__})")
        return rw.pointer_array(pointer_type, [ctypes.cast(o.getNativePtr(), pointer_type) for o in objects])

    def _gather3(self, method_name, fn, objects, cls, pointer_type) -> np.ndarray:
        ptrs = self._per_variant(objects, cls, pointer_type)
        out = np.empty((self.getCopyCount(), 3), np.float32)
        self._call(method_name, lambda p: fn(p, ptrs, pe.fptr(out)))
        return out

    def _gather_scalar(self, method_name, fn, objects, cls, pointer_type, dtype) -> np.ndarray:
        ptrs = self._per_variant(objects, cls, pointer_type)
        out = np.empty(self.getCopyCount(), dtype)
        self._call(method_name, lambda p: fn(p, ptrs, out.ctypes.data_as(ctypes.POINTER(ctypes.c_float if dtype == np.float32 else ctypes.c_int))))
        return out

    def _set_links(self, method_name, fn, objects, cls, pointer_type, copies, articulationIDs, link_indices) -> None:
        ptrs = self._per_variant(objects, cls, pointer_type)
        copy_array = pe.uint_array(list(copies), "copies")
        arts = pe.uint_array(list(articulationIDs), "articulationIDs", copy_array.size)
        links = pe.uint_array(list(link_indices), "link_indices", copy_array.size)
        self._call(method_name, lambda p: fn(p, ptrs, pe.uptr(copy_array), copy_array.size, pe.uptr(arts), pe.uptr(links)))

    def _per_copy_links(self, articulationIDs, link_indices):
        n = self.getCopyCount()
        return pe.uint_array(np.broadcast_to(np.asarray(articulationIDs), (n,)).copy(), "articulationIDs", n), pe.uint_array(np.asarray(link_indices).reshape(-1), "link_indices", n)

    def getBrokenLinkCountAll(self) -> np.ndarray:
        """Joints broken in each copy since it was last reset (PhysicsEngine.getBrokenLinkCount() of every copy)"""
        out = np.empty(self.getCopyCount(), np.uint32)
        self._call("getBrokenLinkCountAll()", lambda p: rw.lib.physicsEngineGetBrokenLinkCountAll(p, pe.uptr(out)))
        return out.astype(np.int64)

    def nearestPlantOrganFindLiveAll(self, finders: Sequence[NearestPlantOrgan], articulationIDs, points) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        For each copy, the organ nearest its point with the plant where it is now in that copy (NearestPlantOrgan.find_live() in every
        copy at once): the link index, the offset from the point to the organ's axis (copies, 3) and the distance to its surface.
        finders has one NearestPlantOrgan per variant, built from that variant's plant; articulationIDs is one ID for all copies or one per copy.
        """
        if not rw._ROBOT_PLANT_FUNCTIONS_AVAILABLE:
            raise NotImplementedError("ParallelRobotSimulations.nearestPlantOrganFindLiveAll() needs the plantarchitecture plug-in, which this build "
                                      "does not have. Rebuild with it: build_scripts/build_helios")
        finders = list(finders)
        if len(finders) != len(self.variants):
            raise ValueError(f"expected one NearestPlantOrgan per variant ({len(self.variants)}), got {len(finders)}")
        for f in finders:
            if not isinstance(f, NearestPlantOrgan):
                raise ValueError(f"expected NearestPlantOrgan objects, got {type(f).__name__}")
            if f.getNativePtr() is None:
                raise ValueError("ParallelRobotSimulations.nearestPlantOrganFindLiveAll(): a NearestPlantOrgan has been destroyed")
        n = self.getCopyCount()
        variants, _ = self.getCopies()
        per_copy = (ctypes.c_void_p * n)(*[ctypes.cast(finders[int(v)].getNativePtr(), ctypes.c_void_p).value for v in variants])
        arts = pe.uint_array(np.broadcast_to(np.asarray(articulationIDs), (n,)).copy(), "articulationIDs", n)
        array = pe.float_array(points, "points", 3 * n).reshape(n, 3)
        links = np.empty(n, np.uint32)
        offsets = np.empty((n, 3), np.float32)
        distances = np.empty(n, np.float32)
        self._call("nearestPlantOrganFindLiveAll()", lambda p: rw.lib.nearestPlantOrganFindLiveAll(p, per_copy, pe.uptr(arts), pe.fptr(array), pe.uptr(links), pe.fptr(offsets), pe.fptr(distances)))
        return links, offsets, distances

    # ---------------------------------------------------------------- engines and sensors of every copy

    def getContactForceAll(self, sensors: Sequence[ContactSensor], excluded_partners: Sequence[str] = ()) -> np.ndarray:
        """Total contact force on each copy's sensor, leaving out the excluded partners: shape (copies, 3)"""
        ptrs = self._per_variant(sensors, ContactSensor, rw._CS)
        names, count = _names(excluded_partners, "excluded_partners")
        out = np.empty((self.getCopyCount(), 3), np.float32)
        self._call("getContactForceAll()", lambda p: rw.lib.contactSensorGetTotalForceAll(p, ptrs, names, count, pe.fptr(out)))
        return out

    def setContactTargetFor(self, sensors: Sequence[ContactSensor], copies: Sequence[int], articulationIDs: Sequence[int], link_indices: Sequence[int]) -> None:
        self._set_links("setContactTargetFor()", rw.lib.contactSensorSetTargetLinkFor, sensors, ContactSensor, rw._CS, copies, articulationIDs, link_indices)

    def getLinkPositionAll(self, articulationIDs, link_indices) -> np.ndarray:
        """Position of one link per copy, in each copy's own engine: shape (copies, 3). articulationIDs may be one ID for all copies."""
        arts, links = self._per_copy_links(articulationIDs, link_indices)
        out = np.empty((self.getCopyCount(), 3), np.float32)
        self._call("getLinkPositionAll()", rw.lib.physicsEngineGetLinkPositionAll, pe.uptr(arts), pe.uptr(links), pe.fptr(out))
        return out

    def isLinkDetachedAll(self, articulationIDs, link_indices) -> np.ndarray:
        arts, links = self._per_copy_links(articulationIDs, link_indices)
        out = np.empty(self.getCopyCount(), np.int32)
        self._call("isLinkDetachedAll()", rw.lib.physicsEngineIsLinkDetachedAll, pe.uptr(arts), pe.uptr(links), pe.iptr(out))
        return out.astype(bool)

    def getDetachableLinkLoadAll(self, articulationIDs, link_indices) -> np.ndarray:
        arts, links = self._per_copy_links(articulationIDs, link_indices)
        out = np.empty(self.getCopyCount(), np.float32)
        self._call("getDetachableLinkLoadAll()", rw.lib.physicsEngineGetDetachableLinkLoadAll, pe.uptr(arts), pe.uptr(links), pe.fptr(out))
        return out

    def setDetachForceFor(self, copies: Sequence[int], articulationIDs: Sequence[int], link_indices: Sequence[int], forces: Sequence[float]) -> None:
        copy_array = pe.uint_array(list(copies), "copies")
        arts = pe.uint_array(list(articulationIDs), "articulationIDs", copy_array.size)
        links = pe.uint_array(list(link_indices), "link_indices", copy_array.size)
        force_array = pe.float_array(forces, "forces", copy_array.size)
        self._call("setDetachForceFor()", rw.lib.physicsEngineSetDetachForceFor, pe.uptr(copy_array), copy_array.size, pe.uptr(arts), pe.uptr(links), pe.fptr(force_array))


@dataclass
class RobotCameraParameters:
    """Settings of a RobotCamera. The defaults match RobotCameraParameters in the plug-in."""
    #: Vertical field of view in degrees
    field_of_view: float = 70.0
    #: Samples per pixel for anti-aliasing; one gives none and is fastest
    antialiasing_samples: int = 1
    #: Color of the sky behind the scene
    background: RGBcolor = field(default_factory=lambda: RGBcolor(0.6, 0.75, 0.95))
    #: Direction toward the light
    light_direction: vec3 = field(default_factory=lambda: vec3(0.3, -0.5, 0.8))
    #: Cast shadows, which look better and draw more slowly
    shadows: bool = False

    def _to_c(self) -> rw.CRobotCameraParameters:
        if not isinstance(self.background, RGBcolor):
            raise ValueError(f"RobotCameraParameters.background must be an RGBcolor, got {type(self.background).__name__}")
        if not isinstance(self.light_direction, vec3):
            raise ValueError(f"RobotCameraParameters.light_direction must be a vec3, got {type(self.light_direction).__name__}")
        c = rw.CRobotCameraParameters()
        c.field_of_view = _number(self.field_of_view, "field_of_view")
        c.antialiasing_samples = _index(self.antialiasing_samples, "antialiasing_samples")
        c.background[:] = [self.background.r, self.background.g, self.background.b]
        c.light_direction[:] = [self.light_direction.x, self.light_direction.y, self.light_direction.z]
        c.shadows = int(bool(self.shadows))
        return c


class RobotCamera(_NativeObject):
    """
    Renders the Context geometry of a simulation, as it stands in one instance, from a fixed camera or one mounted on a body (needs the
    visualizer plug-in).

    OpenGL is tied to a thread: create the camera and call draw(), render() and the image getters on one thread. Use one camera per Context.
    """

    _destructor = "destroyRobotCamera"
    _kind = "RobotCamera"

    def __init__(self, engine: PhysicsEngine, context: Context, width: int, height: int, parameters: Optional[RobotCameraParameters] = None):
        if not isinstance(engine, PhysicsEngine):
            raise ValueError(f"engine must be a PhysicsEngine, got {type(engine).__name__}")
        if not (isinstance(context, Context) or context.__class__.__name__ == 'Context'):
            raise ValueError(f"context must be a Context, got {type(context).__name__}")
        super().__init__(engine)
        _require_plugin()
        rw.require_camera()
        parameters = parameters if parameters is not None else RobotCameraParameters()
        if not isinstance(parameters, RobotCameraParameters):
            raise ValueError(f"parameters must be a RobotCameraParameters, got {type(parameters).__name__}")
        c = parameters._to_c()
        check_context_alive(context, "RobotCamera")
        self._set(_create("RobotCamera", rw.lib.createRobotCamera, ctypes.cast(engine.getNativePtr(), ctypes.POINTER(rw.UPhysicsEngine)), ctypes.cast(context.getNativePtr(), ctypes.POINTER(rw.UContext)),
                          _index(width, "width"), _index(height, "height"), ctypes.byref(c)))
        self.engine = engine
        self.context = context
        self._thread = threading.get_ident()
        self._size = (int(height), int(width))

    def _render_call(self, method_name, fn, *args):
        if threading.get_ident() != self._thread:
            raise RoboticsError(f"RobotCamera.{method_name} was called from a different thread than the one that created the camera. OpenGL is tied to a thread.")
        check_context_alive(self.context, "RobotCamera")
        return self._call(method_name, fn, *args)

    def setPose(self, eye: vec3, look_at: vec3) -> None:
        self._call("setPose()", rw.lib.robotCameraSetPose, _vec3_arg(eye, "eye"), _vec3_arg(look_at, "look_at"))

    def mountOnBody(self, body_name: str, eye: vec3, look_at: vec3) -> None:
        """Carry the camera on a body of a loaded model, with eye and look_at in the body's frame"""
        self._call("mountOnBody()", rw.lib.robotCameraMountOnBody, pe.encode(body_name), _vec3_arg(eye, "eye"), _vec3_arg(look_at, "look_at"))

    def setFieldOfView(self, degrees: float) -> None:
        self._call("setFieldOfView()", rw.lib.robotCameraSetFieldOfView, _number(degrees, "degrees"))

    def getPose(self, instance: int = 0) -> Tuple[vec3, vec3]:
        eye, look = _vec3_out(), _vec3_out()
        self._call("getPose()", rw.lib.robotCameraGetPose, _index(instance, "instance"), eye, look)
        return _to_vec3(eye), _to_vec3(look)

    def prepare(self, instance: int = 0) -> None:
        """Move the geometry to an instance and place the camera, without drawing (uses no OpenGL)"""
        self._call("prepare()", rw.lib.robotCameraPrepare, _index(instance, "instance"))

    def draw(self) -> None:
        self._render_call("draw()", rw.lib.robotCameraDraw)

    def render(self, instance: int = 0) -> None:
        self._render_call("render()", rw.lib.robotCameraRender, _index(instance, "instance"))

    def getWidth(self) -> int:
        return self._size[1]

    def getHeight(self) -> int:
        return self._size[0]

    def getColorImage(self) -> np.ndarray:
        """The last frame: shape (height, width, 3), uint8 RGB, the first row at the top"""
        out = np.empty(self._size + (3,), np.uint8)
        self._render_call("getColorImage()", rw.lib.robotCameraGetColorImage, out.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)), out.size)
        return out

    def getDepthImage(self) -> np.ndarray:
        """Distance in meters along the view direction to the surface seen in each pixel, -1 where nothing is seen"""
        out = np.empty(self._size, np.float32)
        self._render_call("getDepthImage()", rw.lib.robotCameraGetDepthImage, pe.fptr(out), out.size)
        return out

    def getPrimitiveImage(self) -> np.ndarray:
        """UUID of the Context primitive seen in each pixel"""
        out = np.empty(self._size, np.uint32)
        self._render_call("getPrimitiveImage()", rw.lib.robotCameraGetPrimitiveImage, pe.uptr(out), out.size)
        return out

    def getObjectImage(self) -> np.ndarray:
        """ID of the Context object seen in each pixel"""
        out = np.empty(self._size, np.uint32)
        self._render_call("getObjectImage()", rw.lib.robotCameraGetObjectImage, pe.uptr(out), out.size)
        return out

    def saveImage(self, filename: str, format: str = "jpeg") -> None:
        self._render_call("saveImage()", rw.lib.robotCameraSaveImage, pe.encode(filename), pe.encode(format))

    @staticmethod
    def renderAll(simulations: ParallelRobotSimulations, cameras: Sequence["RobotCamera"]) -> np.ndarray:
        """Render every copy with its variant's camera: shape (copies, height, width, 3)"""
        cameras = list(cameras)
        for camera in cameras:
            if isinstance(camera, RobotCamera) and threading.get_ident() != camera._thread:
                raise RoboticsError("RobotCamera.renderAll() was called from a different thread than the one that created the cameras. OpenGL is tied to a thread.")
        ptrs = simulations._per_variant(cameras, RobotCamera, rw._CAM)
        height, width = cameras[0]._size
        out = np.empty((simulations.getCopyCount(), height, width, 3), np.uint8)
        simulations._call("renderAll()", lambda p: rw.lib.robotCameraRenderAll(p, ptrs, out.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)), out.size))
        return out
