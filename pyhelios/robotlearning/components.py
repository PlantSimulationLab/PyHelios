"""
Components a task attaches to its robots and plants. Each is created in every variant once the variant's engine is initialized, and
read over every copy at once. VacuumCup and ProtectiveStop also run every physics step in native code.
"""

from typing import Optional, Sequence

import numpy as np

from .. import Robotics
from ..FruitHarvestTask import VacuumCupParameters
from ..PhysicsEngine import ContactSensor, NearestPlantOrgan as _NearestPlantOrgan, PlantArticulationLinkType
from ..wrappers.DataTypes import vec3
from .scene import View, PlantView, RobotView

# The organs NearestPlantOrgan can search: those simulated as capsules
_ORGANS = {
    "wood": PlantArticulationLinkType.INTERNODE,
    "internode": PlantArticulationLinkType.INTERNODE,
    "petiole": PlantArticulationLinkType.PETIOLE,
    "peduncle": PlantArticulationLinkType.PEDUNCLE,
}


def _articulation_rows(env, plant) -> np.ndarray:
    """One articulation ID per copy: a PlantView's in each copy's variant, or one ID given for every copy"""
    if isinstance(plant, PlantView):
        return plant._articulation_rows()
    if isinstance(plant, (int, np.integer)) and not isinstance(plant, bool) and plant >= 0:
        return np.full(env.num_envs, int(plant), np.uint32)
    raise ValueError(f"plant must be a PlantView or an articulation ID, got {type(plant).__name__}")


class _ComponentSpec:
    """How to build a component in each variant; RobotView.add() turns it into a view"""

    view_class = None

    def _declare(self, robot: RobotView):
        scene = robot._current_scene
        view = scene._declare(self.view_class, f"{robot.name}.{type(self).__name__}")
        view._robot = robot
        view._specs.append(self)
        scene._builder.pending.append((scene.variant_index, view, self))
        return view


class _ComponentView(View):
    def __init__(self, name):
        super().__init__(name)
        self._specs = []
        self._robot = None
        #: Whether the native component runs every physics step in the control loop
        self.in_control_loop = False


class VacuumCupView(_ComponentView):
    """A vacuum cup on every copy's robot"""

    def __init__(self, name):
        super().__init__(name)
        self.in_control_loop = True

    def _instantiate(self, scene):
        spec = self._specs[scene.variant_index]
        robot = self._robot.per_variant[scene.variant_index]
        self.per_variant.append(Robotics.VacuumCup(robot, spec.body, spec.face_center, spec.face_normal, spec.parameters))

    def point(self) -> np.ndarray:
        """The center of the cup's mouth in every copy (shape (copies, 3))"""
        return Robotics.VacuumCup.getFacePositionAll(self.env.simulations, self.per_variant)

    def axis(self) -> np.ndarray:
        return Robotics.VacuumCup.getAxisAll(self.env.simulations, self.per_variant)

    def off_axis(self) -> np.ndarray:
        """Offset of the target from the cup's axis"""
        return Robotics.VacuumCup.getOffAxisAll(self.env.simulations, self.per_variant)

    def gripped(self) -> np.ndarray:
        return Robotics.VacuumCup.isGrippedAll(self.env.simulations, self.per_variant)

    def seal_broken(self) -> np.ndarray:
        return Robotics.VacuumCup.isSealBrokenAll(self.env.simulations, self.per_variant)

    def seal_load(self) -> np.ndarray:
        """The seal's load as a fraction of what breaks it"""
        return Robotics.VacuumCup.getSealLoadAll(self.env.simulations, self.per_variant)

    def seal_gap(self) -> np.ndarray:
        return Robotics.VacuumCup.getSealGapAll(self.env.simulations, self.per_variant)

    def release(self, ids) -> None:
        """Let go of whatever the given copies' cups hold"""
        env = self.env
        for copy in np.asarray(ids, dtype=np.int64).reshape(-1):
            self.per_variant[int(env.copy_variants[copy])].release(int(env.copy_instances[copy]))

    def set_target(self, ids, plant, links) -> None:
        """The link each of the given copies' cups seals on, of a plant (PlantView) or an articulation (its ID)"""
        ids = np.asarray(ids, dtype=np.int64).reshape(-1)
        Robotics.VacuumCup.setTargetFor(self.env.simulations, self.per_variant, ids, _articulation_rows(self.env, plant)[ids], np.asarray(links).reshape(-1))


class VacuumCup(_ComponentSpec):
    """A vacuum cup on a body of the robot, with its mouth at face_center facing face_normal in the body's frame"""

    view_class = VacuumCupView

    def __init__(self, body: str, face_center: vec3, face_normal: vec3 = None, parameters: Optional[VacuumCupParameters] = None):
        face_normal = face_normal if face_normal is not None else vec3(1, 0, 0)
        if not isinstance(body, str):
            raise ValueError(f"Body must be a str, got {type(body).__name__}")
        if not isinstance(face_center, vec3):
            raise ValueError(f"Face_center must be a vec3, got {type(face_center).__name__}")
        if not isinstance(face_normal, vec3):
            raise ValueError(f"Face_normal must be a vec3, got {type(face_normal).__name__}")
        if parameters is not None:
            if not isinstance(parameters, VacuumCupParameters):
                raise ValueError(f"Parameters must be a VacuumCupParameters, got {type(parameters).__name__}")
            parameters.validate()
        self.body = body
        self.face_center = face_center
        self.face_normal = face_normal
        self.parameters = parameters


class ParallelGripperView(_ComponentView):
    """A parallel gripper on every copy's robot"""

    def __init__(self, name):
        super().__init__(name)
        self.in_control_loop = True

    def _instantiate(self, scene):
        spec = self._specs[scene.variant_index]
        robot = self._robot.per_variant[scene.variant_index]
        self.per_variant.append(Robotics.ParallelGripper(robot, spec.body, spec.grasp_point, spec.approach_axis, spec.finger_joints, spec.parameters))

    def point(self) -> np.ndarray:
        """The grasp point between the fingers in every copy (shape (copies, 3))"""
        return Robotics.ParallelGripper.getGraspPositionAll(self.env.simulations, self.per_variant)

    def axis(self) -> np.ndarray:
        """The approach axis in every copy"""
        return Robotics.ParallelGripper.getAxisAll(self.env.simulations, self.per_variant)

    def target_distance(self) -> np.ndarray:
        """Distance from the grasp point to the target's center"""
        return Robotics.ParallelGripper.getTargetDistanceAll(self.env.simulations, self.per_variant)

    def holding(self) -> np.ndarray:
        return Robotics.ParallelGripper.isHoldingAll(self.env.simulations, self.per_variant)

    def slipped(self) -> np.ndarray:
        return Robotics.ParallelGripper.hasSlippedAll(self.env.simulations, self.per_variant)

    def grip_load(self) -> np.ndarray:
        """The grip's load as a fraction of what makes the target slip"""
        return Robotics.ParallelGripper.getGripLoadAll(self.env.simulations, self.per_variant)

    def pull_force(self) -> np.ndarray:
        return Robotics.ParallelGripper.getPullForceAll(self.env.simulations, self.per_variant)

    def release(self, ids) -> None:
        """Open the given copies' grippers and let go of what they hold"""
        env = self.env
        for copy in np.asarray(ids, dtype=np.int64).reshape(-1):
            self.per_variant[int(env.copy_variants[copy])].release(int(env.copy_instances[copy]))

    def set_target(self, ids, plant, links) -> None:
        """The link each of the given copies' grippers can grasp, of a plant (PlantView) or an articulation (its ID)"""
        ids = np.asarray(ids, dtype=np.int64).reshape(-1)
        Robotics.ParallelGripper.setTargetFor(self.env.simulations, self.per_variant, ids, _articulation_rows(self.env, plant)[ids], np.asarray(links).reshape(-1))


class ParallelGripper(_ComponentSpec):
    """A two-finger gripper on a body of the robot, grasping at grasp_point and approaching along approach_axis in the body's frame, driving the given finger joints"""

    view_class = ParallelGripperView

    def __init__(self, body: str, grasp_point: vec3, approach_axis: vec3 = None, finger_joints: Sequence[str] = (), parameters: Optional[Robotics.ParallelGripperParameters] = None):
        approach_axis = approach_axis if approach_axis is not None else vec3(0, 0, 1)
        if not isinstance(body, str):
            raise ValueError(f"Body must be a str, got {type(body).__name__}")
        if not isinstance(grasp_point, vec3):
            raise ValueError(f"Grasp_point must be a vec3, got {type(grasp_point).__name__}")
        if not isinstance(approach_axis, vec3):
            raise ValueError(f"Approach_axis must be a vec3, got {type(approach_axis).__name__}")
        if isinstance(finger_joints, (str, bytes)) or not all(isinstance(j, str) for j in finger_joints):
            raise ValueError("Finger_joints must be a sequence of joint names")
        if parameters is not None:
            if not isinstance(parameters, Robotics.ParallelGripperParameters):
                raise ValueError(f"Parameters must be a ParallelGripperParameters, got {type(parameters).__name__}")
            parameters.validate()
        self.body = body
        self.grasp_point = grasp_point
        self.approach_axis = approach_axis
        self.finger_joints = list(finger_joints)
        self.parameters = parameters


class ContactByOrganView(_ComponentView):
    """Contact forces on every copy's robot, split by what it touches (plant organs by label, the target, boxes, other bodies)"""

    def _instantiate(self, scene):
        spec = self._specs[scene.variant_index]
        sensor = ContactSensor(scene.engine, self._robot.prefix + spec.body)
        sensor.prepareInstances()
        self.per_variant.append(sensor)

    @property
    def partner_names(self):
        return self.per_variant[0].getPartnerNames()

    def total_force(self, excluded: Sequence[str] = ()) -> np.ndarray:
        """Total contact force on every copy's robot (shape (copies, 3)), leaving out the excluded partners"""
        return self.env.simulations.getContactForceAll(self.per_variant, excluded)

    def force_magnitude(self, excluded: Sequence[str] = ()) -> np.ndarray:
        return np.linalg.norm(self.total_force(excluded), axis=1)

    def set_target(self, ids, plant, links) -> None:
        """Report contacts with each given copy's link, of a plant (PlantView) or an articulation (its ID), as the partner 'target'"""
        ids = np.asarray(ids, dtype=np.int64).reshape(-1)
        self.env.simulations.setContactTargetFor(self.per_variant, ids, _articulation_rows(self.env, plant)[ids], np.asarray(links).reshape(-1))


class ContactByOrgan(_ComponentSpec):
    """A contact sensor on a body of the robot and everything it carries (its root body, such as 'base', covers the whole robot)"""

    view_class = ContactByOrganView

    def __init__(self, body: str):
        if not isinstance(body, str):
            raise ValueError(f"Body must be a str, got {type(body).__name__}")
        self.body = body


class ProtectiveStopView(_ComponentView):
    """A protective stop in every copy: ends the control step when the robot presses on anything but its target too hard"""

    def __init__(self, name):
        super().__init__(name)
        self.in_control_loop = True

    def _instantiate(self, scene):
        spec = self._specs[scene.variant_index]
        sensor = spec.contact.per_variant[scene.variant_index]
        self.per_variant.append(Robotics.ProtectiveStop(sensor, spec.limit, spec.ignored))

    def stopped(self) -> np.ndarray:
        return Robotics.ProtectiveStop.isStoppedAll(self.env.simulations, self.per_variant)

    def peak_force(self) -> np.ndarray:
        """Largest contact force of the last control step"""
        return Robotics.ProtectiveStop.getPeakForceAll(self.env.simulations, self.per_variant)


class ProtectiveStop(_ComponentSpec):
    view_class = ProtectiveStopView

    def __init__(self, contact: ContactByOrganView, limit: float, ignored: Sequence[str] = ("target",)):
        if not isinstance(contact, ContactByOrganView):
            raise ValueError(f"contact must be the view a ContactByOrgan returned, got {type(contact).__name__}")
        self.contact = contact
        self.limit = limit
        self.ignored = tuple(ignored)


class NearestOrgan:
    """
    The organ of a kind nearest each copy's point: for observations such as the wood behind a fruit. With live=False it searches the
    plant's rest shape (faster); with live=True it searches the plant where it is now in each copy, so it follows wood that bends.
    """

    def __init__(self, plant: PlantView, organ: str = "wood", live: bool = False):
        if not isinstance(plant, PlantView):
            raise ValueError(f"plant must be a PlantView, got {type(plant).__name__}")
        if organ not in _ORGANS:
            raise ValueError(f"organ must be one of {sorted(_ORGANS)}, got '{organ}'")
        if not isinstance(live, bool):
            raise ValueError(f"live must be a bool, got {type(live).__name__}")
        self.plant = plant
        self.organ = organ
        self.live = live
        self._finders = {}

    def _finder(self, variant: int) -> _NearestPlantOrgan:
        if variant not in self._finders:
            self._finders[variant] = _NearestPlantOrgan(self.plant.articulations[variant], _ORGANS[self.organ])
        return self._finders[variant]

    def offset(self, points) -> np.ndarray:
        """Offset from each copy's point (shape (copies, 3)) to the nearest organ's axis"""
        env = self.plant.env
        points = np.asarray(points, np.float32).reshape(-1, 3)
        if self.live:
            finders = [self._finder(variant) for variant in range(env.variant_count)]
            _, offsets, _ = env.simulations.nearestPlantOrganFindLiveAll(finders, self.plant._articulation_rows(), points)
            return offsets
        result = np.empty_like(points)
        for variant in range(env.variant_count):
            rows = np.flatnonzero(env.copy_variants == variant)
            if rows.size:
                _, offsets, _ = self._finder(variant).find(points[rows])
                result[rows] = offsets
        return result
