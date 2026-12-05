"""
A three-level harvester picking apples from a row of fruiting-wall trees while it drives continuously down the row.

The harvester stands in the alley beside the row, its arms in a vertical plane parallel to the row (x = plane_x), and drives along
the row (+y) at a constant speed. It has three levels stacked one above another, each with one suction arm. A level moves up and down
(z); its arm slides along the row on the level (y, relative to the platform) and extends toward the trees (+x), with a vacuum cup at its
tip. The levels cannot pass each other: adjacent levels always keep at least level_gap between them, which the simulation enforces as
a hard constraint (fixed tendons on the level joints), so a level driven into its neighbor stalls against it. Each level carries a
catcher tray under its retracted cup, which a picked fruit is released into.
"""

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from ...FruitHarvestTask import VacuumCupParameters

#: The arms, from the bottom level up
ARMS = ("bottom", "middle", "top")


@dataclass
class ThreeLevelHarvester:
    """The harvester's geometry and drive. Positions are in meters in the world frame: the row runs along y through x = 0."""
    #: Where the arms' plane stands, in the alley beside the row: clear of the trees' wood (under 1% of a fruiting wall's wood reaches
    #: beyond x = -0.53 m), and within stroke of most of their alley-side fruit
    plane_x: float = -0.7
    #: Farthest each arm extends from the plane toward the trees
    stroke: float = 0.6
    #: How far behind the plane each arm retracts, where it lets a picked fruit go into its level's tray: the trays then stay behind
    #: the plane, clear of the trees' outer wood
    retract: float = 0.15
    #: Each arm slides along its level this far either side of the platform's center
    side_travel: float = 0.3
    #: Lowest and highest a cup can be: the bottom level's lowest and the top level's highest
    z_min: float = 0.3
    z_max: float = 3.1
    #: Least distance between adjacent levels (and so between their cups)
    level_gap: float = 0.25
    #: Width of the frame along the row; the levels' trays span it
    frame_width: float = 0.8
    #: Fastest each arm joint moves, in m/s
    max_speed: float = 0.4
    #: Farthest an arm joint's target can lead the joint, in m: in the plane, and along the extension (shorter, so that an extension
    #: blocked by a fruit or branch presses on it gently)
    max_lead: float = 0.08
    max_extension_lead: float = 0.03
    #: Clearance in meters that a fruit's straight path from the plane must keep from the wood to be a candidate: the cup's lip (0.029 m
    #: in radius) and a margin
    path_clearance: float = 0.045

    def __post_init__(self):
        for name in ("stroke", "retract", "side_travel", "level_gap", "frame_width", "max_speed", "max_lead", "max_extension_lead", "path_clearance"):
            if not getattr(self, name) > 0:
                raise ValueError(f"ThreeLevelHarvester.{name} must be positive, got {getattr(self, name)}")
        if not self.z_max - self.z_min > (len(ARMS) - 1) * self.level_gap:
            raise ValueError(f"ThreeLevelHarvester needs z_max - z_min > {len(ARMS) - 1} level gaps for its {len(ARMS)} levels, got "
                             f"z_min {self.z_min}, z_max {self.z_max} and level_gap {self.level_gap}")
        if not 2 * self.side_travel < self.frame_width:
            raise ValueError(f"ThreeLevelHarvester's arms must slide within its frame: 2 * side_travel ({2 * self.side_travel}) must be less than "
                             f"frame_width ({self.frame_width})")

    def level_range(self, level: int):
        """(lowest, highest) height of a level's cup, leaving room for the levels below and above it"""
        if not 0 <= level < len(ARMS):
            raise ValueError(f"level must be 0 to {len(ARMS) - 1}, got {level}")
        return self.z_min + level * self.level_gap, self.z_max - (len(ARMS) - 1 - level) * self.level_gap

    def home_heights(self) -> list:
        """Heights the levels start at: evenly spread over the travel"""
        return list(np.linspace(self.z_min + 0.15, self.z_max - 0.15, len(ARMS)))


#: Position servos: (stiffness N/m, damping N s/m, force limit N, armature kg). The platform's drive is a tractor's: stiff and strong.
SERVOS = {"platform": (200000.0, 20000.0, 5000.0, 20.0), "z": (20000.0, 2000.0, 500.0, 2.0), "y": (20000.0, 2000.0, 500.0, 2.0), "x": (10000.0, 500.0, 300.0, 1.0)}
#: Below its cup, how far down a level's tray floor is, and where the tray reaches back to and forward to along x from the plane: it catches
#: a fruit let go of with the arm retracted behind the plane (the fruit then hangs just ahead of the cup's mouth, behind the plane)
TRAY_DROP, TRAY_BACK, TRAY_FRONT = 0.12, 0.40, -0.02


def harvester_mjcf(harvester: ThreeLevelHarvester, cup: VacuumCupParameters) -> str:
    """
    The harvester as MJCF, with the frame at the robot's base (plane_x, 0, 0). Joints: platform_y, then for each arm <arm>_z (its level's
    height, which is also its cup's), <arm>_y (along the level) and <arm>_x (the extension). Fixed tendons hold each level at least
    level_gap above the one below.
    """
    h = harvester
    half_width = 0.5 * h.frame_width
    lip = cup.lip_radius
    tube = h.stroke + 0.05
    homes = h.home_heights()
    lines = ['<mujoco model="three_level_harvester">',
             '  <!-- A platform driving along y with three stacked levels; each level carries a suction arm that slides along y and extends along +x -->',
             '  <compiler angle="radian"/>',
             '  <worldbody>',
             '    <body name="platform">',
             f'      <joint name="platform_y" type="slide" axis="0 1 0" range="-100 100"/>',
             '      <inertial pos="-0.3 0 0.3" mass="300" diaginertia="60 40 60"/>',
             # The frame: four posts behind the arms' plane and a base
             *[f'      <geom name="post{k}" type="box" size="0.02 0.02 {0.5 * (h.z_max + 0.25):.3f}" pos="{x:.3f} {y:.3f} {0.5 * (h.z_max + 0.25):.3f}"/>'
               for k, (x, y) in enumerate([(-0.62, -half_width), (-0.62, half_width), (-0.08, -half_width), (-0.08, half_width)])],
             f'      <geom name="base" type="box" size="0.3 {half_width:.3f} 0.05" pos="-0.35 0 0.08"/>']
    for i, arm in enumerate(ARMS):
        low, high = h.level_range(i)
        home = homes[i]
        floor = -TRAY_DROP
        lines += [
            f'      <body name="{arm}_level" pos="0 0 {home:.4f}">',
            f'        <joint name="{arm}_z" type="slide" axis="0 0 1" ref="{home:.4f}" range="{low:.4f} {high:.4f}"/>',
            '        <inertial pos="-0.25 0 -0.05" mass="12" diaginertia="0.8 0.4 1.0"/>',
            # The level's plate, behind the plane, and its tray: a floor under the retracted cup with a lip at the front and walls behind and at the ends
            f'        <geom name="{arm}_plate" type="box" size="0.17 {half_width:.3f} 0.008" pos="-0.45 0 -0.05"/>',
            f'        <geom name="{arm}_tray" type="box" size="{0.5 * (TRAY_BACK + TRAY_FRONT):.4f} {half_width:.3f} 0.005" pos="{0.5 * (TRAY_FRONT - TRAY_BACK):.4f} 0 {floor:.4f}"/>',
            f'        <geom name="{arm}_tray_front" type="box" size="0.005 {half_width:.3f} 0.025" pos="{TRAY_FRONT:.4f} 0 {floor + 0.025:.4f}"/>',
            f'        <geom name="{arm}_tray_back" type="box" size="0.005 {half_width:.3f} 0.05" pos="{-TRAY_BACK:.4f} 0 {floor + 0.05:.4f}"/>',
            *[f'        <geom name="{arm}_tray_end{k}" type="box" size="{0.5 * (TRAY_BACK + TRAY_FRONT):.4f} 0.005 0.04" pos="{0.5 * (TRAY_FRONT - TRAY_BACK):.4f} {s * half_width:.3f} {floor + 0.04:.4f}"/>'
              for k, s in enumerate((-1, 1))],
            f'        <body name="{arm}_carriage">',
            f'          <joint name="{arm}_y" type="slide" axis="0 1 0" range="{-h.side_travel:.4f} {h.side_travel:.4f}"/>',
            '          <inertial pos="-0.3 0 0" mass="4" diaginertia="0.03 0.03 0.03"/>',
            f'          <body name="{arm}_tool">',
            f'            <joint name="{arm}_x" type="slide" axis="1 0 0" range="{-h.retract:.4f} {h.stroke:.4f}"/>',
            # The tube behind the cup, which at full extension spans back to the plane; the cup's mouth is at the tool's origin
            f'            <inertial pos="{-0.5 * tube:.4f} 0 0" mass="1.5" diaginertia="0.001 0.15 0.15"/>',
            f'            <geom name="{arm}_tube" type="cylinder" size="0.02 {0.5 * tube:.4f}" pos="{-0.5 * tube - 0.03:.4f} 0 0" euler="0 1.5708 0"/>',
            f'            <geom name="{arm}_cup" type="sphere" size="0.012" pos="-0.03 0 0"/>',
            *[f'            <geom name="{arm}_lip{k}" type="sphere" size="{cup.lip_thickness:.4f}" pos="0 {lip * np.cos(2 * np.pi * k / 12):.5f} {lip * np.sin(2 * np.pi * k / 12):.5f}"/>'
              for k in range(12)],
            '          </body>',
            '        </body>',
            '      </body>']
    lines += ['    </body>', '  </worldbody>', '  <tendon>']
    # Stiff limits, so that a level driven into its neighbor by its servo's full force sinks into the gap by millimeters, not centimeters
    for i in range(len(ARMS) - 1):
        lines.append(f'    <fixed name="gap_{ARMS[i]}_{ARMS[i + 1]}" limited="true" range="{h.level_gap:.4f} 10" solreflimit="0.004 1">'
                     f'<joint joint="{ARMS[i + 1]}_z" coef="1"/><joint joint="{ARMS[i]}_z" coef="-1"/></fixed>')
    lines += ['  </tendon>', '</mujoco>']
    return "\n".join(lines) + "\n"


def add_harvester_geometry(scene, harvester: ThreeLevelHarvester, cup: VacuumCupParameters) -> None:
    """
    Give the harvester Context geometry, for showing it with the Visualizer, bound to its bodies as they stand in the zero pose (platform at
    y = 0, levels at their home heights, arms centered and at the plane): the frame, each level's plate and tray, and each arm's carriage,
    tube and cup; and a ground. None of it collides; the robot's collision shapes are those of its model.
    """
    from ...wrappers.DataTypes import vec2, RGBcolor
    context, engine = scene.context, scene.engine
    h = harvester
    x0 = h.plane_x
    half = 0.5 * h.frame_width
    # Aluminium frame and tubes, steel level plates, wooden trays, dark carriages and cups. The Visualizer has no reflections, so metal is
    # drawn as neutral greys, and dark ones: its lighting draws a surface up to about twice as bright as its color, so light greys look white.
    frame, plate, tray, carriage, tube, mouth = (RGBcolor(0.34, 0.345, 0.35), RGBcolor(0.28, 0.285, 0.29), RGBcolor(0.45, 0.32, 0.18), RGBcolor(0.12, 0.12, 0.14),
                                                 RGBcolor(0.37, 0.375, 0.38), RGBcolor(0.08, 0.08, 0.08))
    bind = lambda obj, body: engine.bindObjectToBody(obj, "robot/" + body)
    height = h.z_max + 0.25
    for x, y in ((-0.62, -half), (-0.62, half), (-0.08, -half), (-0.08, half)):
        bind(context.addBoxObject(center=vec3(x0 + x, y, 0.5 * height), size=vec3(0.04, 0.04, height), color=frame), "platform")
    bind(context.addBoxObject(center=vec3(x0 - 0.35, 0, 0.08), size=vec3(0.6, h.frame_width, 0.1), color=frame), "platform")
    for i, arm in enumerate(ARMS):
        z = h.home_heights()[i]
        bind(context.addBoxObject(center=vec3(x0 - 0.45, 0, z - 0.05), size=vec3(0.34, h.frame_width, 0.016), color=plate), f"{arm}_level")
        floor = z - TRAY_DROP
        center_x = x0 + 0.5 * (TRAY_FRONT - TRAY_BACK)
        bind(context.addBoxObject(center=vec3(center_x, 0, floor), size=vec3(TRAY_BACK + TRAY_FRONT, h.frame_width, 0.01), color=tray), f"{arm}_level")
        bind(context.addBoxObject(center=vec3(x0 + TRAY_FRONT, 0, floor + 0.025), size=vec3(0.01, h.frame_width, 0.05), color=tray), f"{arm}_level")
        bind(context.addBoxObject(center=vec3(x0 - TRAY_BACK, 0, floor + 0.05), size=vec3(0.01, h.frame_width, 0.1), color=tray), f"{arm}_level")
        for side in (-1, 1):  # the ends, as simulated
            bind(context.addBoxObject(center=vec3(center_x, side * 0.5 * h.frame_width, floor + 0.04), size=vec3(TRAY_BACK + TRAY_FRONT, 0.01, 0.08), color=tray),
                 f"{arm}_level")
        bind(context.addBoxObject(center=vec3(x0 - 0.3, 0, z), size=vec3(0.16, 0.12, 0.1), color=carriage), f"{arm}_carriage")
        bind(context.addConeObject(vec3(x0 - h.stroke - 0.08, 0, z), vec3(x0 - 0.03, 0, z), 0.02, 0.02, ndivs=16, color=tube), f"{arm}_tool")
        bind(context.addConeObject(vec3(x0 - 0.03, 0, z), vec3(x0, 0, z), 0.014, cup.lip_radius, ndivs=24, color=mouth), f"{arm}_tool")
    context.addPatch(center=vec3(0, 0, 0), size=vec2(40, 40), color=RGBcolor(0.36, 0.42, 0.22))


def servos(harvester: ThreeLevelHarvester) -> list:
    """
    (joint, stiffness, damping, force limit, armature) for every driven joint, in the order of the actions' joints. A joint velocity
    action keeps a servo's target at most its lead ahead of the joint, so its top speed is stiffness * lead / damping: an arm joint's
    damping is lowered where needed for that to be 1.25 times the arm's max_speed
    """
    out = [("platform_y",) + SERVOS["platform"]]
    for arm in ARMS:
        for axis in "zyx":
            stiffness, damping, force, armature = SERVOS[axis]
            lead = harvester.max_extension_lead if axis == "x" else harvester.max_lead
            out.append((f"{arm}_{axis}", stiffness, min(damping, stiffness * lead / (1.25 * harvester.max_speed)), force, armature))
    return out


# ==================================================================== the task

import shutil
import tempfile
import weakref
from pathlib import Path
from typing import Optional

from ...PhysicsEngine import PhysicsEngineParameters, PlantPhysicsParameters, PlantArticulationLinkType, NearestPlantOrgan
from ...FruitHarvestTask import FruitHarvestTask, FruitHarvestTaskParameters
from ...wrappers.DataTypes import vec3
from ..task import RobotTask, Outcomes, register_task
from ..components import VacuumCup, ContactByOrgan, ProtectiveStop, NearestOrgan as NearestOrganView
from ..actions import JointVelocityAction, GripAction
from .two_arm_harvest import (ARM_OBSERVATIONS, ARM_OBSERVATION_SIZE, ARM_INDEX, GROUND_CLIPPING, CUP_FACE, flexible_wood, series_stiffness_scales,
                              stem_stiffness_scales, stem_bend_angle, bend_detach_factor, draw_detach_forces, links_below_ground, scripted_arm_actions,
                              settled_stem_reference, add_leaves_to_draw)

#: Observations of each arm after its ARM_OBSERVATIONS block: seconds until its target leaves its reach (in units of 10 s, 0 without
#: one), and the room to the level below and above it (in meters, from its cup to theirs less the least gap; the full travel at the ends)
ARM_EXTRA_OBSERVATIONS = (("time_left", 1), ("room_below", 1), ("room_above", 1), ("wait", 1), ("settling", 1))
ARM_BLOCK_SIZE = ARM_OBSERVATION_SIZE + sum(n for _, n in ARM_EXTRA_OBSERVATIONS)
#: Observations of the whole harvester, after the arms' blocks: the platform's speed (in units of 0.1 m/s) and the fraction of the episode elapsed
GLOBAL_OBSERVATIONS = (("platform_speed", 1), ("elapsed", 1))


def tree_seeds(row: int, tree_count: int) -> list:
    """The random seeds of the trees of a row: row r holds trees r * tree_count to r * tree_count + tree_count - 1"""
    return [int(row) * tree_count + k for k in range(tree_count)]


def tree_positions(tree_count: int, spacing: float) -> list:
    """Where each tree of a row stands along it (y), centered on y = 0"""
    return [(k - 0.5 * (tree_count - 1)) * spacing for k in range(tree_count)]


def starting_heights(rng: np.random.Generator, harvester: ThreeLevelHarvester) -> list:
    """Random heights for the levels at the start of an episode, in order, each within its range and the levels' gaps apart"""
    h = harvester
    unit = np.sort(rng.uniform(0, 1, len(ARMS)))
    heights = []
    for k in range(len(ARMS)):
        low, high = h.level_range(k)
        # At least a gap above the level below; each level's range leaves room for that above the highest the one below can be
        low = max(low, heights[-1] + h.level_gap) if heights else low
        heights.append(min(low + unit[k] * (high - low), high))
    return heights


def hedge(plants, plant_id: int, half_width: float, row_x: float = 0.0) -> int:
    """
    Hedge a tree as fruiting walls are hedged each season: cut back every shoot at its first node beyond half_width either side of the
    row's center (x = row_x), removing what grows beyond. Returns the number of cuts.
    """
    cuts = 0
    changed = True
    while changed:
        changed = False
        hierarchy = plants.getShootHierarchyMap(plant_id)
        shoots = set(hierarchy) | {child for children in hierarchy.values() for child in children}
        for shoot in sorted(shoots):
            try:
                vertices = np.asarray(plants.getShootInternodeVertices(plant_id, shoot), float)
                nodes = plants.getShootNodeCount(plant_id, shoot)
            except Exception:
                continue  # removed with a parent cut earlier in this pass
            if nodes == 0 or vertices.shape[0] < 2:
                continue
            beyond = np.flatnonzero(np.abs(vertices[:, 0] - row_x) > half_width)
            if beyond.size == 0:
                continue
            per_node = (vertices.shape[0] - 1) / nodes
            node = int(max(beyond[0] - 1, 0) // per_node)
            plants.pruneBranch(plant_id, shoot, min(node, nodes - 1))
            cuts += 1
            changed = True
            break  # the shoot map has changed: start over
    return cuts


def row_candidates(positions: np.ndarray, types: np.ndarray, harvester: ThreeLevelHarvester, wood_finders=()) -> list:
    """
    The fruit of a tree the harvester can pick: on its side of the row, within its cups' heights, within its stroke of its plane, and,
    given the wood (NearestPlantOrgan of internodes, or anything with find(points) -> (links, offsets, distances)), with a straight path
    from the plane to just short of the fruit that keeps path_clearance from it
    """
    h = harvester
    result = []
    for link in np.flatnonzero(types == int(PlantArticulationLinkType.FRUIT)):
        x, y, z = positions[link]
        if not (h.z_min <= z <= h.z_max and h.plane_x + 0.1 <= x <= h.plane_x + h.stroke - 0.05):
            continue
        xs = np.arange(h.plane_x, x - 0.06, 0.02)
        if xs.size and any(finder.find(np.stack([xs, np.full_like(xs, y), np.full_like(xs, z)], axis=1))[2].min() < h.path_clearance for finder in wood_finders):
            continue
        result.append(int(link))
    return result


@register_task("three_level_apple_harvest")
class ThreeLevelAppleHarvest(RobotTask):
    """
    A three-level harvester drives continuously along a row of fruiting-wall trees and picks what it can (see the module's documentation).

    Each episode is a window of episode_seconds (30) of a pass down the row, at a speed drawn for the episode from speed_range (0.02-0.10
    m/s), starting where the window still ends within the row. A scheduler (schedule_targets()) gives each arm its target: which fruit it
    goes after, among those it can reach and finish before they leave its along-row reach, keeping the levels in order. The arm's
    actions, as on the two-arm harvester (two_arm_apple_harvest), are velocities of its three joints and a grip value; a fruit counts as
    picked when its arm, still holding it, has retracted to the plane, where the cup lets go of it into its level's tray.

    Config (all optional; the plant and fruit physics as in two_arm_apple_harvest):
      - harvester (ThreeLevelHarvester), cup (VacuumCupParameters), episode_seconds (30), plant_age (2114 days)
      - tree_count (3) and tree_spacing (0.9 m): the trees of each row (seeds from tree_seeds())
      - speed_range ((0.02, 0.10) m/s): the platform's speed is drawn from it for each episode
      - start_at_row_start (False): begin every episode where the row's first fruit comes into reach, rather than at a start drawn so
        that the episode's window stays within the row
      - scheduler ("cpsat"): how arms are given fruit: "cpsat" (harvest_scheduling.schedule(), exact within its time limit) or "greedy"
        (harvest_scheduling.greedy_schedule(), earliest deadline first)
      - show (False): give the harvester and the ground geometry for the Visualizer (add_harvester_geometry()), which changes nothing
        simulated, and show_leaves (False: with show, draw the trees' leaves, grown again from the same seeds and hedged alike, without
        simulating them)
      - hedge_half_width (|plane_x| - 0.08 m): the trees are hedged, as fruiting walls are each season, so that no shoot reaches beyond
        this distance from the row's center (hedge()); 0 leaves them unhedged. The harvester's frame and trays stand behind its plane,
        so unhedged branches reaching into the alley would be struck by them.
      - deliver_extension (-0.14 m): an arm lets its fruit go once retracted this far (negative: behind the plane, over its tray) and is
        then free for its next fruit, but must not extend until settle_seconds (0.6 s) later (the observation settling), when the fruit
        counts as picked if it is resting in the tray, and as dropped otherwise
      - flexible_wood_length (0.6), flexible_joint_spacing (4), joint_armature (True), settling_physics_steps (5000), protective_stop_force
        (50 N), detach_force_mean/sd/min/max (18/7/7/38 N), bend_detachment (True), critical_bend_mean/sd (47.4/8.5 degrees),
        stem_stiffness (0.05 N m/rad), branch_drag_penalty (5), modulus_of_rupture (50 MPa), snap_penalty (5), deliver_extension (0.05 m),
        knock_off_penalty (8), drop_penalty (5), max_slips_per_fruit (2), leaves (False)
    """

    control_hz = 25.0
    physics = PhysicsEngineParameters(ground_collisions=True, articulation_collisions=True, keep_initial_link_overlaps=True, memory_arena_megabytes=96.0,
                                      ground_friction=1.0, ground_rolling_friction=0.003)

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        c = self.config
        self.harvester = c.get("harvester", ThreeLevelHarvester())
        if not isinstance(self.harvester, ThreeLevelHarvester):
            raise ValueError(f"config['harvester'] must be a ThreeLevelHarvester, got {type(self.harvester).__name__}")
        self.cup_parameters = c.get("cup", VacuumCupParameters())
        if not isinstance(self.cup_parameters, VacuumCupParameters):
            raise ValueError(f"config['cup'] must be a VacuumCupParameters, got {type(self.cup_parameters).__name__}")
        self.max_steps = int(round(float(c.get("episode_seconds", 30.0)) * self.control_hz))
        self.plant_age = float(c.get("plant_age", 2114.0))
        self.tree_count = int(c.get("tree_count", 3))
        self.tree_spacing = float(c.get("tree_spacing", 0.9))
        low, high = c.get("speed_range", (0.02, 0.10))
        self.speed_range = (float(low), float(high))
        self.hedge_half_width = float(c.get("hedge_half_width", abs(self.harvester.plane_x) - 0.08))
        self.scheduler = str(c.get("scheduler", "cpsat"))
        self.start_at_row_start = bool(c.get("start_at_row_start", False))
        self.show = bool(c.get("show", False))
        self.show_leaves = bool(c.get("show_leaves", False))
        if self.show_leaves and not self.show:
            raise ValueError("config['show_leaves'] needs config['show']")
        self._leaf_copies = []  # the plants whose leaves are drawn, kept alive with their geometry
        if self.scheduler not in ("cpsat", "greedy"):
            raise ValueError(f"config['scheduler'] must be 'cpsat' or 'greedy', got {self.scheduler!r}")
        if self.hedge_half_width < 0:
            raise ValueError(f"config['hedge_half_width'] must not be negative, got {self.hedge_half_width}")
        self.flexible_length = float(c.get("flexible_wood_length", 0.6))
        self.flexible_spacing = int(c.get("flexible_joint_spacing", 4))
        self.joint_armature = bool(c.get("joint_armature", True))
        self.settling_steps = int(c.get("settling_physics_steps", 5000))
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
        self.deliver_extension = float(c.get("deliver_extension", -0.14))
        self.settle_seconds = float(c.get("settle_seconds", 0.6))
        if not self.settle_seconds > 0:
            raise ValueError(f"config['settle_seconds'] must be positive, got {self.settle_seconds}")
        if not -self.harvester.retract < self.deliver_extension <= 0.05:
            raise ValueError(f"config['deliver_extension'] must be between -retract ({-self.harvester.retract}) and 0.05, got {self.deliver_extension}")
        self.knock_off_penalty = float(c.get("knock_off_penalty", 8.0))
        self.drop_penalty = float(c.get("drop_penalty", 5.0))
        self.max_slips_per_fruit = int(c.get("max_slips_per_fruit", 2))
        if self.tree_count < 1 or not self.tree_spacing > 0:
            raise ValueError(f"config needs tree_count >= 1 and tree_spacing > 0, got {self.tree_count} and {self.tree_spacing}")
        if not 0 < self.speed_range[0] <= self.speed_range[1]:
            raise ValueError(f"config['speed_range'] must satisfy 0 < low <= high, got {self.speed_range}")
        if self.max_steps < 1:
            raise ValueError(f"config['episode_seconds'] must be at least one control step (1 / {self.control_hz} s), got {c.get('episode_seconds')}")
        if self.max_slips_per_fruit < 1 or self.flexible_spacing < 1:
            raise ValueError("config['max_slips_per_fruit'] and config['flexible_joint_spacing'] must be at least 1")
        if not 0 < self.min_detach <= self.detach_mean <= self.max_detach or not self.detach_sd >= 0:
            raise ValueError(f"detach forces must satisfy 0 < min <= mean <= max and sd >= 0, got {self.min_detach}, {self.detach_mean}, {self.max_detach} and {self.detach_sd}")
        for name, value in (("flexible_wood_length", self.flexible_length),
                            ("settling_physics_steps", self.settling_steps), ("stem_stiffness", self.stem_stiffness), ("branch_drag_penalty", self.branch_drag_penalty),
                            ("modulus_of_rupture", self.modulus_of_rupture), ("snap_penalty", self.snap_penalty)):
            if not value >= 0:
                raise ValueError(f"config['{name}'] must not be negative, got {value}")
        directory = tempfile.mkdtemp(prefix="three_level_harvester_")
        weakref.finalize(self, shutil.rmtree, directory, ignore_errors=True)
        self.model_file = Path(directory) / "three_level_harvester.xml"
        self.model_file.write_text(harvester_mjcf(self.harvester, self.cup_parameters))
        self.tree_y = tree_positions(self.tree_count, self.tree_spacing)
        self.candidates = [[] for _ in range(self.tree_count)]  # per tree: a list of fruit links per variant
        self.flexible_links = [[] for _ in range(self.tree_count)]

    # ---------------------------------------------------------------- the scene

    def build_scene(self, scene, variant):
        h = self.harvester
        if isinstance(variant, bool) or not isinstance(variant, (int, np.integer)) or variant < 0:
            raise ValueError(f"variants of three_level_apple_harvest are row numbers (non-negative integers), got {variant!r}")
        if scene.variant_index == 0:
            # Per-variant lists are filled as the variants are built, in order
            self.candidates = [[] for _ in range(self.tree_count)]
            self.flexible_links = [[] for _ in range(self.tree_count)]
        self.plants = []
        for k, (seed, y) in enumerate(zip(tree_seeds(variant, self.tree_count), self.tree_y)):
            def physics(articulation, k=k, y=y):
                positions, types = articulation.getLinkPositions(), articulation.getLinkTypes()
                reachable = row_candidates(positions, types, h, [NearestPlantOrgan(articulation, PlantArticulationLinkType.INTERNODE)])
                self.candidates[k].append(reachable)
                flexible = flexible_wood(articulation, reachable, self.flexible_length, self.flexible_spacing) if reachable and self.flexible_length > 0 else []
                self.flexible_links[k].append(flexible)
                scales = series_stiffness_scales(articulation, reachable, self.flexible_length, flexible) if flexible else {}
                if self.stem_stiffness > 0:
                    scales.update(stem_stiffness_scales(articulation, self.stem_stiffness))
                return PlantPhysicsParameters(rigid_internodes=True, rigid_leaves=True, leaf_collisions=False, apply_joint_armature=self.joint_armature,
                                              detachable_links=reachable, flexible_links=flexible, stiffness_scaled_links=list(scales), stiffness_scales=list(scales.values()),
                                              modulus_of_rupture=self.modulus_of_rupture)

            plant_physics = FruitHarvestTask.plantArticulationParameters(FruitHarvestTaskParameters())
            self.plants.append(scene.add_plant_from_library("apple_fruitingwall", age=self.plant_age, seed=seed, position=vec3(0, float(y), 0), physics=physics,
                                                            leaves=self.leaves, plant_physics=plant_physics, name=f"tree{k}", ground_clipping=GROUND_CLIPPING,
                                                            after_growth=self._hedge if self.hedge_half_width > 0 else None))
        self.robot = scene.add_robot(str(self.model_file), name="robot", base=vec3(h.plane_x, 0, 0), servos=servos(h))
        self.cups = {arm: self.robot.add(VacuumCup(f"{arm}_tool", CUP_FACE, vec3(1, 0, 0), self.cup_parameters)) for arm in ARMS}
        self.contacts = {arm: self.robot.add(ContactByOrgan(f"{arm}_carriage")) for arm in ARMS}
        self.stops = {arm: self.robot.add(ProtectiveStop(self.contacts[arm], self.stop_force, ignored=("target", "fruit"))) for arm in ARMS}
        self.nearest_wood = [NearestOrganView(plant, "wood", live=True) for plant in self.plants]
        if self.show:
            add_harvester_geometry(scene, h, self.cup_parameters)
            if self.show_leaves:
                for k, (seed, y) in enumerate(zip(tree_seeds(variant, self.tree_count), self.tree_y)):
                    self._leaf_copies.append(add_leaves_to_draw(scene, self.plants[k], seed, self.plant_age, position=vec3(0, float(y), 0),
                                                                after_growth=self._hedge if self.hedge_half_width > 0 else None))

    def _hedge(self, plants, plant_id):
        hedge(plants, plant_id, self.hedge_half_width)

    def define_actions(self):
        h = self.harvester
        actions = []
        for arm in ARMS:
            actions.append(JointVelocityAction(self.robot, [f"{arm}_y", f"{arm}_z", f"{arm}_x"], [h.max_speed] * 3, [h.max_lead, h.max_lead, h.max_extension_lead]))
            actions.append(GripAction(self.cups[arm], release_unless_positive=True))
        return actions

    # ---------------------------------------------------------------- setup

    def setup(self, env):
        from .harvest_scheduling import SchedulerSettings
        h = self.harvester
        for k, plant in enumerate(self.plants):
            for v, articulation in enumerate(plant.articulations):
                below = links_below_ground(articulation)
                if below:
                    raise RuntimeError(f"Tree {k} of variant {v} grew {len(below)} plant links that start below the ground; choose another row")
        for scene in env.scenes:
            scene.engine.setBreakageEnabled(False)
            scene.engine.step(self.settling_steps, 0)
            scene.engine.setResetPose(0)
            scene.engine.setBreakageEnabled(True)
        self._recheck_candidates_on_settled_trees(env)
        n = env.num_envs
        # Every candidate fruit of a variant, as (tree, link), with where it hangs once settled and the internode it hangs from
        self.fruit = []
        self.fruit_position = []
        self.bearing = []
        for v in range(env.variant_count):
            fruit = [(k, link) for k in range(self.tree_count) for link in self.candidates[k][v]]
            if not fruit:
                raise RuntimeError(f"Row {v} has no fruit the harvester can reach; choose another row")
            self.fruit.append(fruit)
            engine = env.scenes[v].engine
            self.fruit_position.append(np.array([engine.getLinkPositions(self.plants[k].articulation_ids[v], [link], 0)[0] for k, link in fruit]))
            self.bearing.append([int(self.plants[k].articulations[v].findBearingInternode(int(link))) for k, link in fruit])
        self.rest_positions = [[self.plants[k].articulations[v].getLinkPositions() for k in range(self.tree_count)] for v in range(env.variant_count)]
        # Each candidate's natural position relative to the internode it hangs from, as it hangs on the settled tree (stem_bend_now())
        self.stem_reference = []
        for v in range(env.variant_count):
            engine = env.scenes[v].engine
            self.stem_reference.append([settled_stem_reference(engine, self.plants[k].articulation_ids[v], self.bearing[v][i], self.rest_positions[v][k][self.bearing[v][i]],
                                                               self.fruit_position[v][i]) for i, (k, link) in enumerate(self.fruit[v])])
        # For each tree, per copy, a link to read in place of a target on another tree: one of the tree's own fruit where it has candidates
        self.placeholder = [np.array([self.candidates[k][int(v)][0] if self.candidates[k][int(v)] else 0 for v in env.copy_variants], np.int64)
                            for k in range(self.tree_count)]
        all_fruit_y = np.concatenate([p[:, 1] for p in self.fruit_position])
        self.row_y = (float(all_fruit_y.min()), float(all_fruit_y.max()))
        # Pick times from the scripted controller (80th percentiles over 164 picks at 0.02-0.1 m/s): the pull, from seal to detach, takes
        # about 0.1 s (it bends the stem off), and retracting and letting go 1.8-2.3 s, of which the extension's travel is the scheduler's own
        # Pick stages as the scripted harvester takes them (80th percentiles over 128 picks, beyond moving at max_speed): sealing on a fruit
        # once there, pulling it off, and from back at the plane to letting it go; between picks at least the time a released fruit takes
        # to settle, before which the arm cannot extend
        self.scheduler_settings = SchedulerSettings(side_travel=h.side_travel, level_gap=h.level_gap, level_ranges=[h.level_range(i) for i in range(len(ARMS))],
                                                    max_speed=h.max_speed, plane_x=h.plane_x, seal_seconds=0.7, pull_seconds=0.12, deliver_seconds=0.4,
                                                    line_up_seconds=self.settle_seconds)
        self.target = {arm: np.full(n, -1, np.int64) for arm in ARMS}
        self.speed = np.zeros(n)
        self.start_y = np.zeros(n)
        self.start_time = np.zeros(n)
        self.next_solve = np.zeros(n)
        self.promised = np.zeros(n, np.int64)
        self.depart_at = {arm: np.zeros(n) for arm in ARMS}  # platform time at which each arm sets off for its target's height
        self.plan_arm = [dict() for _ in range(n)]  # fruit -> arm, in the last plan
        self.detached = [set() for _ in range(n)]
        self.skipped = [set() for _ in range(n)]
        self.fruit_slips = [dict() for _ in range(n)]
        self.detach_count = np.zeros(n, np.int64)
        self.picks = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.carrying = {arm: np.zeros(n, bool) for arm in ARMS}
        # Fruit let go over a tray and not yet judged, per copy: (arm, fruit index, platform time let go, the pick's stages)
        self.settling = [[] for _ in range(n)]
        self.detached_by_cup = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.dropped = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.slips = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.let_go = {arm: np.zeros(n, np.int64) for arm in ARMS}
        self.seal_was_broken = {arm: np.zeros(n, bool) for arm in ARMS}
        self.was_holding = {arm: np.zeros(n, bool) for arm in ARMS}
        self.previous_distance = {arm: np.zeros(n) for arm in ARMS}
        self.previous_load = {arm: np.zeros(n) for arm in ARMS}
        self.previous_extension = {arm: np.zeros(n) for arm in ARMS}
        self.knocked_off = np.zeros(n, np.int64)
        self.previously_broken = np.zeros(n, np.int64)
        self.snapped_pulling = np.zeros(n, np.int64)
        self.step_reward = np.zeros(n)
        self.steps = np.zeros(n, np.int64)
        self.solves = np.zeros(n, np.int64)
        self.solve_seconds = np.zeros(n)
        self.planned = np.zeros(n, np.int64)  # fruit in reach during the episode
        self.base_detach_force = [dict() for _ in range(n)]
        self.critical_bend = [dict() for _ in range(n)]
        self.bend_adjusted = [dict() for _ in range(n)]
        self.current_bend = {arm: np.zeros(n) for arm in ARMS}
        self.grip_wood = [dict() for _ in range(n)]
        self.peak_drag = [dict() for _ in range(n)]
        self.peak_pull = [dict() for _ in range(n)]
        self.previous_drag = {arm: np.zeros(n) for arm in ARMS}
        # The times (seconds into the episode) each arm's current pick reached each stage, and every finished pick's, per copy
        self.pick_stage = {arm: [dict() for _ in range(n)] for arm in ARMS}
        self.pick_log = [[] for _ in range(n)]

    def _recheck_candidates_on_settled_trees(self, env):
        """Keep only the candidate fruit whose straight path from the plane clears the wood of every tree of the row as it hangs once settled"""

        class SettledWood:
            def __init__(self, finder, engine, articulation_id):
                self.finder, self.engine, self.articulation_id = finder, engine, articulation_id

            def find(self, points):
                return self.finder.find_live(points, self.engine, self.articulation_id, 0)

        self.candidates_dropped_on_settling = []
        for v, scene in enumerate(env.scenes):
            wood = [SettledWood(NearestPlantOrgan(plant.articulations[v], PlantArticulationLinkType.INTERNODE), scene.engine, plant.articulation_ids[v]) for plant in self.plants]
            dropped = 0
            for k, plant in enumerate(self.plants):
                articulation, articulation_id = plant.articulations[v], plant.articulation_ids[v]
                before = self.candidates[k][v]
                positions = articulation.getLinkPositions().copy()
                if before:
                    positions[before] = scene.engine.getLinkPositions(articulation_id, before, 0)
                kept = set(row_candidates(positions, articulation.getLinkTypes(), self.harvester, wood))
                self.candidates[k][v] = [link for link in before if link in kept]
                dropped += len(before) - len(self.candidates[k][v])
            self.candidates_dropped_on_settling.append(dropped)

    # ---------------------------------------------------------------- per-copy views of the targets

    def _arm_columns(self, arm):
        """Columns of an arm's z, y and x joints in the robot's joint positions (the platform's is column 0)"""
        k = ARMS.index(arm)
        return 1 + 3 * k, 2 + 3 * k, 3 + 3 * k

    def _target_tree_link(self, arm):
        """Each copy's target as (tree, link) arrays; copies with no target get tree -1 and link 0"""
        env = self.env
        trees = np.full(env.num_envs, -1, np.int64)
        links = np.zeros(env.num_envs, np.int64)
        for copy in np.flatnonzero(self.target[arm] >= 0):
            trees[copy], links[copy] = self.fruit[int(env.copy_variants[copy])][int(self.target[arm][copy])]
        return trees, links

    def _per_tree(self, trees, links, read):
        """
        read(plant view, links) for each tree some copy's link belongs to, combined per copy (zeros for tree -1). Copies whose link is on
        another tree read one of this tree's candidate fruit in their place, which is then ignored.
        """
        out = np.zeros((self.env.num_envs, 3))
        for k, plant in enumerate(self.plants):
            mine = trees == k
            if not mine.any():
                continue
            rows = np.where(mine, links, self.placeholder[k])
            out[mine] = read(plant, rows)[mine]
        return out

    def _loads(self, arm):
        """The load in newtons on each copy's target fruit's stem (zero without a target)"""
        env = self.env
        out = np.zeros(env.num_envs)
        trees, links = self._target_tree_link(arm)
        for copy in np.flatnonzero(trees >= 0):
            variant = int(env.copy_variants[copy])
            out[copy] = env.scenes[variant].engine.getDetachableLinkLoad(self.plants[trees[copy]].articulation_ids[variant], int(links[copy]), int(env.copy_instances[copy]))
        return out

    def _to_target(self, arm):
        trees, links = self._target_tree_link(arm)
        offset = self._per_tree(trees, links, lambda plant, rows: plant.link_position(rows)) - self.cups[arm].point()
        offset[trees < 0] = 0.0
        return offset

    def _stem(self, arm):
        """Offset from each copy's target to the internode it hangs from, where they are now (zero without a target, or once picked)"""
        env = self.env
        trees, links = self._target_tree_link(arm)
        bearing = np.zeros(env.num_envs, np.int64)
        for copy in np.flatnonzero(trees >= 0):
            bearing[copy] = self.bearing[int(env.copy_variants[copy])][int(self.target[arm][copy])]
        offset = self._per_tree(trees, bearing, lambda plant, rows: plant.link_position(rows)) - self._per_tree(trees, links, lambda plant, rows: plant.link_position(rows))
        offset[(trees < 0) | self.carrying[arm]] = 0.0
        return offset

    def _in_tray(self, copy, arm, fruit_index, joints):
        """Whether a copy's fruit is inside an arm's tray: behind the front lip, between the ends, and on the floor"""
        h = self.harvester
        k, link = self.fruit[int(self.env.copy_variants[copy])][fruit_index]
        links = np.where(np.arange(self.env.num_envs) == copy, link, self.placeholder[k])
        fruit = self.plants[k].link_position(links)[copy]
        floor = joints[copy, self._arm_columns(arm)[0]] - TRAY_DROP
        x = fruit[0] - h.plane_x
        return bool(-TRAY_BACK <= x <= TRAY_FRONT and abs(fruit[1] - joints[copy, 0]) <= 0.5 * h.frame_width and floor - 0.01 <= fruit[2] <= floor + 0.15)

    def _settling_seconds(self, arm):
        """Seconds until each copy's fruit last let go by this arm is judged (0 if none is settling)"""
        out = np.zeros(self.env.num_envs)
        for copy, entries in enumerate(self.settling):
            for a, _, released, _ in entries:
                if a == arm:
                    out[copy] = max(out[copy], self.settle_seconds - (self._platform_time(copy) - released))
        return np.maximum(out, 0.0)

    def _distance(self, arm):
        return np.linalg.norm(self._to_target(arm), axis=1)

    def _nearest_wood(self, points):
        offsets = np.stack([finder.offset(points) for finder in self.nearest_wood])
        best = np.argmin(np.linalg.norm(offsets, axis=2), axis=0)
        return offsets[best, np.arange(points.shape[0])]

    def _parking_fruit(self, arm, copy):
        """
        A fruit to point an arm's cup at while it has no target, since the cup always needs one (a grip command then finds nothing to seal
        on): the fruit still on the tree farthest from the cup along the row, well out of its reach
        """
        variant = int(self.env.copy_variants[copy])
        y = self.fruit_position[variant][:, 1]
        cup_y = float(self.cups[arm].point()[copy, 1])
        left = [i for i in range(len(y)) if i not in self.detached[copy]]
        return int(max(left, key=lambda i: abs(y[i] - cup_y))) if left else 0

    def _set_targets(self, arm, copies, fruit_indices):
        """Give the listed copies' arm these targets (fruit index, or -1 for none), pointing its cup and contact sensor at them"""
        env = self.env
        copies = np.asarray(copies, np.int64)
        fruit_indices = np.asarray(fruit_indices, np.int64)
        self.target[arm][copies] = fruit_indices
        for c, f in zip(copies, fruit_indices):
            self.pick_stage[arm][c] = {"fruit": int(f), "assigned": self._platform_time(c)} if f >= 0 else {}
        aimed = [f if f >= 0 else self._parking_fruit(arm, c) for c, f in zip(copies, fruit_indices)]
        for k, plant in enumerate(self.plants):
            chosen = [(c, self.fruit[int(env.copy_variants[c])][int(f)][1]) for c, f in zip(copies, aimed)
                      if self.fruit[int(env.copy_variants[c])][int(f)][0] == k]
            if chosen:
                rows = np.array([c for c, _ in chosen])
                links = np.array([l for _, l in chosen])
                self.cups[arm].set_target(rows, plant, links)
                self.contacts[arm].set_target(rows, plant, links)
        self.previous_distance[arm][copies] = self._distance(arm)[copies]
        self.previous_load[arm][copies] = 0.0

    # ---------------------------------------------------------------- the platform and the scheduler

    def _platform_time(self, copy):
        env = self.env
        return env.scenes[int(env.copy_variants[copy])].engine.getSimulationTime(int(env.copy_instances[copy])) - self.start_time[copy]

    def _drive_platform(self, copies):
        """Set each listed copy's platform target one control step ahead of where constant speed puts it"""
        env = self.env
        for copy in copies:
            t = self._platform_time(copy) + 1.0 / self.control_hz
            robot = self.robot.per_variant[int(env.copy_variants[copy])]
            robot.setJointTarget("platform_y", float(self.start_y[copy] + self.speed[copy] * t), int(env.copy_instances[copy]))

    def _arm_busy(self, arm, joints, copy):
        """Whether an arm is committed to its target (reaching for it, holding or carrying it), and seconds until it is free"""
        z_col, y_col, x_col = self._arm_columns(arm)
        if self.target[arm][copy] < 0:
            return False, 0.0
        s = self.scheduler_settings
        extension = joints[copy, x_col]
        held = bool(self._gripped[arm][copy])
        if self.carrying[arm][copy]:
            return True, max(extension, 0.0) / s.max_speed + s.deliver_seconds
        if held:
            return True, 0.5 * s.pull_seconds + extension / s.max_speed + s.deliver_seconds
        if extension > 0.1:
            fruit_x = self.fruit_position[int(self.env.copy_variants[copy])][int(self.target[arm][copy])][0]
            reach = max(fruit_x - s.plane_x, 0.0) / s.max_speed
            return True, max(reach - extension / s.max_speed, 0.0) + s.seal_seconds + s.pull_seconds + reach + s.deliver_seconds
        return False, 0.0

    def schedule_targets(self, copies):
        """Solve each listed copy's plan from now (harvest_scheduling.schedule()) and give every arm that is not busy its next fruit"""
        from .harvest_scheduling import Fruit, ArmState, schedule, greedy_schedule
        env = self.env
        joints = self.robot.joint_positions()
        for copy in np.asarray(copies, np.int64):
            variant = int(env.copy_variants[copy])
            positions = self.fruit_position[variant]
            done = self.detached[copy] | self.skipped[copy]
            arms, busy_arms = [], {}
            for arm in ARMS:
                z_col, _, _ = self._arm_columns(arm)
                busy, free_in = self._arm_busy(arm, joints, copy)
                target = int(self.target[arm][copy])
                height = positions[target][2] if busy else joints[copy, z_col]
                heading = target if not busy and target >= 0 and self._platform_time(copy) >= self.depart_at[arm][copy] else None
                arms.append(ArmState(float(height), float(free_in), target if busy else None, heading))
                busy_arms[arm] = busy
            fruits = [Fruit(i, float(p[0]), float(p[1]), float(p[2])) for i, p in enumerate(positions) if i not in done]
            if self.scheduler == "cpsat":
                plan = schedule(fruits, arms, float(joints[copy, 0]), float(self.speed[copy]), self.scheduler_settings, previous=self.plan_arm[copy])
            else:
                plan = greedy_schedule(fruits, arms, float(joints[copy, 0]), float(self.speed[copy]), self.scheduler_settings)
            self.solves[copy] += 1
            self.solve_seconds[copy] += plan.solve_seconds
            self.plan_arm[copy] = {job.fruit: a for a, jobs in plan.jobs.items() for job in jobs}
            for a, arm in enumerate(ARMS):
                if busy_arms[arm]:
                    continue
                job = plan.next_job(a)
                new = job.fruit if job is not None else -1
                if new != self.target[arm][copy]:
                    self.cups[arm].release([copy])
                    self._set_targets(arm, [copy], [new])
                # Until then the arm waits in the middle of its room, out of its neighbors' way (scripted_actions())
                self.depart_at[arm][copy] = self._platform_time(copy) + (job.depart if job is not None else 0.0)
            self.next_solve[copy] = self._platform_time(copy) + 1.0

    # ---------------------------------------------------------------- episodes

    def reset(self, ids, rng):
        env = self.env
        h = self.harvester
        ids = np.asarray(ids, dtype=np.int64).reshape(-1)
        episode = self.max_steps / self.control_hz
        for arm in ARMS:
            self.cups[arm].release(ids)
            for name in ("picks", "slips", "let_go", "detached_by_cup", "dropped"):
                getattr(self, name)[arm][ids] = 0
            for name in ("seal_was_broken", "carrying", "was_holding"):
                getattr(self, name)[arm][ids] = False
            self.current_bend[arm][ids] = 0.0
            self.previous_drag[arm][ids] = 0.0
        self.knocked_off[ids] = 0
        self.previously_broken[ids] = 0
        self.snapped_pulling[ids] = 0
        self.steps[ids] = 0
        self.detach_count[ids] = 0
        self.solves[ids] = 0
        self.solve_seconds[ids] = 0.0
        copies, trees, links = [], [], []
        for copy in ids:
            variant = int(env.copy_variants[copy])
            self.detached[copy], self.skipped[copy], self.fruit_slips[copy], self.plan_arm[copy] = set(), set(), {}, {}
            self.pick_log[copy] = []
            self.settling[copy] = []
            for arm in ARMS:
                self.pick_stage[arm][copy] = {}
            for d in (self.base_detach_force, self.critical_bend, self.bend_adjusted, self.grip_wood, self.peak_drag, self.peak_pull):
                d[copy] = {}
            for i, (k, link) in enumerate(self.fruit[variant]):
                copies.append(copy), trees.append(k), links.append(link)
        if copies:
            forces = draw_detach_forces(rng, len(copies), self.detach_mean, self.detach_sd, self.min_detach, self.max_detach)
            bends = np.clip(rng.normal(self.critical_bend_mean, self.critical_bend_sd, len(copies)), 30.5, 70.9)
            copies_a, trees_a, links_a = np.array(copies), np.array(trees), np.array(links)
            for k, plant in enumerate(self.plants):
                mine = trees_a == k
                if mine.any():
                    plant.set_detach_force(copies_a[mine], links_a[mine], forces[mine])
            counters = {}
            for copy, link_index, force, bend in zip(copies, range(len(copies)), forces, bends):
                i = counters.get(copy, 0)
                counters[copy] = i + 1
                self.base_detach_force[copy][i] = float(force)
                self.critical_bend[copy][i] = float(bend)
        # The pass: a speed for the episode, and a start from which the window stays within the row
        joints = self.robot.joint_positions()[ids]
        for row, copy in enumerate(ids):
            speed = float(rng.uniform(*self.speed_range))
            low = self.row_y[0] - h.side_travel
            high = max(low, self.row_y[1] + h.side_travel - speed * episode)
            self.speed[copy] = speed
            self.start_y[copy] = low if self.start_at_row_start else float(rng.uniform(low, high))
            variant = int(env.copy_variants[copy])
            y = self.fruit_position[variant][:, 1]
            self.planned[copy] = int(np.sum((y >= self.start_y[copy] - h.side_travel) & (y <= self.start_y[copy] + speed * episode + h.side_travel)))
            joints[row, 0] = self.start_y[copy]
            # The levels at random heights in order, each arm at a random place along its level, retracted
            heights = starting_heights(rng, h)
            for k in range(len(ARMS)):
                joints[row, 1 + 3 * k] = heights[k]
                joints[row, 2 + 3 * k] = rng.uniform(-h.side_travel, h.side_travel)
                joints[row, 3 + 3 * k] = self.deliver_extension
        self.robot.set_joint_positions(ids, joints)
        for copy in ids:
            self.start_time[copy] = self._platform_time(copy) + self.start_time[copy]
        self._drive_platform(ids)
        for arm in ARMS:
            self._set_targets(arm, ids, [-1] * ids.size)
        self._gripped = {arm: self.cups[arm].gripped() for arm in ARMS}
        self.schedule_targets(ids)
        self._promise(ids)

    def _promise(self, ids):
        """
        The picks a plan of the whole episode from its start promises (the episode info "promised"): what the arms would pick if they did
        exactly as planned, against which the picks they make measure how well the plan is carried out
        """
        from .harvest_scheduling import Fruit, ArmState, schedule
        joints = self.robot.joint_positions()
        episode = self.max_steps / self.control_hz
        for copy in np.asarray(ids, np.int64):
            positions = self.fruit_position[int(self.env.copy_variants[copy])]
            arms = [ArmState(float(joints[copy, self._arm_columns(arm)[0]])) for arm in ARMS]
            plan = schedule([Fruit(i, float(p[0]), float(p[1]), float(p[2])) for i, p in enumerate(positions)], arms, float(joints[copy, 0]),
                            float(self.speed[copy]), self.scheduler_settings, horizon=episode)
            self.promised[copy] = sum(job.end <= episode for jobs in plan.jobs.values() for job in jobs)

    def after_step(self, events):
        env = self.env
        self.steps += 1
        self.step_reward[:] = -0.005
        self._drive_platform(range(env.num_envs))
        self._gripped = gripped = {arm: self.cups[arm].gripped() for arm in ARMS}
        needs_plan = set()
        counts = self.plants[0].load_detachment_count()
        for copy in np.flatnonzero(counts > self.detach_count):
            self.detach_count[copy] = counts[copy]
            variant = int(env.copy_variants[copy])
            for i, (k, link) in enumerate(self.fruit[variant]):
                if i in self.detached[copy] or not self.plants[k].is_detached(copy, link):
                    continue
                self.detached[copy].add(i)
                held_by = [arm for arm in ARMS if self.target[arm][copy] == i and gripped[arm][copy]]
                if held_by:
                    self.pick_stage[held_by[0]][copy].setdefault("detached", self._platform_time(copy))
                    self.carrying[held_by[0]][copy] = True
                    self.detached_by_cup[held_by[0]][copy] += 1
                    self.step_reward[copy] += 2.0
                else:
                    self.knocked_off[copy] += 1
                    self.step_reward[copy] -= self.knock_off_penalty
                    for arm in ARMS:
                        if self.target[arm][copy] == i:
                            self.cups[arm].release([copy])
                            self._set_targets(arm, [copy], [-1])
                            needs_plan.add(int(copy))
        joints = self.robot.joint_positions()
        # A fruit let go is picked once it is resting in its arm's tray; one that has fallen or rolled out of it is dropped
        for copy in range(env.num_envs):
            waiting = []
            for arm, fruit_index, released, stage in self.settling[copy]:
                if self._platform_time(copy) - released < self.settle_seconds:
                    waiting.append((arm, fruit_index, released, stage))
                elif self._in_tray(copy, arm, fruit_index, joints):
                    self.picks[arm][copy] += 1
                    self.step_reward[copy] += 8.0
                    self.pick_log[copy].append(dict(stage, delivered=self._platform_time(copy), arm=arm))
                else:
                    self.dropped[arm][copy] += 1
                    self.step_reward[copy] -= self.drop_penalty
            self.settling[copy] = waiting
        for arm in ARMS:
            z_col, y_col, x_col = self._arm_columns(arm)
            extension = joints[:, x_col]
            held = self.cups[arm].gripped()
            carrying = self.carrying[arm]
            finished = []
            # Retracted over the tray with the fruit: let it go. The arm is then free for its next fruit (scripted_actions() keeps it from
            # extending until the fruit has settled), and the fruit is judged settle_seconds later
            letting_go = np.flatnonzero(carrying & held & (extension <= self.deliver_extension))
            if letting_go.size:
                self.cups[arm].release(letting_go)
                for copy in letting_go:
                    stage = self.pick_stage[arm][copy]
                    stage["released"] = self._platform_time(copy)
                    self.settling[copy].append((arm, int(self.target[arm][copy]), stage["released"], dict(stage)))
            dropped = np.flatnonzero(carrying & ~held)
            if dropped.size:
                self.dropped[arm][dropped] += 1
                self.step_reward[dropped] -= self.drop_penalty
            for copy in np.concatenate([letting_go, dropped]):
                carrying[copy] = False
                finished.append(int(copy))
            broken = self.cups[arm].seal_broken()
            slipped = [c for c in np.flatnonzero(broken & ~self.seal_was_broken[arm] & (self.target[arm] >= 0)) if c not in finished]
            self.seal_was_broken[arm] = broken
            # (a target cleared earlier in the step, by its fruit being knocked off, is not given up or slipped)
            gave_up = [int(c) for c in np.flatnonzero(self.was_holding[arm] & ~held & ~broken & ~carrying & (self.target[arm] >= 0)) if c not in finished]
            for copy in gave_up:
                self.let_go[arm][copy] += 1
                self.skipped[copy].add(int(self.target[arm][copy]))
                finished.append(copy)
            if slipped:
                self.slips[arm][slipped] += 1
                self.step_reward[slipped] -= 1.0
                for copy in slipped:
                    i = int(self.target[arm][copy])
                    self.fruit_slips[copy][i] = self.fruit_slips[copy].get(i, 0) + 1
                    if self.fruit_slips[copy][i] >= self.max_slips_per_fruit:
                        self.skipped[copy].add(i)
                        finished.append(int(copy))
            # A target that has left the arm's reach along the row before the arm got hold of it is given up
            for copy in np.flatnonzero((self.target[arm] >= 0) & ~held & ~carrying):
                variant = int(env.copy_variants[copy])
                if self.fruit_position[variant][int(self.target[arm][copy])][1] < joints[copy, 0] - self.harvester.side_travel:
                    self.skipped[copy].add(int(self.target[arm][copy]))
                    finished.append(int(copy))
            if finished:
                self.cups[arm].release(finished)
                self._set_targets(arm, finished, [-1] * len(finished))
                needs_plan.update(finished)
            held_now = self.cups[arm].gripped()
            for copy in np.flatnonzero(held_now & (self.target[arm] >= 0)):
                self.pick_stage[arm][copy].setdefault("sealed", self._platform_time(copy))
            distance = self._distance(arm)
            has_target = self.target[arm] >= 0
            held = held_now
            approach = has_target & ~held
            self.step_reward[approach] += 2.0 * (self.previous_distance[arm][approach] - distance[approach])
            load = np.where(has_target & ~carrying, self._loads(arm), 0.0)
            pulling = has_target & held & ~carrying
            self.step_reward[pulling] += 3.0 * (load[pulling] - self.previous_load[arm][pulling]) / self.max_detach
            for copy in np.flatnonzero(pulling):
                i = int(self.target[arm][copy])
                self.peak_pull[copy][i] = max(self.peak_pull[copy].get(i, 0.0), float(load[copy]))
            returning = held & carrying
            self.step_reward[returning] += 1.0 * (self.previous_extension[arm][returning] - extension[returning])
            self.previous_distance[arm] = distance
            self.previous_load[arm] = np.where(pulling, load, 0.0)
            self.previous_extension[arm] = extension
            self.was_holding[arm] = held & ~carrying & (self.target[arm] >= 0)
            contact = np.minimum(self.contacts[arm].force_magnitude(excluded=["target", "fruit"]), self.stop_force)
            self.step_reward -= 0.02 * contact
        self._update_held_stems()
        if self.modulus_of_rupture > 0:
            broken = env.simulations.getBrokenLinkCountAll()
            new = broken - self.previously_broken
            self.step_reward -= self.snap_penalty * new
            # Wood broken while an arm holds a fruit in the canopy (pulling it off, or carrying it out, including the spring-back of thin wood
            # as the fruit comes off) is the pick's doing; wood broken otherwise is an arm or the frame sweeping through it
            joints = self.robot.joint_positions()
            pulling = np.zeros(env.num_envs, bool)
            for arm in ARMS:
                pulling |= self.cups[arm].gripped() & (self.target[arm] >= 0) & (joints[:, self._arm_columns(arm)[2]] > 0.0)
            self.snapped_pulling += np.where(pulling, new, 0)
            self.previously_broken = broken
        # Plan again where an arm finished or gave up a fruit, and in every copy once a second
        for copy in range(env.num_envs):
            if self._platform_time(copy) >= self.next_solve[copy]:
                needs_plan.add(copy)
        self._gripped = {arm: self.cups[arm].gripped() for arm in ARMS}
        if needs_plan:
            self.schedule_targets(sorted(needs_plan))

    def stem_bend_now(self, copy: int, fruit: int) -> float:
        """Degrees a candidate fruit's stem (by its index in the row's fruit) is bent from how it hangs on the settled tree, where it is now"""
        env = self.env
        variant, instance = int(env.copy_variants[copy]), int(env.copy_instances[copy])
        k, link = self.fruit[variant][fruit]
        engine, articulation = env.scenes[variant].engine, self.plants[k].articulation_ids[variant]
        bearing = self.bearing[variant][fruit]
        natural = engine.getLinkPointPosition(articulation, bearing, vec3(*map(float, self.stem_reference[variant][fruit])), instance).to_list()
        base = engine.getLinkPosition(articulation, bearing, instance).to_list()
        position = engine.getLinkPosition(articulation, link, instance).to_list()
        return float(stem_bend_angle([base], [position], [natural])[0])

    def _update_held_stems(self):
        """As in two_arm_apple_harvest: each held fruit's stem bend and the drag of the wood it hangs from, and its detach force for its bend"""
        env = self.env
        wanted = {}
        for arm in ARMS:
            held = self.cups[arm].gripped() & ~self.carrying[arm] & (self.target[arm] >= 0)
            bend_now = np.zeros(env.num_envs)
            drag_now = np.zeros(env.num_envs)
            for copy in np.flatnonzero(held):
                i, variant, instance = int(self.target[arm][copy]), int(env.copy_variants[copy]), int(env.copy_instances[copy])
                k, link = self.fruit[variant][i]
                engine, articulation = env.scenes[variant].engine, self.plants[k].articulation_ids[variant]
                bearing = self.bearing[variant][i]
                natural = engine.getLinkPointPosition(articulation, bearing, vec3(*map(float, self.stem_reference[variant][i])), instance).to_list()
                base = np.array(engine.getLinkPosition(articulation, bearing, instance).to_list())
                fruit = engine.getLinkPosition(articulation, link, instance).to_list()
                bend = float(stem_bend_angle([base], [fruit], [natural])[0])
                bend_now[copy] = bend
                gripped_at = self.grip_wood[copy].setdefault(i, base)
                drag_now[copy] = float(np.linalg.norm(base - gripped_at))
                self.peak_drag[copy][i] = max(self.peak_drag[copy].get(i, 0.0), drag_now[copy])
                force = 1e-3 if bend >= self.critical_bend[copy][i] else self.base_detach_force[copy][i] * float(bend_detach_factor(bend))
                wanted[(int(copy), i)] = force
            self.step_reward -= self.branch_drag_penalty * np.maximum(drag_now - self.previous_drag[arm], 0.0)
            self.previous_drag[arm] = drag_now
            self.current_bend[arm] = bend_now
        if not self.bend_detachment:
            return
        changes = []
        for copy in range(env.num_envs):
            for i in list(self.bend_adjusted[copy]):
                if (copy, i) not in wanted:
                    changes.append((copy, i, self.base_detach_force[copy][i]))
                    del self.bend_adjusted[copy][i]
        for (copy, i), force in wanted.items():
            if self.bend_adjusted[copy].get(i) != force:
                changes.append((copy, i, force))
                self.bend_adjusted[copy][i] = force
        for k, plant in enumerate(self.plants):
            mine = [(c, self.fruit[int(env.copy_variants[c])][i][1], f) for c, i, f in changes if self.fruit[int(env.copy_variants[c])][i][0] == k]
            if mine:
                plant.set_detach_force([m[0] for m in mine], [m[1] for m in mine], [m[2] for m in mine])

    def observe(self):
        h = self.harvester
        observation = {}
        joints = self.robot.joint_positions()
        z = {arm: joints[:, self._arm_columns(arm)[0]] for arm in ARMS}
        for a, arm in enumerate(ARMS):
            cup = self.cups[arm]
            point = cup.point()
            z_col, y_col, x_col = self._arm_columns(arm)
            observation[f"{arm}_to_target"] = self._to_target(arm)
            observation[f"{arm}_stem"] = self._stem(arm)
            observation[f"{arm}_has_target"] = (self.target[arm] >= 0).astype(np.float32)
            # In the two-arm task's order: along the row, up, extension
            observation[f"{arm}_joints"] = np.stack([joints[:, y_col], joints[:, z_col], joints[:, x_col]], axis=1)
            observation[f"{arm}_gripped"] = cup.gripped().astype(np.float32)
            observation[f"{arm}_carrying"] = self.carrying[arm].astype(np.float32)
            observation[f"{arm}_seal_load"] = cup.seal_load()
            observation[f"{arm}_stem_bend"] = self.current_bend[arm] / 90.0
            observation[f"{arm}_contact"] = self.contacts[arm].force_magnitude(excluded=["target", "fruit"]) / 10.0
            observation[f"{arm}_nearest_wood"] = self._nearest_wood(point)
            time_left = np.zeros(self.env.num_envs)
            for copy in np.flatnonzero(self.target[arm] >= 0):
                y = self.fruit_position[int(self.env.copy_variants[copy])][int(self.target[arm][copy])][1]
                time_left[copy] = (y - joints[copy, 0] + h.side_travel) / self.speed[copy]
            observation[f"{arm}_time_left"] = time_left / 10.0
            below = z[arm] - z[ARMS[a - 1]] - h.level_gap if a > 0 else z[arm] - h.level_range(a)[0]
            above = z[ARMS[a + 1]] - z[arm] - h.level_gap if a + 1 < len(ARMS) else h.level_range(a)[1] - z[arm]
            observation[f"{arm}_room_below"] = below
            observation[f"{arm}_room_above"] = above
            # Seconds (in tens) until the arm sets off for its target's height, as the plan has it
            wait = np.zeros(self.env.num_envs)
            for copy in np.flatnonzero((self.target[arm] >= 0) & ~self.carrying[arm] & ~cup.gripped()):
                wait[copy] = max(self.depart_at[arm][copy] - self._platform_time(copy), 0.0)
            observation[f"{arm}_wait"] = wait / 10.0
            # Seconds (in units of settle_seconds) until the fruit this arm let go is judged: it must not extend until then
            observation[f"{arm}_settling"] = self._settling_seconds(arm) / self.settle_seconds
        observation["platform_speed"] = self.speed / 0.1
        observation["elapsed"] = self.steps / float(self.max_steps)
        return observation

    def outcome(self, events):
        stopped = np.zeros(self.env.num_envs, bool)
        self.stopped_by = [[] for _ in range(self.env.num_envs)]
        for arm in ARMS:
            by_arm = self.stops[arm].stopped()
            for copy in np.flatnonzero(by_arm):
                self.stopped_by[copy].append(arm)
            stopped |= by_arm
        return Outcomes(collision=stopped)

    def reward(self, observation, outcomes):
        return self.step_reward - 5.0 * outcomes.is_("collision")

    def episode_info(self, ids):
        out = []
        for c in ids:
            total = lambda name: int(sum(getattr(self, name)[arm][c] for arm in ARMS))
            info = {"picks": total("picks"), "detached": total("detached_by_cup"), "dropped": total("dropped"), "knocked_off": int(self.knocked_off[c]),
                    "slips": total("slips"), "let_go": total("let_go"), "skipped": len(self.skipped[c]), "branches_snapped": int(self.previously_broken[c]),
                    "snapped_while_pulling": int(self.snapped_pulling[c]),
                    "candidates": int(self.planned[c]), "promised": int(self.promised[c]), "speed": float(self.speed[c]), "solves": int(self.solves[c]),
                    "mean_solve_ms": 1000.0 * float(self.solve_seconds[c]) / max(1, int(self.solves[c])),
                    "peak_pull_n": float(np.mean(list(self.peak_pull[c].values()))) if self.peak_pull[c] else 0.0}
            for arm in ARMS:
                info[f"picks_{arm}"] = int(self.picks[arm][c])
            info["pick_log"] = [dict(p) for p in self.pick_log[c]]
            info["stopped_by"] = list(getattr(self, "stopped_by", [[]] * (c + 1))[c])
            out.append(info)
        return out




def scripted_actions(observations: np.ndarray, max_speed: float = 0.4, safe_extension: float = 0.05) -> np.ndarray:
    """
    A scripted controller for the three arms: each arm runs the two-arm harvester's controller (two_arm_harvest.scripted_arm_actions())
    on its target, with the platform's speed fed forward along the row while it goes for or holds its target (the target drifts back past
    the arm at that speed) and whenever it is extended into the canopy. An arm with no target, or one whose plan has it set off for its
    target's height later (the observation wait), retracts and then moves to the middle of the room between its neighbors, out of their way. The
    canopy starts close to this harvester's plane, so an arm moves across only while extended less than safe_extension (0.05 m).
    """
    observations = np.asarray(observations, np.float32)
    n = observations.shape[0]
    actions = np.zeros((n, 4 * len(ARMS)), np.float32)
    speed = 0.1 * observations[:, len(ARMS) * ARM_BLOCK_SIZE]
    extra = {name: k for k, (name, _) in enumerate(ARM_EXTRA_OBSERVATIONS)}
    for a in range(len(ARMS)):
        block = observations[:, ARM_BLOCK_SIZE * a:ARM_BLOCK_SIZE * (a + 1)]
        act = scripted_arm_actions(block[:, :ARM_OBSERVATION_SIZE], safe_extension=safe_extension)
        has_target = block[:, ARM_INDEX["has_target"]][:, 0] > 0.5
        carrying = block[:, ARM_INDEX["carrying"]][:, 0] > 0.5
        extension = block[:, ARM_INDEX["joints"]][:, 2]
        # Keep pace with the row while going for or holding a fruit, and whenever extended into the canopy (carrying a fruit out, or
        # retracting with none), so that the tube does not sweep along the row through the branches
        tracking = (has_target & ~carrying) | (extension > safe_extension)
        act[tracking, 0] = np.clip(act[tracking, 0] - speed[tracking] / max_speed, -1, 1)
        below = block[:, ARM_OBSERVATION_SIZE + extra["room_below"]]
        above = block[:, ARM_OBSERVATION_SIZE + extra["room_above"]]
        gripped = block[:, ARM_INDEX["gripped"]][:, 0] > 0.5
        # A fruit just let go is still falling into the tray: move up, down or along the row toward the next fruit, but do not extend (that
        # pushed fruit out over the tray's lip) or seal
        settling = block[:, ARM_OBSERVATION_SIZE + extra["settling"]] > 0
        act[settling, 2] = -1.0
        act[settling, 3] = -1.0
        waiting = has_target & ~gripped & ~carrying & (block[:, ARM_OBSERVATION_SIZE + extra["wait"]] > 0)
        act[waiting, 2] = -1.0
        idle = ~has_target | waiting
        act[idle, 1] = np.clip(4.0 * 0.5 * (above[idle] - below[idle]), -1, 1)
        # Out of the canopy first: an arm left in it (its fruit lost or given up) moves up or down only once retracted
        act[idle & (extension > safe_extension), 1] = 0.0
        actions[:, 4 * a:4 * a + 4] = act
    return actions


def screen_row(row: int, harvester: Optional[ThreeLevelHarvester] = None, tree_count: int = 3, tree_spacing: float = 0.9, plant_age: float = 2114.0,
               hedge_half_width: Optional[float] = None) -> dict:
    """
    Grow a row's trees as the task does (ground clipping, hedging), without simulating them, and report whether the row can be used: the
    candidate fruit of each tree, and the links of each tree that start below the ground. Takes seconds per tree rather than the minutes
    of building and settling a row.
    """
    from ...Context import Context
    from ...PlantArchitecture import PlantArchitecture
    from ...PhysicsEngine import PlantPhysicsArticulation
    harvester = harvester if harvester is not None else ThreeLevelHarvester()
    hedge_half_width = abs(harvester.plane_x) - 0.08 if hedge_half_width is None else hedge_half_width
    context = Context()
    try:
        plants = PlantArchitecture(context)
        plants.enableGroundClipping(GROUND_CLIPPING)
        articulations = []
        for seed, y in zip(tree_seeds(row, tree_count), tree_positions(tree_count, tree_spacing)):
            context.seedRandomGenerator(int(seed))
            plants.loadPlantModelFromLibrary("apple_fruitingwall")
            plant_id = plants.buildPlantInstanceFromLibrary(vec3(0, float(y), 0), plant_age)
            if hedge_half_width > 0:
                hedge(plants, plant_id, hedge_half_width)
            plants.removePlantLeaves(plant_id)
            articulations.append(PlantPhysicsArticulation(plants, plant_id))
        finders = [NearestPlantOrgan(a, PlantArticulationLinkType.INTERNODE) for a in articulations]
        candidates = [row_candidates(a.getLinkPositions(), a.getLinkTypes(), harvester, finders) for a in articulations]
        below = [links_below_ground(a) for a in articulations]
        return {"row": int(row), "candidates": [len(c) for c in candidates], "links_below_ground": [len(b) for b in below],
                "usable": sum(len(c) for c in candidates) > 0 and not any(below)}
    finally:
        context.__exit__(None, None, None)
