"""
A robot learning task written in Python with pyhelios.robotlearning: the harvest arm reaches a tomato fruit and seals its vacuum cup on it.

Each scene variant is a tomato plant grown from its own seed; each has several parallel copies. The task is one RobotTask class:
build_scene() grows the plant and adds the robot and its components, define_actions() gives the tool's velocity and the grip, and
reset(), observe(), outcome() and reward() work on every copy at once.

    python docs/examples/robotlearning_reach_grip.py                     # scripted controller, with timing
    python docs/examples/robotlearning_reach_grip.py --train 20000      # then train PPO, evaluate it and export it to ONNX

Needs the robotics plug-in (build_scripts/build_helios) and pip install pyhelios3d[rl].
"""

import argparse
import time

import numpy as np

from pyhelios import FruitHarvestTask, PlantPhysicsParameters, PlantArticulationLinkType, VacuumCupParameters
from pyhelios.types import vec3
from pyhelios import robotlearning as rl
from pyhelios.robotlearning.components import VacuumCup, ContactByOrgan, ProtectiveStop, NearestOrgan
from pyhelios.robotlearning.actions import ToolVelocityAction, GripAction

# The harvest arm shipped with the robotics plug-in, with the servos and cup of the fruit harvest task
SERVOS = [(s.joint, s.stiffness, s.damping, s.force_limit, s.armature) for s in FruitHarvestTask.getJointServos()]
CUP_FACE = FruitHarvestTask.getCupFace()
ROBOT_BASE = vec3(-1.55, 0, 0)
START_POSE = [0.0, 0.0, 110.0, -150.0, 40.0, 0.0]


@rl.register_task("tomato_reach_grip")
class TomatoReachGrip(rl.RobotTask):
    control_hz = 25.0
    max_steps = 150

    def build_scene(self, scene, variant):
        def physics(articulation):
            # Rigid wood, fruit that can come off, and no leaf collisions: fast, and enough to reach and grip
            fruit = articulation.findLinksInBox(PlantArticulationLinkType.FRUIT, vec3(-5, -5, 0), vec3(5, 5, 3))
            return PlantPhysicsParameters(rigid_internodes=True, rigid_leaves=True, leaf_collisions=False, detachable_links=fruit)

        self.plant = scene.add_plant_from_library("tomato", age=100, seed=variant, physics=physics)
        self.robot = scene.add_robot("harvest_arm.urdf", name="robot", base=ROBOT_BASE, servos=SERVOS, tool=("tool", CUP_FACE, vec3(1, 0, 0)), home_pose=START_POSE)
        self.cup = self.robot.add(VacuumCup("tool", CUP_FACE, vec3(1, 0, 0), VacuumCupParameters()))
        self.contact = self.robot.add(ContactByOrgan("world_base"))
        self.stop = self.robot.add(ProtectiveStop(self.contact, 50.0))
        self.nearest_wood = NearestOrgan(self.plant, "wood")

    def define_actions(self):
        return [ToolVelocityAction(self.robot, max_speed=0.3, max_lead=0.08, locked_joints=["roll"], axis_away_from_pivot=(vec3(ROBOT_BASE.x + 0.15, ROBOT_BASE.y, ROBOT_BASE.z), "drive")),
                GripAction(self.cup)]

    def setup(self, env):
        # Each variant's candidate fruit: the three nearest the robot
        self.candidates = []
        for variant in range(env.variant_count):
            fruit = self.plant.links_of_type(variant, PlantArticulationLinkType.FRUIT, vec3(-5, -5, 0), vec3(5, 5, 3))
            positions = self.plant.articulations[variant].getLinkPositions()
            self.candidates.append(sorted(fruit, key=lambda link: positions[link][0])[:3])
        self.target = np.zeros(env.num_envs, np.uint32)
        self.start = np.tile(np.asarray(START_POSE, np.float32), (env.num_envs, 1))

    def reset(self, ids, rng):
        variants = self.env.copy_variants[ids]
        self.target[ids] = [rng.choice(self.candidates[v]) for v in variants]
        fruit = self.plant.link_position(self.target)
        # Drive the platform along the row to beside the fruit, with the arm in its start pose
        self.start[ids, 0] = fruit[ids, 1] + rng.uniform(-0.2, 0.2, len(ids))
        self.robot.set_joint_positions(ids, self.start[ids])
        self.cup.set_target(ids, self.plant, self.target[ids])
        self.contact.set_target(ids, self.plant, self.target[ids])
        self.plant.set_detach_force(ids, self.target[ids], rng.uniform(14.0, 28.0, len(ids)))

    def observe(self):
        cup = self.cup.point()
        return {
            "to_fruit": self.plant.link_position(self.target) - cup,
            "cup_axis": self.cup.axis(),
            "nearest_wood": self.nearest_wood.offset(cup),
            "gripped": self.cup.gripped(),
            "contact": self.contact.force_magnitude(excluded=["target"]) / 10.0,
        }

    def outcome(self, events):
        detached = self.plant.detached(self.target)
        gripped = self.cup.gripped()
        return rl.Outcomes(success=gripped, knocked_off=detached & ~gripped, slipped=self.cup.seal_broken(), protective_stop=self.stop.stopped())

    def reward(self, observation, outcomes):
        distance = np.linalg.norm(observation["to_fruit"], axis=1)
        return -0.005 - 0.1 * distance - 0.02 * np.minimum(10.0 * observation["contact"], 50.0) + 10.0 * outcomes.is_("success") - 2.0 * outcomes.failed()


def scripted(observations, seat=0.025):
    """Head for where the fruit seats in the cup's mouth, along the cup's axis, with the grip on"""
    to_fruit, axis = observations[:, 0:3], observations[:, 3:6]
    actions = np.zeros((observations.shape[0], 4), np.float32)
    actions[:, :3] = np.clip(8.0 * (to_fruit - seat * axis), -1.0, 1.0)
    actions[:, 3] = 1.0
    return actions


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variants", default="1-4", help="tomato seeds, e.g. 1-4")
    parser.add_argument("--copies", type=int, default=4, help="copies of each variant")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--episodes", type=int, default=3, help="episodes per copy for evaluation")
    parser.add_argument("--train", type=int, default=0, help="PPO training steps (0: scripted controller only)")
    parser.add_argument("--export", default="tomato_reach_grip.onnx")
    args = parser.parse_args()
    low, high = (int(v) for v in args.variants.split("-"))

    start = time.perf_counter()
    env = rl.make_vec_env("tomato_reach_grip", variants=range(low, high + 1), copies_per_variant=args.copies, threads=args.threads, seed=0)
    print(f"Built {env.variant_count} variants x {args.copies} copies in {time.perf_counter() - start:.1f} s; observations {env.observation_layout}")

    rates, total = rl.evaluate(env, scripted, args.episodes)
    print("Scripted controller:\n" + rl.report(rates, total))
    timing = env.timing()
    share = timing["python_per_step"] / (timing["python_per_step"] + timing["native_per_step"])
    print(f"Per control step of all {env.num_envs} copies: {1000 * timing['native_per_step']:.2f} ms native, {1000 * timing['python_per_step']:.2f} ms Python ({share:.0%})")

    if args.train:
        from stable_baselines3 import PPO
        model = PPO("MlpPolicy", rl.sb3(env), n_steps=64, batch_size=256, device="cpu", verbose=1).learn(args.train)
        rates, total = rl.evaluate(env, model, args.episodes)
        print("Trained policy:\n" + rl.report(rates, total))
        rl.export_policy(model, args.export, env.observation_layout)
        print(f"Exported the policy to {args.export}")
    env.close()


if __name__ == "__main__":
    main()
