"""
High-level interface to the Helios physics engine plug-in.

The physics engine simulates rigid and articulated bodies with MuJoCo: plants built with PlantArchitecture (as articulations of
capsule links joined by springy joints), articulations described directly, kinematic boxes, and robots loaded from URDF or MJCF
model files. One engine holds one scene; createInstance() adds independent parallel copies of it, which stepInstances() advances
on worker threads. Context geometry bound to links follows the simulation through updateContextGeometry().

Robots and their components (pyhelios.Robotics) are built on top of an engine.
"""

import ctypes
import logging
import math
import numbers
from dataclasses import dataclass, field, fields
from enum import IntEnum
from typing import List, Optional, Sequence, Tuple

import numpy as np

from .plugins.registry import get_plugin_registry
from .wrappers import UPhysicsEngineWrapper as pe
from .wrappers.DataTypes import vec3, RGBcolor
from .Context import Context, check_context_alive
from .exceptions import HeliosError

logger = logging.getLogger(__name__)


class PhysicsEngineError(HeliosError):
    """Raised when a physics engine operation fails."""
    pass


class PhysicsShapeType(IntEnum):
    """Collision shape of a link (PhysicsShapeType)"""
    CAPSULE = 0
    SPHERE = 1
    BOX = 2
    ELLIPSOID = 3
    CONVEX_MESH = 4


class PhysicsJointType(IntEnum):
    """Joint between a link and its parent (PhysicsJointType)"""
    WELDED = 0
    BALL = 1
    DETACHABLE = 2
    #: Turns about PhysicsLink.hinge_axis only, as between two strips of a leaf blade
    HINGE = 3


# The organ a plant articulation link represents, and the physical properties of a plant: the same classes as PlantArchitecture's
from .PlantArchitecture import PlantArticulationLinkType, USDExportParameters  # noqa: E402


_UINT_MAX = 2 ** 32 - 1


def _number(owner: str, name: str, value, minimum=None, integer=False):
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ValueError(f"{owner}.{name} must be a number, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{owner}.{name} must be finite, got {value}")
    if integer and value > _UINT_MAX:
        raise ValueError(f"{owner}.{name} must be at most {_UINT_MAX}, got {value}")
    if integer and int(value) != value:
        raise ValueError(f"{owner}.{name} must be a whole number, got {value}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{owner}.{name} must be at least {minimum}, got {value}")


def _require_vec3(value, name: str) -> vec3:
    if not isinstance(value, vec3):
        raise ValueError(f"{name} must be a vec3, got {type(value).__name__}")
    return value


def _require_quaternion(value, name: str) -> None:
    if isinstance(value, (str, bytes)) or not hasattr(value, "__len__") or len(value) != 4:
        raise ValueError(f"{name} must be a quaternion of 4 numbers (w, x, y, z), got {value!r}")
    for v in value:
        if isinstance(v, bool) or not isinstance(v, numbers.Real) or not math.isfinite(v):
            raise ValueError(f"{name} must hold finite numbers, got {v!r}")


def _require_enum(enum_type, value, name: str) -> None:
    try:
        enum_type(value)
    except ValueError:
        raise ValueError(f"{name} must be a {enum_type.__name__}, got {value!r}") from None


def _require_index(value, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral) or not 0 <= value <= _UINT_MAX:
        raise ValueError(f"{name} must be an integer from 0 to {_UINT_MAX}, got {value!r}")
    return int(value)


def _vec3_array(v: vec3):
    return (ctypes.c_float * 3)(v.x, v.y, v.z)


def _to_vec3(buffer) -> vec3:
    return vec3(buffer[0], buffer[1], buffer[2])


def _bool_field(owner, name, value):
    if not isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{owner}.{name} must be a bool, got {type(value).__name__}")


@dataclass
class PhysicsEngineParameters:
    """Settings of the physics simulation. The defaults match PhysicsEngineParameters in the plug-in."""
    #: Physics time step in seconds
    timestep: float = 0.002
    #: MuJoCo integrator: "discrete", "implicitfast", "implicit", "Euler", or "RK4"
    integrator: str = "discrete"
    #: MuJoCo constraint solver: "PGS", "Newton", or "CG"
    solver: str = "PGS"
    #: Time constant in seconds over which contact penetration is corrected; at least twice the time step
    contact_time_constant: float = 0.004
    #: Let the links of articulations collide with each other, in addition to colliding with kinematic bodies
    articulation_collisions: bool = False
    #: Distance in meters at which colliding articulation links start to push each other apart
    articulation_collision_margin: float = 0.001
    #: With articulation_collisions, let links that overlap as the articulations were added stay overlapped
    keep_initial_link_overlaps: bool = False
    #: Let articulation links collide with the ground plane at z = 0
    ground_collisions: bool = False
    #: Sliding friction coefficient of contacts
    friction: float = 0.5
    #: Apply gravity
    gravity: bool = True
    #: Simulate each welded link as part of the body of the nearest link above it that can move (much faster for mostly rigid plants)
    merge_welded_links: bool = True
    #: Megabytes of MuJoCo memory per instance; zero chooses automatically. MuJoCo ends the program if its solver runs out, so leave a wide margin.
    memory_arena_megabytes: float = 0.0
    #: Sliding friction coefficient of contacts with the ground, with ground_collisions. Zero (the default) leaves the ground
    #: frictionless when articulation_collisions is enabled, so that a fallen link slides on indefinitely; a positive value gives
    #: ground contacts sliding, torsional, and rolling friction.
    ground_friction: float = 0.0
    #: Rolling friction of ground contacts in meters, used when ground_friction is positive; a few millimeters stops a fallen fruit
    #: from rolling on indefinitely
    ground_rolling_friction: float = 0.0
    #: Physics steps in a row a joint's elastic moment must exceed its PhysicsLink.rupture_moment before it breaks
    rupture_persistence_steps: int = 3
    #: Share of its damping a joint keeps once it has broken
    broken_joint_damping_fraction: float = 0.05
    #: Capsules of articulation links thinner than this radius in meters (twigs) make soft, force-capped contact with robots instead of
    #: rigid contact, as OrchardBench models twigs. Zero (the default) keeps every contact rigid.
    soft_contact_radius: float = 0.0
    #: Stiffness in N/m of soft contacts, per pair of robot geom and capsule
    soft_contact_stiffness: float = 1200.0
    #: Damping in N s/m of soft contacts while the pair closes
    soft_contact_damping: float = 45.0
    #: Largest force in N of a soft contact, per pair
    soft_contact_max_force: float = 30.0

    def _to_c(self) -> pe.CPhysicsEngineParameters:
        owner = "PhysicsEngineParameters"
        for name in ("timestep", "contact_time_constant", "articulation_collision_margin", "friction", "memory_arena_megabytes"):
            _number(owner, name, getattr(self, name))
        for name in ("ground_friction", "ground_rolling_friction", "soft_contact_radius", "soft_contact_stiffness", "soft_contact_damping", "soft_contact_max_force"):
            _number(owner, name, getattr(self, name), minimum=0.0)
        _number(owner, "rupture_persistence_steps", self.rupture_persistence_steps, minimum=1, integer=True)
        _number(owner, "broken_joint_damping_fraction", self.broken_joint_damping_fraction, minimum=0.0)
        if self.broken_joint_damping_fraction > 1.0:
            raise ValueError(f"{owner}.broken_joint_damping_fraction must be at most 1, got {self.broken_joint_damping_fraction}")
        for name in ("articulation_collisions", "keep_initial_link_overlaps", "ground_collisions", "gravity", "merge_welded_links"):
            _bool_field(owner, name, getattr(self, name))
        for name in ("integrator", "solver"):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value.encode('utf-8')) >= pe.NAME_CAPACITY:
                raise ValueError(f"{owner}.{name} must be a str shorter than {pe.NAME_CAPACITY} bytes")
        c = pe.CPhysicsEngineParameters()
        for f in fields(self):
            value = getattr(self, f.name)
            integer = f.type in (int, 'int')
            setattr(c, f.name, value.encode('utf-8') if isinstance(value, str) else (int(value) if isinstance(value, (bool, np.bool_)) or integer else float(value)))
        return c

    @classmethod
    def _from_c(cls, c: pe.CPhysicsEngineParameters) -> "PhysicsEngineParameters":
        values = {}
        for f in fields(cls):
            raw = getattr(c, f.name)
            if isinstance(raw, bytes):
                values[f.name] = raw.decode('utf-8')
            elif f.type in (bool, 'bool'):
                values[f.name] = bool(raw)
            elif f.type in (int, 'int'):
                values[f.name] = int(raw)
            else:
                values[f.name] = float(raw)
        return cls(**values)


@dataclass
class PlantPhysicsParameters:
    """How a plant is simulated by the physics engine. The defaults match PlantPhysicsParameters in the plug-in."""
    #: Give each joint the armature that USDExportParameters::armature_stability_ratio implies
    apply_joint_armature: bool = False
    #: Largest bend in degrees of each wood joint
    max_joint_bend_degrees: float = 60.0
    #: Give leaves collision shapes
    leaf_collisions: bool = True
    #: Thickness in meters of leaf collision shapes
    leaf_collision_thickness: float = 0.002
    #: Leaf collision shape: "box", "ellipsoid", or "triangles"
    leaf_collision_shape: str = "box"
    #: Weld all internodes to their parents (rigid wood), except flexible_links
    rigid_internodes: bool = False
    #: Weld all leaves to their parents
    rigid_leaves: bool = False
    #: Links that stay flexible when rigid_internodes or rigid_leaves is set
    flexible_links: List[int] = field(default_factory=list)
    #: Links (fruit) held by a detachable joint that can break
    detachable_links: List[int] = field(default_factory=list)
    #: Links whose joint stiffness, damping and armature are multiplied by the matching entry of stiffness_scales; each must keep its
    #: joint. With rigid_internodes, a flexible internode that carries n welded internodes beyond it can be given 1 / (1 + n), so that
    #: it is about as compliant as those internodes bending in series (see two_arm_harvest.series_stiffness_scales).
    stiffness_scaled_links: List[int] = field(default_factory=list)
    #: Positive factor for each link in stiffness_scaled_links
    stiffness_scales: List[float] = field(default_factory=list)
    #: Modulus of rupture of the wood in Pa: each internode with a joint breaks past modulus_of_rupture * pi * r^3 / 4 (green apple wood
    #: is about 45-60 MPa). Zero, the default, makes wood that does not break.
    modulus_of_rupture: float = 0.0

    def _to_c(self) -> Tuple[pe.CPlantPhysicsParameters, list]:
        owner = "PlantPhysicsParameters"
        for name in ("apply_joint_armature", "leaf_collisions", "rigid_internodes", "rigid_leaves"):
            _bool_field(owner, name, getattr(self, name))
        _number(owner, "max_joint_bend_degrees", self.max_joint_bend_degrees)
        _number(owner, "modulus_of_rupture", self.modulus_of_rupture, minimum=0.0)
        _number(owner, "leaf_collision_thickness", self.leaf_collision_thickness)
        if not isinstance(self.leaf_collision_shape, str) or len(self.leaf_collision_shape.encode('utf-8')) >= pe.NAME_CAPACITY:
            raise ValueError(f"{owner}.leaf_collision_shape must be a str shorter than {pe.NAME_CAPACITY} bytes")
        flexible = pe.uint_array(list(self.flexible_links), f"{owner}.flexible_links")
        detachable = pe.uint_array(list(self.detachable_links), f"{owner}.detachable_links")
        scaled = pe.uint_array(list(self.stiffness_scaled_links), f"{owner}.stiffness_scaled_links")
        scales = pe.float_array(list(self.stiffness_scales), f"{owner}.stiffness_scales")
        if scales.size != scaled.size:
            raise ValueError(f"{owner} has {scaled.size} stiffness_scaled_links but {scales.size} stiffness_scales; give one scale per link")
        if np.any(scales <= 0):
            raise ValueError(f"{owner}.stiffness_scales must be positive, got {scales[scales <= 0].tolist()}")
        c = pe.CPlantPhysicsParameters()
        c.apply_joint_armature = int(self.apply_joint_armature)
        c.max_joint_bend_degrees = float(self.max_joint_bend_degrees)
        c.leaf_collisions = int(self.leaf_collisions)
        c.leaf_collision_thickness = float(self.leaf_collision_thickness)
        c.leaf_collision_shape = self.leaf_collision_shape.encode('utf-8')
        c.rigid_internodes = int(self.rigid_internodes)
        c.rigid_leaves = int(self.rigid_leaves)
        c.flexible_links = pe.uptr(flexible)
        c.flexible_link_count = flexible.size
        c.detachable_links = pe.uptr(detachable)
        c.detachable_link_count = detachable.size
        c.stiffness_scaled_links = pe.uptr(scaled)
        c.stiffness_scales = pe.fptr(scales)
        c.stiffness_scaled_link_count = scaled.size
        c.modulus_of_rupture = float(self.modulus_of_rupture)
        # The arrays must outlive the native call
        return c, [flexible, detachable, scaled, scales]


@dataclass
class PhysicsCollisionShape:
    """A collision shape of a link, in the link's frame"""
    type: PhysicsShapeType = PhysicsShapeType.SPHERE
    #: Capsule: (radius, half length, -); sphere: (radius, -, -); box: half sizes; ellipsoid: semi-axes
    size: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    position: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    #: Orientation as a quaternion (w, x, y, z)
    orientation: Tuple[float, float, float, float] = (1.0, 0.0, 0.0, 0.0)
    #: Vertices of a convex mesh
    mesh_vertices: List[vec3] = field(default_factory=list)
    color: RGBcolor = field(default_factory=lambda: RGBcolor(0.45, 0.32, 0.2))


@dataclass
class PhysicsLink:
    """A rigid link of an articulation, in the world frame at rest"""
    name: str
    label: str = ""
    #: Index of the parent link, or -1 for the root
    parent_index: int = -1
    position: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    #: Orientation as a quaternion (w, x, y, z)
    orientation: Tuple[float, float, float, float] = (1.0, 0.0, 0.0, 0.0)
    mass: float = 0.0
    inertia_diagonal: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    joint_type: PhysicsJointType = PhysicsJointType.WELDED
    anchor_in_parent: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    #: Axis of a hinge in the link frame; need not be a unit vector. Not used by other joints.
    hinge_axis: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    stiffness: float = 0.0
    #: Moment in N m, in the link frame, that the spring of a ball joint or hinge exerts on the link in the rest pose. The moment that
    #: balances the weight beyond the joint keeps the link where it is under gravity. Zero makes the rest pose the relaxed one. Left out
    #: when PhysicsEngineParameters.gravity is off.
    spring_preload: vec3 = field(default_factory=lambda: vec3(0, 0, 0))
    damping: float = 0.0
    armature: float = 0.0
    max_rotation: float = 0.0
    #: Elastic moment in N m (stiffness times bend from the rest pose) past which a ball joint breaks; zero never breaks. A broken joint
    #: loses its spring and is no longer limited, separately in each instance, until resetInstance().
    rupture_moment: float = 0.0
    shapes: List[PhysicsCollisionShape] = field(default_factory=list)


@dataclass
class PhysicsArticulation:
    """A tree of links joined by joints, added to an engine with PhysicsEngine.addArticulation()"""
    name: str
    links: List[PhysicsLink] = field(default_factory=list)
    #: Pairs of link indices that never collide with each other
    contact_exclusions: List[Tuple[int, int]] = field(default_factory=list)

    def _to_c(self):
        """The C struct and the arrays it points into, which must outlive the native call"""
        # The native side reads a fixed number of values per entry, so every length and index is checked here
        links = self.links
        n = len(links)
        for i, link in enumerate(links):
            if not isinstance(link, PhysicsLink):
                raise ValueError(f"links[{i}] must be a PhysicsLink, got {type(link).__name__}")
            for name in ("position", "inertia_diagonal", "anchor_in_parent", "hinge_axis", "spring_preload"):
                _require_vec3(getattr(link, name), f"links[{i}].{name}")
            _require_quaternion(link.orientation, f"links[{i}].orientation")
            for field_name in ("mass", "stiffness", "damping", "armature", "max_rotation"):
                _number(f"links[{i}]", field_name, getattr(link, field_name))
            _number(f"links[{i}]", "rupture_moment", link.rupture_moment, minimum=0.0)
            if isinstance(link.parent_index, bool) or not isinstance(link.parent_index, numbers.Integral) or not -1 <= link.parent_index < n or link.parent_index == i:
                raise ValueError(f"links[{i}].parent_index must be -1 or the index of another link (0 to {n - 1}), got {link.parent_index!r}")
            _require_enum(PhysicsJointType, link.joint_type, f"links[{i}].joint_type")
        shapes = [(i, s) for i, link in enumerate(links) for s in link.shapes]
        for i, s in shapes:
            if not isinstance(s, PhysicsCollisionShape):
                raise ValueError(f"links[{i}].shapes must hold PhysicsCollisionShape, got {type(s).__name__}")
            _require_vec3(s.size, f"links[{i}] shape size")
            _require_vec3(s.position, f"links[{i}] shape position")
            _require_quaternion(s.orientation, f"links[{i}] shape orientation")
            _require_enum(PhysicsShapeType, s.type, f"links[{i}] shape type")
            for v in s.mesh_vertices:
                _require_vec3(v, f"links[{i}] shape mesh vertex")
            if not isinstance(s.color, RGBcolor):
                raise ValueError(f"links[{i}] shape color must be an RGBcolor, got {type(s.color).__name__}")
        for pair in self.contact_exclusions:
            if len(pair) != 2 or any(isinstance(k, bool) or not isinstance(k, numbers.Integral) or not 0 <= k < n for k in pair):
                raise ValueError(f"contact_exclusions must hold pairs of link indices (0 to {n - 1}), got {pair!r}")
        keep = {
            "names": b"".join(pe.encode(l.name) + b"\0" for l in links) or b"\0",
            "labels": b"".join(pe.encode(l.label) + b"\0" for l in links) or b"\0",
            "parents": np.array([l.parent_index for l in links] or [0], np.int32),
            "positions": np.array([[l.position.x, l.position.y, l.position.z] for l in links] or [[0, 0, 0]], np.float32),
            "orientations": np.array([list(l.orientation) for l in links] or [[1, 0, 0, 0]], np.float32),
            "masses": np.array([l.mass for l in links] or [0], np.float32),
            "inertias": np.array([[l.inertia_diagonal.x, l.inertia_diagonal.y, l.inertia_diagonal.z] for l in links] or [[0, 0, 0]], np.float32),
            "joints": np.array([int(l.joint_type) for l in links] or [0], np.int32),
            "anchors": np.array([[l.anchor_in_parent.x, l.anchor_in_parent.y, l.anchor_in_parent.z] for l in links] or [[0, 0, 0]], np.float32),
            "hinge_axes": np.array([[l.hinge_axis.x, l.hinge_axis.y, l.hinge_axis.z] for l in links] or [[0, 0, 0]], np.float32),
            "spring_preloads": np.array([[l.spring_preload.x, l.spring_preload.y, l.spring_preload.z] for l in links] or [[0, 0, 0]], np.float32),
            "stiffnesses": np.array([l.stiffness for l in links] or [0], np.float32),
            "dampings": np.array([l.damping for l in links] or [0], np.float32),
            "armatures": np.array([l.armature for l in links] or [0], np.float32),
            "max_rotations": np.array([l.max_rotation for l in links] or [0], np.float32),
            "rupture_moments": np.array([l.rupture_moment for l in links] or [0], np.float32),
            "shape_links": np.array([i for i, _ in shapes] or [0], np.uint32),
            "shape_types": np.array([int(s.type) for _, s in shapes] or [0], np.int32),
            "shape_sizes": np.array([[s.size.x, s.size.y, s.size.z] for _, s in shapes] or [[0, 0, 0]], np.float32),
            "shape_positions": np.array([[s.position.x, s.position.y, s.position.z] for _, s in shapes] or [[0, 0, 0]], np.float32),
            "shape_orientations": np.array([list(s.orientation) for _, s in shapes] or [[1, 0, 0, 0]], np.float32),
            "shape_colors": np.array([[s.color.r, s.color.g, s.color.b] for _, s in shapes] or [[0, 0, 0]], np.float32),
            "vertex_counts": np.array([len(s.mesh_vertices) for _, s in shapes] or [0], np.uint32),
            "vertices": np.array([[v.x, v.y, v.z] for _, s in shapes for v in s.mesh_vertices] or [[0, 0, 0]], np.float32),
            "exclusions": np.array([list(p) for p in self.contact_exclusions] or [[0, 0]], np.uint32),
            "name": pe.encode(self.name),
        }
        c = pe.CPhysicsArticulation()
        c.name = keep["name"]
        c.link_count = len(links)
        c.link_names = keep["names"]
        c.link_labels = keep["labels"]
        c.parent_indices = pe.iptr(keep["parents"])
        c.positions = pe.fptr(keep["positions"])
        c.orientations = pe.fptr(keep["orientations"])
        c.masses = pe.fptr(keep["masses"])
        c.inertia_diagonals = pe.fptr(keep["inertias"])
        c.joint_types = pe.iptr(keep["joints"])
        c.anchors_in_parent = pe.fptr(keep["anchors"])
        c.hinge_axes = pe.fptr(keep["hinge_axes"])
        c.stiffnesses = pe.fptr(keep["stiffnesses"])
        c.spring_preloads = pe.fptr(keep["spring_preloads"])
        c.dampings = pe.fptr(keep["dampings"])
        c.armatures = pe.fptr(keep["armatures"])
        c.max_rotations = pe.fptr(keep["max_rotations"])
        c.rupture_moments = pe.fptr(keep["rupture_moments"])
        c.shape_count = len(shapes)
        c.shape_links = pe.uptr(keep["shape_links"])
        c.shape_types = pe.iptr(keep["shape_types"])
        c.shape_sizes = pe.fptr(keep["shape_sizes"])
        c.shape_positions = pe.fptr(keep["shape_positions"])
        c.shape_orientations = pe.fptr(keep["shape_orientations"])
        c.shape_colors = pe.fptr(keep["shape_colors"])
        c.shape_vertex_counts = pe.uptr(keep["vertex_counts"])
        c.mesh_vertices = pe.fptr(keep["vertices"])
        c.contact_exclusion_count = len(self.contact_exclusions)
        c.contact_exclusions = pe.uptr(keep["exclusions"])
        return c, keep


def _require_plugin(name: str = "physicsengine") -> None:
    if not get_plugin_registry().is_plugin_available(name):
        raise PhysicsEngineError(
            f"This requires the '{name}' plug-in, which is not available.\n\n"
            "The physics engine simulates plants, articulations and robots with MuJoCo.\n\n"
            "To enable it, build PyHelios with all plug-ins:\n"
            "   build_scripts/build_helios\n\n"
            "System requirements:\n"
            "  - Platforms: Windows, Linux, macOS\n"
            "  - Network access at build time to download MuJoCo 3.16.0")


def _native(owner: str, method_name: str, fn, *args):
    try:
        return fn(*args)
    except (NotImplementedError, ValueError):
        raise
    except Exception as e:
        raise PhysicsEngineError(f"{owner}.{method_name} failed: {e}") from e


def _plantarchitecture_pointer(plantarchitecture):
    ptr = getattr(plantarchitecture, "_plantarch_ptr", None)
    if not ptr:
        raise ValueError(f"plantarchitecture must be a live PlantArchitecture, got {type(plantarchitecture).__name__}")
    return ctypes.cast(ptr, ctypes.c_void_p)


class PhysicsEngine:
    """
    A MuJoCo simulation of the plants, articulations, kinematic boxes and robot models of a scene, in one or more parallel instances.

    Build the scene (addPlant(), addArticulation(), addKinematicBox(), addModelFile(), servos and sensors), then initialize(); then
    createInstance() for each further parallel copy, and step() or stepInstances().

    Example:
        >>> with Context() as context:
        ...     plants = PlantArchitecture(context)
        ...     plants.loadPlantModelFromLibrary("tomato")
        ...     plant = plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), 60)
        ...     engine = PhysicsEngine(context)
        ...     tree = engine.addPlant(plants, plant)
        ...     engine.initialize()
        ...     engine.step(500)
        ...     engine.updateContextGeometry()
    """

    def __init__(self, context: Context):
        if not (isinstance(context, Context) or context.__class__.__name__ == 'Context'):
            raise TypeError(f"PhysicsEngine requires a Context instance, got {type(context).__name__}")
        self._engine = None
        self.context = context
        _require_plugin()
        pe.require_available()
        self._engine = _native("PhysicsEngine", "__init__", pe.lib.createPhysicsEngine, ctypes.cast(context.getNativePtr(), ctypes.POINTER(pe.UContext)))
        if not self._engine:
            self._engine = None
            raise PhysicsEngineError("Failed to create PhysicsEngine: the native library returned no engine.")

    def _call(self, method_name: str, fn, *args):
        if self._engine is None:
            raise PhysicsEngineError(f"PhysicsEngine.{method_name}: the engine has been destroyed.")
        check_context_alive(self.context, "PhysicsEngine")
        return _native("PhysicsEngine", method_name, fn, self._engine, *args)

    # ---------------------------------------------------------------- building the scene

    @staticmethod
    def getDefaultParameters() -> PhysicsEngineParameters:
        """The native default settings, which PhysicsEngineParameters() matches"""
        _require_plugin()
        c = pe.CPhysicsEngineParameters()
        pe.lib.getDefaultPhysicsEngineParameters(ctypes.byref(c))
        return PhysicsEngineParameters._from_c(c)

    def addArticulation(self, articulation: PhysicsArticulation) -> int:
        """Add an articulation described link by link; returns its ID"""
        if not isinstance(articulation, PhysicsArticulation):
            raise ValueError(f"articulation must be a PhysicsArticulation, got {type(articulation).__name__}")
        c, keep = articulation._to_c()
        return self._call("addArticulation()", pe.lib.physicsEngineAddArticulation, ctypes.byref(c))

    def addPlant(self, plantarchitecture, plant_id: int, plant_physics: Optional[USDExportParameters] = None, parameters: Optional[PlantPhysicsParameters] = None) -> int:
        """
        Add a plant grown with PlantArchitecture as an articulation; returns its ID. Its Context geometry follows the simulation.

        Args:
            plantarchitecture: The PlantArchitecture holding the plant (built on this engine's Context)
            plant_id: ID of the plant
            plant_physics: Physical properties of wood and organs
            parameters: How the plant is simulated (rigid wood, detachable fruit, leaf collisions)
        """
        pe.require_plant_physics()
        plant_id = _require_index(plant_id, "plant_id")
        plant_physics = plant_physics if plant_physics is not None else USDExportParameters()
        parameters = parameters if parameters is not None else PlantPhysicsParameters()
        if not isinstance(plant_physics, USDExportParameters):
            raise ValueError(f"plant_physics must be a USDExportParameters, got {type(plant_physics).__name__}")
        if not isinstance(parameters, PlantPhysicsParameters):
            raise ValueError(f"parameters must be a PlantPhysicsParameters, got {type(parameters).__name__}")
        c_params, keep = parameters._to_c()
        c_usd = plant_physics._to_c()
        return self._call("addPlant()", lambda e: pe.lib.physicsEngineAddPlant(e, ctypes.cast(self.context.getNativePtr(), ctypes.POINTER(pe.UContext)), _plantarchitecture_pointer(plantarchitecture),
                                                                             plant_id, ctypes.byref(c_usd), ctypes.byref(c_params)))

    def addKinematicBox(self, center: vec3, size: vec3, color: RGBcolor = None) -> int:
        """Add a box that moves only as setKinematicBoxPosition() moves it and pushes what it touches; returns its ID"""
        _require_vec3(center, "center")
        _require_vec3(size, "size")
        color = color if color is not None else RGBcolor(0.9, 0.35, 0.1)
        if not isinstance(color, RGBcolor):
            raise ValueError(f"color must be an RGBcolor, got {type(color).__name__}")
        return self._call("addKinematicBox()", pe.lib.physicsEngineAddKinematicBox, _vec3_array(center), _vec3_array(size), (ctypes.c_float * 3)(color.r, color.g, color.b))

    def addModelFile(self, filename: str, prefix: str, position: vec3 = None, yaw_degrees: float = 0.0, gravity_compensation: bool = False) -> None:
        """Add a robot or other model from a URDF or MJCF file, with every name prefixed by prefix"""
        position = position if position is not None else vec3(0, 0, 0)
        _require_vec3(position, "position")
        _number("addModelFile", "yaw_degrees", yaw_degrees)
        self._call("addModelFile()", pe.lib.physicsEngineAddModelFile, pe.encode(filename), pe.encode(prefix), _vec3_array(position), float(yaw_degrees), int(bool(gravity_compensation)))

    def addPositionServo(self, joint_name: str, stiffness: float, damping: float, force_limit: float = 0.0, armature: float = 0.0) -> None:
        """Drive a joint of a loaded model toward a target position"""
        for name, value in (("stiffness", stiffness), ("damping", damping), ("force_limit", force_limit), ("armature", armature)):
            _number("addPositionServo", name, value)
        self._call("addPositionServo()", pe.lib.physicsEngineAddPositionServo, pe.encode(joint_name), float(stiffness), float(damping), float(force_limit), float(armature))

    def addForceTorqueSensor(self, name: str, body_name: str, position: vec3 = None) -> None:
        position = position if position is not None else vec3(0, 0, 0)
        _require_vec3(position, "position")
        self._call("addForceTorqueSensor()", pe.lib.physicsEngineAddForceTorqueSensor, pe.encode(name), pe.encode(body_name), _vec3_array(position))

    def bindObjectToLink(self, objID: int, articulationID: int, link_index: int) -> None:
        """Make a Context object follow a link"""
        self._call("bindObjectToLink()", pe.lib.physicsEngineBindObjectToLink, _require_index(objID, "objID"), _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"))

    def bindObjectToBody(self, objID: int, body_name: str) -> None:
        """Make a Context object follow a body of a loaded model"""
        self._call("bindObjectToBody()", pe.lib.physicsEngineBindObjectToBody, _require_index(objID, "objID"), pe.encode(body_name))

    def bindTubeNodesToLinks(self, objID: int, articulationID: int, node_link_indices: Sequence[int]) -> None:
        nodes = pe.uint_array(list(node_link_indices), "node_link_indices")
        self._call("bindTubeNodesToLinks()", pe.lib.physicsEngineBindTubeNodesToLinks, _require_index(objID, "objID"), _require_index(articulationID, "articulationID"), pe.uptr(nodes), nodes.size)

    def bindPolymeshVerticesToLinks(self, objID: int, articulationID: int, vertex_link_indices: Sequence[int]) -> None:
        """
        Make each vertex of a Context polymesh object follow a link, so that the mesh bends with the articulation. Call it before
        initialize(). vertex_link_indices holds the link of each vertex, in the order of Context.getPolymeshObjectVertices(). addPlant()
        does this itself for leaves divided into segments.
        """
        vertices = pe.uint_array(list(vertex_link_indices), "vertex_link_indices")
        self._call("bindPolymeshVerticesToLinks()", pe.lib.physicsEngineBindPolymeshVerticesToLinks, _require_index(objID, "objID"), _require_index(articulationID, "articulationID"),
                   pe.uptr(vertices), vertices.size)

    # ---------------------------------------------------------------- simulation and instances

    def initialize(self, parameters: Optional[PhysicsEngineParameters] = None) -> None:
        """Compile the scene; instance 0 exists afterward"""
        parameters = parameters if parameters is not None else PhysicsEngineParameters()
        if not isinstance(parameters, PhysicsEngineParameters):
            raise ValueError(f"parameters must be a PhysicsEngineParameters, got {type(parameters).__name__}")
        c = parameters._to_c()
        self._call("initialize()", pe.lib.physicsEngineInitialize, ctypes.byref(c))

    def createInstance(self) -> int:
        """Add a parallel copy of the scene, at the reset pose; returns its ID"""
        return self._call("createInstance()", pe.lib.physicsEngineCreateInstance)

    def getInstanceCount(self) -> int:
        return self._call("getInstanceCount()", pe.lib.physicsEngineGetInstanceCount)

    def resetInstance(self, instance: int = 0) -> None:
        self._call("resetInstance()", pe.lib.physicsEngineResetInstance, _require_index(instance, "instance"))

    def setResetPose(self, instance: int = 0) -> None:
        """Make an instance's current state the one resetInstance() returns to"""
        self._call("setResetPose()", pe.lib.physicsEngineSetResetPose, _require_index(instance, "instance"))

    def clearResetPose(self) -> None:
        self._call("clearResetPose()", pe.lib.physicsEngineClearResetPose)

    def step(self, step_count: int = 1, instance: int = 0) -> None:
        self._call("step()", pe.lib.physicsEngineStep, _require_index(step_count, "step_count"), _require_index(instance, "instance"))

    def stepInstances(self, step_count: int = 1, thread_count: int = 0) -> None:
        """Advance every instance, on thread_count threads (zero: one per hardware thread)"""
        self._call("stepInstances()", pe.lib.physicsEngineStepInstances, _require_index(step_count, "step_count"), _require_index(thread_count, "thread_count"))

    # ---------------------------------------------------------------- detachable links and kinematic boxes

    def detachLink(self, articulationID: int, link_index: int, instance: int = 0) -> None:
        self._call("detachLink()", pe.lib.physicsEngineDetachLink, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"), _require_index(instance, "instance"))

    def isLinkDetached(self, articulationID: int, link_index: int, instance: int = 0) -> bool:
        return bool(self._call("isLinkDetached()", pe.lib.physicsEngineIsLinkDetached, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"),
                               _require_index(instance, "instance")))

    def getDetachableLinkLoad(self, articulationID: int, link_index: int, instance: int = 0) -> float:
        return self._call("getDetachableLinkLoad()", pe.lib.physicsEngineGetDetachableLinkLoad, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"),
                          _require_index(instance, "instance"))

    def setDetachForce(self, articulationID: int, link_index: int, force: float, instance: int = 0) -> None:
        _number("setDetachForce", "force", force)
        self._call("setDetachForce()", pe.lib.physicsEngineSetDetachForce, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"), float(force),
                   _require_index(instance, "instance"))

    def clearDetachForces(self, instance: int = 0) -> None:
        self._call("clearDetachForces()", pe.lib.physicsEngineClearDetachForces, _require_index(instance, "instance"))

    def getLoadDetachmentCount(self, instance: int = 0) -> int:
        return self._call("getLoadDetachmentCount()", pe.lib.physicsEngineGetLoadDetachmentCount, _require_index(instance, "instance"))

    def splitTubesAtLink(self, articulationID: int, link_index: int) -> None:
        self._call("splitTubesAtLink()", pe.lib.physicsEngineSplitTubesAtLink, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"))

    def setKinematicBoxPosition(self, boxID: int, center: vec3, velocity: vec3 = None, instance: int = 0) -> None:
        _require_vec3(center, "center")
        velocity = velocity if velocity is not None else vec3(0, 0, 0)
        _require_vec3(velocity, "velocity")
        self._call("setKinematicBoxPosition()", pe.lib.physicsEngineSetKinematicBoxPosition, _require_index(boxID, "boxID"), _vec3_array(center), _vec3_array(velocity), _require_index(instance, "instance"))

    # ---------------------------------------------------------------- Context geometry and display

    def updateContextGeometry(self, instance: int = 0) -> None:
        """Move the Context geometry bound to links to where an instance has them"""
        self._call("updateContextGeometry()", pe.lib.physicsEngineUpdateContextGeometry, _require_index(instance, "instance"))

    def setContextUpdateTolerance(self, tolerance: float) -> None:
        _number("setContextUpdateTolerance", "tolerance", tolerance, minimum=0)
        self._call("setContextUpdateTolerance()", pe.lib.physicsEngineSetContextUpdateTolerance, float(tolerance))

    def getDisplayBodyCount(self) -> int:
        return self._call("getDisplayBodyCount()", pe.lib.physicsEngineGetDisplayBodyCount)

    def getDisplayBodyNames(self) -> List[str]:
        return self._call("getDisplayBodyNames()", lambda e: pe.read_strings(pe.lib.physicsEngineGetDisplayBodyNames, e))

    def getDisplayBodyPoses(self, instance: int = 0) -> np.ndarray:
        """The pose of every display body: shape (bodies, 7), x, y, z, qw, qx, qy, qz"""
        poses = np.empty((self.getDisplayBodyCount(), 7), np.float32)
        self._call("getDisplayBodyPoses()", pe.lib.physicsEngineGetDisplayBodyPoses, pe.fptr(poses), poses.size, _require_index(instance, "instance"))
        return poses

    def showDisplayBodyPoses(self, poses, instance: int = 0) -> None:
        """Move the Context geometry to the given display body poses (as getDisplayBodyPoses() gives them), for showing a recorded state"""
        array = pe.float_array(poses, "poses")
        self._call("showDisplayBodyPoses()", pe.lib.physicsEngineShowDisplayBodyPoses, pe.fptr(array), array.size, _require_index(instance, "instance"))

    def writeMJCF(self, filename: str) -> None:
        """Write the compiled scene as a MuJoCo MJCF file"""
        self._call("writeMJCF()", pe.lib.physicsEngineWriteMJCF, pe.encode(filename))

    # ---------------------------------------------------------------- queries

    def getSimulationTime(self, instance: int = 0) -> float:
        return self._call("getSimulationTime()", pe.lib.physicsEngineGetSimulationTime, _require_index(instance, "instance"))

    def getTimestep(self) -> float:
        return self._call("getTimestep()", pe.lib.physicsEngineGetTimestep)

    def getLinkCount(self) -> int:
        return self._call("getLinkCount()", pe.lib.physicsEngineGetLinkCount)

    def getArticulationCount(self) -> int:
        return self._call("getArticulationCount()", pe.lib.physicsEngineGetArticulationCount)

    def getArticulationLinkCount(self, articulationID: int) -> int:
        return self._call("getArticulationLinkCount()", pe.lib.physicsEngineGetArticulationLinkCount, _require_index(articulationID, "articulationID"))

    def getLinkLabel(self, articulationID: int, link_index: int) -> str:
        a, l = _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index")
        return self._call("getLinkLabel()", lambda e: pe.read_string(pe.lib.physicsEngineGetLinkLabel, e, a, l))

    def getLinkBodyID(self, articulationID: int, link_index: int) -> int:
        return self._call("getLinkBodyID()", pe.lib.physicsEngineGetLinkBodyID, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"))

    def hasOwnBody(self, articulationID: int, link_index: int) -> bool:
        return bool(self._call("hasOwnBody()", pe.lib.physicsEngineHasOwnBody, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index")))

    def getGeomLink(self, geom_ID: int) -> Optional[Tuple[int, int]]:
        """
        Find the articulation link that a MuJoCo collision shape (geom) belongs to (helios-core v1.3.101+).

        With PhysicsEngineParameters.merge_welded_links, a body can carry the shapes of several links, so the body of a contact does not
        tell which link was touched; its geom does.

        Args:
            geom_ID: MuJoCo geom ID, from 0 to the model's number of geoms minus 1

        Returns:
            ``(articulationID, link_index)`` when the geom belongs to an articulation link, or ``None`` when it does not: kinematic
            boxes, the ground and shapes of models loaded with addModelFile() belong to no link, which is a normal result, not an error.

        Raises:
            ValueError: If geom_ID is not a non-negative int
            PhysicsEngineError: If the engine is not initialized or the geom does not exist
            NotImplementedError: If the native library predates helios-core v1.3.101
        """
        if isinstance(geom_ID, bool) or not isinstance(geom_ID, numbers.Integral) or not 0 <= geom_ID <= 2 ** 31 - 1:
            raise ValueError(f"geom_ID must be an integer from 0 to 2^31 - 1, got {geom_ID!r}")
        pe.require_geom_link()
        articulation = ctypes.c_uint()
        link = ctypes.c_uint()
        found = self._call("getGeomLink()", pe.lib.physicsEngineGetGeomLink, int(geom_ID), ctypes.byref(articulation), ctypes.byref(link))
        if not found:
            return None
        return int(articulation.value), int(link.value)

    def getLinkPosition(self, articulationID: int, link_index: int, instance: int = 0) -> vec3:
        out = pe.vec3_buffer()
        self._call("getLinkPosition()", pe.lib.physicsEngineGetLinkPosition, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"), _require_index(instance, "instance"), out)
        return _to_vec3(out)

    def isLinkBroken(self, articulationID: int, link_index: int, instance: int = 0) -> bool:
        """Whether a link's joint has broken (PhysicsLink.rupture_moment) in an instance since it was last reset"""
        return bool(self._call("isLinkBroken()", pe.lib.physicsEngineIsLinkBroken, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"), _require_index(instance, "instance")))

    def getBrokenLinkCount(self, instance: int = 0) -> int:
        """Joints broken in an instance since it was created or last reset"""
        return int(self._call("getBrokenLinkCount()", pe.lib.physicsEngineGetBrokenLinkCount, _require_index(instance, "instance")))

    def getSoftContactForce(self, instance: int = 0) -> float:
        """Total magnitude in N of the soft contact forces (PhysicsEngineParameters.soft_contact_radius) in the last physics step of an instance"""
        return float(self._call("getSoftContactForce()", pe.lib.physicsEngineGetSoftContactForce, _require_index(instance, "instance")))

    def getLinkRuptureMoment(self, articulationID: int, link_index: int) -> float:
        """Rupture moment of a link's joint in N m; zero if it never breaks"""
        return float(self._call("getLinkRuptureMoment()", pe.lib.physicsEngineGetLinkRuptureMoment, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index")))

    def setBreakageEnabled(self, enabled: bool) -> None:
        """Turn breaking of joints on or off for every instance (on by default), for example off while a plant settles"""
        if not isinstance(enabled, bool):
            raise ValueError(f"enabled must be a bool, got {type(enabled).__name__}")
        self._call("setBreakageEnabled()", pe.lib.physicsEngineSetBreakageEnabled, int(enabled))

    def isBreakageEnabled(self) -> bool:
        return bool(self._call("isBreakageEnabled()", pe.lib.physicsEngineIsBreakageEnabled))

    def getLinkPointPosition(self, articulationID: int, link_index: int, rest_point: vec3, instance: int = 0) -> vec3:
        """Where a point fixed to a link is now, given where it is when the link is in its rest pose"""
        _require_vec3(rest_point, "rest_point")
        out = pe.vec3_buffer()
        self._call("getLinkPointPosition()", pe.lib.physicsEngineGetLinkPointPosition, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"), _vec3_array(rest_point),
                   _require_index(instance, "instance"), out)
        return _to_vec3(out)

    def getLinkPositions(self, articulationID: int, link_indices: Sequence[int], instance: int = 0) -> np.ndarray:
        """Positions of several links of an articulation: shape (links, 3)"""
        links = pe.uint_array(list(link_indices), "link_indices")
        out = np.empty((links.size, 3), np.float32)
        self._call("getLinkPositions()", pe.lib.physicsEngineGetLinkPositions, _require_index(articulationID, "articulationID"), pe.uptr(links), links.size, _require_index(instance, "instance"), pe.fptr(out))
        return out

    def getExternalContactForce(self, articulationID: int, instance: int = 0) -> vec3:
        out = pe.vec3_buffer()
        self._call("getExternalContactForce()", pe.lib.physicsEngineGetExternalContactForce, _require_index(articulationID, "articulationID"), _require_index(instance, "instance"), out)
        return _to_vec3(out)

    def getContactCount(self, instance: int = 0) -> int:
        return self._call("getContactCount()", pe.lib.physicsEngineGetContactCount, _require_index(instance, "instance"))

    def getMaxLinkDisplacement(self, instance: int = 0) -> float:
        return self._call("getMaxLinkDisplacement()", pe.lib.physicsEngineGetMaxLinkDisplacement, _require_index(instance, "instance"))

    def getMaxLinkSpeed(self, instance: int = 0) -> float:
        return self._call("getMaxLinkSpeed()", pe.lib.physicsEngineGetMaxLinkSpeed, _require_index(instance, "instance"))

    def getMaxKinematicBoxPenetration(self, instance: int = 0) -> float:
        return self._call("getMaxKinematicBoxPenetration()", pe.lib.physicsEngineGetMaxKinematicBoxPenetration, _require_index(instance, "instance"))

    def getLinkOverlapCount(self, min_depth: float = 0.0, instance: int = 0) -> int:
        _number("getLinkOverlapCount", "min_depth", min_depth)
        return self._call("getLinkOverlapCount()", pe.lib.physicsEngineGetLinkOverlapCount, float(min_depth), _require_index(instance, "instance"))

    def getMaxLinkOverlapDepth(self, instance: int = 0) -> float:
        return self._call("getMaxLinkOverlapDepth()", pe.lib.physicsEngineGetMaxLinkOverlapDepth, _require_index(instance, "instance"))

    def getExcludedInitialOverlapCount(self) -> int:
        return self._call("getExcludedInitialOverlapCount()", pe.lib.physicsEngineGetExcludedInitialOverlapCount)

    def disableMessages(self) -> None:
        self._call("disableMessages()", pe.lib.physicsEngineDisableMessages)

    def enableMessages(self) -> None:
        self._call("enableMessages()", pe.lib.physicsEngineEnableMessages)

    # ---------------------------------------------------------------- lifetime

    def getNativePtr(self):
        return self._engine

    def destroy(self) -> None:
        if self._engine is not None:
            pe.lib.destroyPhysicsEngine(self._engine)
            self._engine = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.destroy()

    def __del__(self):
        if getattr(self, "_engine", None) is not None:
            try:
                self.destroy()
            except Exception as e:
                import warnings
                warnings.warn(f"Error in PhysicsEngine.__del__: {e}")


class ContactSensor:
    """
    Contact forces on a body of a loaded model (and the bodies it carries), split by what touches it: each articulation link's label
    (such as "wood", "fruit" and "leaf" for plants), kinematic boxes, other model bodies, and optionally a target link.
    """

    def __init__(self, engine: PhysicsEngine, body_name: str):
        if not isinstance(engine, PhysicsEngine):
            raise ValueError(f"engine must be a PhysicsEngine, got {type(engine).__name__}")
        self._sensor = None
        self.engine = engine
        self._sensor = engine._call("ContactSensor()", pe.lib.createContactSensor, pe.encode(body_name))

    def _call(self, method_name: str, fn, *args):
        if self._sensor is None:
            raise PhysicsEngineError(f"ContactSensor.{method_name}: the sensor has been destroyed.")
        if self.engine.getNativePtr() is None:
            raise PhysicsEngineError(f"ContactSensor.{method_name}: the PhysicsEngine it was built on has been destroyed.")
        check_context_alive(self.engine.context, "ContactSensor")
        return _native("ContactSensor", method_name, fn, self._sensor, *args)

    def prepareInstances(self) -> None:
        self._call("prepareInstances()", pe.lib.contactSensorPrepareInstances)

    def getPreparedInstanceCount(self) -> int:
        return self._call("getPreparedInstanceCount()", pe.lib.contactSensorGetPreparedInstanceCount)

    def setTargetLink(self, articulationID: int, link_index: int, instance: int = 0) -> None:
        """Report contacts with this link as the partner "target", rather than by its label"""
        self._call("setTargetLink()", pe.lib.contactSensorSetTargetLink, _require_index(articulationID, "articulationID"), _require_index(link_index, "link_index"), _require_index(instance, "instance"))

    def clearTargetLink(self, instance: int = 0) -> None:
        self._call("clearTargetLink()", pe.lib.contactSensorClearTargetLink, _require_index(instance, "instance"))

    def getPartnerNames(self) -> List[str]:
        return self._call("getPartnerNames()", lambda s: pe.read_strings(pe.lib.contactSensorGetPartnerNames, s))

    def getForces(self, instance: int = 0) -> np.ndarray:
        """Force from each partner in getPartnerNames() order: shape (partners, 3), N in the world frame"""
        count = self._call("getPartnerNames()", pe.lib.contactSensorGetPartnerCount)
        out = np.empty((count, 3), np.float32)
        self._call("getForces()", pe.lib.contactSensorGetForces, _require_index(instance, "instance"), pe.fptr(out), out.size)
        return out

    def getForce(self, partner: str, instance: int = 0) -> vec3:
        out = pe.vec3_buffer()
        self._call("getForce()", pe.lib.contactSensorGetForce, pe.encode(partner), _require_index(instance, "instance"), out)
        return _to_vec3(out)

    def getTotalForce(self, excluded_partners: Sequence[str] = (), instance: int = 0) -> vec3:
        names, count = pe.string_array(list(excluded_partners))
        out = pe.vec3_buffer()
        self._call("getTotalForce()", pe.lib.contactSensorGetTotalForce, names, count, _require_index(instance, "instance"), out)
        return _to_vec3(out)

    def isPenetrating(self, excluded_partners: Sequence[str] = (), instance: int = 0) -> bool:
        names, count = pe.string_array(list(excluded_partners))
        return bool(self._call("isPenetrating()", pe.lib.contactSensorIsPenetrating, names, count, _require_index(instance, "instance")))

    def getNativePtr(self):
        return self._sensor

    def destroy(self) -> None:
        if self._sensor is not None:
            pe.lib.destroyContactSensor(self._sensor)
            self._sensor = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.destroy()

    def __del__(self):
        if getattr(self, "_sensor", None) is not None:
            try:
                self.destroy()
            except Exception:
                pass


def plantLinkLabel(link_type: PlantArticulationLinkType) -> str:
    """The label the physics engine gives links of a plant organ type (as ContactSensor reports them)"""
    _require_plugin()
    pe.require_plant_physics()
    return _native("plantLinkLabel", "()", lambda: pe.read_string(pe.lib.physicsEnginePlantLinkLabel, int(PlantArticulationLinkType(link_type))))


class PlantPhysicsArticulation:
    """
    The links and joints of a plant as an articulation (PlantArchitecture::getPlantArticulation()), for choosing links to simulate as
    flexible or detachable, and for finding organs near a point.
    """

    def __init__(self, plantarchitecture, plant_id: int, parameters: Optional[USDExportParameters] = None):
        self._articulation = None
        _require_plugin()
        pe.require_plant_physics()
        parameters = parameters if parameters is not None else USDExportParameters()
        if not isinstance(parameters, USDExportParameters):
            raise ValueError(f"parameters must be a USDExportParameters, got {type(parameters).__name__}")
        self.plantarchitecture = plantarchitecture
        c = parameters._to_c()
        self._articulation = _native("PlantPhysicsArticulation", "__init__", pe.lib.createPlantArticulation, _plantarchitecture_pointer(plantarchitecture), _require_index(plant_id, "plant_id"),
                                     ctypes.byref(c))
        self._count = int(pe.lib.plantArticulationGetLinkCount(self._articulation))

    def _per_link(self, fn, dtype, values_per_link=1):
        shape = (self._count,) if values_per_link == 1 else (self._count, values_per_link)
        out = np.empty(shape, dtype)
        ptr = out.ctypes.data_as(ctypes.POINTER({np.float32: ctypes.c_float, np.int32: ctypes.c_int, np.uint32: ctypes.c_uint}[dtype]))
        _native("PlantPhysicsArticulation", fn.__name__, fn, self._articulation, ptr, out.size)
        return out

    def getLinkCount(self) -> int:
        return self._count

    def getLinkNames(self) -> List[str]:
        return pe.read_strings(pe.lib.plantArticulationGetLinkNames, self._articulation)

    def getLinkTypes(self) -> np.ndarray:
        """PlantArticulationLinkType of each link"""
        return self._per_link(pe.lib.plantArticulationGetLinkTypes, np.int32)

    def getLinkParents(self) -> np.ndarray:
        return self._per_link(pe.lib.plantArticulationGetLinkParents, np.int32)

    def getLinkPositions(self) -> np.ndarray:
        return self._per_link(pe.lib.plantArticulationGetLinkPositions, np.float32, 3)

    def getLinkOrientations(self) -> np.ndarray:
        return self._per_link(pe.lib.plantArticulationGetLinkOrientations, np.float32, 4)

    def getLinkRadii(self) -> np.ndarray:
        return self._per_link(pe.lib.plantArticulationGetLinkRadii, np.float32)

    def getLinkHalfLengths(self) -> np.ndarray:
        return self._per_link(pe.lib.plantArticulationGetLinkHalfLengths, np.float32)

    def getLinkMasses(self) -> np.ndarray:
        return self._per_link(pe.lib.plantArticulationGetLinkMasses, np.float32)

    def getLinkObjectIDs(self) -> np.ndarray:
        return self._per_link(pe.lib.plantArticulationGetLinkObjectIDs, np.uint32)

    def getLinkLeafSegments(self) -> Tuple[np.ndarray, np.ndarray]:
        """(which segment of its leaf each link is, counted from the base of the blade; how many segments that leaf has). 0 and 1 for a leaf in one piece and for any other link."""
        return self._per_link(pe.lib.plantArticulationGetLinkLeafSegments, np.uint32), self._per_link(pe.lib.plantArticulationGetLinkLeafSegmentCounts, np.uint32)

    def getJoints(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """(parent link, child link, stiffness, damping) of every joint"""
        n = int(_native("PlantPhysicsArticulation", "getJoints()", pe.lib.plantArticulationGetJointCount, self._articulation))
        parents, children = np.empty(n, np.int32), np.empty(n, np.int32)
        stiffnesses, dampings = np.empty(n, np.float32), np.empty(n, np.float32)
        _native("PlantPhysicsArticulation", "getJoints()", pe.lib.plantArticulationGetJoints, self._articulation, pe.iptr(parents), pe.iptr(children), pe.fptr(stiffnesses), pe.fptr(dampings), n)
        return parents, children, stiffnesses, dampings

    def findLinksInBox(self, link_type: PlantArticulationLinkType, box_min: vec3, box_max: vec3) -> List[int]:
        """Links of a type whose position lies in an axis-aligned box"""
        _require_vec3(box_min, "box_min")
        _require_vec3(box_max, "box_max")
        count = ctypes.c_uint()
        ptr = _native("PlantPhysicsArticulation", "findLinksInBox()", pe.lib.plantArticulationFindLinksInBox, self._articulation, int(PlantArticulationLinkType(link_type)), _vec3_array(box_min),
                      _vec3_array(box_max), ctypes.byref(count))
        return pe.uint_list(ptr, count)

    def findBearingInternode(self, link_index: int) -> int:
        """The internode that bears an organ link"""
        return _native("PlantPhysicsArticulation", "findBearingInternode()", pe.lib.plantArticulationFindBearingInternode, self._articulation, _require_index(link_index, "link_index"))

    def findSupportingInternodes(self, link_index: int, count: int) -> List[int]:
        """Up to count internodes behind a link, toward the trunk"""
        n = ctypes.c_uint()
        ptr = _native("PlantPhysicsArticulation", "findSupportingInternodes()", pe.lib.plantArticulationFindSupportingInternodes, self._articulation, _require_index(link_index, "link_index"),
                      _require_index(count, "count"), ctypes.byref(n))
        return pe.uint_list(ptr, n)

    def destroy(self) -> None:
        if self._articulation is not None:
            pe.lib.destroyPlantArticulation(self._articulation)
            self._articulation = None

    def __del__(self):
        if getattr(self, "_articulation", None) is not None:
            try:
                self.destroy()
            except Exception:
                pass


class NearestPlantOrgan:
    """Finds the organ of a type nearest a point, such as the wood behind a fruit"""

    def __init__(self, articulation: PlantPhysicsArticulation, link_type: PlantArticulationLinkType):
        if not isinstance(articulation, PlantPhysicsArticulation):
            raise ValueError(f"articulation must be a PlantPhysicsArticulation, got {type(articulation).__name__}")
        self._finder = None
        self.articulation = articulation
        self._finder = _native("NearestPlantOrgan", "__init__", pe.lib.createNearestPlantOrgan, articulation._articulation, int(PlantArticulationLinkType(link_type)))

    def find(self, points) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        For each point (shape (points, 3), or one vec3): the nearest organ's link index, the offset from the point to the organ's
        axis (shape (points, 3)), and the distance to its surface.
        """
        if isinstance(points, vec3):
            points = [[points.x, points.y, points.z]]
        array = np.ascontiguousarray(points, dtype=np.float32).reshape(-1, 3)
        n = array.shape[0]
        links = np.empty(n, np.uint32)
        offsets = np.empty((n, 3), np.float32)
        distances = np.empty(n, np.float32)
        _native("NearestPlantOrgan", "find()", pe.lib.nearestPlantOrganFind, self._finder, pe.fptr(array), n, pe.uptr(links), pe.fptr(offsets), pe.fptr(distances))
        return links, offsets, distances

    def find_live(self, points, engine: "PhysicsEngine", articulationID: int, instance: int = 0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        As find(), with the organs where they are now in one instance of a simulation (the plant added to engine as articulationID),
        so that the search follows wood that bends. Slower than find(), which searches the rest shape.
        """
        if not isinstance(engine, PhysicsEngine):
            raise ValueError(f"engine must be a PhysicsEngine, got {type(engine).__name__}")
        if isinstance(points, vec3):
            points = [[points.x, points.y, points.z]]
        array = pe.float_array(points, "points").reshape(-1, 3)
        n = array.shape[0]
        links = np.empty(n, np.uint32)
        offsets = np.empty((n, 3), np.float32)
        distances = np.empty(n, np.float32)
        if engine._engine is None:
            raise PhysicsEngineError("NearestPlantOrgan.find_live(): the engine has been destroyed.")
        check_context_alive(engine.context, "PhysicsEngine")
        _native("NearestPlantOrgan", "find_live()", pe.lib.nearestPlantOrganFindLive, self._finder, engine._engine, _require_index(articulationID, "articulationID"), _require_index(instance, "instance"),
                pe.fptr(array), n, pe.uptr(links), pe.fptr(offsets), pe.fptr(distances))
        return links, offsets, distances

    def getNativePtr(self):
        return self._finder

    def destroy(self) -> None:
        if self._finder is not None:
            pe.lib.destroyNearestPlantOrgan(self._finder)
            self._finder = None

    def __del__(self):
        if getattr(self, "_finder", None) is not None:
            try:
                self.destroy()
            except Exception:
                pass
