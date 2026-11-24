"""
Check that PyHelios's fruit harvest task reproduces the Helios C++ sample (samples/robotics_apple_harvest) episode for episode.

Each simulator runs in its own process, so the two native libraries never share one.

    # 1. Quick check: the first reset observations of a few trees, bit for bit
    python tests/manual/compare_harvest_records.py first-reset --sample-build <helios>/samples/robotics_apple_harvest/build --seeds 301

    # 2. Full check: PyHelios's records of the scripted controller against the sample's, written by
    #    isaac/cross_evaluate.py --simulator helios --controller scripted --seeds 301-312 --threads N --output ref.json
    python tests/manual/compare_harvest_records.py evaluate --seeds 301-312 --threads N --output pyhelios.json
    python tests/manual/compare_harvest_records.py compare ref_scripted.json pyhelios.json
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]

RECORD_FIELDS = ["detach_force", "final_stem_load", "final_grip_force", "pull_x", "pull_y", "pull_z", "peak_contact_force", "peak_wood_motion", "peak_tool_speed", "steps_to_grip",
                 "steps"]


def parse_seeds(text):
    seeds = []
    for part in text.split(","):
        if "-" in part:
            low, high = part.split("-")
            seeds.extend(range(int(low), int(high) + 1))
        else:
            seeds.append(int(part))
    return seeds


SAMPLE_FIRST_RESET = """
import sys, numpy as np
sys.path.insert(0, sys.argv[1])
import harvest_env
env = harvest_env.AppleHarvestVecEnv([int(s) for s in sys.argv[3].split(',')], instances_per_tree=int(sys.argv[4]), threads=int(sys.argv[5]), seed=int(sys.argv[6]))
np.save(sys.argv[2], env.reset())
"""

PYHELIOS_FIRST_RESET = """
import sys, numpy as np
from pyhelios import FruitHarvestTask
with FruitHarvestTask([int(s) for s in sys.argv[2].split(',')], copies_per_tree=int(sys.argv[3]), thread_count=int(sys.argv[4]), seed=int(sys.argv[5])) as task:
    np.save(sys.argv[1], task.reset())
"""


def first_reset(args):
    sample_dir = Path(args.sample_build).resolve().parent
    library = Path(args.sample_build).resolve() / "lib" / "libapple_harvest_env.so"
    seeds = ",".join(str(s) for s in parse_seeds(args.seeds))
    with tempfile.TemporaryDirectory() as tmp:
        sample_out, pyhelios_out = os.path.join(tmp, "sample.npy"), os.path.join(tmp, "pyhelios.npy")
        env = dict(os.environ, HARVEST_ENV_LIBRARY=str(library))
        subprocess.run([sys.executable, "-c", SAMPLE_FIRST_RESET, str(sample_dir), sample_out, seeds, str(args.copies), str(args.threads), str(args.seed)], check=True, env=env,
                       cwd=args.sample_build)
        env = dict(os.environ, PYTHONPATH=str(REPO_ROOT))
        subprocess.run([sys.executable, "-c", PYHELIOS_FIRST_RESET, pyhelios_out, seeds, str(args.copies), str(args.threads), str(args.seed)], check=True, env=env, cwd=str(REPO_ROOT))
        sample, pyhelios = np.load(sample_out), np.load(pyhelios_out)
    if sample.shape != pyhelios.shape:
        print(f"DIFFERENT SHAPES: sample {sample.shape}, PyHelios {pyhelios.shape}")
        return 1
    if np.array_equal(sample, pyhelios):
        print(f"IDENTICAL: first reset observations of {sample.shape[0]} copies, bit for bit")
        return 0
    rows, cols = np.nonzero(sample != pyhelios)
    print(f"DIFFERENT: {len(rows)} of {sample.size} values; largest difference {np.max(np.abs(sample - pyhelios)):.3g}")
    for r, c in list(zip(rows, cols))[:10]:
        print(f"  copy {r} observation {c}: sample {sample[r, c]!r} PyHelios {pyhelios[r, c]!r}")
    return 1


def evaluate(args):
    from pyhelios.robotlearning import FruitHarvestVecEnv, evaluate as evaluate_controller, scripted_actions
    seeds = parse_seeds(args.seeds)
    start = time.perf_counter()
    env = FruitHarvestVecEnv(seeds, copies_per_tree=args.copies, threads=args.threads, seed=args.seed)
    build_seconds = time.perf_counter() - start
    records = []
    start = time.perf_counter()
    rates, total = evaluate_controller(env, scripted_actions, args.episodes, records)
    evaluate_seconds = time.perf_counter() - start
    env.close()
    print(f"scripted in PyHelios, trees {args.seeds}: {total} episodes. " + ", ".join(f"{name} {rate:.1%}" for name, rate in rates.items()))
    episodes = []
    for outcome, record in records:
        episode = {"outcome": outcome}
        episode.update({name: getattr(record, name) for name in RECORD_FIELDS})
        episodes.append(episode)
    with open(args.output, "w") as f:
        json.dump({"simulator": "pyhelios", "controller": "scripted", "seeds": seeds, "instances": args.copies, "episodes_per_simulation": args.episodes, "build_seconds": build_seconds,
                   "evaluate_seconds": evaluate_seconds, "episodes": episodes}, f, indent=1)
    return 0


def compare(args):
    a, b = (json.load(open(path)) for path in (args.reference, args.candidate))
    ea, eb = a["episodes"], b["episodes"]
    if len(ea) != len(eb):
        print(f"DIFFERENT: {len(ea)} episodes in the reference, {len(eb)} in the candidate")
        return 1
    mismatched = []
    for i, (x, y) in enumerate(zip(ea, eb)):
        differences = [name for name in ["outcome"] + RECORD_FIELDS if x[name] != y[name] and not (isinstance(x[name], float) and np.float32(x[name]) == np.float32(y[name]))]
        if differences:
            mismatched.append((i, differences))
    if not mismatched:
        successes = sum(1 for e in ea if e["outcome"] == "success")
        print(f"IDENTICAL: all {len(ea)} episodes have the same outcome and record, field for field ({successes} successes)")
        return 0
    print(f"DIFFERENT: {len(mismatched)} of {len(ea)} episodes")
    for i, differences in mismatched[:10]:
        print(f"  episode {i}: " + ", ".join(f"{name} {ea[i][name]!r} vs {eb[i][name]!r}" for name in differences))
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("first-reset")
    p.add_argument("--sample-build", required=True, help="the C++ sample's build directory, holding lib/libapple_harvest_env.so")
    p.add_argument("--seeds", default="301")
    p.add_argument("--copies", type=int, default=2)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--seed", type=int, default=2000)
    p = sub.add_parser("evaluate")
    p.add_argument("--seeds", default="301-312")
    p.add_argument("--copies", type=int, default=2)
    p.add_argument("--episodes", type=int, default=10)
    p.add_argument("--threads", type=int, default=12)
    p.add_argument("--seed", type=int, default=2000)
    p.add_argument("--output", required=True)
    p = sub.add_parser("compare")
    p.add_argument("reference")
    p.add_argument("candidate")
    args = parser.parse_args()
    return {"first-reset": first_reset, "evaluate": evaluate, "compare": compare}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
