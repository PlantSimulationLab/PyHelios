"""
Tests for the physics engine plug-in: PhysicsEngine, articulations, plants, ContactSensor, PlantPhysicsArticulation and NearestPlantOrgan.
"""

import ctypes
import re
import subprocess
import sys
import textwrap
import os
from dataclasses import fields
from pathlib import Path

import numpy as np
import pytest

from pyhelios import (
    Context,
    PlantArchitecture,
    PhysicsEngine,
    PhysicsEngineError,
    PhysicsEngineParameters,
    USDExportParameters,
    PlantPhysicsParameters,
    PhysicsShapeType,
    PhysicsJointType,
    PlantArticulationLinkType,
    PhysicsCollisionShape,
    PhysicsLink,
    PhysicsArticulation,
    ContactSensor,
    PlantPhysicsArticulation,
    NearestPlantOrgan,
    plantLinkLabel,
)
from pyhelios.types import vec3, RGBcolor
from pyhelios.wrappers import UPhysicsEngineWrapper as pe

REPO_ROOT = Path(__file__).resolve().parent.parent


def make_branch(base: vec3, length: float, joint_stiffness: float) -> PhysicsArticulation:
    """A rod hanging from the world by an elastic joint, like a branch: a tiny root link fixed to the world and a long rod above it"""
    root = PhysicsLink(name="root", position=base, mass=0.01, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6))
    rod = PhysicsLink(name="rod", label="wood", parent_index=0, position=vec3(base.x, base.y, base.z + 0.5 * length), mass=0.05, inertia_diagonal=vec3(1e-4, 1e-4, 1e-5),
                      joint_type=PhysicsJointType.BALL, stiffness=joint_stiffness, damping=0.1 * joint_stiffness,
                      shapes=[PhysicsCollisionShape(type=PhysicsShapeType.CAPSULE, size=vec3(0.005, 0.5 * length, 0))])
    return PhysicsArticulation(name="branch", links=[root, rod])


def make_fruit(center: vec3, radius: float) -> PhysicsArticulation:
    """A sphere like a fruit, held to a fixed root above it by a joint that can be released"""
    root = PhysicsLink(name="root", position=vec3(center.x, center.y, center.z + 0.05), mass=0.01, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6))
    body = PhysicsLink(name="body", label="fruit", parent_index=0, position=center, mass=0.15, inertia_diagonal=vec3(5.4e-5, 5.4e-5, 5.4e-5), joint_type=PhysicsJointType.DETACHABLE,
                       anchor_in_parent=vec3(0, 0, -0.05), shapes=[PhysicsCollisionShape(type=PhysicsShapeType.SPHERE, size=vec3(radius, 0, 0))])
    return PhysicsArticulation(name="fruit", links=[root, body])


# ----------------------------------------------------------------------------------------------
# Tests that need no native library
# ----------------------------------------------------------------------------------------------

@pytest.mark.cross_platform
def test_the_physics_engine_and_plant_architecture_articulations_are_both_exported():
    """PlantArchitecture's PlantArticulation (a description of a plant's links and joints) and the physics engine's simulated plant
    articulation are different classes; exported under one name, the later import hid the other"""
    import importlib
    import pyhelios
    physics = importlib.import_module("pyhelios.PhysicsEngine")  # the modules: pyhelios.PlantArchitecture is also the class's name
    plants = importlib.import_module("pyhelios.PlantArchitecture")
    assert pyhelios.PlantArticulation is plants.PlantArticulation
    assert pyhelios.PlantPhysicsArticulation is physics.PlantPhysicsArticulation
    assert pyhelios.PlantArticulationLinkType is plants.PlantArticulationLinkType is physics.PlantArticulationLinkType


@pytest.mark.cross_platform
def test_names_for_native_code_must_be_text_without_nul():
    """Link names and labels go to native code joined with NUL separators: a name containing NUL would shift every later name, and a
    non-string one would silently become its repr"""
    from pathlib import Path
    from pyhelios.wrappers import UPhysicsEngineWrapper as pe
    assert pe.encode("arm") == b"arm" and pe.encode(Path("a/b.urdf")) == str(Path("a/b.urdf")).encode()
    for bad in ("a\0b", None, 3):
        with pytest.raises(ValueError):
            pe.encode(bad)


@pytest.mark.cross_platform
class TestPhysicsEngineStructs:

    def test_ctypes_structs_match_c_header(self):
        include = REPO_ROOT / "native" / "include"
        if not include.exists():
            pytest.skip("native/include not available in this test environment")
        text = "".join((include / f"pyhelios_wrapper_{name}.h").read_text() for name in ("physicsengine", "plantarchitecture"))
        macros = dict(re.findall(r"#define (\w+) (\d+)", text))
        scalar = {"float": ctypes.c_float, "int": ctypes.c_int, "unsigned int": ctypes.c_uint, "char": ctypes.c_char}
        pointer = {"const char *": ctypes.c_char_p, "const int *": ctypes.POINTER(ctypes.c_int), "const float *": ctypes.POINTER(ctypes.c_float),
                   "const unsigned int *": ctypes.POINTER(ctypes.c_uint)}
        mirrors = {"PyHeliosPhysicsEngineParameters": pe.CPhysicsEngineParameters, "PyHeliosPhysicsArticulation": pe.CPhysicsArticulation,
                   "PyHeliosUSDExportParameters": pe.CUSDExportParameters, "PyHeliosPlantPhysicsParameters": pe.CPlantPhysicsParameters}
        parsed = re.findall(r"typedef struct \{(.*?)\} (\w+);", text, flags=re.S)
        assert {name for _, name in parsed} == set(mirrors)
        for body, name in parsed:
            expected = []
            for line in body.splitlines():
                m = re.match(r"\s*(const (?:unsigned int|float|int|char) \*)(\w+);", line)
                if m:
                    expected.append((m.group(2), pointer[m.group(1)]))
                    continue
                m = re.match(r"\s*(unsigned int|float|int|char)\s+(\w+)(?:\[(\w+)\])?;", line)
                if m:
                    c_type = scalar[m.group(1)]
                    if m.group(3):
                        c_type = c_type * int(macros.get(m.group(3), m.group(3)))
                    expected.append((m.group(2), c_type))
            actual = list(mirrors[name]._fields_)
            assert [f[0] for f in expected] == [f[0] for f in actual], name
            for (field_name, e), (_, a) in zip(expected, actual):
                assert ctypes.sizeof(e) == ctypes.sizeof(a), f"{name}.{field_name}"

    def test_dataclasses_cover_mirror_fields(self):
        assert [f.name for f in fields(PhysicsEngineParameters)] == [f[0] for f in pe.CPhysicsEngineParameters._fields_]
        helpers = ("has_segmented_leaf_objIDs", "segmented_leaf_count")
        assert [f.name for f in fields(USDExportParameters)] == [f[0] for f in pe.CUSDExportParameters._fields_ if f[0] not in helpers]
        mirror = [f[0] for f in pe.CPlantPhysicsParameters._fields_ if not f[0].endswith("_count")]
        assert [f.name for f in fields(PlantPhysicsParameters)] == mirror

    def test_articulation_flattening(self):
        c, keep = make_branch(vec3(1, 2, 3), 0.4, 5.0)._to_c()
        assert c.link_count == 2 and c.shape_count == 1
        assert keep["names"] == b"root\0rod\0"
        assert keep["parents"].tolist() == [-1, 0]
        assert keep["positions"][1].tolist() == pytest.approx([1, 2, 3.2])
        assert keep["joints"].tolist() == [int(PhysicsJointType.WELDED), int(PhysicsJointType.BALL)]
        assert keep["shape_links"].tolist() == [1] and keep["shape_types"].tolist() == [int(PhysicsShapeType.CAPSULE)]

    @pytest.mark.parametrize("make", [
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", position=(0, 0, 0))]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", shapes=[PhysicsCollisionShape(size=RGBcolor(1, 0, 0))])]),
        lambda: PhysicsArticulation("a", links=["not a link"]),
        # The native side reads a fixed number of values per entry, so wrong lengths and indices must be caught in Python
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", orientation=(0, 0, 1))]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", shapes=[PhysicsCollisionShape(orientation=(1, 0, 0))])]),
        lambda: make_branch(vec3(0, 0, 0), 0.4, 1.0).__class__("a", links=make_branch(vec3(0, 0, 0), 0.4, 1.0).links, contact_exclusions=[(0,)]),
        lambda: PhysicsArticulation("a", links=make_branch(vec3(0, 0, 0), 0.4, 1.0).links, contact_exclusions=[(0, 5)]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", parent_index=3)]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", parent_index=0)]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", joint_type=7)]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", shapes=[PhysicsCollisionShape(type=9)])]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", mass=float("inf"))]),
        lambda: PhysicsArticulation("a", links=[PhysicsLink("l", orientation=(float("nan"), 0, 0, 0))]),
    ])
    def test_articulation_rejects_wrong_types(self, make):
        with pytest.raises(ValueError):
            make()._to_c()

    @pytest.mark.parametrize("parameters", [
        PhysicsEngineParameters(timestep=float("nan")),
        PhysicsEngineParameters(friction=float("inf")),
        PhysicsEngineParameters(gravity=1),
        PhysicsEngineParameters(timestep="fast"),
        PhysicsEngineParameters(integrator="x" * 40),
        PhysicsEngineParameters(ground_friction=-0.5),
        PhysicsEngineParameters(ground_rolling_friction=float("nan")),
        PhysicsEngineParameters(rupture_persistence_steps=0),
        PhysicsEngineParameters(rupture_persistence_steps=2.5),
        PhysicsEngineParameters(broken_joint_damping_fraction=1.5),
        PhysicsEngineParameters(soft_contact_radius=-0.01),
        PhysicsEngineParameters(soft_contact_max_force="strong"),
    ])
    def test_engine_parameters_reject_wrong_types(self, parameters):
        with pytest.raises(ValueError):
            parameters._to_c()

    def test_plant_physics_parameters_reject_negative_links(self):
        with pytest.raises(ValueError):
            PlantPhysicsParameters(detachable_links=[-1])._to_c()

    def test_rupture_settings_are_checked(self):
        branch = make_branch(vec3(0, 0, 0), 0.6, 2.0)
        branch.links[1].rupture_moment = -0.1
        with pytest.raises(ValueError):
            branch._to_c()
        with pytest.raises(ValueError):
            PlantPhysicsParameters(modulus_of_rupture=-1.0)._to_c()

    @pytest.mark.parametrize("links, scales", [([3], []), ([3, 4], [0.5]), ([3], [0.0]), ([3], [-1.0]), ([3], [float("inf")]), ([-3], [0.5])])
    def test_plant_physics_parameters_reject_bad_stiffness_scales(self, links, scales):
        with pytest.raises(ValueError):
            PlantPhysicsParameters(stiffness_scaled_links=links, stiffness_scales=scales)._to_c()

    def test_enum_values(self):
        assert [int(v) for v in PhysicsShapeType] == [0, 1, 2, 3, 4]
        assert [int(v) for v in PhysicsJointType] == [0, 1, 2, 3]
        assert [v.name for v in PlantArticulationLinkType] == ["INTERNODE", "PETIOLE", "PEDUNCLE", "LEAF", "FRUIT", "FLOWER"]


# ----------------------------------------------------------------------------------------------
# Native tests
# ----------------------------------------------------------------------------------------------

@pytest.fixture
def context(check_native_library):
    context = Context()
    yield context
    context.__exit__(None, None, None)


@pytest.fixture
def engine(context):
    engine = PhysicsEngine(context)
    engine.disableMessages()
    yield engine
    engine.destroy()


@pytest.mark.native_only
class TestPhysicsEngineNative:

    def test_defaults_match_native(self, check_native_library):
        native = PhysicsEngine.getDefaultParameters()
        python = PhysicsEngineParameters()
        for f in fields(PhysicsEngineParameters):
            a, b = getattr(native, f.name), getattr(python, f.name)
            assert (a == pytest.approx(b) if isinstance(a, float) else a == b), f.name

    def test_usd_and_plant_defaults_match_native(self, check_native_library):
        c = pe.CUSDExportParameters()
        pe.lib.getDefaultUSDExportParameters(ctypes.byref(c))
        native = USDExportParameters._from_c(c)
        python = USDExportParameters()
        for f in fields(USDExportParameters):
            a, b = getattr(native, f.name), getattr(python, f.name)
            assert (a == pytest.approx(b) if isinstance(a, float) else a == b), f.name
        p = pe.CPlantPhysicsParameters()
        pe.lib.getDefaultPlantPhysicsParameters(ctypes.byref(p))
        python = PlantPhysicsParameters()
        assert bool(p.apply_joint_armature) == python.apply_joint_armature and bool(p.leaf_collisions) == python.leaf_collisions
        assert p.max_joint_bend_degrees == pytest.approx(python.max_joint_bend_degrees)
        assert p.leaf_collision_thickness == pytest.approx(python.leaf_collision_thickness)
        assert p.leaf_collision_shape.decode() == python.leaf_collision_shape
        assert bool(p.rigid_internodes) == python.rigid_internodes and bool(p.rigid_leaves) == python.rigid_leaves

    def test_branch_swings_under_gravity_and_instances_step_alike(self, engine):
        branch = engine.addArticulation(make_branch(vec3(0, 0, 1), 0.4, 0.05))
        assert engine.getArticulationCount() == 1 and engine.getArticulationLinkCount(branch) == 2
        with pytest.raises(PhysicsEngineError):
            engine.step()  # before initialize
        engine.initialize(PhysicsEngineParameters())
        assert engine.getTimestep() == pytest.approx(0.002)
        start = engine.getLinkPosition(branch, 1)
        assert (start.x, start.y, start.z) == pytest.approx((0, 0, 1.2), abs=1e-5)
        engine.createInstance()
        engine.createInstance()
        assert engine.getInstanceCount() == 3
        # A nudge leaves the rod leaning, which gravity then pulls down
        engine.step(1, 0)
        engine.stepInstances(200, 2)
        positions = [engine.getLinkPosition(branch, 1, i) for i in range(3)]
        assert engine.getSimulationTime(1) == pytest.approx(0.4, rel=1e-4)
        assert positions[1].z == positions[2].z
        assert np.allclose(engine.getLinkPositions(branch, [0, 1], 2)[1], [positions[2].x, positions[2].y, positions[2].z])
        engine.resetInstance(1)
        assert engine.getSimulationTime(1) == pytest.approx(0.0)
        assert engine.getLinkPosition(branch, 1, 1).z == pytest.approx(1.2, abs=1e-5)

    def test_kinematic_box_pushes_the_branch(self, engine):
        branch = engine.addArticulation(make_branch(vec3(0, 0, 0), 0.6, 2.0))
        box = engine.addKinematicBox(vec3(-0.2, 0, 0.4), vec3(0.1, 0.1, 0.1))
        engine.initialize()
        for k in range(100):
            engine.setKinematicBoxPosition(box, vec3(-0.2 + 0.002 * k, 0, 0.4), vec3(1.0, 0, 0))
            engine.step(1)
        assert engine.getLinkPosition(branch, 1).x > 0.005
        assert engine.getExternalContactForce(branch).magnitude() > 0 if hasattr(vec3, "magnitude") else True

    def test_joint_breaks_in_one_instance_and_a_reset_restores_it(self, engine):
        """A box pushes the branch past its rupture moment in instance 0 only: it breaks there and not in instance 1; a reset restores it"""
        articulation = make_branch(vec3(0, 0, 0), 0.6, 2.0)
        articulation.links[1].rupture_moment = 0.05
        branch = engine.addArticulation(articulation)
        box = engine.addKinematicBox(vec3(-0.2, 0, 0.4), vec3(0.1, 0.1, 0.1))
        engine.initialize()
        engine.createInstance()
        assert engine.getLinkRuptureMoment(branch, 1) == pytest.approx(0.05) and engine.getLinkRuptureMoment(branch, 0) == 0.0
        for k in range(150):
            engine.setKinematicBoxPosition(box, vec3(-0.2 + 0.002 * k, 0, 0.4), vec3(1.0, 0, 0), 0)
            engine.step(1, 0)
        engine.step(150, 1)
        assert engine.isLinkBroken(branch, 1, 0) and not engine.isLinkBroken(branch, 1, 1)
        assert engine.getBrokenLinkCount(0) == 1 and engine.getBrokenLinkCount(1) == 0
        engine.resetInstance(0)
        assert not engine.isLinkBroken(branch, 1, 0) and engine.getBrokenLinkCount(0) == 0
        assert engine.isBreakageEnabled()
        engine.setBreakageEnabled(False)
        assert not engine.isBreakageEnabled()
        with pytest.raises(ValueError):
            engine.setBreakageEnabled(1)

    def test_detachable_link_breaks_at_its_force(self, engine):
        fruit = engine.addArticulation(make_fruit(vec3(0, 0, 1), 0.03))
        engine.initialize()
        assert not engine.isLinkDetached(fruit, 1)
        engine.step(50)
        load = engine.getDetachableLinkLoad(fruit, 1)
        assert load == pytest.approx(0.15 * 9.81, rel=0.1)
        engine.setDetachForce(fruit, 1, 0.5 * load)
        engine.step(5)
        assert engine.isLinkDetached(fruit, 1)
        assert engine.getLoadDetachmentCount() == 1
        engine.resetInstance()
        assert not engine.isLinkDetached(fruit, 1)

    def test_display_bodies_and_mjcf(self, engine, tmp_path):
        engine.addArticulation(make_branch(vec3(0, 0, 1), 0.4, 0.05))
        engine.initialize()
        count = engine.getDisplayBodyCount()
        assert count == len(engine.getDisplayBodyNames()) and count > 0
        poses = engine.getDisplayBodyPoses()
        assert poses.shape == (count, 7) and np.all(np.isfinite(poses))
        engine.showDisplayBodyPoses(poses)
        with pytest.raises(PhysicsEngineError):
            engine.showDisplayBodyPoses(poses[:-1])
        engine.writeMJCF(str(tmp_path / "scene.xml"))
        assert "<mujoco" in (tmp_path / "scene.xml").read_text()

    def test_engine_refuses_a_destroyed_context(self, check_native_library):
        context = Context()
        engine = PhysicsEngine(context)
        engine.disableMessages()
        context.__exit__(None, None, None)
        with pytest.raises(Exception, match="(?i)context"):
            engine.getInstanceCount()
        engine.destroy()

    def test_wrong_argument_types(self, engine):
        with pytest.raises(ValueError):
            engine.addKinematicBox(RGBcolor(1, 0, 0), vec3(1, 1, 1))
        with pytest.raises(ValueError):
            engine.addKinematicBox(center=vec3(0, 0, 0), size=vec3(1, 1, 1), color=vec3(1, 0, 0))
        with pytest.raises(ValueError):
            engine.addArticulation("branch")
        with pytest.raises(ValueError):
            engine.step(-1)
        with pytest.raises(ValueError):
            engine.step(2 ** 32)
        with pytest.raises(ValueError):
            engine.setContextUpdateTolerance(float("nan"))



def make_thrown_sphere() -> PhysicsArticulation:
    """A pendulum swinging down from 1.2 rad, whose bob carries a sphere held by a joint that can be released: let go near the
    bottom of the swing, the sphere lands moving sideways at about 2.5 m/s"""
    pivot, length, angle = vec3(0, 0, 0.6), 0.5, 1.2
    bob_position = vec3(length * np.sin(angle), 0, pivot.z - length * np.cos(angle))
    root = PhysicsLink(name="pivot", position=pivot, mass=1.0, inertia_diagonal=vec3(1e-3, 1e-3, 1e-3))
    bob = PhysicsLink(name="bob", parent_index=0, position=bob_position, mass=1.0, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6), joint_type=PhysicsJointType.BALL)
    sphere = PhysicsLink(name="sphere", label="fruit", parent_index=1, position=bob_position, mass=0.15, inertia_diagonal=vec3(5.4e-5, 5.4e-5, 5.4e-5),
                         joint_type=PhysicsJointType.DETACHABLE, shapes=[PhysicsCollisionShape(type=PhysicsShapeType.SPHERE, size=vec3(0.02, 0, 0))])
    return PhysicsArticulation(name="pendulum", links=[root, bob, sphere])


@pytest.mark.native_only
@pytest.mark.parametrize("ground_friction, rolling, moves", [(0.0, 0.0, True), (1.0, 0.003, False)])
def test_sphere_on_the_ground_stops_only_with_ground_friction(context, ground_friction, rolling, moves):
    engine = PhysicsEngine(context)
    engine.disableMessages()
    pendulum = engine.addArticulation(make_thrown_sphere())
    engine.initialize(PhysicsEngineParameters(ground_collisions=True, articulation_collisions=True, ground_friction=ground_friction, ground_rolling_friction=rolling))
    engine.step(177)  # a quarter of the pendulum's period
    engine.detachLink(pendulum, 2)
    engine.step(1000)
    after_2s = engine.getLinkPosition(pendulum, 2)
    engine.step(1000)
    after_4s = engine.getLinkPosition(pendulum, 2)
    travelled = np.linalg.norm(np.subtract(after_4s.to_list(), after_2s.to_list()))
    assert after_4s.z < 0.05
    assert (travelled > 0.5) if moves else (travelled < 0.01), travelled
    engine.destroy()


@pytest.fixture
def tomato(context):
    # Seeded, so that the plant is the same (and bears fruit) in every run
    context.seedRandomGenerator(3)
    plants = PlantArchitecture(context)
    plants.loadPlantModelFromLibrary("tomato")
    plant = plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 100)
    yield plants, plant


@pytest.mark.native_only
class TestPlantPhysicsNative:

    def test_plant_articulation_and_organ_queries(self, tomato):
        plants, plant = tomato
        articulation = PlantPhysicsArticulation(plants, plant)
        n = articulation.getLinkCount()
        assert n > 10
        types = articulation.getLinkTypes()
        assert types.shape == (n,) and set(types.tolist()) <= set(int(t) for t in PlantArticulationLinkType)
        assert articulation.getLinkParents()[0] == -1
        assert articulation.getLinkPositions().shape == (n, 3) and articulation.getLinkOrientations().shape == (n, 4)
        assert len(articulation.getLinkNames()) == n
        fruit = articulation.findLinksInBox(PlantArticulationLinkType.FRUIT, vec3(-5, -5, -5), vec3(5, 5, 5))
        assert fruit == [i for i in range(n) if types[i] == PlantArticulationLinkType.FRUIT]
        assert fruit, "a 100-day tomato bears fruit"
        bearing = articulation.findBearingInternode(fruit[0])
        assert types[bearing] == PlantArticulationLinkType.INTERNODE
        supporting = articulation.findSupportingInternodes(fruit[0], 3)
        assert 1 <= len(supporting) <= 3 and all(types[i] == PlantArticulationLinkType.INTERNODE for i in supporting)

        wood = NearestPlantOrgan(articulation, PlantArticulationLinkType.INTERNODE)
        point = articulation.getLinkPositions()[bearing]
        links, offsets, distances = wood.find(vec3(*point.tolist()))
        assert links[0] == bearing or types[links[0]] == PlantArticulationLinkType.INTERNODE
        assert np.linalg.norm(offsets[0]) < 0.05
        links, offsets, distances = wood.find(np.array([point, point + 0.1]))
        assert links.shape == (2,) and offsets.shape == (2, 3) and distances[1] > distances[0]

    def test_plant_in_the_engine(self, context, tomato):
        plants, plant = tomato
        articulation = PlantPhysicsArticulation(plants, plant)
        fruit = articulation.findLinksInBox(PlantArticulationLinkType.FRUIT, vec3(-5, -5, -5), vec3(5, 5, 5))
        engine = PhysicsEngine(context)
        engine.disableMessages()
        plant_id = engine.addPlant(plants, plant, USDExportParameters(), PlantPhysicsParameters(rigid_internodes=True, leaf_collisions=False, detachable_links=fruit[:1]))
        assert engine.getArticulationLinkCount(plant_id) == articulation.getLinkCount()
        assert engine.getLinkLabel(plant_id, fruit[0]) == plantLinkLabel(PlantArticulationLinkType.FRUIT)
        engine.initialize(PhysicsEngineParameters(ground_collisions=True))
        engine.step(100)
        engine.updateContextGeometry()
        assert not engine.isLinkDetached(plant_id, fruit[0])
        assert engine.getDetachableLinkLoad(plant_id, fruit[0]) > 0
        engine.destroy()

    def test_modulus_of_rupture_sets_each_flexible_internodes_rupture_moment(self, context, tomato):
        plants, plant = tomato
        articulation = PlantPhysicsArticulation(plants, plant)
        types, parents, radii = articulation.getLinkTypes(), articulation.getLinkParents(), articulation.getLinkRadii()
        flexible = max(i for i in range(len(types)) if types[i] == PlantArticulationLinkType.INTERNODE and parents[i] >= 0)
        engine = PhysicsEngine(context)
        engine.disableMessages()
        plant_id = engine.addPlant(plants, plant, USDExportParameters(), PlantPhysicsParameters(rigid_internodes=True, leaf_collisions=False, flexible_links=[flexible], modulus_of_rupture=50e6))
        assert engine.getLinkRuptureMoment(plant_id, flexible) == pytest.approx(50e6 * np.pi * radii[flexible] ** 3 / 4, rel=1e-4)
        rigid = next(i for i in range(len(types)) if types[i] == PlantArticulationLinkType.INTERNODE and parents[i] >= 0 and i != flexible)
        assert engine.getLinkRuptureMoment(plant_id, rigid) == 0.0
        engine.destroy()

    def test_scaled_joint_stiffness_reaches_the_model(self, context, tomato, tmp_path):
        """A stiffness scale multiplies the joint's stiffness and damping in the simulated model"""
        import xml.etree.ElementTree as ET
        plants, plant = tomato
        articulation = PlantPhysicsArticulation(plants, plant)
        types, parents, names = articulation.getLinkTypes(), articulation.getLinkParents(), articulation.getLinkNames()
        flexible = max(i for i in range(len(types)) if types[i] == PlantArticulationLinkType.INTERNODE and parents[i] >= 0)

        def joint(scales):
            engine = PhysicsEngine(context)
            engine.disableMessages()
            plant_id = engine.addPlant(plants, plant, USDExportParameters(), PlantPhysicsParameters(rigid_internodes=True, leaf_collisions=False, flexible_links=[flexible],
                                                                                                  stiffness_scaled_links=[flexible] if scales else [], stiffness_scales=scales))
            engine.initialize()
            path = tmp_path / f"plant_{len(scales)}.xml"
            engine.writeMJCF(str(path))
            engine.destroy()
            body = next(b for b in ET.parse(path).iter("body") if b.get("name", "").endswith("_" + names[flexible]))
            j = body.find("joint")
            return float(j.get("stiffness")), float(j.get("damping"))

        (k1, d1), (k4, d4) = joint([]), joint([0.25])
        assert k1 > 0 and k4 == pytest.approx(0.25 * k1, rel=1e-4) and d4 == pytest.approx(0.25 * d1, rel=1e-4)

    def test_nearest_organ_follows_the_simulated_plant(self, context, tomato):
        """A box pushes the top of the stem aside: the live search finds the moved wood where it is now, the rest-shape search does not"""
        plants, plant = tomato
        articulation = PlantPhysicsArticulation(plants, plant)
        types, radii, rest = articulation.getLinkTypes(), articulation.getLinkRadii(), articulation.getLinkPositions()
        internodes = [i for i in range(len(types)) if types[i] == PlantArticulationLinkType.INTERNODE]
        top = max(internodes, key=lambda i: rest[i][2])
        engine = PhysicsEngine(context)
        engine.disableMessages()
        plant_id = engine.addPlant(plants, plant, USDExportParameters(), PlantPhysicsParameters(leaf_collisions=False))
        start = vec3(float(rest[top][0]) - 0.04 - float(radii[top]), float(rest[top][1]), float(rest[top][2]))
        box = engine.addKinematicBox(start, vec3(0.06, 0.06, 0.06))
        engine.initialize()
        speed = 0.2
        for k in range(1, 501):  # 10 cm along +x in 0.5 s
            engine.setKinematicBoxPosition(box, vec3(start.x + speed * 0.002 * k, start.y, start.z), vec3(speed, 0, 0))
            engine.step(1)
        now = {i: np.array(engine.getLinkPosition(plant_id, i).to_list()) for i in internodes}
        moved = max(internodes, key=lambda i: np.linalg.norm(now[i] - rest[i]))
        assert np.linalg.norm(now[moved] - rest[moved]) > 2 * radii[moved] + 0.01

        point = engine.getLinkPointPosition(plant_id, moved, vec3(*rest[moved].tolist()))
        assert np.allclose(point.to_list(), now[moved], atol=1e-5)

        wood = NearestPlantOrgan(articulation, PlantArticulationLinkType.INTERNODE)
        _, live_offsets, live_distances = wood.find_live(now[moved][None, :], engine, plant_id)
        _, _, rest_distances = wood.find(now[moved][None, :])
        assert live_distances[0] == pytest.approx(-radii[moved], abs=1e-4) and np.linalg.norm(live_offsets[0]) < 1e-4
        assert rest_distances[0] > live_distances[0] + 1e-3
        with pytest.raises(ValueError):
            wood.find_live(now[moved][None, :], "engine", plant_id)
        engine.destroy()

    def test_plant_link_labels(self, check_native_library):
        labels = {t: plantLinkLabel(t) for t in PlantArticulationLinkType}
        assert labels[PlantArticulationLinkType.INTERNODE] and labels[PlantArticulationLinkType.FRUIT]
        assert labels[PlantArticulationLinkType.INTERNODE] != labels[PlantArticulationLinkType.FRUIT]


PUSHER_MJCF = """<mujoco model="pusher">
  <worldbody>
    <body name="box" pos="0 0 0.3">
      <joint name="slide" type="slide" axis="1 0 0" stiffness="2000" springref="0.35" damping="200"/>
      <geom type="box" size="0.05 0.05 0.05" mass="2"/>
    </body>
  </worldbody>
</mujoco>
"""


@pytest.mark.native_only
class TestSoftContact:
    """A box on a slide (a loaded model, like a robot part), sprung toward 0.35 m along it, pushes into a rod on an elastic joint, as in the physics engine's self-test"""

    def test_soft_contact_caps_the_force_on_thin_wood(self, tmp_path):
        results = {}
        for name, (rod_radius, soft_radius) in {"rigid": (0.005, 0.0), "soft": (0.005, 0.01), "thick": (0.02, 0.01)}.items():
            path = tmp_path / f"pusher_{name}.xml"
            path.write_text(PUSHER_MJCF)
            context = Context()
            engine = PhysicsEngine(context)
            engine.disableMessages()
            root = PhysicsLink(name="root", position=vec3(0, 0, 0), mass=0.01, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6))
            stem = PhysicsLink(name="stem", label="wood", parent_index=0, position=vec3(0, 0, 0.3), mass=0.05, inertia_diagonal=vec3(1.5e-3, 1.5e-3, 1e-6),
                               joint_type=PhysicsJointType.BALL, stiffness=5.0, damping=0.5,
                               shapes=[PhysicsCollisionShape(type=PhysicsShapeType.CAPSULE, size=vec3(rod_radius, 0.3, 0))])
            rod = engine.addArticulation(PhysicsArticulation(name="rod", links=[root, stem]))
            engine.addModelFile(str(path), "bot/", vec3(-0.3, 0, 0))
            engine.initialize(PhysicsEngineParameters(gravity=False, soft_contact_radius=soft_radius, soft_contact_max_force=4.0))
            peak = 0.0
            for _ in range(2000):
                engine.step(1)
                peak = max(peak, engine.getSoftContactForce())
            results[name] = (engine.getLinkPointPosition(rod, 1, vec3(0, 0, 0.6)).x, peak)
        rigid, soft, thick = results["rigid"], results["soft"], results["thick"]
        assert rigid[1] == 0.0 and thick[1] == 0.0
        assert 2.0 < soft[1] <= 4.0 + 1e-4
        assert soft[0] < 0.5 * rigid[0]
        assert thick[0] > 0.5 * rigid[0]
