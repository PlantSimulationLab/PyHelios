"""
Scenes of a robot learning task, and views of what they hold that cover every copy of every variant.

Each variant is a Context with its own PhysicsEngine. A view (of a plant, a robot, a component or an action) holds the native object
of each variant and reads or sets every copy at once through the parallel simulations.
"""

from pathlib import Path
from typing import List, Optional, Sequence

import numpy as np

from ..Context import Context
from ..PhysicsEngine import PhysicsEngine, PlantPhysicsArticulation, PlantPhysicsParameters, USDExportParameters, PlantArticulationLinkType
from ..Robotics import Robot
from ..wrappers.DataTypes import vec3, RGBcolor


class View:
    """Something declared in every variant's scene, read and set over every copy"""

    def __init__(self, name: str):
        self.name = name
        self.per_variant: List = []
        self._env = None

    @property
    def env(self):
        if self._env is None:
            raise RuntimeError(f"{type(self).__name__} '{self.name}' is used before the environment is set up; use it from setup(), reset(), observe(), reward() or outcome().")
        return self._env

    def _bind(self, env) -> None:
        self._env = env

    def _instantiate(self, scene: "Scene") -> None:
        """Create the native object of a variant, once its engine is initialized (components and actions)"""

    def _variant_rows(self, values_per_variant) -> np.ndarray:
        """Spread one value per variant to one row per copy"""
        return np.asarray(values_per_variant)[self.env.copy_variants]


def resolve_model_file(model_file: str) -> str:
    """A model file path, or the name of a robot model shipped with the robotics plug-in (such as 'harvest_arm.urdf')"""
    path = Path(model_file)
    if path.exists():
        return str(path.resolve())
    from ..assets import get_asset_manager
    build = get_asset_manager()._get_helios_build_path()
    candidates = []
    if build is not None:
        candidates.append(build / "plugins" / "robotics" / "assets" / model_file)
    candidates.append(Path(__file__).resolve().parents[2] / "pyhelios_build" / "build" / "plugins" / "robotics" / "assets" / model_file)
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    raise FileNotFoundError(f"Robot model '{model_file}' was not found as a file or among the robotics plug-in's models ({', '.join(str(c) for c in candidates)})")


class PlantView(View):
    """A plant in every variant (each variant may grow its own), simulated by the physics engine"""

    def __init__(self, name: str):
        super().__init__(name)
        self.plantarchitectures = []
        self.plant_ids = []
        self.articulations: List[PlantPhysicsArticulation] = []
        self.articulation_ids: List[int] = []

    def _add(self, scene, plant_model, age, seed, position, physics, plant_physics, leaves, ground_clipping, after_growth=None):
        from ..PlantArchitecture import PlantArchitecture
        if seed is not None:
            scene.context.seedRandomGenerator(int(seed))
        # A scene's plants are grown in one PlantArchitecture (per ground clipping setting, which cannot be undone), so that each gets its
        # own plant ID and with it an articulation name of its own; a plant grows the same as it would alone from the same seed
        plants = scene._plantarchitectures.get(ground_clipping)
        if plants is None:
            plants = PlantArchitecture(scene.context)
            if ground_clipping is not None:
                plants.enableGroundClipping(ground_clipping)
            scene._plantarchitectures[ground_clipping] = plants
        plants.loadPlantModelFromLibrary(plant_model)
        plant_id = plants.buildPlantInstanceFromLibrary(position, age)
        if after_growth is not None:
            after_growth(plants, plant_id)
        if not leaves:
            plants.removePlantLeaves(plant_id)
        articulation = PlantPhysicsArticulation(plants, plant_id, plant_physics)
        if callable(physics):
            physics = physics(articulation)
        articulation_id = scene.engine.addPlant(plants, plant_id, plant_physics, physics)
        self.plantarchitectures.append(plants)
        self.plant_ids.append(plant_id)
        self.articulations.append(articulation)
        self.articulation_ids.append(articulation_id)
        self.per_variant.append(articulation_id)

    def links_of_type(self, variant: int, link_type: PlantArticulationLinkType, box_min: vec3 = None, box_max: vec3 = None) -> List[int]:
        """Links of a type in a variant's plant, optionally only those in a box"""
        box_min = box_min if box_min is not None else vec3(-1e6, -1e6, -1e6)
        box_max = box_max if box_max is not None else vec3(1e6, 1e6, 1e6)
        return self.articulations[variant].findLinksInBox(link_type, box_min, box_max)

    def _articulation_rows(self) -> np.ndarray:
        return self._variant_rows(self.articulation_ids)

    def link_position(self, links) -> np.ndarray:
        """Position of one link per copy (shape (copies, 3))"""
        return self.env.simulations.getLinkPositionAll(self._articulation_rows(), links)

    def detached(self, links) -> np.ndarray:
        """Whether one detachable link per copy has come off"""
        return self.env.simulations.isLinkDetachedAll(self._articulation_rows(), links)

    def load(self, links) -> np.ndarray:
        """Load in newtons on one detachable link per copy"""
        return self.env.simulations.getDetachableLinkLoadAll(self._articulation_rows(), links)

    def load_detachment_count(self) -> np.ndarray:
        """How many links of each copy's scene have come off under load since its episode began"""
        env = self.env
        return np.array([env.scenes[int(v)].engine.getLoadDetachmentCount(int(i)) for v, i in zip(env.copy_variants, env.copy_instances)], np.int64)

    def is_detached(self, copy: int, link: int) -> bool:
        """Whether a link of one copy's plant has come off"""
        env = self.env
        variant = int(env.copy_variants[copy])
        return env.scenes[variant].engine.isLinkDetached(self.articulation_ids[variant], int(link), int(env.copy_instances[copy]))

    def set_detach_force(self, ids, links, forces) -> None:
        """Force at which the given copies' detachable links come off"""
        ids = np.asarray(ids, dtype=np.int64).reshape(-1)
        self.env.simulations.setDetachForceFor(ids, self._articulation_rows()[ids], np.asarray(links).reshape(-1), np.asarray(forces, np.float32).reshape(-1))


class RobotView(View):
    """A robot in every variant"""

    def __init__(self, name: str):
        super().__init__(name)
        self.prefix = name + "/"
        # The scene of the variant being built, which components declared through add() belong to
        self._current_scene = None

    def _add(self, scene, model_file, base, yaw_degrees, servos, tool, home_pose):
        robot = Robot(scene.engine, resolve_model_file(model_file), self.name, base, yaw_degrees)
        for servo in servos:
            robot.addJointServo(*servo)
        if tool is not None:
            robot.setTool(*tool)
        self.per_variant.append(robot)
        self._current_scene = scene
        scene._robots.append((robot, home_pose))

    def add(self, component):
        """Attach a component (a VacuumCup or ContactByOrgan from pyhelios.robotlearning.components) to this robot; returns its view"""
        return component._declare(self)

    @property
    def joint_names(self) -> List[str]:
        return self.per_variant[0].getJointNames()

    def tool_position(self) -> np.ndarray:
        return Robot.getToolPositionAll(self.env.simulations, self.per_variant)

    def tool_axis(self) -> np.ndarray:
        return Robot.getToolAxisAll(self.env.simulations, self.per_variant)

    def joint_positions(self) -> np.ndarray:
        """Joint positions of every copy (meters for sliding joints, degrees for hinges)"""
        return Robot.getJointPositionsAll(self.env.simulations, self.per_variant)

    def set_joint_positions(self, ids, positions) -> None:
        """Place the joints of the given copies directly (one row of positions per copy)"""
        Robot.setJointPositionsFor(self.env.simulations, self.per_variant, np.asarray(ids).reshape(-1), positions)


class Scene:
    """
    One variant's scene, handed to RobotTask.build_scene(). It holds the variant's Context and PhysicsEngine; what is added to it
    must be added in the same order in every variant.
    """

    def __init__(self, builder, variant_index: int, variant):
        self._builder = builder
        self.variant_index = variant_index
        #: The value from make_vec_env's variants list this scene is built for (such as a plant's random seed)
        self.variant = variant
        self.context = Context()
        self.engine = PhysicsEngine(self.context)
        self.engine.disableMessages()
        self._declarations = 0
        self._robots = []
        self._plantarchitectures = {}  # ground clipping height (or None) -> the PlantArchitecture the scene's plants with it are grown in

    def _declare(self, cls, name: str):
        """The view for the next declaration: new in the first variant, the same object in the others"""
        k = self._declarations
        self._declarations += 1
        views = self._builder.views
        if self.variant_index == 0:
            view = cls(name)
            views.append(view)
            return view
        if k >= len(views) or not isinstance(views[k], cls):
            raise RuntimeError(f"Variant {self.variant_index} declared a {cls.__name__} as its declaration {k}, but the first variant declared "
                               f"{type(views[k]).__name__ if k < len(views) else 'nothing'} there. Every variant must add the same things in the same order.")
        return views[k]

    def add_plant_from_library(self, plant_model: str, age: float, seed: Optional[int] = None, position: vec3 = None, physics=None, plant_physics: Optional[USDExportParameters] = None,
                               leaves: bool = False, name: str = "plant", ground_clipping: Optional[float] = None, after_growth=None) -> PlantView:
        """
        Grow a plant from the plant architecture library and simulate it.

        Args:
            plant_model: Plant model, such as "tomato" or "apple_fruitingwall"
            age: Age in days
            seed: Random seed of the plant's growth (defaults to the Context's)
            position: Base of the plant
            physics: PlantPhysicsParameters, or a function from the plant's PlantPhysicsArticulation to them (for choosing flexible or detachable links)
            plant_physics: Physical properties of wood and organs
            leaves: Keep the leaves (they only change what a camera sees, and are slower)
            ground_clipping: Height of a ground plane through which the plant may not grow: shoots that reach below it are pruned as it grows
                (PlantArchitecture.enableGroundClipping()). None grows the plant without one.
            after_growth: A function of (PlantArchitecture, plant ID) called once the plant is grown, before it is simulated, such as to
                prune it
        """
        position = position if position is not None else vec3(0, 0, 0)
        if not isinstance(position, vec3):
            raise ValueError(f"Position must be a vec3, got {type(position).__name__}")
        if physics is not None and not callable(physics) and not isinstance(physics, PlantPhysicsParameters):
            raise ValueError(f"Physics must be a PlantPhysicsParameters or a function returning one, got {type(physics).__name__}")
        if plant_physics is not None and not isinstance(plant_physics, USDExportParameters):
            raise ValueError(f"Plant_physics must be a USDExportParameters, got {type(plant_physics).__name__}")
        if ground_clipping is not None and not isinstance(ground_clipping, (int, float)):
            raise ValueError(f"Ground_clipping must be a height in meters or None, got {type(ground_clipping).__name__}")
        if after_growth is not None and not callable(after_growth):
            raise ValueError(f"After_growth must be a function of (PlantArchitecture, plant ID) or None, got {type(after_growth).__name__}")
        view = self._declare(PlantView, name)
        view._add(self, plant_model, age, seed, position, physics if physics is not None else PlantPhysicsParameters(),
                  plant_physics if plant_physics is not None else USDExportParameters(), leaves, None if ground_clipping is None else float(ground_clipping), after_growth)
        return view

    def add_robot(self, model_file: str, name: str = "robot", base: vec3 = None, yaw_degrees: float = 0.0, servos: Sequence = (), tool=None, home_pose: Optional[Sequence[float]] = None) -> RobotView:
        """
        Load a robot model (a URDF or MJCF file, or a model shipped with the robotics plug-in such as 'harvest_arm.urdf').

        Args:
            servos: (joint, stiffness, damping, force limit, armature) for each driven joint
            tool: (body, point, axis) of the tool, in the body's frame
            home_pose: Joint positions every episode starts from (before RobotTask.reset())
        """
        base = base if base is not None else vec3(0, 0, 0)
        if not isinstance(base, vec3):
            raise ValueError(f"Base must be a vec3, got {type(base).__name__}")
        view = self._declare(RobotView, name)
        view._add(self, model_file, base, yaw_degrees, servos, tool, home_pose)
        return view

    def add_kinematic_box(self, center: vec3, size: vec3, color: RGBcolor = None) -> int:
        return self.engine.addKinematicBox(center, size, color)
