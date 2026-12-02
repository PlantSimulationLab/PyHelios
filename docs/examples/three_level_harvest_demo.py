"""
A demo movie of the three-level harvester driving down a row of fruiting-wall trees and picking, drawn with the Visualizer.

    python docs/examples/three_level_harvest_demo.py --row 33 --speed 0.05 --output three_level_demo.mp4

The scripted controller drives the arms, with the CP-SAT scheduler (or --scheduler greedy) giving each arm its fruit. The harvester gets
geometry for the picture, which changes nothing simulated. The trees' leaves are drawn (grown again from the same seeds and hedged
alike) but not simulated, as in training; --no-leaves leaves them out of the picture.
"""

import argparse
import json
import tempfile
import time
from pathlib import Path

from pyhelios import RobotCameraParameters
from pyhelios.types import vec3
from pyhelios import robotlearning as rl
from pyhelios.robotlearning.tasks.three_level_harvest import scripted_actions


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--row", type=int, default=33, help="row number: its trees are seeds 3 * row to 3 * row + 2")
    parser.add_argument("--speed", type=float, default=0.05, help="platform speed in m/s")
    parser.add_argument("--seconds", type=float, default=30.0)
    parser.add_argument("--scheduler", choices=["cpsat", "greedy"], default="cpsat")
    parser.add_argument("--seed", type=int, default=2000)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--output", default="three_level_demo.mp4")
    parser.add_argument("--from-first-tree", action=argparse.BooleanOptionalAction, default=True,
                        help="start where the row's first fruit comes into reach (otherwise at a random place along the row)")
    parser.add_argument("--leaves", action=argparse.BooleanOptionalAction, default=True, help="draw the trees' leaves (not simulated)")
    args = parser.parse_args()

    start = time.time()
    config = {"episode_seconds": args.seconds, "speed_range": (args.speed, args.speed), "scheduler": args.scheduler, "show": True, "show_leaves": args.leaves,
              "start_at_row_start": args.from_first_tree}
    env = rl.make_vec_env("three_level_apple_harvest", variants=[args.row], copies_per_variant=1, threads=1, seed=args.seed, config=config)
    print(f"built in {time.time() - start:.0f} s", flush=True)
    task = env.task
    with tempfile.TemporaryDirectory() as directory:
        recording = Path(directory) / "recording.npz"
        meta = rl.record(env, scripted_actions, str(recording), env.task.max_steps)
        # A camera in the alley, beside and a little behind the stretch of row the harvester drives along, at about the arms' height,
        # looking across the arms toward the trees
        travel = args.speed * args.seconds
        middle_y = float(task.start_y[0]) + 0.5 * travel
        eye = vec3(task.harvester.plane_x - 2.3, middle_y - 1.6, 1.9)
        look_at = vec3(-0.35, middle_y + 0.2, 1.05)
        frames = rl.render_movie(env, str(recording), args.output, copy=0, eye=eye, look_at=look_at, width=args.width, height=args.height, fps=25,
                                 camera_parameters=RobotCameraParameters(field_of_view=55.0, antialiasing_samples=4, shadows=True))
    print(json.dumps({"frames": frames, "output": args.output, "episodes": meta.get("episodes", None)}), flush=True)
    env.close()


if __name__ == "__main__":
    main()
