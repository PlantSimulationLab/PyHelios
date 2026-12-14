"""
A demo movie of the two-arm gantry harvester picking apples, drawn with the Visualizer.

    python docs/examples/two_arm_harvest_demo.py --controller runs/two_arm/best --output two_arm_demo.mp4
    python docs/examples/two_arm_harvest_demo.py --controller scripted --output two_arm_scripted.mp4

The controller is "scripted" or a policy saved by two_arm_harvest.py train (its path without .zip). The harvester gets geometry for the
picture, which changes nothing simulated (the bin it delivers fruit into is always simulated). The tree's leaves are drawn (grown again from
the same seed) but not simulated, as in training; --no-leaves leaves them out of the picture.
"""

import argparse
import json
import pickle
import tempfile
import time
from pathlib import Path

from pyhelios import RobotCameraParameters
from pyhelios.types import vec3, RGBcolor
from pyhelios import robotlearning as rl
from pyhelios.robotlearning.tasks.two_arm_harvest import scripted_actions


def load_policy(path):
    from stable_baselines3 import PPO
    model = PPO.load(str(path) + ".zip", device="cpu")
    with open(str(path) + "_normalization.pkl", "rb") as f:
        normalization = pickle.load(f)
    normalization.training = False
    return lambda observations: model.predict(normalization.normalize_obs(observations), deterministic=True)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--controller", default="scripted")
    parser.add_argument("--tree", type=int, default=101, help="tree seed (101-104 were held out of training)")
    parser.add_argument("--seconds", type=float, default=30.0)
    parser.add_argument("--seed", type=int, default=2000)
    parser.add_argument("--output", default="two_arm_demo.mp4")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--leaves", action=argparse.BooleanOptionalAction, default=True, help="draw the tree's leaves (not simulated)")
    args = parser.parse_args()

    start = time.time()
    env = rl.make_vec_env("two_arm_apple_harvest", variants=[args.tree], copies_per_variant=1, threads=args.threads, seed=args.seed,
                          config={"episode_seconds": args.seconds, "show": True, "show_leaves": args.leaves})
    print(f"built tree {args.tree} in {time.time() - start:.0f} s", flush=True)
    controller = scripted_actions if args.controller == "scripted" else load_policy(args.controller)

    recording = Path(tempfile.mkdtemp()) / "run.npz"
    meta = rl.record(env, controller, str(recording), env.max_steps)
    for episode in meta["episodes"]:
        print(f"episode ended at step {episode['step'] + 1} ({episode['outcome']}): {episode['picks']} fruit delivered to the bin "
              f"({episode['picks_left']} left, {episode['picks_right']} right) of {episode['candidates']} in reach; {episode['detached']} taken off "
              f"the tree, {episode['dropped']} dropped, {episode['knocked_off']} knocked off, {episode['slips']} slips", flush=True)

    camera = RobotCameraParameters(field_of_view=45, antialiasing_samples=4, shadows=True, background=RGBcolor(0.62, 0.76, 0.95), light_direction=vec3(-0.4, -0.6, 0.8))
    start = time.time()
    frames = rl.render_movie(env, str(recording), args.output, copy=0, eye=vec3(-2.6, -4.6, 2.4), look_at=vec3(-0.55, 0.0, 1.4),
                             width=args.width, height=args.height, fps=int(round(env.task.control_hz)), camera_parameters=camera)
    print(f"wrote {frames} frames to {args.output} in {time.time() - start:.0f} s", flush=True)
    env.close()


if __name__ == "__main__":
    main()
