"""
High-level interface to the fruit harvest task of the Helios robotics plug-in.

A robot arm with a vacuum cup reaches a fruit on a tree, seals the cup on it, and pulls until it detaches.
The task holds several trees (scene variants), each grown from its own random seed and simulated in its own
physics engine, and several parallel simulations (copies) of each. All copies are reset, stepped, observed and
rewarded together on native worker threads, through arrays with one row per copy, so one call advances every
copy by one control step.

For training with Gymnasium-style libraries such as Stable-Baselines3, see
pyhelios.robotlearning.FruitHarvestVecEnv, which wraps this class.
"""

import logging
import math
import numbers
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field, fields
from enum import IntEnum
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import numpy as np

from .plugins.registry import get_plugin_registry
from .wrappers import URoboticsWrapper as robotics_wrapper
from .wrappers.DataTypes import vec3
from .exceptions import HeliosError
from .assets import get_asset_manager
from .assets.working_directory import build_working_directory

logger = logging.getLogger(__name__)

#: Joint positions the robot reports and is shown in: the drive in meters, then yaw, shoulder, elbow, wrist and roll in degrees
ROBOT_JOINT_COUNT = 6


class FruitHarvestTaskError(HeliosError):
    """Raised when a fruit harvest task operation fails."""
    pass


class FruitHarvestOutcome(IntEnum):
    """How an episode of a FruitHarvestTask ended"""
    #: The episode has not ended
    RUNNING = 0
    #: The fruit detached while the cup held it
    SUCCESS = 1
    #: The episode ran out of control steps
    TIMEOUT = 2
    #: The cup's seal broke while it held the fruit
    SLIPPED = 3
    #: The fruit detached without being held
    KNOCKED_OFF = 4
    #: The robot pressed on the tree hard enough for its protective stop
    COLLISION = 5


_UINT_MAX = 2 ** 32 - 1


def _check_number(owner: str, name: str, value, minimum=None, integer=False):
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ValueError(f"{owner}.{name} must be a number, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{owner}.{name} must be finite, got {value}")
    if integer and int(value) != value:
        raise ValueError(f"{owner}.{name} must be a whole number, got {value}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{owner}.{name} must be at least {minimum}, got {value}")
    if integer and value > _UINT_MAX:
        raise ValueError(f"{owner}.{name} must be at most {_UINT_MAX}, got {value}")


@dataclass
class VacuumCupParameters:
    """Settings of the vacuum cup on the robot's tool. The defaults match VacuumCupParameters in the robotics plug-in."""
    #: Outer radius in meters of the cup's lip
    lip_radius: float = 0.025
    #: Radial thickness in meters of the lip, which bears on the object
    lip_thickness: float = 0.004
    #: The cup seals when every point of its lip is within this distance in meters of the object's surface
    seal_reach: float = 0.005
    #: Stiffness in N/m of the hold between the sealed cup and the object
    stiffness: float = 2000.0
    #: Damping in N s/m of the hold
    damping: float = 20.0
    #: Seconds over which the hold ramps up after the cup seals
    ramp_seconds: float = 0.1
    #: Pull along the cup's axis in newtons that breaks the seal
    pull_limit: float = 40.0
    #: Force across the cup's axis in newtons that breaks the seal
    shear_limit: float = 20.0
    #: Moment in N m about the cup's face that peels it off
    moment_limit: float = 1.0

    def validate(self) -> None:
        for f in fields(self):
            _check_number("VacuumCupParameters", f.name, getattr(self, f.name), minimum=0)

    def _to_c(self) -> robotics_wrapper.CVacuumCupParameters:
        return robotics_wrapper.CVacuumCupParameters(*(float(getattr(self, f.name)) for f in fields(self)))

    @classmethod
    def _from_c(cls, c: robotics_wrapper.CVacuumCupParameters) -> "VacuumCupParameters":
        return cls(**{f.name: float(getattr(c, f.name)) for f in fields(cls)})


_FLOAT_FIELDS = ("plant_age", "wood_elastic_modulus", "wood_density", "fruit_mass", "min_fruit_height", "max_fruit_height", "protective_stop_force", "min_detach_force",
                 "max_detach_force", "max_tool_speed", "max_target_lead", "start_offset", "memory_arena_megabytes")
_UINT_FIELDS = ("candidates_per_tree", "flexible_internodes_per_candidate", "settling_physics_steps", "physics_steps_per_control", "max_control_steps")
_BOOL_FIELDS = ("leaves", "show_arm")


@dataclass
class FruitHarvestTaskParameters:
    """
    Settings of a FruitHarvestTask. The defaults are the apple harvest of the Helios sample robotics_apple_harvest:
    a mature tall-spindle apple wall and the harvest arm shipped with the robotics plug-in. They match
    FruitHarvestTaskParameters in the plug-in.
    """

    # The tree

    #: Plant model from the plant architecture library. It must bear fruit at plant_age within reach of the arm.
    plant_model: str = "apple_fruitingwall"
    #: Age in days at which each tree is grown. The default is the harvest of the sixth leaf, when the tall spindle is a mature wall.
    plant_age: float = 2114.0
    #: Keep the trees' leaves. Leaves are fixed to the wood and collide with nothing, so they only change what a camera sees, and they make a tree much slower to build and draw.
    leaves: bool = False
    #: Young's modulus of the wood in Pa
    wood_elastic_modulus: float = 5e9
    #: Density of the wood in kg/m^3
    wood_density: float = 750.0
    #: Mass of each fruit in kg
    fruit_mass: float = 0.15
    #: Lowest height in meters of a fruit that can be picked
    min_fruit_height: float = 0.8
    #: Highest height in meters of a fruit that can be picked
    max_fruit_height: float = 1.75
    #: The fruit of each tree that episodes pick from: the reachable fruit nearest the robot (smallest x), at most this many
    candidates_per_tree: int = 8
    #: Internodes behind each candidate fruit, toward the trunk, that are simulated as flexible; all other wood is rigid
    flexible_internodes_per_candidate: int = 8
    #: Physics steps (2 ms) for which each tree settles under gravity when it is built
    settling_physics_steps: int = 10000

    # The robot

    #: Where the robot's platform stands. The default is in the alley beside the row, which runs along y through x = 0.
    robot_base: vec3 = field(default_factory=lambda: vec3(-1.55, 0.0, 0.0))
    #: Joint positions the arm starts each episode in (drive in meters, then yaw, shoulder, elbow, wrist and roll in degrees)
    start_pose: List[float] = field(default_factory=lambda: [0.0, 0.0, 110.0, -150.0, 40.0, 0.0])
    #: Contact force in newtons of the robot on anything other than the fruit being picked at which its protective stop ends the episode
    protective_stop_force: float = 50.0
    #: Give the whole arm geometry, for showing the robot from outside, rather than only the tool, which is all the wrist camera sees
    show_arm: bool = False

    # The cup and the fruit

    #: The vacuum cup on the tool
    cup: VacuumCupParameters = field(default_factory=VacuumCupParameters)
    #: Smallest force in newtons to detach a fruit; each episode draws its fruit's force uniformly between this and max_detach_force
    min_detach_force: float = 14.0
    #: Largest force in newtons to detach a fruit
    max_detach_force: float = 28.0

    # Control

    #: Physics steps (2 ms) per control step: 20 is 25 Hz
    physics_steps_per_control: int = 20
    #: Control steps after which an episode times out
    max_control_steps: int = 250
    #: Fastest speed in m/s the actions can command the tool to move
    max_tool_speed: float = 0.3
    #: Farthest in meters the commanded tool position can lead the actual one
    max_target_lead: float = 0.08

    # Episodes

    #: Farthest in meters along the row that the robot starts from the fruit
    start_offset: float = 0.2
    #: Megabytes of MuJoCo memory for each simulation. Episodes use well under 1 MB.
    memory_arena_megabytes: float = 32.0

    def validate(self) -> None:
        """Check the types of the settings. The native task checks their values when it is built."""
        owner = "FruitHarvestTaskParameters"
        if not isinstance(self.plant_model, str):
            raise ValueError(f"{owner}.plant_model must be a str, got {type(self.plant_model).__name__}")
        if len(self.plant_model.encode('utf-8')) >= robotics_wrapper.PLANT_MODEL_CAPACITY:
            raise ValueError(f"{owner}.plant_model must be shorter than {robotics_wrapper.PLANT_MODEL_CAPACITY} bytes")
        for name in _FLOAT_FIELDS:
            _check_number(owner, name, getattr(self, name))
        for name in _UINT_FIELDS:
            _check_number(owner, name, getattr(self, name), minimum=0, integer=True)
        for name in _BOOL_FIELDS:
            if not isinstance(getattr(self, name), (bool, np.bool_)):
                raise ValueError(f"{owner}.{name} must be a bool, got {type(getattr(self, name)).__name__}")
        if not isinstance(self.robot_base, vec3):
            raise ValueError(f"{owner}.robot_base must be a vec3, got {type(self.robot_base).__name__}")
        if isinstance(self.start_pose, (str, bytes)) or not isinstance(self.start_pose, Sequence) and not isinstance(self.start_pose, np.ndarray):
            raise ValueError(f"{owner}.start_pose must be a sequence of numbers, got {type(self.start_pose).__name__}")
        if len(self.start_pose) > robotics_wrapper.START_POSE_CAPACITY:
            raise ValueError(f"{owner}.start_pose has {len(self.start_pose)} values, more than {robotics_wrapper.START_POSE_CAPACITY}")
        for i, value in enumerate(self.start_pose):
            _check_number(owner, f"start_pose[{i}]", value)
        if not isinstance(self.cup, VacuumCupParameters):
            raise ValueError(f"{owner}.cup must be a VacuumCupParameters, got {type(self.cup).__name__}")
        self.cup.validate()

    def _to_c(self) -> robotics_wrapper.CFruitHarvestTaskParameters:
        self.validate()
        c = robotics_wrapper.CFruitHarvestTaskParameters()
        c.plant_model = self.plant_model.encode('utf-8')
        for name in _FLOAT_FIELDS:
            setattr(c, name, float(getattr(self, name)))
        for name in _UINT_FIELDS:
            setattr(c, name, int(getattr(self, name)))
        for name in _BOOL_FIELDS:
            setattr(c, name, 1 if getattr(self, name) else 0)
        c.robot_base[0], c.robot_base[1], c.robot_base[2] = self.robot_base.x, self.robot_base.y, self.robot_base.z
        for i, value in enumerate(self.start_pose):
            c.start_pose[i] = float(value)
        c.start_pose_count = len(self.start_pose)
        c.cup = self.cup._to_c()
        return c

    @classmethod
    def _from_c(cls, c: robotics_wrapper.CFruitHarvestTaskParameters) -> "FruitHarvestTaskParameters":
        values = {name: float(getattr(c, name)) for name in _FLOAT_FIELDS}
        values.update({name: int(getattr(c, name)) for name in _UINT_FIELDS})
        values.update({name: bool(getattr(c, name)) for name in _BOOL_FIELDS})
        return cls(plant_model=c.plant_model.decode('utf-8'), robot_base=vec3(c.robot_base[0], c.robot_base[1], c.robot_base[2]),
                   start_pose=[float(c.start_pose[i]) for i in range(c.start_pose_count)], cup=VacuumCupParameters._from_c(c.cup), **values)


@dataclass
class FruitHarvestEpisodeRecord:
    """What happened in an episode of a FruitHarvestTask, for understanding how a controller succeeds or fails"""
    #: Force in newtons it took to detach the fruit, drawn for the episode
    detach_force: float
    #: Load in newtons on the fruit's stem when the episode ended
    final_stem_load: float
    #: Pull in newtons of the cup on the fruit when the episode ended
    final_grip_force: float
    #: Unit direction in which the cup last pulled the fruit (zero if it never did)
    pull_direction: vec3
    #: Largest contact force in newtons of the robot on the tree, other than on the fruit being picked
    peak_contact_force: float
    #: Farthest in meters the wood bearing the fruit moved from where it settled
    peak_wood_motion: float
    #: Largest speed of the tool in m/s
    peak_tool_speed: float
    #: Control steps until the cup first held the fruit, or -1 if it never did
    steps_to_grip: int
    #: Control steps in the episode
    steps: int

    @property
    def pull_x(self) -> float:
        return self.pull_direction.x

    @property
    def pull_y(self) -> float:
        return self.pull_direction.y

    @property
    def pull_z(self) -> float:
        return self.pull_direction.z

    @classmethod
    def _from_c(cls, c: robotics_wrapper.CFruitHarvestEpisodeRecord) -> "FruitHarvestEpisodeRecord":
        return cls(detach_force=c.detach_force, final_stem_load=c.final_stem_load, final_grip_force=c.final_grip_force,
                   pull_direction=vec3(c.pull_direction[0], c.pull_direction[1], c.pull_direction[2]), peak_contact_force=c.peak_contact_force,
                   peak_wood_motion=c.peak_wood_motion, peak_tool_speed=c.peak_tool_speed, steps_to_grip=int(c.steps_to_grip), steps=int(c.steps))


@dataclass
class FruitHarvestJointServo:
    """A position servo on a joint of the harvest arm (see FruitHarvestTask.getJointServos())"""
    #: Name of the joint in harvest_arm.urdf
    joint: str
    #: Stiffness in N/m or N m/rad
    stiffness: float
    #: Damping in N s/m or N m s/rad
    damping: float
    #: Largest force or torque in N or N m
    force_limit: float
    #: Armature in kg or kg m^2
    armature: float


@dataclass
class FruitHarvestCameraView:
    """What the wrist camera of a simulation sees, as fractions of its image"""
    #: Showing the fruit being picked
    target_fruit: float
    #: Showing other fruit
    other_fruit: float
    #: Showing leaves
    leaves: float
    #: Showing leaves within 15 cm of the camera, which a real arm would have pushed aside
    near_leaves: float
    #: Showing wood
    wood: float

    @classmethod
    def _from_c(cls, c: robotics_wrapper.CFruitHarvestCameraView) -> "FruitHarvestCameraView":
        return cls(**{f.name: float(getattr(c, f.name)) for f in fields(cls)})


@contextmanager
def _robotics_working_directory():
    """
    Run native calls from the Helios build directory, where plug-in assets are opened by relative path
    (the radiation movie cameras open the color board's spectra this way).
    """
    working_dir = get_asset_manager()._get_helios_build_path()
    if not working_dir or not working_dir.exists():
        working_dir = Path(__file__).parent.parent / 'pyhelios_build' / 'build'
        if not (working_dir / 'lib').exists():
            raise FruitHarvestTaskError(f"PyHelios build directory not found at {working_dir}. The robotics plug-in requires native libraries to be built. Run: build_scripts/build_helios")
    robot_model = working_dir / 'plugins' / 'robotics' / 'assets' / 'harvest_arm.urdf'
    if not robot_model.exists():
        raise FruitHarvestTaskError(f"The harvest arm's robot model was not found at {robot_model}. The build did not copy the robotics plug-in's assets. Run: build_scripts/build_helios --clean")
    with build_working_directory(working_dir):
        yield working_dir


def _articulation_pointer(articulation):
    from .PhysicsEngine import PlantArticulation
    if not isinstance(articulation, PlantArticulation) or articulation._articulation is None:
        raise ValueError(f"articulation must be a live PlantArticulation, got {type(articulation).__name__}")
    return articulation._articulation


def _require_plugin() -> None:
    if not get_plugin_registry().is_plugin_available('robotics'):
        raise FruitHarvestTaskError(
            "FruitHarvestTask requires the 'robotics' plug-in, which is not available.\n\n"
            "The robotics plug-in simulates robot arms and end effectors with the MuJoCo physics engine, and holds the fruit harvest "
            "reinforcement learning task.\n\n"
            "To enable it, build PyHelios with all plug-ins:\n"
            "   build_scripts/build_helios\n\n"
            "System requirements:\n"
            "  - Platforms: Windows, Linux, macOS\n"
            "  - Network access at build time to download MuJoCo 3.16.0\n"
            "  - The plug-in also builds 'physicsengine' and needs 'plantarchitecture'")


class FruitHarvestTask:
    """
    A reinforcement learning task: a robot arm with a vacuum cup reaches a fruit on a tree, seals the cup on it, and pulls until it detaches.

    Copies are numbered tree by tree, the copies of each tree next to each other. Each episode picks a fruit at random from its tree's
    candidates, draws the force to detach it, and starts the arm near it. Each control step applies every copy's action
    (getActionSize() values in [-1, 1]: the tool's velocity along x, y and z as a fraction of max_tool_speed, and a positive value to
    seal the cup if it can). A copy whose episode ends is reset at once, so the observations returned are the start of its next
    episode, and its last observations are returned separately.

    Observations (getObservationSize() = 26 values per copy): the fruit's position relative to the cup's face (3); the gap between the
    cup's lip and the fruit (1); the tool's position relative to the platform (3) and its linear velocity (3); the drive in meters and
    the other five joints in radians (6); whether the cup holds the fruit (1); the seal's load as a fraction of what breaks it (1); the
    contact force on the tree in units of 10 N (1); the fraction of the episode elapsed (1); the offset from the cup's face to the axis
    of the nearest wood (3); and the fruit's offset from the cup's axis (3).

    Building takes about as long as growing each tree: minutes, and about 0.7 GB, for each default mature apple tree. The native call
    releases the GIL while it runs, but cannot be interrupted.

    Cameras use OpenGL, which is tied to a thread: every render call must come from the thread that enabled the camera.

    Example:
        >>> from pyhelios import FruitHarvestTask, FruitHarvestTaskParameters
        >>> with FruitHarvestTask([301, 302], copies_per_tree=2, thread_count=4, seed=2000) as task:
        ...     obs = task.reset()
        ...     obs, rewards, outcomes, terminal_obs = task.step(np.zeros((task.getCopyCount(), 4), np.float32))
    """

    def __init__(self, tree_seeds: Sequence[int], copies_per_tree: int = 1, thread_count: int = 0, seed: int = 0, parameters: Optional[FruitHarvestTaskParameters] = None):
        """
        Build the trees and their simulations.

        Args:
            tree_seeds: Random seed of each tree; each must give a tree with fruit within reach (see treeHasReachableFruit())
            copies_per_tree: Parallel simulations of each tree
            thread_count: Threads that run copies, counting the calling thread. Zero uses one per hardware thread.
            seed: Seed of the random draws of the episodes. Copy i of tree t draws from seed + 1000 t + i.
            parameters: Settings of the task (defaults: the apple harvest)

        Raises:
            FruitHarvestTaskError: If the robotics plug-in is not available, or the native task cannot be built
            ValueError: If an argument has the wrong type
        """
        self._task = None
        if parameters is None:
            parameters = FruitHarvestTaskParameters()
        if not isinstance(parameters, FruitHarvestTaskParameters):
            raise ValueError(f"parameters must be a FruitHarvestTaskParameters, got {type(parameters).__name__}")
        if isinstance(tree_seeds, (str, bytes)) or not hasattr(tree_seeds, '__iter__'):
            raise ValueError(f"tree_seeds must be a sequence of integers, got {type(tree_seeds).__name__}")
        seeds = list(tree_seeds)
        for s in seeds:
            if isinstance(s, bool) or not isinstance(s, numbers.Integral):
                raise ValueError(f"tree_seeds must hold integers, got {type(s).__name__}")
            if not -2 ** 31 <= s < 2 ** 31:
                raise ValueError(f"tree_seeds must fit in a 32-bit signed integer, got {s}")
        for name, value in (("copies_per_tree", copies_per_tree), ("thread_count", thread_count), ("seed", seed)):
            if isinstance(value, bool) or not isinstance(value, numbers.Integral) or not 0 <= value <= _UINT_MAX:
                raise ValueError(f"{name} must be an integer from 0 to {_UINT_MAX}, got {value!r}")
        c_parameters = parameters._to_c()
        _require_plugin()

        with _robotics_working_directory():
            self._task = self._native("FruitHarvestTask()", robotics_wrapper.createFruitHarvestTask, seeds, copies_per_tree, thread_count, seed, c_parameters)
        if not self._task:
            self._task = None
            raise FruitHarvestTaskError("Failed to create FruitHarvestTask: the native library returned no task.")

        self._copies = robotics_wrapper.getCopyCount(self._task)
        self._observation_size = robotics_wrapper.getObservationSize()
        self._action_size = robotics_wrapper.getActionSize()
        self._observations = np.zeros((self._copies, self._observation_size), np.float32)
        self._terminal_observations = np.zeros((self._copies, self._observation_size), np.float32)
        self._rewards = np.zeros(self._copies, np.float32)
        self._outcomes = np.zeros(self._copies, np.int32)
        self._render_thread = None
        self._wrist_image_size = None
        self._movie_image_size = None
        logger.info(f"FruitHarvestTask built: {len(seeds)} trees, {self._copies} copies")

    @staticmethod
    def _native(method_name: str, fn, *args):
        try:
            return fn(*args)
        except (NotImplementedError, ValueError):
            raise
        except Exception as e:
            raise FruitHarvestTaskError(f"{method_name} failed: {e}") from e

    def _call(self, method_name: str, fn, *args):
        if self._task is None:
            raise FruitHarvestTaskError(f"{method_name}: the FruitHarvestTask has been destroyed.")
        return self._native(method_name, fn, self._task, *args)

    def _check_copy(self, copy: int, method_name: str) -> int:
        if isinstance(copy, bool) or not isinstance(copy, numbers.Integral) or not 0 <= copy <= _UINT_MAX:
            raise ValueError(f"{method_name}: copy must be a non-negative integer, got {copy!r}")
        return int(copy)

    def _claim_render_thread(self) -> None:
        self._render_thread = threading.get_ident()

    def _check_render_thread(self, method_name: str) -> None:
        if self._render_thread is not None and threading.get_ident() != self._render_thread:
            raise FruitHarvestTaskError(f"{method_name} was called from a different thread than the one that enabled the camera. OpenGL is tied to a thread, "
                                        "so render on the thread that called enableWristCamera(), enableMovieCamera() or enableRadiationMovieCameras().")

    # ---------------------------------------------------------------- settings and sizes

    @staticmethod
    def getDefaultParameters() -> FruitHarvestTaskParameters:
        """The native default settings, which FruitHarvestTaskParameters() matches"""
        _require_plugin()
        return FruitHarvestTaskParameters._from_c(robotics_wrapper.getDefaultFruitHarvestTaskParameters())

    @staticmethod
    def treeHasReachableFruit(tree_seed: int, parameters: Optional[FruitHarvestTaskParameters] = None) -> bool:
        """Whether a tree seed gives a tree with fruit within reach of the arm. Takes about as long as growing the tree."""
        if isinstance(tree_seed, bool) or not isinstance(tree_seed, numbers.Integral) or not -2 ** 31 <= tree_seed < 2 ** 31:
            raise ValueError(f"tree_seed must be a 32-bit signed integer, got {tree_seed!r}")
        if parameters is None:
            parameters = FruitHarvestTaskParameters()
        if not isinstance(parameters, FruitHarvestTaskParameters):
            raise ValueError(f"parameters must be a FruitHarvestTaskParameters, got {type(parameters).__name__}")
        c_parameters = parameters._to_c()
        _require_plugin()
        with _robotics_working_directory():
            return FruitHarvestTask._native("treeHasReachableFruit()", robotics_wrapper.treeHasReachableFruit, tree_seed, c_parameters)

    @staticmethod
    def getJointServos() -> List[FruitHarvestJointServo]:
        """The position servos on the harvest arm's joints, in the order drive, yaw, shoulder, elbow, wrist, roll"""
        _require_plugin()
        names, stiffnesses, dampings, force_limits, armatures = robotics_wrapper.getJointServos()
        return [FruitHarvestJointServo(n, float(s), float(d), float(f), float(a)) for n, s, d, f, a in zip(names, stiffnesses, dampings, force_limits, armatures)]

    @staticmethod
    def getCupFace() -> vec3:
        """The center of the cup's mouth in the frame of the robot's tool link; the cup's axis is the tool's x axis"""
        _require_plugin()
        return vec3(*robotics_wrapper.getCupFace())

    @staticmethod
    def chooseCandidateFruit(articulation, parameters: Optional[FruitHarvestTaskParameters] = None) -> List[int]:
        """The candidate fruit of a tree (a PlantArticulation): the reachable fruit nearest the robot, at most candidates_per_tree. Raises if there are none."""
        _require_plugin()
        parameters = parameters if parameters is not None else FruitHarvestTaskParameters()
        return FruitHarvestTask._native("chooseCandidateFruit()", robotics_wrapper.chooseCandidateFruit, _articulation_pointer(articulation), parameters._to_c())

    @staticmethod
    def chooseFlexibleInternodes(articulation, candidates: Sequence[int], parameters: Optional[FruitHarvestTaskParameters] = None) -> List[int]:
        """The internodes simulated as flexible: flexible_internodes_per_candidate behind each candidate fruit"""
        _require_plugin()
        parameters = parameters if parameters is not None else FruitHarvestTaskParameters()
        return FruitHarvestTask._native("chooseFlexibleInternodes()", robotics_wrapper.chooseFlexibleInternodes, _articulation_pointer(articulation), list(candidates), parameters._to_c())

    @staticmethod
    def plantArticulationParameters(parameters: Optional[FruitHarvestTaskParameters] = None):
        """The physical properties of the trees' wood and fruit (a USDExportParameters), as the task builds them"""
        from .PhysicsEngine import USDExportParameters
        _require_plugin()
        parameters = parameters if parameters is not None else FruitHarvestTaskParameters()
        return USDExportParameters._from_c(FruitHarvestTask._native("plantArticulationParameters()", robotics_wrapper.plantArticulationParameters, parameters._to_c()))

    @staticmethod
    def getObservationSize() -> int:
        """Values in each copy's observation (26)"""
        return robotics_wrapper.getObservationSize()

    @staticmethod
    def getActionSize() -> int:
        """Values in each copy's action (4)"""
        return robotics_wrapper.getActionSize()

    def getCopyCount(self) -> int:
        """Number of parallel simulations (copies) of all trees"""
        return self._copies

    def getMaxControlSteps(self) -> int:
        """Control steps after which an episode times out"""
        return self._call("getMaxControlSteps()", robotics_wrapper.getMaxControlSteps)

    def getParameters(self) -> FruitHarvestTaskParameters:
        """The settings the task was built with"""
        return FruitHarvestTaskParameters._from_c(self._call("getParameters()", robotics_wrapper.getParameters))

    # ---------------------------------------------------------------- episodes

    def reset(self) -> np.ndarray:
        """
        Start a new episode in every copy.

        Returns:
            Observations, shape (copies, 26)
        """
        self._call("reset()", robotics_wrapper.reset, self._observations, self._copies, self._observation_size)
        return self._observations.copy()

    def step(self, actions) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Advance every copy by one control step.

        A copy whose episode ends is reset, so its row of observations is the start of its next episode, and its row of
        terminal observations holds how the last one ended. Rows of terminal observations of copies that go on keep their
        previous values.

        Args:
            actions: Shape (copies, 4), values in [-1, 1]

        Returns:
            (observations (copies, 26), rewards (copies,), outcomes (copies,) as FruitHarvestOutcome values, terminal observations (copies, 26))
        """
        action_array = np.ascontiguousarray(actions, dtype=np.float32)
        if action_array.size != self._copies * self._action_size:
            raise ValueError(f"step(): actions must have shape ({self._copies}, {self._action_size}), got {np.shape(actions)}")
        self._call("step()", robotics_wrapper.step, action_array.reshape(-1), self._observations, self._rewards, self._outcomes, self._terminal_observations, self._copies,
                   self._observation_size, self._action_size)
        return self._observations.copy(), self._rewards.copy(), self._outcomes.copy(), self._terminal_observations.copy()

    def setNearStartFraction(self, fraction: float) -> None:
        """Start this share (0 to 1) of episodes with the cup a few centimeters short of its fruit, for training only. Applies from each copy's next episode."""
        _check_number("setNearStartFraction", "fraction", fraction)
        self._call("setNearStartFraction()", robotics_wrapper.setNearStartFraction, fraction)

    def setFollowThrough(self, control_steps: int) -> None:
        """For showing: after a success, go on for this many control steps with the cup backing away from the tree. Not for training or evaluation."""
        _check_number("setFollowThrough", "control_steps", control_steps, minimum=0, integer=True)
        self._call("setFollowThrough()", robotics_wrapper.setFollowThrough, control_steps)

    def getLastEpisode(self, copy: int) -> FruitHarvestEpisodeRecord:
        """The record of a copy's last finished episode. Raises if the copy has not finished one."""
        copy = self._check_copy(copy, "getLastEpisode()")
        return FruitHarvestEpisodeRecord._from_c(self._call("getLastEpisode()", robotics_wrapper.getLastEpisode, copy))

    def getTargetFruitPosition(self, copy: int) -> vec3:
        """Where the fruit a copy is picking settled when its tree was built"""
        copy = self._check_copy(copy, "getTargetFruitPosition()")
        return vec3(*self._call("getTargetFruitPosition()", robotics_wrapper.getTargetFruitPosition, copy))

    # ---------------------------------------------------------------- wrist camera (needs the visualizer plug-in)

    def enableWristCamera(self, width: int, height: int) -> None:
        """Add a camera on the robot's wrist to every tree. Call it on the thread that will render. It cannot be used with the movie cameras."""
        _check_number("enableWristCamera", "width", width, minimum=1, integer=True)
        _check_number("enableWristCamera", "height", height, minimum=1, integer=True)
        with _robotics_working_directory():
            self._call("enableWristCamera()", robotics_wrapper.enableWristCamera, width, height)
        self._claim_render_thread()
        self._wrist_image_size = (int(height), int(width))

    def renderWristCameras(self) -> np.ndarray:
        """
        Render the wrist camera of every copy.

        Returns:
            Images, shape (copies, height, width, 3), uint8 RGB, the first row at the top
        """
        self._check_render_thread("renderWristCameras()")
        if self._wrist_image_size is None:
            raise FruitHarvestTaskError("renderWristCameras(): call enableWristCamera() first.")
        height, width = self._wrist_image_size
        images = np.empty((self._copies, height, width, 3), np.uint8)
        self._call("renderWristCameras()", robotics_wrapper.renderWristCameras, images)
        return images

    def saveWristCameraImage(self, copy: int, filename: str) -> None:
        """Render the wrist camera of one copy and write it to an image file (JPEG or PNG, by the file's extension)"""
        copy = self._check_copy(copy, "saveWristCameraImage()")
        self._check_render_thread("saveWristCameraImage()")
        self._call("saveWristCameraImage()", robotics_wrapper.saveWristCameraImage, copy, str(filename))

    def measureWristCameraView(self, copy: int) -> FruitHarvestCameraView:
        """Measure what the wrist camera of a copy sees. Slow, since it renders the image again: for understanding a policy, not for training."""
        copy = self._check_copy(copy, "measureWristCameraView()")
        self._check_render_thread("measureWristCameraView()")
        return FruitHarvestCameraView._from_c(self._call("measureWristCameraView()", robotics_wrapper.measureWristCameraView, copy))

    # ---------------------------------------------------------------- showing simulations from outside

    def getPlantLinkCount(self, copy: int) -> int:
        """Number of links of the tree simulated by a copy"""
        copy = self._check_copy(copy, "getPlantLinkCount()")
        return self._call("getPlantLinkCount()", robotics_wrapper.getPlantLinkCount, copy)

    def getPlantLinkNames(self, copy: int) -> List[str]:
        """Names of the links of the tree simulated by a copy, parents first"""
        copy = self._check_copy(copy, "getPlantLinkNames()")
        return self._call("getPlantLinkNames()", robotics_wrapper.getPlantLinkNames, copy)

    def getRestLinkPoses(self, copy: int) -> np.ndarray:
        """The rest pose of every link of the tree simulated by a copy: shape (links, 7), x, y, z, qw, qx, qy, qz in the world frame"""
        copy = self._check_copy(copy, "getRestLinkPoses()")
        return self._call("getRestLinkPoses()", robotics_wrapper.getRestLinkPoses, copy, self.getPlantLinkCount(copy))

    def getDisplayState(self, copy: int, last_episode: bool = False) -> Tuple[np.ndarray, np.ndarray]:
        """
        The pose of a copy, for showing it.

        Args:
            copy: Copy
            last_episode: The pose as the copy's last finished episode ended, rather than now

        Returns:
            (link poses (links, 7) as getRestLinkPoses() gives them, NaN for a link without a body of its own;
             robot joints (6,): the drive in meters, the others in degrees)
        """
        copy = self._check_copy(copy, "getDisplayState()")
        return self._call("getDisplayState()", robotics_wrapper.getDisplayState, copy, bool(last_episode), self.getPlantLinkCount(copy), ROBOT_JOINT_COUNT)

    def addMovieScenery(self, neighbors_each_side: int, trellis: bool) -> None:
        """Draw the rest of the row around each tree, for movies. None of it is simulated. Call it before enabling a camera."""
        _check_number("addMovieScenery", "neighbors_each_side", neighbors_each_side, minimum=0, integer=True)
        with _robotics_working_directory():
            self._call("addMovieScenery()", robotics_wrapper.addMovieScenery, neighbors_each_side, bool(trellis))

    def enableMovieCamera(self, width: int, height: int) -> None:
        """Add a camera for showing each tree from outside (needs the visualizer plug-in). Call it on the thread that will render. It cannot be used with the wrist camera."""
        _check_number("enableMovieCamera", "width", width, minimum=1, integer=True)
        _check_number("enableMovieCamera", "height", height, minimum=1, integer=True)
        with _robotics_working_directory():
            self._call("enableMovieCamera()", robotics_wrapper.enableMovieCamera, width, height)
        self._claim_render_thread()
        self._movie_image_size = (int(height), int(width))

    def _movie_image(self, method_name: str) -> np.ndarray:
        self._check_render_thread(method_name)
        if self._movie_image_size is None:
            raise FruitHarvestTaskError(f"{method_name}: call enableMovieCamera() first.")
        height, width = self._movie_image_size
        return np.empty((height, width, 3), np.uint8)

    def renderMovieFrame(self, copy: int, link_poses, robot_joints, eye: vec3, look_at: vec3) -> np.ndarray:
        """
        Render a copy from eye looking at look_at, with its tree in the given link poses and the robot at the given joint positions, as getDisplayState() gives them.

        This leaves the copy in the pose shown, so a task used for this should only be used for showing.

        Returns:
            Image, shape (height, width, 3), uint8 RGB, the first row at the top
        """
        copy = self._check_copy(copy, "renderMovieFrame()")
        if not isinstance(eye, vec3):
            raise ValueError(f"Eye must be a vec3, got {type(eye).__name__}")
        if not isinstance(look_at, vec3):
            raise ValueError(f"Look_at must be a vec3, got {type(look_at).__name__}")
        image = self._movie_image("renderMovieFrame()")
        self._call("renderMovieFrame()", robotics_wrapper.renderMovieFrame, copy, link_poses, robot_joints, eye.to_list(), look_at.to_list(), image)
        return image

    def renderWristFrame(self, copy: int, link_poses, robot_joints) -> np.ndarray:
        """As renderMovieFrame(), seen from where the wrist camera would be, with its field of view and the movie camera's image size"""
        copy = self._check_copy(copy, "renderWristFrame()")
        image = self._movie_image("renderWristFrame()")
        self._call("renderWristFrame()", robotics_wrapper.renderWristFrame, copy, link_poses, robot_joints, image)
        return image

    def enableRadiationMovieCameras(self, width: int, height: int, wrist_width: int, wrist_height: int, antialiasing_samples: int = 64, periodic_repeats: int = 0,
                                    row_repeats: int = 0) -> None:
        """
        Draw movies with radiation cameras rather than the visualizer (needs the radiation and leafoptics plug-ins, and an RTX-class GPU).

        Adds a camera from outside of width by height pixels and one on the wrist of wrist_width by wrist_height, each tracing
        antialiasing_samples rays per pixel. Call it after addMovieScenery(), and instead of enableMovieCamera(). A 1280 x 720
        frame takes tens of seconds.
        """
        for name, value in (("width", width), ("height", height), ("wrist_width", wrist_width), ("wrist_height", wrist_height), ("antialiasing_samples", antialiasing_samples)):
            _check_number("enableRadiationMovieCameras", name, value, minimum=1, integer=True)
        for name, value in (("periodic_repeats", periodic_repeats), ("row_repeats", row_repeats)):
            _check_number("enableRadiationMovieCameras", name, value, minimum=0, integer=True)
        with _robotics_working_directory():
            self._call("enableRadiationMovieCameras()", robotics_wrapper.enableRadiationMovieCameras, width, height, wrist_width, wrist_height, antialiasing_samples, periodic_repeats,
                       row_repeats)
        self._claim_render_thread()

    def renderRadiationMovieFrame(self, copy: int, link_poses, robot_joints, eye: vec3, look_at: vec3, directory: str) -> Tuple[str, str]:
        """
        As renderMovieFrame(), with the radiation cameras: renders the view from eye looking at look_at and the wrist camera's view of the
        same pose, and writes them as JPEG images in directory.

        Returns:
            (path of the image from outside, path of the wrist camera's image)
        """
        copy = self._check_copy(copy, "renderRadiationMovieFrame()")
        if not isinstance(eye, vec3):
            raise ValueError(f"Eye must be a vec3, got {type(eye).__name__}")
        if not isinstance(look_at, vec3):
            raise ValueError(f"Look_at must be a vec3, got {type(look_at).__name__}")
        self._check_render_thread("renderRadiationMovieFrame()")
        directory = str(Path(directory).resolve())
        with _robotics_working_directory():
            return self._call("renderRadiationMovieFrame()", robotics_wrapper.renderRadiationMovieFrame, copy, link_poses, robot_joints, eye.to_list(), look_at.to_list(), directory)

    # ---------------------------------------------------------------- lifetime

    def getNativePtr(self):
        """The native FruitHarvestTask pointer"""
        return self._task

    def destroy(self) -> None:
        """Free the native task and its simulations now"""
        if self._task is not None:
            robotics_wrapper.destroyFruitHarvestTask(self._task)
            self._task = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.destroy()

    def __del__(self):
        if getattr(self, '_task', None) is not None:
            try:
                self.destroy()
            except Exception as e:
                import warnings
                warnings.warn(f"Error in FruitHarvestTask.__del__: {e}")
