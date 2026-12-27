"""
Tests for leaves that bend in a physics simulation (helios-core 1.3.102): the leaf settings of writePlantStructureUSD(),
getPlantArticulation() and USDExportParameters, getPlantLeafObjectIDsNearFruit(), and the physics engine's hinges, spring preloads
and mesh binding.
"""

import dataclasses
import inspect

import numpy as np
import pytest

from pyhelios import (
    Context,
    PhysicsArticulation,
    PhysicsCollisionShape,
    PhysicsEngine,
    PhysicsEngineParameters,
    PhysicsJointType,
    PhysicsLink,
    PhysicsShapeType,
    PlantArchitecture,
    PlantArchitectureError,
    PlantArticulationLinkType,
    PlantPhysicsArticulation,
    PlantPhysicsParameters,
    USDExportParameters,
)
from pyhelios.plugins.registry import get_plugin_registry
from pyhelios.types import RGBcolor, int3, vec3
from pyhelios.wrappers import UPlantArchitectureWrapper as plantarch_wrapper

GRAVITY = 9.81
#: Leaves in three segments that carry their weight in the pose they were grown in. The stiffnesses are of a plausible size, not measured.
BENDING = dict(leaf_segments=3, leaf_bending_stiffness=2e-4, petiole_elastic_modulus=1e8, gravity_preload=True, damping_ratio=0.5)


def require_plugin(name):
    if not get_plugin_registry().is_plugin_available(name):
        pytest.skip(f"{name} plugin not available")  # physicsengine is left out of PyPI wheels


def array(v):
    return np.array([v.x, v.y, v.z])


def rotate(q, v):
    """Rotate a vector by a quaternion (w, x, y, z)"""
    w, axis = q[0], np.array(q[1:])
    return v + 2 * w * np.cross(axis, v) + 2 * np.cross(axis, np.cross(axis, v))


def make_strip(joint_type=PhysicsJointType.HINGE, preload=True, segments=3, length=0.06, mass=1e-4, stiffness=1e-4):
    """A level strip along +x, clamped at the origin, of equal segments joined across y"""
    h = length / segments
    links = [PhysicsLink(name="root", position=vec3(0, 0, 0), mass=0.01, inertia_diagonal=vec3(1e-6, 1e-6, 1e-6))]
    for i in range(segments):
        beyond = segments - i
        moment = beyond * mass * GRAVITY * beyond * h / 2  # of the weight beyond the joint, which turns the strip down, about +y
        links.append(PhysicsLink(
            name=f"segment{i}", label="leaf", parent_index=i, position=vec3((i + 0.5) * h, 0, 0), mass=mass, inertia_diagonal=vec3(1e-9, 5e-9, 5e-9),
            joint_type=joint_type, anchor_in_parent=vec3(0, 0, 0) if i == 0 else vec3(0.5 * h, 0, 0), hinge_axis=vec3(0, 1, 0),
            stiffness=stiffness, damping=0.02 * stiffness, max_rotation=1.0, spring_preload=vec3(0, -moment, 0) if preload else vec3(0, 0, 0),
            shapes=[PhysicsCollisionShape(type=PhysicsShapeType.BOX, size=vec3(0.45 * h, 0.01, 0.0005))]))
    return PhysicsArticulation(name="strip", links=links)


@pytest.mark.cross_platform
class TestLeafSettings:

    def test_segmented_leaves_distinguish_not_set_from_none(self):
        """Not set divides every leaf and an empty list divides none, such as when no leaf is near a fruit"""
        everything = USDExportParameters()._to_c()
        assert everything.has_segmented_leaf_objIDs == 0
        nothing = USDExportParameters(segmented_leaf_objIDs=[])._to_c()
        assert nothing.has_segmented_leaf_objIDs == 1 and nothing.segmented_leaf_count == 0
        some = USDExportParameters(segmented_leaf_objIDs=np.array([7, 9], np.uint32))._to_c()
        assert some.segmented_leaf_objIDs[:some.segmented_leaf_count] == [7, 9]

    @pytest.mark.parametrize("parameters", [USDExportParameters(), USDExportParameters(segmented_leaf_objIDs=[], fruit_mass=0.125),
                                            USDExportParameters(leaf_segments=4, leaf_bending_stiffness=0.25, segmented_leaf_objIDs=[3, 5], petiole_elastic_modulus=2.0 ** 26, gravity_preload=True,
                                                                damping_ratio=0.5),
                                            USDExportParameters(physx_solver_type="TGS", contact_stiffness=0.0, contact_damping=0.5, max_joint_velocity=0.0)])
    def test_settings_survive_the_c_struct(self, parameters):
        back = USDExportParameters._from_c(parameters._to_c())
        for name in ("leaf_segments", "leaf_bending_stiffness", "segmented_leaf_objIDs", "petiole_elastic_modulus", "gravity_preload", "damping_ratio", "physx_solver_type", "contact_stiffness", "contact_damping", "max_joint_velocity", "fruit_mass"):
            expected = getattr(parameters, name)
            assert getattr(back, name) == (pytest.approx(expected) if isinstance(expected, float) else expected), name

    @pytest.mark.parametrize("kwargs, match", [
        ({"leaf_segments": 3}, "leaf_bending_stiffness"),
        ({"leaf_segments": 0}, "leaf_segments"),
        ({"leaf_segments": True}, "leaf_segments"),
        ({"leaf_bending_stiffness": -1e-4}, "leaf_bending_stiffness"),
        ({"segmented_leaf_objIDs": 4}, "segmented_leaf_objIDs"),
        ({"segmented_leaf_objIDs": [1.5]}, "segmented_leaf_objIDs"),
        ({"gravity_preload": "yes"}, "gravity_preload"),
        ({"damping_ratio": float("inf")}, "damping_ratio"),
        ({"physx_solver_type": "pgs"}, "physx_solver_type"),
        ({"physx_solver_type": 1}, "physx_solver_type"),
        ({"contact_stiffness": -1.0}, "contact_stiffness"),
        ({"contact_damping": float("nan")}, "contact_damping"),
        ({"max_joint_velocity": "fast"}, "max_joint_velocity"),
    ])
    def test_bad_settings_are_named(self, kwargs, match):
        with pytest.raises(ValueError, match=match):
            USDExportParameters(**kwargs)._to_c()

    @pytest.mark.parametrize("method", [PlantArchitecture.writePlantStructureUSD, PlantArchitecture.getPlantArticulation])
    def test_keyword_defaults_are_those_of_the_settings(self, method):
        settings = {f.name: f.default for f in dataclasses.fields(USDExportParameters)}
        keywords = {name: p.default for name, p in inspect.signature(method).parameters.items() if name in settings}
        assert len(keywords) > 15
        assert keywords == {name: settings[name] for name in keywords}

    @pytest.mark.parametrize("name", ["hinge_axis", "spring_preload"])
    def test_hinge_vectors_must_be_vec3(self, name):
        for wrong in ((0, 1, 0), RGBcolor(0, 1, 0)):
            strip = make_strip()
            setattr(strip.links[1], name, wrong)
            with pytest.raises(ValueError, match=name):
                strip._to_c()

    @pytest.mark.parametrize("distance", [-0.1, float("nan"), "near", True])
    def test_near_fruit_distance_is_checked(self, distance):
        plants = PlantArchitecture.__new__(PlantArchitecture)
        plants._plantarch_ptr = None
        plants.context = None
        with pytest.raises(ValueError, match="distance"):
            plants.getPlantLeafObjectIDsNearFruit(0, distance)


@pytest.fixture
def context(check_native_library):
    with Context() as context:
        context.seedRandomGenerator(8)
        yield context


@pytest.fixture
def strawberry(context):
    """A strawberry plant with fruit near some of its leaves"""
    require_plugin("plantarchitecture")
    with PlantArchitecture(context) as plants:
        plants.loadPlantModelFromLibrary("strawberry")
        yield plants, plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 90)


@pytest.mark.native_only
class TestLeafArticulation:

    def test_every_leaf_is_one_rigid_piece_by_default(self, strawberry):
        plants, plant = strawberry
        articulation = plants.getPlantArticulation(plant)
        assert all(link.leaf_segment == 0 and link.leaf_segment_count == 1 and not link.segment_triangles and not link.segment_vertices for link in articulation.links)
        assert not any(joint.is_hinge or np.any(array(joint.spring_preload)) for joint in articulation.joints)

    def test_leaves_weigh_what_their_own_area_does(self, strawberry):
        plants, plant = strawberry
        areas = dict(zip(plants.getPlantLeafObjectIDs(plant), plants.getPlantLeafAreas(plant)))
        leaves = [link for link in plants.getPlantArticulation(plant, leaf_mass_per_area=0.08).links if link.type == PlantArticulationLinkType.LEAF]
        assert {link.source_objID for link in leaves} == set(areas), "a leaf is missing"
        for link in leaves:
            assert link.mass == pytest.approx(max(1e-6, 0.08 * areas[link.source_objID]), rel=1e-3)

    def test_segments_are_joined_by_hinges_and_cover_the_leaf(self, context, strawberry):
        plants, plant = strawberry
        articulation = plants.getPlantArticulation(plant, **BENDING)
        joint_of = {joint.child_index: joint for joint in articulation.joints}
        segments = {}
        for i, link in enumerate(articulation.links):
            if link.leaf_segment_count > 1:
                assert link.leaf_segment_count == 3 and link.type == PlantArticulationLinkType.LEAF
                segments.setdefault(link.source_objID, []).append((link.leaf_segment, i))
        assert len(segments) > 5
        for objID, pieces in segments.items():
            assert [k for k, _ in sorted(pieces)] == [0, 1, 2]
            vertices = [v for _, i in pieces for v in articulation.links[i].segment_vertices]
            assert sorted(vertices) == list(range(len(context.getPolymeshObjectVertices(objID))))
            assert all(articulation.links[i].segment_triangles and len(articulation.links[i].segment_triangles) % 3 == 0 for _, i in pieces)
            for k, i in pieces:
                joint = joint_of[i]
                assert joint.is_hinge == (k > 0)
                if k > 0:
                    assert articulation.links[joint.parent_index].source_objID == objID
                    assert np.linalg.norm(array(joint.hinge_axis)) == pytest.approx(1, abs=1e-4)

    def test_preload_carries_the_weight_beyond_each_joint(self, strawberry):
        """The spring's moment on each link balances the weight of everything beyond the joint, about the axes the joint turns on"""
        plants, plant = strawberry
        articulation = plants.getPlantArticulation(plant, **BENDING)
        links = articulation.links
        mass = np.array([link.mass for link in links])
        moment = mass[:, None] * np.array([array(link.position) for link in links])
        for i in reversed(range(len(links))):  # parents precede their children
            if links[i].parent_index >= 0:
                mass[links[i].parent_index] += mass[i]
                moment[links[i].parent_index] += moment[i]
        checked = 0
        for joint in articulation.joints:
            i, link = joint.child_index, links[joint.child_index]
            anchor = array(link.position) + rotate(link.orientation, array(joint.anchor_in_child))
            weight = np.cross(moment[i] / mass[i] - anchor, [0, 0, -GRAVITY * mass[i]])
            spring = rotate(link.orientation, array(joint.spring_preload))
            if joint.is_hinge:
                axis = rotate(link.orientation, array(joint.hinge_axis))
                weight, spring = axis * np.dot(axis, weight), axis * np.dot(axis, spring)
            assert np.linalg.norm(spring + weight) <= 1e-2 * max(np.linalg.norm(weight), 1e-3 * GRAVITY * mass[i])
            checked += 1
        assert checked > 100

    def test_only_the_leaves_asked_for_are_divided(self, strawberry):
        plants, plant = strawberry
        every_leaf = plants.getPlantLeafObjectIDs(plant)
        near = plants.getPlantLeafObjectIDsNearFruit(plant, 0.05)
        assert 0 < len(near) < len(every_leaf)
        assert near == [leaf for leaf in every_leaf if leaf in set(near)]
        assert set(plants.getPlantLeafObjectIDsNearFruit(plant, 0.0)) <= set(near)

        def divided(leaves):
            links = plants.getPlantArticulation(plant, segmented_leaf_objIDs=leaves, **BENDING).links
            return {link.source_objID for link in links if link.leaf_segment_count > 1}

        assert divided(near) and divided(near) <= set(near)
        assert divided([]) == set()
        assert divided(None) >= divided(near)
        with pytest.raises(PlantArchitectureError):
            divided([10 ** 8])

    def test_an_outdated_library_is_refused(self, strawberry, monkeypatch, tmp_path):
        """A library that does not know the leaf settings must not be used as if they had been applied"""
        plants, plant = strawberry
        monkeypatch.setattr(plantarch_wrapper, "_PLANTARCHITECTURE_13102_AVAILABLE", False)
        for call in (lambda: plants.writePlantStructureUSD(plant, tmp_path / "plant.usda"), lambda: plants.getPlantArticulation(plant),
                     lambda: plants.getPlantLeafObjectIDsNearFruit(plant, 0.1)):
            with pytest.raises(NotImplementedError, match="1.3.102.*rebuild"):
                call()

    def test_links_are_at_their_centers_of_mass(self, context, strawberry):
        """The origin of a leaf is the center of its surface, not the average of its vertices, many of which are in the stalk of a leaflet"""
        plants, plant = strawberry
        leaves = [link for link in plants.getPlantArticulation(plant).links if link.type == PlantArticulationLinkType.LEAF]
        for link in leaves:
            moment, area = np.zeros(3), 0.0
            for UUID in context.getObjectPrimitiveUUIDs(link.source_objID):
                if context.doesPrimitiveDataExist(UUID, "object_label") and context.getPrimitiveData(UUID, "object_label") == "petiolule":
                    continue
                a = context.getPrimitiveArea(UUID)
                moment += a * np.mean([array(v) for v in context.getPrimitiveVertices(UUID)], axis=0)
                area += a
            assert array(link.position) == pytest.approx(moment / area, abs=2e-4)

    def test_usd_file_states_centers_of_mass_and_push_settings(self, strawberry, tmp_path):
        plants, plant = strawberry
        plain, pushed = tmp_path / "plain.usda", tmp_path / "pushed.usda"
        plants.writePlantStructureUSD(plant, plain, physx_solver_type="TGS", solver_position_iterations=32, contact_stiffness=0, max_joint_velocity=0)
        plants.writePlantStructureUSD(plant, pushed)
        plain, pushed = plain.read_text(), pushed.read_text()
        for text in (plain, pushed):
            assert text.count("physics:centerOfMass = (0, 0, 0)") == text.count('"PhysicsRigidBodyAPI"') > 100
        assert "solverPositionIterationCount = 32\n" in plain and "solverPositionIterationCount = 8\n" in pushed
        assert 'solverType = "TGS"' in plain and "compliantContact" not in plain and "maxJointVelocity" not in plain
        assert 'solverType = "PGS"' in pushed and "compliantContactStiffness = 200" in pushed and "compliantContactDamping = 2" in pushed
        assert pushed.count("physxJoint:maxJointVelocity = 3000") == pushed.count("physxJoint:armature")
        fruit = sum(link.type == PlantArticulationLinkType.FRUIT for link in plants.getPlantArticulation(plant).links)
        assert pushed.count("PhysicsMaterials/WoodMaterial>") == fruit > 0, "only fruit keep rigid contact"

    def test_unknown_plant_raises(self, strawberry):
        plants, _ = strawberry
        with pytest.raises(PlantArchitectureError):
            plants.getPlantLeafObjectIDsNearFruit(999, 0.1)

    def test_damping_ratio_only_raises_damping(self, strawberry):
        plants, plant = strawberry
        soft = {key: value for key, value in BENDING.items() if key != "damping_ratio"}
        base = np.array([joint.damping for joint in plants.getPlantArticulation(plant, **soft).joints])
        damped = np.array([joint.damping for joint in plants.getPlantArticulation(plant, damping_ratio=0.5, **soft).joints])
        assert np.all(damped >= base) and np.any(damped > 1.1 * base)

    def test_usd_file_has_hinges_between_segments(self, strawberry, tmp_path):
        plants, plant = strawberry
        rigid, bending = tmp_path / "rigid.usda", tmp_path / "bending.usda"
        plants.writePlantStructureUSD(plant, rigid)
        plants.writePlantStructureUSD(plant, bending, **BENDING)
        hinges = sum(joint.is_hinge for joint in plants.getPlantArticulation(plant, **BENDING).joints)
        assert hinges > 10
        assert "PhysicsRevoluteJoint" not in rigid.read_text()
        assert bending.read_text().count("def PhysicsRevoluteJoint") == hinges


@pytest.mark.native_only
class TestLeavesInThePhysicsEngine:

    @pytest.fixture(autouse=True)
    def physics_engine(self, check_native_library):
        require_plugin("physicsengine")

    @staticmethod
    def _run(context, strip, seconds=0.5, **parameters):
        with PhysicsEngine(context) as engine:
            engine.disableMessages()
            articulation = engine.addArticulation(strip)
            engine.initialize(PhysicsEngineParameters(**parameters))
            engine.step(int(round(seconds / engine.getTimestep())))
            return array(engine.getLinkPosition(articulation, len(strip.links) - 1)) - array(strip.links[-1].position)

    @pytest.mark.parametrize("joint_type", [PhysicsJointType.HINGE, PhysicsJointType.BALL])
    def test_preload_holds_a_strip_that_would_otherwise_sag(self, context, joint_type):
        assert self._run(context, make_strip(joint_type, preload=False))[2] < -0.005
        assert np.linalg.norm(self._run(context, make_strip(joint_type, preload=True))) < 1e-5
        assert np.linalg.norm(self._run(context, make_strip(joint_type, preload=True), gravity=False)) < 1e-5

    def test_hinge_needs_an_axis(self, context):
        strip = make_strip()
        strip.links[2].hinge_axis = vec3(0, 0, 0)
        with PhysicsEngine(context) as engine, pytest.raises(Exception, match="hinge"):
            engine.addArticulation(strip)

    def test_mesh_vertices_follow_their_links(self, context):
        strip = make_strip(preload=False)
        nodes = [vec3(x, y, 0) for x in (0.0, 0.02, 0.04, 0.06) for y in (-0.01, 0.01)]
        triangles = [face for i in range(0, 6, 2) for face in ((i, i + 2, i + 3), (i, i + 3, i + 1))]
        UUIDs = [context.addTriangle(*[nodes[k] for k in face]) for face in triangles]
        objID = context.addPolymeshObject(UUIDs)
        context.setPolymeshObjectTopology(objID, nodes, [int3(*face) for face in triangles], UUIDs)
        with PhysicsEngine(context) as engine:
            engine.disableMessages()
            articulation = engine.addArticulation(strip)
            engine.bindPolymeshVerticesToLinks(objID, articulation, [1, 1, 1, 1, 2, 2, 3, 3])
            engine.initialize(PhysicsEngineParameters())
            engine.step(250)
            engine.updateContextGeometry()
            tip = engine.getLinkPointPosition(articulation, 3, vec3(0.06, -0.01, 0))  # where the tip was at rest
        moved = context.getPolymeshObjectVertices(objID)
        assert array(moved[0]) == pytest.approx([0, -0.01, 0], abs=1e-4), "the clamped end stays"
        assert moved[6].z < -0.005
        assert array(moved[6]) == pytest.approx(array(tip), abs=1e-5)

    def test_plant_with_divided_leaves_keeps_its_shape_and_bends_its_meshes(self, context, strawberry):
        plants, plant = strawberry
        leaves = plants.getPlantLeafObjectIDsNearFruit(plant, 0.05)
        settings = USDExportParameters(segmented_leaf_objIDs=leaves, **BENDING)
        description = PlantPhysicsArticulation(plants, plant, settings)
        segment, count = description.getLinkLeafSegments()
        assert set(np.unique(count)) == {1, 3} and set(np.unique(segment)) == {0, 1, 2}
        assert np.all(segment < count)
        with PhysicsEngine(context) as engine:
            engine.disableMessages()
            articulation = engine.addPlant(plants, plant, settings, PlantPhysicsParameters(rigid_internodes=True))
            assert engine.getArticulationLinkCount(articulation) == description.getLinkCount()
            engine.initialize(PhysicsEngineParameters())
            engine.step(250)
            assert engine.getMaxLinkDisplacement() < 1e-3

    @pytest.mark.parametrize("segments", [1, 3])
    def test_a_leaf_pushed_at_its_tip_bends_only_when_divided(self, context, strawberry, segments):
        plants, plant = strawberry
        leaf, _ = max(zip(plants.getPlantLeafObjectIDs(plant), plants.getPlantLeafAreas(plant)), key=lambda pair: pair[1])
        outer = max((link for link in plants.getPlantArticulation(plant, **BENDING).links if link.source_objID == leaf), key=lambda link: link.leaf_segment)
        settings = USDExportParameters(**{**BENDING, "leaf_segments": segments})
        before = np.array([array(v) for v in context.getPolymeshObjectVertices(leaf)])
        with PhysicsEngine(context) as engine:
            engine.disableMessages()
            engine.addPlant(plants, plant, settings, PlantPhysicsParameters(rigid_internodes=True))
            top = vec3(outer.position.x, outer.position.y, before[:, 2].max() + 0.03)
            box = engine.addKinematicBox(top, vec3(0.03, 0.03, 0.03))
            engine.initialize(PhysicsEngineParameters())
            speed = 0.2
            for i in range(200):
                engine.setKinematicBoxPosition(box, vec3(top.x, top.y, top.z - speed * i * engine.getTimestep()), vec3(0, 0, -speed))
                engine.step()
            assert engine.getMaxLinkSpeed() < 5
            engine.updateContextGeometry()
        after = np.array([array(v) for v in context.getPolymeshObjectVertices(leaf)])
        assert np.linalg.norm(after - before, axis=1).max() > 0.01, "the box did not move the leaf"
        # A rigid leaf keeps every distance between its vertices
        change = np.abs(np.linalg.norm(after[:, None] - after[None], axis=2) - np.linalg.norm(before[:, None] - before[None], axis=2)).max()
        assert change > 1e-3 if segments > 1 else change < 1e-5
