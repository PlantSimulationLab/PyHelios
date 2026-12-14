"""
A two-arm gantry harvester picking apples from a fruiting wall, for as long as an episode lasts.

The harvester stands in the alley beside the row. A gantry carries two suction arms in a vertical plane parallel to the row
(x = plane_x). Each arm moves in that plane, along the row (y) and up and down (z), and extends toward the trees, normal to the
plane (+x). The arms have no angular joints: all three of each arm's joints slide. The plane is split at y = 0 into two vertical
slices, one per arm; an arm's along-row travel stops short of the split, so the arms can never cross into each other's space.

Each episode lasts a fixed time. Each arm always has a target: the fruit left in its slice nearest it. When a held fruit comes
off, the arm carries it back: the fruit counts as picked when the arm has retracted to the plane still holding it, where the cup
lets it go into the bin below, and the arm's next target is chosen. A fruit dropped on the way, or knocked off without being held,
is a loss. A fruit the arm lets go of while it is still on the tree, or that slips from the cup max_slips_per_fruit times (2), is
left on the tree for the rest of the episode; letting go costs nothing but the time spent on it. The episode ends early only if an arm presses on the wood hard enough for its protective stop.

Actions (8): for each arm (left, then right), velocities along the row, up and along the extension as fractions of max_speed,
and a grip value (positive: seal the cup on the target when it can; otherwise let go).

Observations (37): for each arm (left, then right), the target fruit from the cup's mouth (3); the wood the target hangs from, from
the target, where it is now (3); whether it has a target (1); its three joint positions (3); whether its cup holds the target (1);
whether it is carrying a picked fruit back (1); the seal's load as a fraction of what breaks it (1); how far the held fruit's stem is
bent from its natural direction, in units of 90 degrees (1); the contact force of the arm
on the wood in units of 10 N (1); the offset from the cup's mouth to the nearest wood, where it is now (3). Then the fraction of the
episode elapsed (1).

The wood of the trees is rigid except, behind each fruit the arms can reach, the branch back toward the trunk for
flexible_wood_length (0.6 m), so that a branch bends as its fruit is pulled; plant joints get armature, which keeps the constraint
solver well conditioned. The force to detach each fruit is drawn for each episode from a normal distribution (18 +/- 7 N, kept
within 7-38 N), after straight-pull measurements on apple stems: 16.3 +/- 7.5 N over Gala, Golden Delicious and Red Delicious
(Michigan State), 19.9-24.8 N (Penn State), and a median of 15 N over 7-38 N for robotic picks in the field. That is the force of a
straight pull. A fruit whose stem is bent from its natural direction while it is held comes off with less (bend_detach_factor(), after
Li et al. 2016: about 60% at 10 degrees, 19% at 30 degrees), and bending alone detaches it past a critical angle drawn for each fruit
(47 +/- 9 degrees). Each fruit stem bends at its spur like a spring of 0.05 N m/rad, as measured for Gala. Fallen fruit come to rest
on the ground (sliding and rolling friction).
"""

import shutil
import tempfile
import weakref
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

import numpy as np

from ...FruitHarvestTask import FruitHarvestTask, FruitHarvestTaskParameters, VacuumCupParameters
from ...PhysicsEngine import PhysicsEngineParameters, PlantPhysicsParameters, PlantArticulationLinkType, NearestPlantOrgan
from ...wrappers.DataTypes import vec3, RGBcolor
from ..task import RobotTask, Outcomes, register_task
from ..components import VacuumCup, ContactByOrgan, ProtectiveStop, NearestOrgan as NearestOrganView
from ..actions import JointVelocityAction, GripAction

ARMS = ("left", "right")
#: Observations of each arm, in order, and their sizes
ARM_OBSERVATIONS = (("to_target", 3), ("stem", 3), ("has_target", 1), ("joints", 3), ("gripped", 1), ("carrying", 1), ("seal_load", 1), ("stem_bend", 1),
                    ("contact", 1), ("nearest_wood", 3))
ARM_OBSERVATION_SIZE = sum(n for _, n in ARM_OBSERVATIONS)
#: Index of each arm observation in an arm's block of observations
ARM_INDEX = {}
_start = 0
for _name, _size in ARM_OBSERVATIONS:
    ARM_INDEX[_name] = slice(_start, _start + _size)
    _start += _size


@dataclass
class TwoArmGantry:
    """The harvester's geometry. Positions are in meters, in the world frame (the row runs along y through x = 0)."""
    #: Where the arms' plane stands, in the alley beside the row
    plane_x: float = -1.0
    #: Farthest each arm extends from the plane toward the trees
    reach: float = 1.2
    #: The plane spans y from -half_width to half_width; each arm has one half
    half_width: float = 0.5
    #: An arm's center stays this far from the split at y = 0, so the cups' lips (radius 0.029 m) never cross it
    split_clearance: float = 0.03
    #: Lowest and highest the arms reach
    z_min: float = 0.5
    z_max: float = 2.8
    #: Fastest each joint moves, in m/s
    max_speed: float = 0.4
    #: Farthest each sliding joint's target can lead the joint, in m: in the plane, and along the extension (shorter, so that an
    #: extension blocked by a fruit or branch presses on it gently)
    max_lead: float = 0.08
    max_extension_lead: float = 0.03
    #: Clearance in meters that a fruit's straight path from the plane must keep from the wood to be a candidate: the cup's lip (0.029 m in
    #: radius) and a margin. Checked on the tree as it hangs once settled, which is where the arm lines up on the fruit.
    path_clearance: float = 0.045

    #: Height the bin below the arms needs (its walls stop BIN_TOP_CLEARANCE below the lowest travel of the arms)
    BIN_MIN_HEIGHT = 0.2
    BIN_TOP_CLEARANCE = 0.08

    def __post_init__(self):
        for name in ("reach", "max_speed", "max_lead", "max_extension_lead", "path_clearance"):
            if not getattr(self, name) > 0:
                raise ValueError(f"TwoArmGantry.{name} must be positive, got {getattr(self, name)}")
        if not 0 <= self.split_clearance < self.half_width:
            raise ValueError(f"TwoArmGantry needs 0 <= split_clearance < half_width, got {self.split_clearance} and {self.half_width}")
        if not self.z_min < self.z_max:
            raise ValueError(f"TwoArmGantry needs z_min < z_max, got {self.z_min} and {self.z_max}")
        if self.z_min - self.BIN_TOP_CLEARANCE < self.BIN_MIN_HEIGHT:
            raise ValueError(f"TwoArmGantry.z_min ({self.z_min} m) leaves no room below the arms for the bin they deliver fruit into "
                             f"(it needs at least {self.BIN_MIN_HEIGHT + self.BIN_TOP_CLEARANCE} m)")

    def slice(self, arm: str):
        """(lowest, highest) y of an arm's center"""
        if arm == "left":
            return -self.half_width, -self.split_clearance
        if arm == "right":
            return self.split_clearance, self.half_width
        raise ValueError(f"arm must be 'left' or 'right', got {arm!r}")

    def slice_center(self, arm: str) -> float:
        low, high = self.slice(arm)
        return 0.5 * (low + high)

    def z_center(self) -> float:
        return 0.5 * (self.z_min + self.z_max)


#: Position servos on each arm's joints: (stiffness N/m, damping N s/m, force limit N, armature kg)
SERVOS = {"y": (20000.0, 2000.0, 500.0, 2.0), "z": (20000.0, 2000.0, 500.0, 2.0), "x": (10000.0, 1000.0, 300.0, 1.0)}
#: The cup's mouth in the frame of an arm's tool, which faces +x
CUP_FACE = vec3(0.0, 0.0, 0.0)


def gantry_urdf(gantry: TwoArmGantry, cup: VacuumCupParameters) -> str:
    """The harvester as a URDF, with the frame at the robot's base (plane_x, 0, 0)"""
    lip = cup.lip_radius
    parts = ['<?xml version="1.0"?>',
             '<!-- Two-arm gantry harvester: two suction arms that slide in a vertical plane (y, z) and extend along +x. -->',
             '<robot name="two_arm_gantry">',
             '  <mujoco><compiler fusestatic="false" discardvisual="true"/></mujoco>',
             '  <link name="frame"><inertial><mass value="50"/><inertia ixx="5" iyy="5" izz="5" ixy="0" ixz="0" iyz="0"/></inertial></link>']
    for arm in ARMS:
        low, high = gantry.slice(arm)
        center = gantry.slice_center(arm)
        half_travel = 0.5 * (high - low)
        z_half = 0.5 * (gantry.z_max - gantry.z_min)
        tube = gantry.reach - 0.03
        lips = "\n".join(f'    <collision name="{arm}_lip{k}"><origin xyz="0 {lip * np.cos(2 * np.pi * k / 12):.5f} {lip * np.sin(2 * np.pi * k / 12):.5f}"/><geometry><sphere radius="{cup.lip_thickness:.4f}"/></geometry></collision>'
                         for k in range(12))
        parts += [
            f'  <link name="{arm}_carriage_y"><inertial><mass value="6"/><inertia ixx="0.05" iyy="0.05" izz="0.05" ixy="0" ixz="0" iyz="0"/></inertial></link>',
            f'  <joint name="{arm}_y" type="prismatic"><origin xyz="0 {center:.5f} {gantry.z_center():.5f}"/><parent link="frame"/><child link="{arm}_carriage_y"/>'
            f'<axis xyz="0 1 0"/><limit lower="{-half_travel:.5f}" upper="{half_travel:.5f}" effort="500" velocity="1"/></joint>',
            f'  <link name="{arm}_carriage_z"><inertial><mass value="4"/><inertia ixx="0.03" iyy="0.03" izz="0.03" ixy="0" ixz="0" iyz="0"/></inertial></link>',
            f'  <joint name="{arm}_z" type="prismatic"><parent link="{arm}_carriage_y"/><child link="{arm}_carriage_z"/>'
            f'<axis xyz="0 0 1"/><limit lower="{-z_half:.5f}" upper="{z_half:.5f}" effort="500" velocity="1"/></joint>',
            # The tool: a tube behind the cup, so that at full extension it spans from the plane to the cup. Its mouth is at the tool's origin.
            f'  <link name="{arm}_tool">',
            f'    <inertial><origin xyz="{-0.5 * tube:.4f} 0 0"/><mass value="1.5"/><inertia ixx="0.001" iyy="0.15" izz="0.15" ixy="0" ixz="0" iyz="0"/></inertial>',
            f'    <collision name="{arm}_tube"><origin xyz="{-0.5 * tube - 0.03:.4f} 0 0" rpy="0 1.5708 0"/><geometry><cylinder radius="0.02" length="{tube:.4f}"/></geometry></collision>',
            f'    <collision name="{arm}_cup"><origin xyz="-0.03 0 0"/><geometry><sphere radius="0.012"/></geometry></collision>',
            lips,
            '  </link>',
            f'  <joint name="{arm}_x" type="prismatic"><parent link="{arm}_carriage_z"/><child link="{arm}_tool"/>'
            f'<axis xyz="1 0 0"/><limit lower="0" upper="{gantry.reach:.5f}" effort="300" velocity="1"/></joint>',
        ]
    parts.append('</robot>')
    return "\n".join(parts) + "\n"


def _depths(parents):
    """Depth of each link from the root, computed on demand"""
    depth = {}

    def depth_of(link):
        chain = []
        while link not in depth and link >= 0:
            chain.append(link)
            link = int(parents[link])
        d = depth.get(link, -1)
        for l in reversed(chain):
            d += 1
            depth[l] = d
        return depth[chain[0]] if chain else depth[link]

    return depth_of


def _walk_toward_trunk(articulation, fruit, length):
    """The internodes from a fruit's bearing internode back toward the trunk, up to length meters along them (the root excluded)"""
    parents = articulation.getLinkParents()
    types = articulation.getLinkTypes()
    half = articulation.getLinkHalfLengths()
    internode = int(PlantArticulationLinkType.INTERNODE)
    link = articulation.findBearingInternode(int(fruit))
    travelled = 0.0
    while link >= 0 and parents[link] >= 0 and types[link] == internode and travelled < length:
        yield int(link)
        travelled += 2.0 * float(half[link])
        link = int(parents[link])


def flexible_wood(articulation, fruit_links, length: float, spacing: int = 1) -> list:
    """
    The internodes simulated as flexible: for each fruit, the wood from the fruit back toward the trunk, up to length meters along it.
    A fixed number of internodes is not enough, since most fruit hang on spurs whose internodes are a few millimeters long: the
    branch behind the spur, which does most of the bending, would be rigid.

    With spacing k > 1, only internodes whose depth from the root is a multiple of k bend, each carrying the internodes welded beyond
    it; series_stiffness_scales() gives the factors that make each such joint as compliant as the internodes it stands for. The depth
    decides, not the walk from each fruit, so chains of fruit that share a branch keep the same joints.
    """
    if spacing < 1:
        raise ValueError(f"spacing must be at least 1, got {spacing}")
    depth_of = _depths(articulation.getLinkParents())
    flexible = set()
    for fruit in fruit_links:
        for link in _walk_toward_trunk(articulation, fruit, length):
            if depth_of(link) % spacing == 0:
                flexible.add(link)
    return sorted(flexible)


def series_stiffness_scales(articulation, fruit_links, length: float, flexible) -> dict:
    """
    For each flexible internode from flexible_wood(), the factor on its joint stiffness that makes it as compliant as itself and the n
    welded internodes it carries toward each fruit, taken as springs of equal stiffness in series: 1 / (1 + n). Where the paths from
    several fruit differ, the factor is their mean. Internodes beyond the last flexible one toward the trunk are part of the rigid wood.

    Summing the welded joints' own compliances instead (1 / K = sum of 1 / K_j) over-softens the branch: it gives each welded joint the
    full lever arm of the joint it is lumped into, so the thin internodes nearest the fruit, which bend little under a load at the
    fruit, dominate. On a fruiting-wall apple tree it left settled fruit twice as far from where they settle with a joint at every
    internode as the equal-stiffness factor does.
    """
    flexible = set(int(f) for f in flexible)
    per_link = {}
    for fruit in fruit_links:
        carried = 0  # welded internodes passed since the last flexible one
        for link in _walk_toward_trunk(articulation, fruit, length):
            if link in flexible:
                per_link.setdefault(link, []).append(1.0 / (1.0 + carried))
                carried = 0
            else:
                carried += 1
    return {link: float(np.mean(values)) for link, values in sorted(per_link.items())}


def bend_detach_factor(bend_degrees) -> np.ndarray:
    """
    The share of a straight pull's detach force that detaches a fruit whose stem is bent this many degrees from its natural direction.
    From the bend-and-pull measurements of Li et al. (2016, Gala; Comput. Electron. Agric. 127:633-640), the mean of their fits along
    and against the stem's growth direction, F = 0.015 b^2 - 1.155 b + 26.09 N, made relative to its value at 0 degrees. They measured
    10 to 30 degrees; beyond 35 degrees, where the fit turns up again, the factor is held at its value there (0.155). Bu et al. (2021)
    found a horizontal pull detaching a hanging fruit at 29% of the force of a vertical one, in line with this.
    """
    b = np.clip(np.asarray(bend_degrees, np.float64), 0.0, 35.0)
    return (0.015 * b * b - 1.155 * b + 26.09) / 26.09


def stem_bend_angle(base, fruit, natural) -> np.ndarray:
    """
    Degrees between each fruit's stem now (base to fruit) and where it would be unbent (base to natural, the fruit's rest position carried
    along by the wood it hangs from), for points of shape (n, 3)
    """
    now = np.asarray(fruit, np.float64) - np.asarray(base, np.float64)
    unbent = np.asarray(natural, np.float64) - np.asarray(base, np.float64)
    cos = np.sum(now * unbent, axis=-1) / np.maximum(np.linalg.norm(now, axis=-1) * np.linalg.norm(unbent, axis=-1), 1e-12)
    return np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))


def stem_stiffness_scales(articulation, stiffness: float) -> dict:
    """
    For the joints of each fruit's stem (its peduncle links, back from the fruit), the factor that gives them, in series, a bending
    stiffness of stiffness N m/rad at the spur. Li et al. (2016) measured the stem-spur joint of Gala apples as a linear spring: the
    fruit came off at 37-43 mN m after 45-50 degrees of bend, about 0.05 N m/rad.
    """
    parents = articulation.getLinkParents()
    types = articulation.getLinkTypes()
    _, children, joint_stiffness, _ = articulation.getJoints()
    K = dict(zip((int(c) for c in children), (float(k) for k in joint_stiffness)))
    fruit, peduncle = int(PlantArticulationLinkType.FRUIT), int(PlantArticulationLinkType.PEDUNCLE)
    scales = {}
    for link in np.flatnonzero(types == fruit):
        stem = []
        parent = int(parents[link])
        while parent >= 0 and types[parent] == peduncle:
            stem.append(parent)
            parent = int(parents[parent])
        if stem:
            # sum over the stem of 1 / (s K_i) = 1 / stiffness, with the same factor s on every joint
            factor = stiffness * sum(1.0 / K[j] for j in stem)
            for j in stem:
                scales[j] = factor
    return scales


def settled_stem_reference(engine, articulation_id: int, bearing: int, bearing_rest: np.ndarray, settled_fruit: np.ndarray, instance: int = 0) -> np.ndarray:
    """
    The point in a fruit's bearing internode's rest frame that lands where the fruit hangs in the engine's current pose, which is then the
    fruit's natural position relative to that internode: PhysicsEngine.getLinkPointPosition() of it follows the internode as it moves. Taken
    on the settled tree, it measures a stem's bend from how the fruit hangs under gravity, not from the tree as it was grown.
    """
    r0 = np.asarray(bearing_rest, float)
    points = [r0, r0 + [1.0, 0, 0], r0 + [0, 1.0, 0], r0 + [0, 0, 1.0]]
    mapped = [np.array(engine.getLinkPointPosition(articulation_id, bearing, vec3(*map(float, q)), instance).to_list()) for q in points]
    A = np.stack([mapped[1] - mapped[0], mapped[2] - mapped[0], mapped[3] - mapped[0]], axis=1)
    return r0 + np.linalg.solve(A, np.asarray(settled_fruit, float) - mapped[0])


def draw_detach_forces(rng: np.random.Generator, count: int, mean: float, sd: float, low: float, high: float) -> np.ndarray:
    """count forces from a normal distribution kept within [low, high] (values outside it are drawn again)"""
    forces = rng.normal(mean, sd, count) if sd > 0 else np.full(count, float(mean))
    outside = (forces < low) | (forces > high)
    while np.any(outside):
        forces[outside] = rng.normal(mean, sd, int(outside.sum()))
        outside = (forces < low) | (forces > high)
    return forces


def candidate_fruit(positions: np.ndarray, types: np.ndarray, gantry: TwoArmGantry, arm: str, wood=None) -> list:
    """
    The fruit an arm can pick: in its slice, within its vertical travel, in front of its cup within its reach, and, given the wood
    (a NearestPlantOrgan of the internodes), with a straight path from the plane that keeps path_clearance from it
    """
    low, high = gantry.slice(arm)
    result = []
    for link in np.flatnonzero(types == int(PlantArticulationLinkType.FRUIT)):
        x, y, z = positions[link]
        if not (low <= y <= high and gantry.z_min <= z <= gantry.z_max and gantry.plane_x + 0.1 <= x <= gantry.plane_x + gantry.reach - 0.05):
            continue
        if wood is not None:
            # The cup's path, from the plane to just short of the fruit
            xs = np.arange(gantry.plane_x, x - 0.06, 0.02)
            if xs.size:
                _, _, distances = wood.find(np.stack([xs, np.full_like(xs, y), np.full_like(xs, z)], axis=1))
                if distances.min() < gantry.path_clearance:
                    continue
        result.append(int(link))
    return result


def add_harvester_geometry(scene, gantry: TwoArmGantry, cup: VacuumCupParameters) -> None:
    """
    Give the harvester Context geometry, for showing it with the Visualizer: a static frame with rails, and for each arm a mast that
    slides along the row, a carriage that slides up it, and the extending tube with its cup. Moving parts are bound to the robot's
    bodies, as they stand in the zero pose. None of it collides; the robot's collision shapes are those of its URDF.
    """
    from ...wrappers.DataTypes import vec2
    context, engine = scene.context, scene.engine
    frame_color, mast_color, carriage_color = RGBcolor(0.35, 0.37, 0.4), RGBcolor(0.95, 0.55, 0.1), RGBcolor(0.15, 0.15, 0.17)
    tube_color, cup_color = RGBcolor(0.8, 0.82, 0.85), RGBcolor(0.08, 0.08, 0.08)
    x_rail = gantry.plane_x - 0.18
    span = gantry.half_width + 0.15
    # The frame: two posts at the ends of the plane, rails along the row above and below the arms' travel, and a base
    for y in (-span, span):
        context.addBoxObject(center=vec3(x_rail, y, 0.5 * (gantry.z_max + 0.15)), size=vec3(0.08, 0.08, gantry.z_max + 0.15), color=frame_color)
    for z in (gantry.z_min - 0.12, gantry.z_max + 0.12):
        context.addBoxObject(center=vec3(x_rail, 0, z), size=vec3(0.06, 2 * span, 0.06), color=frame_color)
    context.addBoxObject(center=vec3(x_rail - 0.35, 0, 0.1), size=vec3(0.7, 2 * span + 0.2, 0.2), color=frame_color)

    for arm in ARMS:
        y = gantry.slice_center(arm)
        z = gantry.z_center()
        prefix = "robot/"
        mast = context.addBoxObject(center=vec3(x_rail + 0.06, y, z), size=vec3(0.05, 0.07, gantry.z_max - gantry.z_min + 0.2), color=mast_color)
        engine.bindObjectToBody(mast, prefix + f"{arm}_carriage_y")
        carriage = context.addBoxObject(center=vec3(gantry.plane_x - 0.07, y, z), size=vec3(0.16, 0.12, 0.12), color=carriage_color)
        engine.bindObjectToBody(carriage, prefix + f"{arm}_carriage_z")
        tube = context.addConeObject(vec3(gantry.plane_x - gantry.reach, y, z), vec3(gantry.plane_x - 0.03, y, z), 0.02, 0.02, ndivs=16, color=tube_color)
        engine.bindObjectToBody(tube, prefix + f"{arm}_tool")
        mouth = context.addConeObject(vec3(gantry.plane_x - 0.03, y, z), vec3(gantry.plane_x, y, z), 0.014, cup.lip_radius, ndivs=24, color=cup_color)
        engine.bindObjectToBody(mouth, prefix + f"{arm}_tool")
    context.addPatch(center=vec3(0, 0, 0), size=vec2(12, 12), color=RGBcolor(0.42, 0.36, 0.26))


def bin_boxes(gantry: TwoArmGantry) -> list:
    """
    The (center, size) of each box of the bin the arms deliver fruit into: an open crate on the ground below the plane, in front of
    the gantry frame, where a retracted cup lets go. A fruit dropped from the top of the arms' travel lands at about 7 m/s, so the
    floor and walls are thick enough not to be passed through in a time step, and the walls as tall as the arms allow.
    """
    span = gantry.half_width + 0.1
    x0, x1, wall, floor = gantry.plane_x - 0.09, gantry.plane_x + 0.3, 0.06, 0.1  # the frame's rails stand at plane_x - 0.18
    height = gantry.z_min - gantry.BIN_TOP_CLEARANCE
    boxes = [(vec3(0.5 * (x0 + x1), y, 0.5 * height), vec3(x1 - x0 + wall, wall, height)) for y in (-span, span)]
    boxes += [(vec3(x, 0, 0.5 * height), vec3(wall, 2 * span + wall, height)) for x in (x0, x1)]
    # The floor's top is 2 cm above the ground; the rest of it is below the ground
    boxes.append((vec3(0.5 * (x0 + x1), 0, 0.02 - 0.5 * floor), vec3(x1 - x0, 2 * span, floor)))
    return boxes


def add_bin(scene, gantry: TwoArmGantry) -> None:
    """The bin of bin_boxes(), as kinematic boxes, so fruit let go over it land in it (the arms pass above it and do not touch it)"""
    color = RGBcolor(0.55, 0.38, 0.2)
    for center, size in bin_boxes(gantry):
        scene.engine.addKinematicBox(center, size, color)


#: Height (m) the trees may not grow below, just above the ground: hanging shoots that reach it are pruned as the tree grows, as a grower
#: would, rather than left for the ground to strike on the first step
GROUND_CLIPPING = 0.02


def links_below_ground(articulation, clearance: float = 0.01) -> list:
    """The links of a plant articulation that start within clearance of the ground plane or below it, in its grown shape. The ground
    would strike them on the first step and the simulation diverge. The root, which stands on the ground fixed to the world, is not counted."""
    positions, radii, parents = articulation.getLinkPositions(), articulation.getLinkRadii(), articulation.getLinkParents()
    return np.flatnonzero((positions[:, 2] - radii < clearance) & (parents >= 0)).tolist()


def screen_tree(seed: int, gantry: Optional[TwoArmGantry] = None, plant_age: float = 2114.0) -> dict:
    """
    Grow a tree as the task does, without simulating it, and report whether it can be used: the candidate fruit of each arm, and the
    plant links that start inside the bin (which its kinematic boxes would push) or below the ground. Takes seconds rather than the minutes of building
    and settling a simulation, so seeds can be screened before training.
    """
    from ...Context import Context
    from ...PlantArchitecture import PlantArchitecture
    from ...PhysicsEngine import PlantPhysicsArticulation
    gantry = gantry if gantry is not None else TwoArmGantry()
    if not isinstance(gantry, TwoArmGantry):
        raise ValueError(f"gantry must be a TwoArmGantry, got {type(gantry).__name__}")
    context = Context()
    try:
        context.seedRandomGenerator(int(seed))
        plants = PlantArchitecture(context)
        plants.enableGroundClipping(GROUND_CLIPPING)
        plants.loadPlantModelFromLibrary("apple_fruitingwall")
        plant_id = plants.buildPlantInstanceFromLibrary(vec3(0, 0, 0), plant_age)
        plants.removePlantLeaves(plant_id)
        articulation = PlantPhysicsArticulation(plants, plant_id)
        positions, types = articulation.getLinkPositions(), articulation.getLinkTypes()
        wood = NearestPlantOrgan(articulation, PlantArticulationLinkType.INTERNODE)
        candidates = {arm: candidate_fruit(positions, types, gantry, arm, wood) for arm in ARMS}
        radii = articulation.getLinkRadii()
        in_bin = set()
        for center, size in bin_boxes(gantry):
            c, h = np.array(center.to_list()), 0.5 * np.array(size.to_list())
            inside = np.all(np.abs(positions - c) <= h + radii[:, None], axis=1)
            in_bin.update(np.flatnonzero(inside).tolist())
        below = links_below_ground(articulation)
        return {"seed": int(seed), "candidates": {arm: list(map(int, v)) for arm, v in candidates.items()}, "links_in_bin": sorted(in_bin),
                "links_below_ground": below, "usable": bool(candidates["left"] or candidates["right"]) and not in_bin and not below}
    finally:
        context.__exit__(None, None, None)


def add_leaves_to_draw(scene, plant, variant, age, position=None, after_growth=None):
    """
    Grow the tree of a variant again, from the same seed (variant), at the same position (the origin unless given) and with the same
    after_growth step it had (such as hedging), and keep only its leaves and petioles, so that the Visualizer draws them on the simulated
    tree without simulating them. Each follows the simulated wood nearest it, so leaves move with branches that bend. Returns the copy's
    PlantArchitecture, which must be kept alive with its leaves.
    """
    from ...PlantArchitecture import PlantArchitecture
    context = scene.context
    context.seedRandomGenerator(int(variant))
    copy = PlantArchitecture(context)
    copy.enableGroundClipping(GROUND_CLIPPING)
    copy.loadPlantModelFromLibrary("apple_fruitingwall")
    copy_id = copy.buildPlantInstanceFromLibrary(position if position is not None else vec3(0, 0, 0), age)
    if after_growth is not None:
        after_growth(copy, copy_id)
    simulated = plant.plantarchitectures[-1].getPlantInternodeLengths(plant.plant_ids[-1])
    if not np.allclose(copy.getPlantInternodeLengths(copy_id), simulated):
        raise RuntimeError(f"The tree regrown from seed {variant} to draw its leaves differs from the simulated one, so its leaves would not sit on its branches")
    kept = list(copy.getPlantLeafObjectIDs(copy_id)) + list(copy.getPlantPetioleObjectIDs(copy_id))
    keep = set(kept)
    context.deleteObject([obj for obj in copy.getAllPlantObjectIDs(copy_id) if obj not in keep])
    articulation, articulation_id = plant.articulations[-1], plant.articulation_ids[-1]
    centers = np.array([context.getObjectCenter(obj).to_list() for obj in kept], np.float64)
    wood = NearestPlantOrgan(articulation, PlantArticulationLinkType.INTERNODE)
    links = np.asarray(wood.find(centers)[0]).reshape(-1)
    for obj, link in zip(kept, links):
        scene.engine.bindObjectToLink(int(obj), int(articulation_id), int(link))
    return copy


@register_task("two_arm_apple_harvest")
class TwoArmAppleHarvest(RobotTask):
    """
    Two suction arms on a gantry pick as many apples as they can from a fruiting wall in a fixed time (see the module's documentation).

    Config (all optional):
      - gantry (TwoArmGantry), cup (VacuumCupParameters), episode_seconds (30), plant_age (2114 days)
      - flexible_wood_length (0.6 m of branch behind each fruit in reach simulated as flexible; 0 to use flexible_internodes_per_candidate, 4, instead)
      - flexible_joint_spacing (4: only every k-th internode of that wood bends, each joint made as compliant as the internodes it
        stands for in series, see series_stiffness_scales(); 1 for a joint at every internode, several times slower)
      - joint_armature (True: give the plant's joints armature, which the constraint solver needs to converge quickly)
      - settling_physics_steps (5000), protective_stop_force (50 N)
      - detach_force_mean (18 N), detach_force_sd (7 N), min_detach_force (7 N), max_detach_force (38 N): the normal distribution each
        fruit's detach force for a straight pull is drawn from every episode, kept within the bounds
      - bend_detachment (True: a held fruit's detach force falls as its stem bends, see bend_detach_factor()), critical_bend_mean (47.4
        degrees) and critical_bend_sd (8.5 degrees): the stem bend at which a held fruit comes off by bending alone, drawn for each fruit
      - stem_stiffness (0.05 N m/rad: the bending stiffness of each fruit stem at its spur; 0 keeps the plant model's)
      - branch_drag_penalty (5 per meter): the reward lost as the wood a held fruit hangs from is dragged from where it was when the
        cup took hold, which a picker avoids since it damages the spur and branch
      - modulus_of_rupture (50 MPa, green wood; 0 for wood that does not break): flexible wood breaks when its bending moment passes
        modulus_of_rupture * pi * r^3 / 4, and snap_penalty (5) is the reward lost for each branch broken. Breaking is off while the trees
        settle. The trees carry their crop at up to 60% of this; a 6 N sideways pull on a fruit loads its nearest wood to 60-95% of it.
      - deliver_extension (0.05 m: how far out an arm may still be when it delivers a fruit), knock_off_penalty (8), drop_penalty (5)
      - max_slips_per_fruit (2: slips after which an arm gives up on a fruit and moves to the next)
      - for showing: show (False: give the harvester and the ground geometry for the Visualizer, which changes nothing simulated) and
        show_leaves (False: with show, draw the trees' leaves, grown from the same seed, without simulating them). The bin is always
        simulated (and drawn), so that delivered fruit land in it.
      - leaves (False: keep and simulate the trees' leaves). Simulated leaves change the simulation: their petioles collide and they
        weigh down the branches, so a policy trained without them does worse with them.
    """

    control_hz = 25.0
    # Fallen fruit come to rest: without ground friction they would slide (or roll) away indefinitely
    physics = PhysicsEngineParameters(ground_collisions=True, articulation_collisions=True, keep_initial_link_overlaps=True, memory_arena_megabytes=32.0,
                                      ground_friction=1.0, ground_rolling_friction=0.003)

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        c = self.config
        self.gantry = c.get("gantry", TwoArmGantry())
        if not isinstance(self.gantry, TwoArmGantry):
            raise ValueError(f"config['gantry'] must be a TwoArmGantry, got {type(self.gantry).__name__}")
        self.cup_parameters = c.get("cup", VacuumCupParameters())
        if not isinstance(self.cup_parameters, VacuumCupParameters):
            raise ValueError(f"config['cup'] must be a VacuumCupParameters, got {type(self.cup_parameters).__name__}")
        self.max_steps = int(round(float(c.get("episode_seconds", 30.0)) * self.control_hz))
        self.plant_age = float(c.get("plant_age", 2114.0))
        self.flexible_per_candidate = int(c.get("flexible_internodes_per_candidate", 4))
        self.flexible_length = float(c.get("flexible_wood_length", 0.6))
        self.flexible_spacing = int(c.get("flexible_joint_spacing", 4))
        self.joint_armature = bool(c.get("joint_armature", True))
        self.settling_steps = int(c.get("settling_physics_steps", 5000))
        self.show = bool(c.get("show", False))
        self.leaves = bool(c.get("leaves", False))
        self.stop_force = float(c.get("protective_stop_force", 50.0))
        self.min_detach, self.max_detach = float(c.get("min_detach_force", 7.0)), float(c.get("max_detach_force", 38.0))
        self.detach_mean, self.detach_sd = float(c.get("detach_force_mean", 18.0)), float(c.get("detach_force_sd", 7.0))
        self.bend_detachment = bool(c.get("bend_detachment", True))
        self.critical_bend_mean, self.critical_bend_sd = float(c.get("critical_bend_mean", 47.4)), float(c.get("critical_bend_sd", 8.5))
        self.stem_stiffness = float(c.get("stem_stiffness", 0.05))
        self.branch_drag_penalty = float(c.get("branch_drag_penalty", 5.0))
        self.modulus_of_rupture = float(c.get("modulus_of_rupture", 50e6))
        self.snap_penalty = float(c.get("snap_penalty", 5.0))
        self.deliver_extension = float(c.get("deliver_extension", 0.05))
        self.knock_off_penalty = float(c.get("knock_off_penalty", 8.0))
        self.drop_penalty = float(c.get("drop_penalty", 5.0))
        self.max_slips_per_fruit = int(c.get("max_slips_per_fruit", 2))
        if self.max_slips_per_fruit < 1:
            raise ValueError(f"config['max_slips_per_fruit'] must be at least 1, got {self.max_slips_per_fruit}")
        if self.flexible_spacing < 1:
            raise ValueError(f"config['flexible_joint_spacing'] must be at least 1, got {self.flexible_spacing}")
        if self.max_steps < 1:
            raise ValueError(f"config['episode_seconds'] must be at least one control step (1 / {self.control_hz} s), got {c.get('episode_seconds')}")
        for name, value in (("flexible_wood_length", self.flexible_length), ("deliver_extension", self.deliver_extension), ("settling_physics_steps", self.settling_steps)):
            if value < 0:
                raise ValueError(f"config['{name}'] must not be negative, got {value}")
        self.show_leaves = bool(c.get("show_leaves", False))
        if self.show_leaves and not self.show:
            raise ValueError("config['show_leaves'] needs config['show']")
        if not 0 < self.min_detach <= self.detach_mean <= self.max_detach:
            raise ValueError(f"detach forces must satisfy 0 < min <= mean <= max, got {self.min_detach}, {self.detach_mean} and {self.max_detach}")
        if not self.detach_sd >= 0:
            raise ValueError(f"config['detach_force_sd'] must not be negative, got {self.detach_sd}")
        for name, value in (("stem_stiffness", self.stem_stiffness), ("critical_bend_sd", self.critical_bend_sd), ("branch_drag_penalty", self.branch_drag_penalty),
                            ("modulus_of_rupture", self.modulus_of_rupture), ("snap_penalty", self.snap_penalty)):
            if not value >= 0:
                raise ValueError(f"config['{name}'] must not be negative, got {value}")
        directory = tempfile.mkdtemp(prefix="two_arm_gantry_")
        weakref.finalize(self, shutil.rmtree, directory, ignore_errors=True)
        self.urdf = Path(directory) / "two_arm_gantry.urdf"
        self.urdf.write_text(gantry_urdf(self.gantry, self.cup_parameters))
        self.candidates = {arm: [] for arm in ARMS}  # per arm: a list per variant
        self.flexible_links = []  # per variant
        self.plant_physics_parameters = []  # per variant
        self._leaf_copies = []  # the plants whose leaves are drawn, kept alive with their geometry

    # ---------------------------------------------------------------- the scene

    def build_scene(self, scene, variant):
        gantry = self.gantry
        harvest_settings = replace(FruitHarvestTaskParameters(), flexible_internodes_per_candidate=self.flexible_per_candidate)

        def physics(articulation):
            positions, types = articulation.getLinkPositions(), articulation.getLinkTypes()
            wood = NearestPlantOrgan(articulation, PlantArticulationLinkType.INTERNODE)
            per_arm = {arm: candidate_fruit(positions, types, gantry, arm, wood) for arm in ARMS}
            for arm in ARMS:
                self.candidates[arm].append(per_arm[arm])
            reachable = per_arm["left"] + per_arm["right"]
            if not reachable:
                raise RuntimeError(f"Tree {variant} has no fruit within the harvester's reach; choose another seed")
            if self.flexible_length > 0:
                flexible = flexible_wood(articulation, reachable, self.flexible_length, self.flexible_spacing)
            elif self.flexible_per_candidate > 0:
                flexible = FruitHarvestTask.chooseFlexibleInternodes(articulation, reachable, harvest_settings)
            else:
                flexible = []
            self.flexible_links.append(flexible)
            scales = series_stiffness_scales(articulation, reachable, self.flexible_length, flexible) if self.flexible_length > 0 else {}
            if self.stem_stiffness > 0:
                scales.update(stem_stiffness_scales(articulation, self.stem_stiffness))
            # Joint armature: the discrete integrator is stable without it, but stiff joints on very light links (fruit stem tips welded to
            # their fruit) leave the constraint solver badly conditioned, so it needs two to three times the iterations
            settings = PlantPhysicsParameters(rigid_internodes=True, rigid_leaves=True, leaf_collisions=False, apply_joint_armature=self.joint_armature,
                                              detachable_links=reachable, flexible_links=flexible, stiffness_scaled_links=list(scales), stiffness_scales=list(scales.values()),
                                              modulus_of_rupture=self.modulus_of_rupture)
            self.plant_physics_parameters.append(settings)
            return settings

        plant_physics = FruitHarvestTask.plantArticulationParameters(harvest_settings)
        self.plant = scene.add_plant_from_library("apple_fruitingwall", age=self.plant_age, seed=variant, physics=physics, leaves=self.leaves,
                                                  plant_physics=plant_physics, ground_clipping=GROUND_CLIPPING)
        servos = [(f"{arm}_{axis}",) + SERVOS[axis] for arm in ARMS for axis in "yzx"]
        self.robot = scene.add_robot(str(self.urdf), name="robot", base=vec3(gantry.plane_x, 0, 0), servos=servos)
        self.cups = {arm: self.robot.add(VacuumCup(f"{arm}_tool", CUP_FACE, vec3(1, 0, 0), self.cup_parameters)) for arm in ARMS}
        self.contacts = {arm: self.robot.add(ContactByOrgan(f"{arm}_carriage_y")) for arm in ARMS}
        # The wood is what a stop protects; pressing on fruit, and holding the target, are not reasons to stop
        self.stops = {arm: self.robot.add(ProtectiveStop(self.contacts[arm], self.stop_force, ignored=("target", "fruit"))) for arm in ARMS}
        self.nearest_wood = NearestOrganView(self.plant, "wood", live=True)
        add_bin(scene, gantry)
        if self.show:
            add_harvester_geometry(scene, gantry, self.cup_parameters)
            if self.show_leaves:
                self._leaf_copies.append(add_leaves_to_draw(scene, self.plant, variant, self.plant_age))

    def define_actions(self):
        g = self.gantry
        actions = []
        for arm in ARMS:
            actions.append(JointVelocityAction(self.robot, [f"{arm}_y", f"{arm}_z", f"{arm}_x"], [g.max_speed] * 3, [g.max_lead, g.max_lead, g.max_extension_lead]))
            actions.append(GripAction(self.cups[arm], release_unless_positive=True))
        return actions

    def setup(self, env):
        # Let every tree settle under gravity, with the arms retracted, and start each episode from there
        for v, articulation in enumerate(self.plant.articulations):
            below = links_below_ground(articulation)
            if below:
                raise RuntimeError(f"Variant {v} grew {len(below)} plant links that start below the ground, which the ground would strike on the "
                                   f"first step; choose another seed (screen_tree() reports such trees)")
        for scene in env.scenes:
            # Breaking is for what the robot does: a tree settling under its own weight from its unloaded rest shape does not break
            scene.engine.setBreakageEnabled(False)
            scene.engine.step(self.settling_steps, 0)
            scene.engine.setResetPose(0)
            scene.engine.setBreakageEnabled(True)
        self._recheck_candidates_on_settled_trees(env)
        n = env.num_envs
        self.target = {arm: np.full(n, -1, np.int64) for arm in ARMS}
        self.detached = [set() for _ in range(n)]
        self.fruit_slips = [dict() for _ in range(n)]  # slips of each fruit in the episode
        self.skipped = [set() for _ in range(n)]  # fruit given up on after too many slips
        self.detach_count = np.zeros(n, np.int64)
        self.previous_distance = {arm: np.zeros(n) for arm in ARMS}
        self.previous_load = {arm: np.zeros(n) for arm in ARMS}
        self.picks = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.carrying = {arm: np.zeros(n, bool) for arm in ARMS}
        self.detached_by_cup = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.dropped = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.previous_extension = {arm: np.zeros(n) for arm in ARMS}
        self.knocked_off = np.zeros(n, np.int64)
        self.previously_broken = np.zeros(n, np.int64)
        self.slips = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.seal_was_broken = {arm: np.zeros(n, bool) for arm in ARMS}
        self.was_holding = {arm: np.zeros(n, bool) for arm in ARMS}  # held its target, still on the tree, after the last step
        self.let_go = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.step_reward = np.zeros(n)
        self.steps = np.zeros(n, np.int64)
        self.all_candidates = [sorted(self.candidates["left"][v] + self.candidates["right"][v]) for v in range(env.variant_count)]
        self.fallback_link = np.array([self.all_candidates[int(v)][0] for v in env.copy_variants], np.int64)
        # The internode each candidate fruit hangs from, per variant
        self.bearing = [{int(link): int(self.plant.articulations[v].findBearingInternode(int(link))) for link in self.all_candidates[v]} for v in range(env.variant_count)]
        self.rest_positions = [self.plant.articulations[v].getLinkPositions() for v in range(env.variant_count)]
        # Each candidate's natural position relative to the internode it hangs from, as it hangs on the settled tree (stem_bend_now())
        self.stem_reference = []
        for v in range(env.variant_count):
            engine, articulation = env.scenes[v].engine, self.plant.articulation_ids[v]
            self.stem_reference.append({int(link): settled_stem_reference(engine, articulation, self.bearing[v][int(link)], self.rest_positions[v][self.bearing[v][int(link)]],
                                                                          engine.getLinkPositions(articulation, [int(link)], 0)[0]) for link in self.all_candidates[v]})
        self.base_detach_force = [dict() for _ in range(n)]  # the straight-pull detach force of each candidate fruit, drawn each episode
        self.critical_bend = [dict() for _ in range(n)]
        self.bend_adjusted = [dict() for _ in range(n)]  # fruit whose detach force is lowered for a bent stem, and the force set
        self.current_bend = {arm: np.zeros(n) for arm in ARMS}  # degrees the held fruit's stem is bent
        self.grip_wood = [dict() for _ in range(n)]  # where the wood each held fruit hangs from was when the cup took hold
        self.peak_drag = [dict() for _ in range(n)]  # farthest that wood was dragged from there while the fruit was held
        self.peak_pull = [dict() for _ in range(n)]  # largest load on each held fruit's stem: what the cup, the fruit and the spur bear
        self.previous_drag = {arm: np.zeros(n) for arm in ARMS}
        for v, bearing in enumerate(self.bearing):
            orphans = [link for link, internode in bearing.items() if internode < 0]
            if orphans:
                raise RuntimeError(f"Candidate fruit {orphans} of variant {v} hang from no internode, so their stems cannot be observed")

    def _recheck_candidates_on_settled_trees(self, env):
        """
        Keep only the candidate fruit whose straight path from the plane clears the wood as the tree hangs once settled: the arm lines up on
        the fruit where it hangs, and wood and fruit sag a few centimeters from the grown shape the candidates were first chosen on.
        """
        from ...PhysicsEngine import NearestPlantOrgan as Finder

        class SettledWood:
            def __init__(self, finder, engine, articulation_id):
                self.finder, self.engine, self.articulation_id = finder, engine, articulation_id

            def find(self, points):
                return self.finder.find_live(points, self.engine, self.articulation_id, 0)

        self.candidates_dropped_on_settling = []
        for v, scene in enumerate(env.scenes):
            articulation, articulation_id = self.plant.articulations[v], self.plant.articulation_ids[v]
            wood = SettledWood(Finder(articulation, PlantArticulationLinkType.INTERNODE), scene.engine, articulation_id)
            types = articulation.getLinkTypes()
            positions = articulation.getLinkPositions().copy()
            fruit = sorted(set(self.candidates["left"][v]) | set(self.candidates["right"][v]))
            positions[fruit] = scene.engine.getLinkPositions(articulation_id, fruit, 0)
            dropped = 0
            for arm in ARMS:
                kept = set(candidate_fruit(positions, types, self.gantry, arm, wood))
                before = self.candidates[arm][v]
                self.candidates[arm][v] = [link for link in before if link in kept]
                dropped += len(before) - len(self.candidates[arm][v])
            if not (self.candidates["left"][v] or self.candidates["right"][v]):
                raise RuntimeError(f"Variant {v} has no fruit the arms can reach without passing the wood once the tree has settled; choose another seed")
            self.candidates_dropped_on_settling.append(dropped)

    # ---------------------------------------------------------------- targets

    def _cup_yz(self, arm):
        return self.cups[arm].point()[:, 1:3]

    def _choose_targets(self, arm, ids):
        """The fruit left in each copy's slice nearest its cup, or -1 when none is left"""
        ids = np.asarray(ids, dtype=np.int64).reshape(-1)
        if ids.size == 0:
            return
        env = self.env
        cup = self._cup_yz(arm)
        chosen = []
        for copy in ids:
            variant = int(env.copy_variants[copy])
            left = [link for link in self.candidates[arm][variant] if link not in self.detached[copy] and link not in self.skipped[copy]]
            if not left:
                self.target[arm][copy] = -1
                continue
            positions = self.plant.articulations[variant].getLinkPositions()[left][:, 1:3]
            best = left[int(np.argmin(np.linalg.norm(positions - cup[copy], axis=1)))]
            self.target[arm][copy] = best
            chosen.append(copy)
        if chosen:
            chosen = np.asarray(chosen)
            self.cups[arm].set_target(chosen, self.plant, self.target[arm][chosen])
            self.contacts[arm].set_target(chosen, self.plant, self.target[arm][chosen])
        self.previous_distance[arm][ids] = self._distance(arm)[ids]
        self.previous_load[arm][ids] = 0.0

    def _target_rows(self, arm):
        """Each copy's target link or, where it has none, a candidate fruit of its tree, so that every row names a detachable fruit (whose values are then ignored)"""
        return np.where(self.target[arm] >= 0, self.target[arm], self.fallback_link)

    def _to_target(self, arm):
        offset = self.plant.link_position(self._target_rows(arm)) - self.cups[arm].point()
        offset[self.target[arm] < 0] = 0.0
        return offset

    def _stem(self, arm):
        """Offset from each copy's target to the internode it hangs from, in their current poses (zero without a target, or once picked)"""
        rows = self._target_rows(arm)
        bearing = np.array([self.bearing[int(v)][int(link)] for v, link in zip(self.env.copy_variants, rows)], np.int64)
        offset = self.plant.link_position(bearing) - self.plant.link_position(rows)
        offset[(self.target[arm] < 0) | self.carrying[arm]] = 0.0
        return offset

    def _distance(self, arm):
        return np.linalg.norm(self._to_target(arm), axis=1)

    # ---------------------------------------------------------------- episodes

    def reset(self, ids, rng):
        env = self.env
        ids = np.asarray(ids, dtype=np.int64).reshape(-1)
        for arm in ARMS:
            self.cups[arm].release(ids)
            self.picks[arm][ids] = 0
            self.slips[arm][ids] = 0
            self.seal_was_broken[arm][ids] = False
            self.carrying[arm][ids] = False
            self.was_holding[arm][ids] = False
            self.let_go[arm][ids] = 0
            self.detached_by_cup[arm][ids] = 0
            self.dropped[arm][ids] = 0
        self.knocked_off[ids] = 0
        self.previously_broken[ids] = 0
        self.steps[ids] = 0
        self.detach_count[ids] = 0
        # A force to detach each candidate fruit, drawn for the episode
        copies, links = [], []
        for copy in ids:
            self.detached[copy] = set()
            self.fruit_slips[copy] = {}
            self.skipped[copy] = set()
            fruit = self.all_candidates[int(env.copy_variants[copy])]
            copies += [copy] * len(fruit)
            links += fruit
        if copies:
            forces = draw_detach_forces(rng, len(copies), self.detach_mean, self.detach_sd, self.min_detach, self.max_detach)
            # The bends at which fruit come off by bending alone, within the range Li et al. (2016) observed
            bends = np.clip(rng.normal(self.critical_bend_mean, self.critical_bend_sd, len(copies)), 30.5, 70.9)
            self.plant.set_detach_force(copies, links, forces)
            for copy in ids:
                self.base_detach_force[copy], self.critical_bend[copy], self.bend_adjusted[copy] = {}, {}, {}
                self.grip_wood[copy], self.peak_drag[copy], self.peak_pull[copy] = {}, {}, {}
            for arm in ARMS:
                self.current_bend[arm][ids] = 0.0
                self.previous_drag[arm][ids] = 0.0
            for copy, link, force, bend in zip(copies, links, forces, bends):
                self.base_detach_force[copy][int(link)] = float(force)
                self.critical_bend[copy][int(link)] = float(bend)
        # The arms start at random places in their slices, retracted
        g = self.gantry
        joints = self.robot.joint_positions()[ids]
        for k, arm in enumerate(ARMS):
            low, high = g.slice(arm)
            joints[:, 3 * k] = rng.uniform(low, high, ids.size) - g.slice_center(arm)
            joints[:, 3 * k + 1] = rng.uniform(g.z_min, g.z_max, ids.size) - g.z_center()
            joints[:, 3 * k + 2] = 0.0
        self.robot.set_joint_positions(ids, joints)
        for arm in ARMS:
            self._choose_targets(arm, ids)

    def after_step(self, events):
        env = self.env
        self.steps += 1
        self.step_reward[:] = -0.005
        gripped = {arm: self.cups[arm].gripped() for arm in ARMS}
        retarget = {arm: [] for arm in ARMS}
        counts = self.plant.load_detachment_count()
        for copy in np.flatnonzero(counts > self.detach_count):
            self.detach_count[copy] = counts[copy]
            fruit = self.all_candidates[int(env.copy_variants[copy])]
            for link in fruit:
                if link in self.detached[copy] or not self.plant.is_detached(copy, link):
                    continue
                self.detached[copy].add(link)
                held_by = [arm for arm in ARMS if self.target[arm][copy] == link and gripped[arm][copy]]
                if held_by:
                    # Off the tree and in the cup: the arm now carries it back to the plane
                    arm = held_by[0]
                    self.carrying[arm][copy] = True
                    self.detached_by_cup[arm][copy] += 1
                    self.step_reward[copy] += 2.0
                else:
                    self.knocked_off[copy] += 1
                    self.step_reward[copy] -= self.knock_off_penalty
                    for arm in ARMS:
                        if self.target[arm][copy] == link:
                            retarget[arm].append(copy)
        joints = self.robot.joint_positions()
        for k, arm in enumerate(ARMS):
            extension = joints[:, 3 * k + 2]
            held = self.cups[arm].gripped()
            carrying = self.carrying[arm]
            # A fruit carried back to the plane is picked: the cup lets go of it over the bin
            delivered = np.flatnonzero(carrying & held & (extension <= self.deliver_extension))
            if delivered.size:
                self.picks[arm][delivered] += 1
                self.step_reward[delivered] += 8.0
            # A fruit let go of on the way is lost
            dropped = np.flatnonzero(carrying & ~held)
            if dropped.size:
                self.dropped[arm][dropped] += 1
                self.step_reward[dropped] -= self.drop_penalty
            for copy in np.concatenate([delivered, dropped]):
                carrying[copy] = False
                retarget[arm].append(int(copy))
            # A seal that breaks under load on a fruit still on the tree is a slip: the cup has let go and may seal again. The flag stays
            # set until the cup next seals, so a slip is counted when it first appears.
            broken = self.cups[arm].seal_broken()
            slipped = [c for c in np.flatnonzero(broken & ~self.seal_was_broken[arm]) if c not in retarget[arm]]
            self.seal_was_broken[arm] = broken
            # Letting go of a fruit still on the tree, without the seal breaking, is giving up on it
            gave_up = [int(c) for c in np.flatnonzero(self.was_holding[arm] & ~self.cups[arm].gripped() & ~broken & ~carrying) if c not in retarget[arm]]
            for copy in gave_up:
                self.let_go[arm][copy] += 1
                self.skipped[copy].add(int(self.target[arm][copy]))
                retarget[arm].append(copy)
            if slipped:
                self.slips[arm][slipped] += 1
                self.step_reward[slipped] -= 1.0
                for copy in slipped:
                    link = int(self.target[arm][copy])
                    self.fruit_slips[copy][link] = self.fruit_slips[copy].get(link, 0) + 1
                    if self.fruit_slips[copy][link] >= self.max_slips_per_fruit:
                        self.skipped[copy].add(link)
                        retarget[arm].append(int(copy))
            if retarget[arm]:
                self.cups[arm].release(retarget[arm])
                self._choose_targets(arm, retarget[arm])
            # Shaping: closing in on the target before holding it, loading its stem while holding it, and bringing it back
            distance = self._distance(arm)
            has_target = self.target[arm] >= 0
            held = self.cups[arm].gripped()
            approach = has_target & ~held
            self.step_reward[approach] += 2.0 * (self.previous_distance[arm][approach] - distance[approach])
            load = np.where(has_target & ~carrying, self.plant.load(self._target_rows(arm)), 0.0)
            pulling = has_target & held & ~carrying
            self.step_reward[pulling] += 3.0 * (load[pulling] - self.previous_load[arm][pulling]) / self.max_detach
            for copy in np.flatnonzero(pulling):
                link = int(self.target[arm][copy])
                self.peak_pull[copy][link] = max(self.peak_pull[copy].get(link, 0.0), float(load[copy]))
            returning = held & carrying
            self.step_reward[returning] += 1.0 * (self.previous_extension[arm][returning] - extension[returning])
            self.previous_distance[arm] = distance
            self.previous_load[arm] = np.where(pulling, load, 0.0)
            self.previous_extension[arm] = extension
            self.was_holding[arm] = self.cups[arm].gripped() & ~carrying & (self.target[arm] >= 0)
            contact = np.minimum(self.contacts[arm].force_magnitude(excluded=["target", "fruit"]), self.stop_force)
            self.step_reward -= 0.02 * contact
        self._update_held_stems()
        if self.modulus_of_rupture > 0:
            broken = self.env.simulations.getBrokenLinkCountAll()
            self.step_reward -= self.snap_penalty * (broken - self.previously_broken)
            self.previously_broken = broken

    def stem_bend_now(self, copy: int, link: int) -> float:
        """Degrees a candidate fruit's stem is bent from its natural direction in a copy, where the fruit and the wood it hangs from are now"""
        env = self.env
        variant, instance = int(env.copy_variants[copy]), int(env.copy_instances[copy])
        engine, articulation = env.scenes[variant].engine, self.plant.articulation_ids[variant]
        bearing = self.bearing[variant][link]
        reference = self.stem_reference[variant][link]
        natural = engine.getLinkPointPosition(articulation, bearing, vec3(*map(float, reference)), instance).to_list()
        base = np.array(engine.getLinkPosition(articulation, bearing, instance).to_list())
        fruit = engine.getLinkPosition(articulation, link, instance).to_list()
        return float(stem_bend_angle([base], [fruit], [natural])[0])

    def _update_held_stems(self):
        """
        For each held fruit: how far its stem is bent, and how far the wood it hangs from has been dragged since the cup took hold (which
        costs reward). With bend_detachment, set each held fruit's detach force for its bend, and restore those no longer held.
        """
        env = self.env
        wanted = {}
        for arm in ARMS:
            held = self.cups[arm].gripped() & ~self.carrying[arm] & (self.target[arm] >= 0)
            bend_now = np.zeros(env.num_envs)
            drag_now = np.zeros(env.num_envs)
            for copy in np.flatnonzero(held):
                link, variant, instance = int(self.target[arm][copy]), int(env.copy_variants[copy]), int(env.copy_instances[copy])
                engine, articulation = env.scenes[variant].engine, self.plant.articulation_ids[variant]
                bearing = self.bearing[variant][link]
                reference = self.stem_reference[variant][link]
                natural = engine.getLinkPointPosition(articulation, bearing, vec3(*map(float, reference)), instance).to_list()
                base = np.array(engine.getLinkPosition(articulation, bearing, instance).to_list())
                fruit = engine.getLinkPosition(articulation, link, instance).to_list()
                bend = float(stem_bend_angle([base], [fruit], [natural])[0])
                bend_now[copy] = bend
                gripped_at = self.grip_wood[copy].setdefault(link, base)
                drag_now[copy] = float(np.linalg.norm(base - gripped_at))
                self.peak_drag[copy][link] = max(self.peak_drag[copy].get(link, 0.0), drag_now[copy])
                # Past its critical bend the fruit comes off by bending alone: a token force lets its weight detach it
                force = 1e-3 if bend >= self.critical_bend[copy][link] else self.base_detach_force[copy][link] * float(bend_detach_factor(bend))
                wanted[(int(copy), link)] = force
            # Dragging the wood further costs reward; letting it spring back does not earn it back
            self.step_reward -= self.branch_drag_penalty * np.maximum(drag_now - self.previous_drag[arm], 0.0)
            self.previous_drag[arm] = drag_now
            self.current_bend[arm] = bend_now
        if not self.bend_detachment:
            return
        copies, links, forces = [], [], []
        for copy in range(env.num_envs):
            for link in list(self.bend_adjusted[copy]):
                if (copy, link) not in wanted:
                    copies.append(copy), links.append(link), forces.append(self.base_detach_force[copy][link])
                    del self.bend_adjusted[copy][link]
        for (copy, link), force in wanted.items():
            if self.bend_adjusted[copy].get(link) != force:
                copies.append(copy), links.append(link), forces.append(force)
                self.bend_adjusted[copy][link] = force
        if copies:
            self.plant.set_detach_force(copies, links, forces)

    def observe(self):
        observation = {}
        for arm in ARMS:
            cup = self.cups[arm]
            point = cup.point()
            observation[f"{arm}_to_target"] = self._to_target(arm)
            observation[f"{arm}_stem"] = self._stem(arm)
            observation[f"{arm}_has_target"] = (self.target[arm] >= 0).astype(np.float32)
            observation[f"{arm}_joints"] = self.robot.joint_positions()[:, 3 * ARMS.index(arm):3 * ARMS.index(arm) + 3]
            observation[f"{arm}_gripped"] = cup.gripped().astype(np.float32)
            observation[f"{arm}_carrying"] = self.carrying[arm].astype(np.float32)
            observation[f"{arm}_seal_load"] = cup.seal_load()
            observation[f"{arm}_stem_bend"] = self.current_bend[arm] / 90.0
            observation[f"{arm}_contact"] = self.contacts[arm].force_magnitude(excluded=["target", "fruit"]) / 10.0
            observation[f"{arm}_nearest_wood"] = self.nearest_wood.offset(point)
        observation["elapsed"] = self.steps / float(self.max_steps)
        return observation

    def outcome(self, events):
        return Outcomes(collision=self.stops["left"].stopped() | self.stops["right"].stopped())

    def reward(self, observation, outcomes):
        return self.step_reward - 5.0 * outcomes.is_("collision")

    def episode_info(self, ids):
        return [{"picks": int(self.picks["left"][c] + self.picks["right"][c]), "picks_left": int(self.picks["left"][c]), "picks_right": int(self.picks["right"][c]),
                 "detached": int(self.detached_by_cup["left"][c] + self.detached_by_cup["right"][c]),
                 "dropped": int(self.dropped["left"][c] + self.dropped["right"][c]),
                 "knocked_off": int(self.knocked_off[c]), "slips": int(self.slips["left"][c] + self.slips["right"][c]), "skipped": len(self.skipped[c]), "let_go": int(self.let_go["left"][c] + self.let_go["right"][c]),
                 "branch_drag_mm": 1000.0 * float(np.mean(list(self.peak_drag[c].values()))) if self.peak_drag[c] else 0.0,
                 "peak_pull_n": float(np.mean(list(self.peak_pull[c].values()))) if self.peak_pull[c] else 0.0,
                 "branches_snapped": int(self.previously_broken[c]),
                 "candidates": len(self.all_candidates[int(self.env.copy_variants[c])])} for c in ids]


def scripted_actions(observations: np.ndarray, seat: float = 0.03, standoff: float = 0.15, safe_extension: float = 0.35, pressed_newtons: float = 5.0,
                     give_up_newtons: float = 30.0, bend_pull_degrees: float = 35.0, bend_until_degrees: float = 40.0) -> np.ndarray:
    """
    A scripted controller for each arm: line the cup up with its target in the plane, held back from it, then extend until the lip
    seals, and once the fruit is held bend it off its stem: pull at bend_pull_degrees to the stem, away from the wood it hangs from,
    until the stem is bent bend_until_degrees, then pull along the bent stem, as a picker bends and pulls (a bent stem detaches with a
    fraction of the force a straight pull needs, and drags the branch less). The pull leans toward the plane when that bends the stem,
    and otherwise downward. Once the fruit comes off, the arm carries it back to the plane, where it is delivered. A branch
    that follows its fruit can press on the arm and take the pull off the stem; while the arm feels more than pressed_newtons on the
    wood, it pulls back at half speed, and above give_up_newtons it lets go of the fruit, which leaves it on the tree, rather than
    reach the protective stop. An arm moves in the plane, other than to bend a held fruit's stem, only while it is retracted past the canopy
    (extension below safe_extension) or already lined up, so that it never sweeps through the branches. With no target, it retracts.
    """
    observations = np.asarray(observations, np.float32)
    actions = np.zeros((observations.shape[0], 8), np.float32)
    for k in range(2):
        block = observations[:, ARM_OBSERVATION_SIZE * k:ARM_OBSERVATION_SIZE * (k + 1)]
        actions[:, 4 * k:4 * k + 4] = scripted_arm_actions(block, seat, standoff, safe_extension, pressed_newtons, give_up_newtons, bend_pull_degrees, bend_until_degrees)
    return actions


def scripted_arm_actions(block: np.ndarray, seat: float = 0.03, standoff: float = 0.15, safe_extension: float = 0.35, pressed_newtons: float = 5.0,
                         give_up_newtons: float = 30.0, bend_pull_degrees: float = 35.0, bend_until_degrees: float = 40.0) -> np.ndarray:
    """
    The scripted controller of one arm (see scripted_actions()): from its block of observations (ARM_OBSERVATIONS, one row per copy), its
    actions: velocities along the row, up and along the extension as fractions of max_speed, and its grip value
    """
    block = np.asarray(block, np.float32)
    actions = np.zeros((block.shape[0], 4), np.float32)
    to = block[:, ARM_INDEX["to_target"]]
    extension = block[:, ARM_INDEX["joints"]][:, 2]
    has_target = block[:, ARM_INDEX["has_target"]][:, 0] > 0.5
    gripped = block[:, ARM_INDEX["gripped"]][:, 0] > 0.5
    carrying = block[:, ARM_INDEX["carrying"]][:, 0] > 0.5
    pressed = gripped & ~carrying & (10.0 * block[:, ARM_INDEX["contact"]][:, 0] > pressed_newtons)
    hard = pressed & (10.0 * block[:, ARM_INDEX["contact"]][:, 0] > give_up_newtons)
    off_line = np.hypot(to[:, 1], to[:, 2])
    lined_up = off_line < 0.004
    # Held back by a standoff plus three quarters of the distance still off the line, then in to where the fruit seats in the mouth
    wanted = np.where(lined_up, seat, seat + standoff + np.minimum(0.75 * off_line, 0.2))
    a = actions
    a[:, 0] = np.clip(8.0 * to[:, 1], -1, 1)
    a[:, 1] = np.clip(8.0 * to[:, 2], -1, 1)
    a[:, 2] = np.clip(8.0 * (to[:, 0] - wanted), -1, 1)
    # Far off the line while reaching into the canopy: retract before moving across
    sweep = (off_line > 0.02) & (extension > safe_extension)
    a[sweep, :2] = 0.0
    a[sweep, 2] = -1.0
    # Holding a fruit still on the tree: bend-and-pull, in world (x, y, z), mapped to the arm's (y, z, extension) velocities
    holding = gripped & ~carrying
    stem = block[:, ARM_INDEX["stem"]].astype(np.float64)  # from the fruit to the wood it hangs from
    bend = 90.0 * block[:, ARM_INDEX["stem_bend"]][:, 0]
    away = -stem / np.maximum(np.linalg.norm(stem, axis=1, keepdims=True), 1e-9)
    lean = np.zeros_like(away)
    for preferred in (np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, -1.0])):
        across = preferred - np.sum(preferred * away, axis=1, keepdims=True) * away
        size = np.linalg.norm(across, axis=1, keepdims=True)
        use = (np.linalg.norm(lean, axis=1, keepdims=True) == 0) & (size > 0.3)
        lean = np.where(use, across / np.maximum(size, 1e-9), lean)
    angle = np.radians(np.where(bend < bend_until_degrees, bend_pull_degrees, 0.0))[:, None]
    pull = np.cos(angle) * away + np.sin(angle) * lean
    pull = np.where(np.linalg.norm(stem, axis=1, keepdims=True) > 0, pull, np.array([[-1.0, 0.0, 0.0]]))
    a[gripped, :2] = 0.0
    a[gripped, 2] = -1.0
    a[holding, 0] = pull[holding, 1]
    a[holding, 1] = pull[holding, 2]
    a[holding, 2] = pull[holding, 0]
    # Wood pressing on the arm: no bending across, a slow pull straight back
    a[pressed, :2] = 0.0
    a[pressed, 2] = -0.5
    a[hard, 2] = -1.0
    a[~has_target, :3] = 0.0
    a[~has_target, 2] = -1.0
    a[:, 3] = np.where(hard, -1.0, 1.0)
    return actions
