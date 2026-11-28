"""
Actions a task's define_actions() returns. Each turns numbers of every copy's row of actions into motion, in native code, every
physics step.
"""

from typing import Optional, Sequence

from .. import Robotics
from ..wrappers.DataTypes import vec2, vec3
from .scene import View, RobotView
from .components import VacuumCupView


def _require_robot(robot) -> None:
    if not isinstance(robot, RobotView):
        raise ValueError(f"Robot must be the view Scene.add_robot() returned, got {type(robot).__name__}")


class ActionView(View):
    """An action in every variant"""

    def __init__(self, name: str):
        super().__init__(name)

    @property
    def size(self) -> int:
        return self.per_variant[0].getActionSize()


class ToolVelocityAction(ActionView):
    """
    Three numbers in [-1, 1]: the tool's velocity as a fraction of max_speed, reached through inverse kinematics, with a target that
    cannot lead the tool by more than max_lead.

    Args:
        robot: The robot
        max_speed: Fastest tool speed in m/s
        max_lead: Farthest in meters the target can lead the tool
        locked_joints: Joints the inverse kinematics leaves where they are
        axis: Keep the tool pointing along this axis
        axis_away_from_pivot: (pivot, slide joint): keep the tool level and pointing away from a vertical axis through pivot, which moves with the slide joint
    """

    def __init__(self, robot: RobotView, max_speed: float, max_lead: float = 0.05, locked_joints: Sequence[str] = (), axis: Optional[vec3] = None, axis_away_from_pivot=None):
        _require_robot(robot)
        if axis is not None and not isinstance(axis, vec3):
            raise ValueError(f"Axis must be a vec3, got {type(axis).__name__}")
        if axis_away_from_pivot is not None:
            if not (isinstance(axis_away_from_pivot, (tuple, list)) and len(axis_away_from_pivot) == 2 and isinstance(axis_away_from_pivot[0], vec3) and isinstance(axis_away_from_pivot[1], str)):
                raise ValueError(f"Axis_away_from_pivot must be (pivot as a vec3, slide joint name), got {axis_away_from_pivot!r}")
        super().__init__(f"{robot.name}.ToolVelocityAction")
        self.robot = robot
        self.max_speed = max_speed
        self.max_lead = max_lead
        self.locked_joints = list(locked_joints)
        self.axis = axis
        self.axis_away_from_pivot = axis_away_from_pivot

    def _instantiate(self, scene):
        action = Robotics.ToolVelocityAction(self.robot.per_variant[scene.variant_index], self.max_speed, self.max_lead)
        if self.locked_joints:
            action.setLockedJoints(self.locked_joints)
        if self.axis is not None:
            action.setToolAxis(self.axis)
        if self.axis_away_from_pivot is not None:
            pivot, slide_joint = self.axis_away_from_pivot
            action.setToolAxisAwayFromPivot(pivot, slide_joint)
        self.per_variant.append(action)

    def target(self):
        return Robotics.ToolVelocityAction.getTargetAll(self.env.simulations, self.per_variant)


class GripAction(ActionView):
    """One number: a positive value seals the cup if it can; with release_unless_positive, anything else releases it"""

    def __init__(self, cup: VacuumCupView, release_unless_positive: bool = False):
        if not isinstance(cup, VacuumCupView):
            raise ValueError(f"cup must be the view a VacuumCup returned, got {type(cup).__name__}")
        super().__init__(f"{cup.name}.GripAction")
        self.cup = cup
        self.release_unless_positive = release_unless_positive

    def _instantiate(self, scene):
        self.per_variant.append(Robotics.VacuumCupGripAction(self.cup.per_variant[scene.variant_index], self.release_unless_positive))


class GraspAction(ActionView):
    """One number: a positive value closes the gripper on a centred target; with release_unless_positive (the default), anything else opens it"""

    def __init__(self, gripper, release_unless_positive: bool = True):
        from .components import ParallelGripperView
        if not isinstance(gripper, ParallelGripperView):
            raise ValueError(f"gripper must be the view a ParallelGripper returned, got {type(gripper).__name__}")
        super().__init__(f"{gripper.name}.GraspAction")
        self.gripper = gripper
        self.release_unless_positive = release_unless_positive

    def _instantiate(self, scene):
        self.per_variant.append(Robotics.ParallelGripperAction(self.gripper.per_variant[scene.variant_index], self.release_unless_positive))


class JointPositionAction(ActionView):
    """One number per joint in [-1, 1], scaled to the joint's range (or the given ranges) as its servo target"""

    def __init__(self, robot: RobotView, joints: Sequence[str], ranges: Optional[Sequence[vec2]] = None):
        _require_robot(robot)
        if ranges is not None:
            for r in ranges:
                if not isinstance(r, vec2):
                    raise ValueError(f"Ranges must hold vec2, got {type(r).__name__}")
        super().__init__(f"{robot.name}.JointPositionAction")
        self.robot = robot
        self.joints = list(joints)
        self.ranges = ranges

    def _instantiate(self, scene):
        self.per_variant.append(Robotics.JointPositionAction(self.robot.per_variant[scene.variant_index], self.joints, self.ranges))


class JointVelocityAction(ActionView):
    """One number per joint in [-1, 1]: its velocity as a fraction of its max speed"""

    def __init__(self, robot: RobotView, joints: Sequence[str], max_speeds: Sequence[float], max_leads: Sequence[float]):
        _require_robot(robot)
        super().__init__(f"{robot.name}.JointVelocityAction")
        self.robot = robot
        self.joints = list(joints)
        self.max_speeds = list(max_speeds)
        self.max_leads = list(max_leads)

    def _instantiate(self, scene):
        self.per_variant.append(Robotics.JointVelocityAction(self.robot.per_variant[scene.variant_index], self.joints, self.max_speeds, self.max_leads))


class BaseVelocityAction(ActionView):
    """Three numbers in [-1, 1]: forward speed, sideways speed and turn rate of a mobile base on planar joints, in the base's own frame"""

    def __init__(self, robot: RobotView, x_joint: str, y_joint: str, yaw_joint: str, max_speed: float, max_lateral_speed: float, max_turn_rate: float,
                 max_lead: float = 0.2, max_turn_lead: float = 30.0):
        _require_robot(robot)
        super().__init__(f"{robot.name}.BaseVelocityAction")
        self.robot = robot
        self.joints = (x_joint, y_joint, yaw_joint)
        self.limits = (max_speed, max_lateral_speed, max_turn_rate, max_lead, max_turn_lead)

    def _instantiate(self, scene):
        self.per_variant.append(Robotics.BaseVelocityAction(self.robot.per_variant[scene.variant_index], *self.joints, *self.limits))
