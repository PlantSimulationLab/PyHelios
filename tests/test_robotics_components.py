"""
Tests for the robots and components of the robotics plug-in: Robot, VacuumCup, ParallelGripper, ToolVelocityAction, ProtectiveStop, joint actions,
ControlLoop, ParallelRobotSimulations and RobotCamera. Mirrors helios-core/plugins/robotics/tests/selfTest.cpp with its planar arm.
"""

import os
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pytest

from pyhelios import (
    Context,
    PhysicsEngineError,
    PhysicsEngine,
    PhysicsArticulation,
    PhysicsLink,
    PhysicsCollisionShape,
    PhysicsJointType,
    PhysicsShapeType,
    ContactSensor,
    Robot,
    RoboticsError,
    VacuumCup,
    VacuumCupGripAction,
    VacuumCupParameters,
    ParallelGripper,
    ParallelGripperAction,
    ParallelGripperParameters,
    ToolVelocityAction,
    ProtectiveStop,
    JointPositionAction,
    JointVelocityAction,
    BaseVelocityAction,
    ControlLoop,
    ParallelRobotSimulations,
    RobotCamera,
    RobotCameraParameters,
)
from pyhelios.types import vec2, vec3, RGBcolor

REPO_ROOT = Path(__file__).resolve().parent.parent

# A planar arm that swings in the x-z plane about y: hinge at the origin, 0.4 m upper link, 0.3 m forearm with a 0.05 m tool body.
# At zero joint angles it lies along +x. A slide along y moves the whole arm.
PLANAR_ARM_URDF = """<?xml version="1.0"?>
<robot name="planar_arm">
  <mujoco><compiler fusestatic="false" discardvisual="true"/></mujoco>
  <link name="base"><inertial><mass value="5"/><inertia ixx="0.1" iyy="0.1" izz="0.1" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="carriage"><inertial><mass value="1"/><inertia ixx="0.01" iyy="0.01" izz="0.01" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="upper"><inertial><origin xyz="0.2 0 0"/><mass value="1"/><inertia ixx="0.001" iyy="0.01" izz="0.01" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="forearm"><inertial><origin xyz="0.15 0 0"/><mass value="0.5"/><inertia ixx="0.001" iyy="0.005" izz="0.005" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="tool">
    <inertial><origin xyz="0.05 0 0"/><mass value="0.2"/><inertia ixx="0.0001" iyy="0.0005" izz="0.0005" ixy="0" ixz="0" iyz="0"/></inertial>
    <collision><origin xyz="0.05 0 0"/><geometry><sphere radius="0.04"/></geometry></collision>
  </link>
  <joint name="slide" type="prismatic"><parent link="base"/><child link="carriage"/><axis xyz="0 1 0"/><limit lower="-1" upper="1" effort="500" velocity="1"/></joint>
  <joint name="shoulder" type="revolute"><parent link="carriage"/><child link="upper"/><axis xyz="0 -1 0"/><limit lower="-1.5" upper="1.5" effort="100" velocity="2"/></joint>
  <joint name="elbow" type="revolute"><origin xyz="0.4 0 0"/><parent link="upper"/><child link="forearm"/><axis xyz="0 -1 0"/><limit lower="-2.5" upper="2.5" effort="100" velocity="2"/></joint>
  <joint name="wrist" type="revolute"><origin xyz="0.3 0 0"/><parent link="forearm"/><child link="tool"/><axis xyz="0 -1 0"/><limit lower="-2" upper="2" effort="100" velocity="2"/></joint>
</robot>
"""


# The planar arm with two fingers on its tool body that slide along z about (0.2, 0, 0), clear of the tool's collision sphere
GRIPPER_ARM_URDF = PLANAR_ARM_URDF.replace("</robot>", """  <link name="finger_left"><inertial><mass value="0.02"/><inertia ixx="1e-6" iyy="1e-6" izz="1e-6" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="finger_right"><inertial><mass value="0.02"/><inertia ixx="1e-6" iyy="1e-6" izz="1e-6" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <joint name="finger_left_joint" type="prismatic"><origin xyz="0.2 0 0"/><parent link="tool"/><child link="finger_left"/><axis xyz="0 0 1"/><limit lower="0" upper="0.04" effort="70" velocity="0.2"/></joint>
  <joint name="finger_right_joint" type="prismatic"><origin xyz="0.2 0 0"/><parent link="tool"/><child link="finger_right"/><axis xyz="0 0 -1"/><limit lower="0" upper="0.04" effort="70" velocity="0.2"/></joint>
</robot>""")


def write_arm(directory) -> str:
    path = Path(directory) / "planar_arm.urdf"
    path.write_text(PLANAR_ARM_URDF)
    return str(path)


def add_arm_servos(robot: Robot) -> None:
    robot.addJointServo("slide", 5000.0, 500.0, 0.0, 5.0)
    robot.addJointServo("shoulder", 500.0, 50.0, 0.0, 0.5)
    robot.addJointServo("elbow", 500.0, 50.0, 0.0, 0.5)
    robot.addJointServo("wrist", 100.0, 10.0, 0.0, 0.1)
    robot.setTool("tool", vec3(0.1, 0, 0), vec3(1, 0, 0))


def place_tool(robot: Robot, tool_point: vec3, instance: int = 0) -> None:
    converged, joints, _, _ = robot.solveInverseKinematics(tool_point, vec3(1, 0, 0), ["slide"], instance)
    assert converged
    robot.setJointPositions(joints, instance)


def make_fruit(center: vec3, radius: float) -> PhysicsArticulation:
    root = PhysicsLink(name="root", position=vec3(center.x, center.y, center.z + 0.05), mass=0.01, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6))
    body = PhysicsLink(name="body", label="fruit", parent_index=0, position=center, mass=0.15, inertia_diagonal=vec3(5.4e-5, 5.4e-5, 5.4e-5), joint_type=PhysicsJointType.DETACHABLE,
                       anchor_in_parent=vec3(0, 0, -0.05), shapes=[PhysicsCollisionShape(type=PhysicsShapeType.SPHERE, size=vec3(radius, 0, 0))])
    return PhysicsArticulation(name="fruit", links=[root, body])


def make_branch(base: vec3, length: float, joint_stiffness: float) -> PhysicsArticulation:
    """A rod held to the world by an elastic joint, like a branch"""
    root = PhysicsLink(name="root", position=base, mass=0.01, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6))
    rod = PhysicsLink(name="rod", label="wood", parent_index=0, position=vec3(base.x, base.y, base.z + 0.5 * length), mass=0.05, inertia_diagonal=vec3(1e-4, 1e-4, 1e-5),
                      joint_type=PhysicsJointType.BALL, stiffness=joint_stiffness, damping=0.1 * joint_stiffness,
                      shapes=[PhysicsCollisionShape(type=PhysicsShapeType.CAPSULE, size=vec3(0.005, 0.5 * length, 0))])
    return PhysicsArticulation(name="branch", links=[root, rod])


class ArmScene:
    """A planar arm with a tool velocity action in a control loop, in instance_count instances"""

    def __init__(self, arm_file: str, base: vec3, instance_count: int):
        self.context = Context()
        self.engine = PhysicsEngine(self.context)
        self.engine.disableMessages()
        self.robot = Robot(self.engine, arm_file, "arm", base)
        add_arm_servos(self.robot)
        self.engine.initialize()
        self.robot.initialize()
        while self.engine.getInstanceCount() < instance_count:
            self.engine.createInstance()
        self.robot.prepareInstances()
        self.action = ToolVelocityAction(self.robot, 0.1, 0.05)
        self.action.setLockedJoints(["slide"])
        self.loop = ControlLoop(self.engine, 20)
        self.loop.addComponent(self.action)
        for instance in range(instance_count):
            place_tool(self.robot, vec3(base.x + 0.55, base.y, base.z), instance)


@pytest.fixture
def arm_file(tmp_path, check_native_library):
    return write_arm(tmp_path)


@pytest.mark.native_only
class TestRobot:

    def test_forward_kinematics_matches_the_arm(self, arm_file):
        context = Context()
        engine = PhysicsEngine(context)
        engine.disableMessages()
        base = vec3(1, 2, 0.5)
        robot = Robot(engine, arm_file, "arm", base)
        add_arm_servos(robot)
        engine.initialize()
        robot.initialize()
        assert robot.getJointNames() == ["slide", "shoulder", "elbow", "wrist"]
        assert robot.getName() == "arm"
        tool = robot.getToolPosition()
        assert (tool.x, tool.y, tool.z) == pytest.approx((1.8, 2, 0.5), abs=1e-5)
        axis = robot.getToolAxis()
        assert (axis.x, axis.y, axis.z) == pytest.approx((1, 0, 0), abs=1e-5)
        assert robot.getJointRange("shoulder").y == pytest.approx(np.degrees(1.5), rel=1e-4)

        rotated_context = Context()
        rotated_engine = PhysicsEngine(rotated_context)
        rotated_engine.disableMessages()
        rotated = Robot(rotated_engine, arm_file, "arm", base, 90.0)
        add_arm_servos(rotated)
        rotated_engine.initialize()
        rotated.initialize()
        tool = rotated.getToolPosition()
        assert (tool.x, tool.y, tool.z) == pytest.approx((1, 2.8, 0.5), abs=1e-5)

    def test_inverse_kinematics_and_servos(self, arm_file):
        scene = ArmScene(arm_file, vec3(0, 0, 0), 1)
        robot = scene.robot
        converged, joints, position_error, axis_error = robot.solveInverseKinematics(vec3(0.5, 0, 0.2), vec3(1, 0, 0), ["slide"])
        assert converged and position_error < 1e-3 and joints.shape == (4,)
        robot.setJointTargets(joints)
        scene.engine.step(1500)
        tool = robot.getToolPosition()
        assert (tool.x, tool.z) == pytest.approx((0.5, 0.2), abs=0.01)
        with pytest.raises(RoboticsError):
            robot.getJointRange("no such joint")
        with pytest.raises(ValueError):
            robot.solveInverseKinematics(RGBcolor(0.5, 0, 0.2), vec3(1, 0, 0))
        with pytest.raises(ValueError):
            robot.setJointTarget("shoulder", float("inf"))
        with pytest.raises(ValueError):
            robot.setJointPositions([0, float("nan"), 0, 0])
        with pytest.raises(ValueError):
            robot.getToolPosition(2 ** 32)

    def test_home_pose_and_reset(self, arm_file):
        scene = ArmScene(arm_file, vec3(0, 0, 0), 1)
        home = scene.robot.getJointPositions()
        scene.robot.setHomePose(home)
        scene.robot.setJointPositions(home + np.array([0, 10, 0, 0], np.float32))
        scene.robot.resetInstance(0)
        assert scene.robot.getJointPositions() == pytest.approx(home, abs=1e-3)


@pytest.mark.native_only
class TestComponents:

    def test_vacuum_cup_seals_only_when_lined_up(self, arm_file):
        context = Context()
        engine = PhysicsEngine(context)
        engine.disableMessages()
        face = vec3(0.55, 0, 0)
        radius = 0.03
        parameters = VacuumCupParameters()
        reach = radius + parameters.lip_thickness
        seat = np.sqrt(reach ** 2 - parameters.lip_radius ** 2)
        fruit = engine.addArticulation(make_fruit(vec3(face.x + seat, 0, 0), radius))
        robot = Robot(engine, arm_file, "arm")
        add_arm_servos(robot)
        engine.initialize()
        robot.initialize()
        cup = VacuumCup(robot, "tool", vec3(0.1, 0, 0), vec3(1, 0, 0), parameters)
        with pytest.raises(RoboticsError):
            cup.getSealGap()  # no target yet
        cup.setTarget(fruit, 1)
        assert cup.getSeatDistance() == pytest.approx(seat, rel=1e-4)
        place_tool(robot, vec3(face.x - 0.03, 0, 0))
        assert not cup.grip()
        place_tool(robot, face)
        assert abs(cup.getSealGap()) < 1e-3
        assert cup.grip() and cup.isGripped()
        assert cup.getAxis().x == pytest.approx(1.0, abs=1e-4)
        cup.release()
        assert not cup.isGripped()

    def test_joint_actions_have_one_number_per_joint(self, arm_file):
        scene = ArmScene(arm_file, vec3(0, 0, 0), 1)
        position = JointPositionAction(scene.robot, ["shoulder", "elbow"], [vec2(-30, 30), vec2(-60, 60)])
        velocity = JointVelocityAction(scene.robot, ["shoulder", "elbow", "wrist"], [20, 20, 20], [5, 5, 5])
        assert position.getActionSize() == 2 and velocity.getActionSize() == 3
        assert scene.action.getActionSize() == 3
        velocity.prepareInstances()
        velocity.resetInstance(0)
        with pytest.raises(ValueError):
            JointVelocityAction(scene.robot, ["shoulder"], [20, 20], [5])
        with pytest.raises(ValueError):
            JointPositionAction(scene.robot, "shoulder")

    def test_control_loop_runs_its_physics_steps(self, arm_file):
        scene = ArmScene(arm_file, vec3(0, 0, 0), 1)
        assert scene.loop.getPhysicsStepsPerControl() == 20
        assert scene.loop.getControlPeriod() == pytest.approx(0.04)
        steps, event = scene.loop.step(0)
        assert steps == 20 and not event
        assert scene.engine.getSimulationTime(0) == pytest.approx(0.04, rel=1e-4)

    def test_protective_stop_and_contact_sensor(self, arm_file):
        context = Context()
        engine = PhysicsEngine(context)
        engine.disableMessages()
        robot = Robot(engine, arm_file, "arm")
        add_arm_servos(robot)
        engine.initialize()
        robot.initialize()
        sensor = ContactSensor(engine, "arm/base")
        stop = ProtectiveStop(sensor, 20.0)
        stop.prepareInstances()
        assert stop.getForceLimit() == pytest.approx(20.0)
        assert not stop.isStopped() and stop.getPeakForce() == pytest.approx(0.0)
        assert stop.measureForce() == pytest.approx(0.0)


@pytest.mark.native_only
class TestParallelRobotSimulations:

    def test_parallel_copies_step_exactly_as_one_at_a_time(self, arm_file):
        bases = [vec3(0, 0, 0), vec3(0, 1, 0)]
        instances = 2
        parallel = [ArmScene(arm_file, b, instances) for b in bases]
        serial = [ArmScene(arm_file, b, instances) for b in bases]
        simulations = ParallelRobotSimulations(3)
        assert simulations.getThreadCount() == 3
        for scene in parallel:
            simulations.addVariant(scene.engine, scene.loop, [scene.action])
        assert simulations.getCopyCount() == 4 and simulations.getVariantCount() == 2 and simulations.getActionSize() == 3
        variants, copy_instances = simulations.getCopies()
        assert variants.tolist() == [0, 0, 1, 1] and copy_instances.tolist() == [0, 1, 0, 1]

        actions = np.array([[0, 0, 1], [0, 0, -1], [1, 0, 1], [-1, 0, 0]], np.float32)
        for _ in range(10):
            steps, events = simulations.step(actions)
            assert steps.tolist() == [20] * 4 and not events.any()
            for copy in range(4):
                scene = serial[copy // instances]
                scene.action.apply(vec3(*actions[copy].tolist()), scene.loop.getControlPeriod(), copy % instances)
                scene.loop.step(copy % instances)
        tools = Robot.getToolPositionAll(simulations, [s.robot for s in parallel])
        for copy in range(4):
            expected = serial[copy // instances].robot.getToolPosition(copy % instances)
            assert tools[copy, 0] == expected.x and tools[copy, 2] == expected.z
        assert tools[0, 2] > 0.01 and tools[1, 2] < -0.01
        joints = Robot.getJointPositionsAll(simulations, [s.robot for s in parallel])
        assert joints.shape == (4, 4)
        assert joints[3] == pytest.approx(parallel[1].robot.getJointPositions(1))

        simulations.reset([1, 2])
        assert parallel[0].engine.getSimulationTime(1) == pytest.approx(0.0)
        assert parallel[1].engine.getSimulationTime(0) == pytest.approx(0.0)
        assert parallel[0].engine.getSimulationTime(0) > 0.0

        with pytest.raises(ValueError):
            simulations.step(actions[:3])
        with pytest.raises(ValueError):
            Robot.getToolPositionAll(simulations, [parallel[0].robot])
        with pytest.raises(RoboticsError):
            simulations.resetCopy(4)

    def test_simulations_keep_what_they_step_alive(self, arm_file):
        scene = ArmScene(arm_file, vec3(0, 0, 0), 2)
        simulations = ParallelRobotSimulations(2)
        simulations.addVariant(scene.engine, scene.loop, [scene.action])
        engine, action = scene.engine, scene.action
        del scene
        import gc
        gc.collect()
        steps, _ = simulations.step(np.zeros((2, 3), np.float32))
        assert steps.tolist() == [20, 20]
        # Destroying what the simulations step is refused at the next call instead of using freed memory
        action.destroy()
        with pytest.raises(RoboticsError, match="destroyed"):
            simulations.step(np.zeros((2, 3), np.float32))

    def test_batched_cup_and_link_accessors(self, arm_file):
        scenes = []
        cups = []
        fruits = []
        for b in (vec3(0, 0, 0), vec3(0, 1, 0)):
            context = Context()
            engine = PhysicsEngine(context)
            engine.disableMessages()
            fruit = engine.addArticulation(make_fruit(vec3(b.x + 0.6, b.y, b.z), 0.03))
            robot = Robot(engine, arm_file, "arm", b)
            add_arm_servos(robot)
            engine.initialize()
            robot.initialize()
            engine.createInstance()
            robot.prepareInstances()
            cup = VacuumCup(robot, "tool", vec3(0.1, 0, 0), vec3(1, 0, 0))
            grip = VacuumCupGripAction(cup)
            loop = ControlLoop(engine, 10)
            loop.addComponent(cup)
            loop.addComponent(grip)
            scenes.append((context, engine, robot, cup, grip, loop))
            cups.append(cup)
            fruits.append(fruit)
        simulations = ParallelRobotSimulations(2)
        for context, engine, robot, cup, grip, loop in scenes:
            simulations.addVariant(engine, loop, [grip])
        VacuumCup.setTargetFor(simulations, cups, [0, 1, 2, 3], [fruits[0], fruits[0], fruits[1], fruits[1]], [1, 1, 1, 1])
        assert VacuumCup.isGrippedAll(simulations, cups).tolist() == [False] * 4
        faces = VacuumCup.getFacePositionAll(simulations, cups)
        assert faces.shape == (4, 3) and faces[2, 1] == pytest.approx(1.0, abs=1e-4)
        positions = simulations.getLinkPositionAll(fruits[0], [1, 1, 1, 1])
        assert positions[0, 0] == pytest.approx(0.6, abs=1e-4)
        assert simulations.isLinkDetachedAll(fruits[0], [1, 1, 1, 1]).tolist() == [False] * 4
        simulations.setDetachForceFor([3], [fruits[1]], [1], [100.0])



@pytest.mark.native_only
def test_contact_sensor_on_a_model(arm_file):
    context = Context()
    engine = PhysicsEngine(context)
    engine.disableMessages()
    engine.addArticulation(make_branch(vec3(0.5, 0, -0.3), 0.6, 1.0))
    engine.addModelFile(arm_file, "arm/")
    engine.initialize()
    sensor = ContactSensor(engine, "arm/base")
    sensor.prepareInstances()
    assert sensor.getPreparedInstanceCount() == 1
    names = sensor.getPartnerNames()
    assert "wood" in names
    engine.step(10)
    assert sensor.getForces().shape == (len(names), 3)
    total = sensor.getTotalForce()
    assert np.isfinite(total.x)
    assert isinstance(sensor.isPenetrating(["wood"]), bool)
    with pytest.raises(PhysicsEngineError):
        sensor.getForce("no such partner")
    engine.destroy()
    with pytest.raises(PhysicsEngineError, match="destroyed"):
        sensor.getPartnerNames()


def gl_rendering_available() -> bool:
    if sys.platform == 'darwin' and os.environ.get('PYHELIOS_TEST_VISUALIZER') != '1':
        return False
    probe = "from pyhelios import Visualizer\nwith Visualizer(16, 16, headless=True) as v:\n    pass\n"
    try:
        result = subprocess.run([sys.executable, '-c', probe], capture_output=True, timeout=120, cwd=str(REPO_ROOT), env=dict(os.environ, PYTHONPATH=str(REPO_ROOT)))
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


@pytest.mark.native_only
class TestRobotCamera:

    @pytest.fixture(autouse=True)
    def _require_gl(self, check_native_library):
        if not gl_rendering_available():
            pytest.skip("No headless OpenGL rendering here (set PYHELIOS_TEST_VISUALIZER=1 on macOS with a display)")

    def test_images_of_each_instance(self, arm_file):
        context = Context()
        box_id = context.addBoxObject(center=vec3(0.6, 0, 0), size=vec3(0.1, 0.1, 0.1))
        engine = PhysicsEngine(context)
        engine.disableMessages()
        robot = Robot(engine, arm_file, "arm")
        add_arm_servos(robot)
        engine.initialize()
        robot.initialize()
        camera = RobotCamera(engine, context, 32, 24, RobotCameraParameters(field_of_view=60))
        camera.setPose(vec3(-0.5, 0, 0), vec3(0.6, 0, 0))
        camera.render(0)
        color = camera.getColorImage()
        assert color.shape == (24, 32, 3) and color.dtype == np.uint8
        depth = camera.getDepthImage()
        center_depth = depth[12, 16]
        assert center_depth == pytest.approx(1.05, abs=0.05)
        objects = camera.getObjectImage()
        assert objects[12, 16] == box_id
        assert camera.getPrimitiveImage().shape == (24, 32)
        eye, look = camera.getPose(0)
        assert eye.x == pytest.approx(-0.5)

    def test_render_from_another_thread_is_refused(self, arm_file):
        import threading
        context = Context()
        context.addBoxObject(center=vec3(0.6, 0, 0), size=vec3(0.1, 0.1, 0.1))
        engine = PhysicsEngine(context)
        engine.disableMessages()
        engine.addModelFile(arm_file, "arm/")
        engine.initialize()
        camera = RobotCamera(engine, context, 16, 16)
        errors = []

        def render():
            try:
                camera.render(0)
            except RoboticsError as e:
                errors.append(str(e))

        worker = threading.Thread(target=render)
        worker.start()
        worker.join()
        assert errors and "thread" in errors[0]


@pytest.mark.cross_platform
class TestParallelGripperParameters:

    def test_dataclass_matches_mirror(self):
        from dataclasses import fields
        from pyhelios.wrappers import URobotWrapper as rw
        assert [f.name for f in fields(ParallelGripperParameters)] == [f[0] for f in rw.CParallelGripperParameters._fields_]

    def test_mirror_matches_c_header(self):
        import re
        from pyhelios.wrappers import URobotWrapper as rw
        header = REPO_ROOT / "native" / "include" / "pyhelios_wrapper_robot.h"
        if not header.exists():
            pytest.skip("native/include not available in this test environment")
        body = re.search(r"typedef struct \{([^}]*)\} PyHeliosParallelGripperParameters;", header.read_text(), flags=re.S).group(1)
        assert re.findall(r"float (\w+);", body) == [f[0] for f in rw.CParallelGripperParameters._fields_]

    def test_validation(self):
        ParallelGripperParameters().validate()
        with pytest.raises(ValueError, match="slip_force"):
            ParallelGripperParameters(slip_force="strong").validate()
        with pytest.raises(ValueError, match="capture_radius"):
            ParallelGripperParameters(capture_radius=0.0).validate()
        with pytest.raises(ValueError, match="damping"):
            ParallelGripperParameters(damping=-1.0).validate()


@pytest.mark.native_only
class TestParallelGripper:

    def make_scene(self, tmp_path, slip_force=20.0):
        path = Path(tmp_path) / "gripper_arm.urdf"
        path.write_text(GRIPPER_ARM_URDF)
        context = Context()
        engine = PhysicsEngine(context)
        engine.disableMessages()
        grasp_point = vec3(0.55, 0, 0)
        fruit = engine.addArticulation(make_fruit(grasp_point, 0.03))
        robot = Robot(engine, str(path), "arm")
        add_arm_servos(robot)
        robot.addJointServo("finger_left_joint", 500.0, 10.0, 70.0, 0.0)
        robot.addJointServo("finger_right_joint", 500.0, 10.0, 70.0, 0.0)
        engine.initialize()
        robot.initialize()
        gripper = ParallelGripper(robot, "tool", vec3(0.2, 0, 0), vec3(1, 0, 0), ["finger_left_joint", "finger_right_joint"], ParallelGripperParameters(slip_force=slip_force))
        gripper.setTarget(fruit, 1)
        return context, engine, robot, gripper, fruit, grasp_point

    @staticmethod
    def place_grasp(robot, point):
        """The tool point is 0.1 m short of the grasp point along the tool axis (+x)"""
        place_tool(robot, vec3(point.x - 0.1, point.y, point.z))

    def test_defaults_match_native(self):
        import ctypes
        from pyhelios.wrappers import URobotWrapper as rw
        c = rw.CParallelGripperParameters()
        rw.lib.getDefaultParallelGripperParameters(ctypes.byref(c))
        native = ParallelGripperParameters._from_c(c)
        for name, value in vars(ParallelGripperParameters()).items():
            assert getattr(native, name) == pytest.approx(value, rel=1e-6), name

    def test_grasps_only_a_centred_fruit_and_closes_on_it(self, tmp_path):
        context, engine, robot, gripper, fruit, grasp_point = self.make_scene(tmp_path)
        assert gripper.getTargetRadius() == pytest.approx(0.03)
        self.place_grasp(robot, vec3(grasp_point.x, 0, grasp_point.z + 0.03))
        assert gripper.getTargetDistance() == pytest.approx(0.03, rel=0.02)
        assert not gripper.grasp()
        assert gripper.getFingerTarget() == pytest.approx(0.04)
        self.place_grasp(robot, grasp_point)
        assert gripper.getTargetDistance() < 1e-3
        assert gripper.grasp() and gripper.isHolding()
        assert gripper.getFingerTarget() == pytest.approx(0.03)
        loop = ControlLoop(engine, 20)  # drives the fingers and applies the grip every physics step
        loop.addComponent(gripper)
        for _ in range(15):
            loop.step(0)
        left = robot.getJointNames().index("finger_left_joint")
        assert robot.getJointPositions()[left] == pytest.approx(0.03, rel=0.05)
        assert gripper.getAxis().x == pytest.approx(1.0, abs=1e-4)
        gripper.release()
        assert not gripper.isHolding() and not gripper.hasSlipped()

    def test_slips_in_a_control_loop_when_pulled_too_hard(self, tmp_path):
        context, engine, robot, gripper, fruit, grasp_point = self.make_scene(tmp_path)
        loop = ControlLoop(engine, 20)
        loop.addComponent(gripper)
        action = ParallelGripperAction(gripper)
        assert action.getActionSize() == 1
        self.place_grasp(robot, grasp_point)
        loop.step(0)
        converged, back, _, _ = robot.solveInverseKinematics(vec3(grasp_point.x - 0.14, 0, grasp_point.z), vec3(1, 0, 0), ["slide"])
        assert converged
        assert gripper.grasp()
        robot.setJointTargets(back)
        event = False
        for _ in range(100):
            _, event = loop.step(0)
            if event:
                break
        assert event, "the control step ends when the fruit slips"
        assert gripper.hasSlipped() and not gripper.isHolding()
        assert gripper.getFingerTarget() == pytest.approx(0.04)

    def test_errors(self, tmp_path):
        context, engine, robot, gripper, fruit, grasp_point = self.make_scene(tmp_path)
        with pytest.raises(RoboticsError):
            ParallelGripper(robot, "missing", vec3(0.2, 0, 0), vec3(1, 0, 0))
        with pytest.raises(RoboticsError):
            ParallelGripper(robot, "tool", vec3(0.2, 0, 0), vec3(1, 0, 0), ["no_such_joint"])
        with pytest.raises(ValueError):
            ParallelGripper(robot, "tool", vec3(0.2, 0, 0), vec3(1, 0, 0), "finger_left_joint")
        with pytest.raises(ValueError):
            ParallelGripperAction(robot)
        with pytest.raises(RoboticsError):
            gripper.setTarget(fruit, 0)  # the root has no sphere


PLANAR_BASE_URDF = """<?xml version="1.0"?>
<robot name="planar_base">
  <mujoco><compiler fusestatic="false" discardvisual="true"/></mujoco>
  <link name="root"/>
  <link name="base_x"><inertial><mass value="0.01"/><inertia ixx="1e-5" iyy="1e-5" izz="1e-5" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="base_y"><inertial><mass value="0.01"/><inertia ixx="1e-5" iyy="1e-5" izz="1e-5" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="chassis"><inertial><mass value="50"/><inertia ixx="2" iyy="2" izz="3" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <joint name="x" type="prismatic"><parent link="root"/><child link="base_x"/><axis xyz="1 0 0"/><limit lower="-100" upper="100" effort="500" velocity="1"/></joint>
  <joint name="y" type="prismatic"><parent link="base_x"/><child link="base_y"/><axis xyz="0 1 0"/><limit lower="-100" upper="100" effort="500" velocity="1"/></joint>
  <joint name="yaw" type="continuous"><parent link="base_y"/><child link="chassis"/><axis xyz="0 0 1"/><limit effort="200" velocity="1.5"/></joint>
</robot>
"""


@pytest.mark.native_only
class TestBaseVelocityAction:

    def test_base_goes_the_way_it_faces(self, tmp_path):
        path = Path(tmp_path) / "planar_base.urdf"
        path.write_text(PLANAR_BASE_URDF)
        context = Context()
        engine = PhysicsEngine(context)
        engine.disableMessages()
        robot = Robot(engine, str(path), "base")
        robot.addJointServo("x", 2e4, 2e3, 500.0)
        robot.addJointServo("y", 2e4, 2e3, 500.0)
        robot.addJointServo("yaw", 2e3, 2e2, 200.0)
        engine.initialize()
        robot.initialize()
        drive = BaseVelocityAction(robot, "x", "y", "yaw", 0.5, 0.3, 45.0, 0.2, 20.0)
        assert drive.getActionSize() == 3
        loop = ControlLoop(engine, 10)
        simulations = ParallelRobotSimulations(1)
        simulations.addVariant(engine, loop, [drive])

        def run(command, seconds):
            actions = np.asarray([command], np.float32)
            for _ in range(int(round(seconds / loop.getControlPeriod()))):
                simulations.step(actions)

        run([1, 0, 0], 2.0)
        q = robot.getJointPositions()
        assert q[0] == pytest.approx(1.0, rel=0.05) and abs(q[1]) < 0.01
        run([0, 0, 1], 2.0)
        run([0, 0, 0], 1.0)
        turned = robot.getJointPositions()
        assert turned[2] == pytest.approx(90.0, rel=0.05)
        run([1, 0, 0], 2.0)
        q = robot.getJointPositions()
        assert q[1] - turned[1] == pytest.approx(1.0, rel=0.1) and abs(q[0] - turned[0]) < 0.05
        target = drive.getTargets(0)
        assert abs(target.y - q[1]) <= 0.2 + 1e-4

    def test_arguments_are_checked(self, tmp_path):
        path = Path(tmp_path) / "planar_base.urdf"
        path.write_text(PLANAR_BASE_URDF)
        context = Context()
        engine = PhysicsEngine(context)
        robot = Robot(engine, str(path), "base")
        for joint in ("x", "y", "yaw"):
            robot.addJointServo(joint, 2e4, 2e3, 500.0)
        engine.initialize()
        robot.initialize()
        with pytest.raises(ValueError):
            BaseVelocityAction(robot, "x", "y", 3, 0.5, 0.3, 45.0, 0.2, 20.0)
        with pytest.raises(ValueError):
            BaseVelocityAction(robot, "x", "y", "yaw", "fast", 0.3, 45.0, 0.2, 20.0)
        with pytest.raises(RoboticsError):
            BaseVelocityAction(robot, "x", "y", "missing", 0.5, 0.3, 45.0, 0.2, 20.0)
        with pytest.raises(RoboticsError):
            BaseVelocityAction(robot, "x", "y", "yaw", 0.0, 0.3, 45.0, 0.2, 20.0)
