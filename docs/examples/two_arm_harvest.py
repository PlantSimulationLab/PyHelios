"""
Train, evaluate and export a policy for the two-arm gantry harvester (pyhelios.robotlearning.tasks.two_arm_harvest).

Two suction arms on a gantry pick as many apples as they can from a fruiting wall in 30 s. Each mature apple tree takes about a minute
and 0.7 GB to build.

    # The scripted controller on held-out trees
    python docs/examples/two_arm_harvest.py evaluate --trees 101-104 --controller scripted

    # Train (resumable: run again with the same --output to continue from its last checkpoint)
    python docs/examples/two_arm_harvest.py train --steps 3000000 --threads 16 --output runs/two_arm

    # A trained policy on held-out trees
    python docs/examples/two_arm_harvest.py evaluate --trees 101-104 --controller runs/two_arm/final

Two ways to train: --mode imitate (the default) imitates the scripted controller (behaviour cloning, then DAgger) and fine-tunes the
result with PPO; --steps 0 stops after the imitation, as a baseline. --mode residual instead trains a correction that is added to the
scripted controller's action (scaled by --residual-scale), starting from no correction, so that PPO refines the scripted controller
rather than relearning it. Its ONNX export is the correction alone, to be added to scripted_actions().

Three disjoint sets of trees are used: training trees, validation trees (on which the best policy so far is chosen) and test trees
(used only for the final report, which compares each policy with the scripted controller on the same trees and episodes). Each set
is screened first (two_arm_harvest.screen_tree), so that seeds with no fruit in reach are skipped before the minutes of building.

--task three_level trains the three-level harvester instead (pyhelios.robotlearning.tasks.three_level_harvest), which picks from a row
of three trees while it drives down it: its variants are row numbers (row r holds tree seeds 3r to 3r + 2), screened with
three_level_harvest.screen_row(), and its scripted controller is three_level_harvest.scripted_actions(), with the CP-SAT scheduler
giving each arm its fruit.

    python docs/examples/two_arm_harvest.py train --task three_level --mode residual --train-trees 1-40 --train-count 8 --copies 2 \
        --validation-trees 201-230 --validation-count 4 --test-trees 101-150 --test-count 12 --output runs/three_level

Needs the robotics plug-in (build_scripts/build_helios) and pip install pyhelios3d[rl].
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

import importlib

from pyhelios import robotlearning as rl
from pyhelios.robotlearning.tasks.two_arm_harvest import scripted_actions  # registers "two_arm_apple_harvest"

#: The tasks this script trains: registered name, module, and the module's screening function
TASKS = {"two_arm": ("two_arm_apple_harvest", "pyhelios.robotlearning.tasks.two_arm_harvest", "screen_tree"),
         "three_level": ("three_level_apple_harvest", "pyhelios.robotlearning.tasks.three_level_harvest", "screen_row")}
TASK_NAME = "two_arm_apple_harvest"
SCREEN = None


def select_task(name):
    """Point the script at a task: its registered name, its scripted controller and its screening function"""
    global TASK_NAME, scripted_actions, SCREEN
    TASK_NAME, module_name, screen_name = TASKS[name]
    module = importlib.import_module(module_name)
    scripted_actions = module.scripted_actions
    SCREEN = getattr(module, screen_name)


def parse_seeds(text):
    seeds = []
    for part in text.split(","):
        low, _, high = part.partition("-")
        seeds.extend(range(int(low), int(high or low) + 1))
    return seeds


def make_env(seeds, copies, threads, seed):
    return rl.make_vec_env(TASK_NAME, variants=seeds, copies_per_variant=copies, threads=threads, seed=seed)


def screen_seeds(seeds, count, processes, label):
    """
    The first count seeds whose trees the task can use, screened in batches of parallel processes until enough are found. Each process
    grows its tree on one thread: with Helios's OpenMP using every core in every process, the processes slow each other down many times over.
    """
    import multiprocessing
    import os
    from concurrent.futures import ProcessPoolExecutor
    usable = []
    threads_before = os.environ.get("OMP_NUM_THREADS")
    os.environ["OMP_NUM_THREADS"] = "1"  # read by each spawned process as it loads Helios
    try:
        with ProcessPoolExecutor(max_workers=processes, mp_context=multiprocessing.get_context("spawn")) as pool:
            for start in range(0, len(seeds), processes):
                for report in pool.map(SCREEN, seeds[start:start + processes]):
                    variant = report["seed"] if "seed" in report else report["row"]
                    if report["usable"]:
                        usable.append(variant)
                    else:
                        # A tree's report lists links and candidate fruit per arm; a row's counts them per tree
                        if "row" in report:
                            below_count, found = sum(report["links_below_ground"]), sum(report["candidates"])
                        else:
                            below_count, found = len(report["links_below_ground"]), sum(len(c) for c in report["candidates"].values())
                        reason = ("no fruit in reach" if not found else f"{below_count} links start below the ground" if below_count
                                  else f"{len(report.get('links_in_bin', []))} links start inside the bin")
                        print(f"{label} {'row' if 'row' in report else 'tree'} {variant} skipped: {reason}", flush=True)
                if len(usable) >= count:
                    break
    finally:
        if threads_before is None:
            del os.environ["OMP_NUM_THREADS"]
        else:
            os.environ["OMP_NUM_THREADS"] = threads_before
    if len(usable) < count:
        raise RuntimeError(f"Only {len(usable)} of the {label} seeds {seeds[0]}-{seeds[-1]} are usable, {count} are needed; give a wider range")
    return usable[:count]


def one_episode_each(env, controller, seed):
    """Run every copy for one episode from the draws a seed gives, so that controllers can be compared on the same episodes: infos by copy"""
    env.seed(seed)
    observations = env.reset()
    infos_by_copy = [None] * env.num_envs
    while any(info is None for info in infos_by_copy):
        observations, _, dones, infos = env.step(controller(observations))
        for i in np.flatnonzero(dones):
            if infos_by_copy[i] is None:
                infos_by_copy[i] = infos[i]
    return infos_by_copy


def paired_report(env, controllers, seeds):
    """Each controller on the same episodes (every copy, once per seed), and each one's difference from the first, with a 95% interval"""
    infos = {name: [info for seed in seeds for info in one_episode_each(env, controller, seed)] for name, controller in controllers.items()}
    report = {name: summarize([(None, info) for info in values]) for name, values in infos.items()}
    reference = next(iter(controllers))
    base = np.array([info["picks"] for info in infos[reference]], float)
    for name, values in infos.items():
        if name == reference:
            continue
        difference = np.array([info["picks"] for info in values], float) - base
        half_width = 1.96 * difference.std(ddof=1) / np.sqrt(difference.size) if difference.size > 1 else float("nan")
        report[name][f"picks_minus_{reference}"] = {"mean": float(difference.mean()), "ci95": [float(difference.mean() - half_width), float(difference.mean() + half_width)],
                                                     "episodes": int(difference.size)}
    return report


def summarize(records):
    """Mean fruit delivered (picks), dropped, knocked off and slipped per episode, the share of fruit in reach delivered, and the share of episodes ended by a collision"""
    infos = [info for _, info in records]
    picks = np.array([i["picks"] for i in infos], float)
    return {"episodes": len(infos), "picks_per_episode": float(picks.mean()), "share_of_reachable_picked": float(np.mean(picks / np.maximum([i["candidates"] for i in infos], 1))),
            "dropped_per_episode": float(np.mean([i["dropped"] for i in infos])),
            "knocked_off_per_episode": float(np.mean([i["knocked_off"] for i in infos])), "slips_per_episode": float(np.mean([i["slips"] for i in infos])),
            "collision_rate": float(np.mean([i["outcome"] == "collision" for i in infos]))}


def evaluate_controller(env, controller, episodes):
    records = []
    rl.evaluate(env, controller, episodes, records)
    return summarize(records)


def residual_env(venv, scale):
    """The training simulations with each action taken as a correction to the scripted controller's action for the same observation"""
    from stable_baselines3.common.vec_env import VecEnvWrapper

    class ResidualVecEnv(VecEnvWrapper):
        def __init__(self):
            super().__init__(venv)
            self.observations = None

        def reset(self):
            self.observations = self.venv.reset()
            return self.observations

        def step_async(self, actions):
            self.venv.step_async(np.clip(scripted_actions(self.observations) + scale * np.asarray(actions, np.float32), -1.0, 1.0))

        def step_wait(self):
            observations, rewards, dones, infos = self.venv.step_wait()
            self.observations = observations  # after a copy's episode ends, the first observation of its next one
            return observations, rewards, dones, infos

    return ResidualVecEnv()


def controller_of(model, normalization, residual_scale=None):
    """A trained policy as a function of raw observations; a residual policy is added to the scripted controller"""
    if residual_scale is None:
        return lambda observations: model.predict(normalization.normalize_obs(observations), deterministic=True)[0]
    return lambda observations: np.clip(scripted_actions(observations) + residual_scale * model.predict(normalization.normalize_obs(observations), deterministic=True)[0], -1.0, 1.0)


def load_policy(path):
    """A trained policy saved by train, as a function of raw observations"""
    from stable_baselines3 import PPO
    import pickle
    model = PPO.load(str(path) + ".zip", device="cpu")
    with open(str(path) + "_normalization.pkl", "rb") as f:
        normalization = pickle.load(f)
    normalization.training = False
    return model, normalization, (lambda observations: model.predict(normalization.normalize_obs(observations), deterministic=True)[0])


def collect(env, steps, act_with=None):
    """Observations of the training simulations and the scripted controller's actions for them. The simulations follow the scripted
    controller, or act_with (a function of raw observations), as in DAgger, where the expert labels the states the policy visits."""
    training_env = env.venv
    observations, labels = [], []
    observation = training_env.reset()
    for _ in range(max(1, steps // training_env.num_envs)):
        label = scripted_actions(observation)
        observations.append(observation.copy())
        labels.append(label)
        observation, _, _, _ = training_env.step(label if act_with is None else act_with(observation))
    return np.concatenate(observations), np.concatenate(labels)


def fit_policy(model, env, observations, labels, epochs=30, batch_size=4096):
    """Train the policy's mean action to match the labels (behaviour cloning), on observations normalized as the environment does"""
    import torch
    inputs = torch.as_tensor(env.normalize_obs(observations), dtype=torch.float32)
    targets = torch.as_tensor(labels, dtype=torch.float32)
    policy = model.policy
    optimizer = torch.optim.Adam(list(policy.mlp_extractor.policy_net.parameters()) + list(policy.action_net.parameters()), lr=1e-3)
    generator = torch.Generator().manual_seed(0)
    for epoch in range(epochs):
        order = torch.randperm(len(inputs), generator=generator)
        total = 0.0
        for start in range(0, len(inputs), batch_size):
            batch = order[start:start + batch_size]
            mean = policy.action_net(policy.mlp_extractor.forward_actor(policy.extract_features(inputs[batch])))
            loss = torch.nn.functional.mse_loss(mean, targets[batch])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item() * len(batch)
        if epoch % 10 == 9 or epoch == epochs - 1:
            print(f"imitating the scripted controller on {len(inputs)} states: epoch {epoch + 1}, mean squared action error {total / len(inputs):.4f}", flush=True)


# Weight of the observation statistics set by imitation: so large that later batches barely move them, which freezes the normalization the
# imitated policy was trained with (keeping VecNormalize, and so its saved files, standard). Rewards are still normalized as they come.
FROZEN_COUNT = 1e12


def set_normalization(env, observations):
    env.obs_rms.mean = observations.mean(axis=0).astype(np.float64)
    env.obs_rms.var = observations.var(axis=0).astype(np.float64)
    env.obs_rms.count = FROZEN_COUNT


def policy_parameters(model):
    """The parameters of the policy's actions, as opposed to its value estimate"""
    policy = model.policy
    return list(policy.mlp_extractor.policy_net.parameters()) + list(policy.action_net.parameters()) + [policy.log_std]


def action_std(model) -> float:
    return float(np.exp(model.policy.log_std.detach().cpu().numpy()).mean())


def train(args):
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import VecNormalize

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    mode_path = output / "mode.json"
    mode = {"mode": args.mode, "residual_scale": args.residual_scale if args.mode == "residual" else None}
    if mode_path.exists() and json.loads(mode_path.read_text()) != mode:
        raise ValueError(f"{output} holds a run trained with {mode_path.read_text()}; use another --output for {mode}")
    mode_path.write_text(json.dumps(mode))
    residual_scale = mode["residual_scale"]
    checkpoint = output / "checkpoint"
    log_path = output / "progress.jsonl"
    torch.set_num_threads(2)

    start = time.time()
    training_trees = screen_seeds(parse_seeds(args.train_trees), args.train_count, args.threads, "training")
    validation_trees = screen_seeds(parse_seeds(args.validation_trees), args.validation_count, args.threads, "validation")
    test_trees = screen_seeds(parse_seeds(args.test_trees), args.test_count, args.threads, "test")
    if set(training_trees) & set(validation_trees) or set(training_trees) & set(test_trees) or set(validation_trees) & set(test_trees):
        raise ValueError("The training, validation and test trees must be different")
    (output / "trees.json").write_text(json.dumps({"training": training_trees, "validation": validation_trees, "test": test_trees}))
    print(f"screened trees in {time.time() - start:.0f} s: training {training_trees}, validation {validation_trees}, test {test_trees}", flush=True)
    start = time.time()
    training_env = make_env(training_trees, args.copies, args.threads, args.seed)
    validation_env = make_env(validation_trees, 1, args.threads, args.seed + 1000)
    print(f"built {training_env.num_envs} training and {validation_env.num_envs} validation simulations in {time.time() - start:.0f} s", flush=True)
    validation_seed = args.seed + 500

    def validate(controller):
        """A controller on the validation trees, on the same episodes every time it is called (one per tree and validation seed)"""
        return summarize([(None, info) for k in range(args.validation_seeds) for info in one_episode_each(validation_env, controller, validation_seed + k)])

    best = output / "best"
    best_score_path = output / "best_score.json"
    best_score = json.loads(best_score_path.read_text())["picks_per_episode"] if best_score_path.exists() else -1.0

    def keep_if_best(model, normalization, result, stage):
        """Save the policy if it picks the most fruit on the validation trees so far"""
        nonlocal best_score
        if result["picks_per_episode"] > best_score:
            best_score = result["picks_per_episode"]
            model.save(str(best))
            normalization.save(str(best) + "_normalization.pkl")
            best_score_path.write_text(json.dumps({"stage": stage, **result}))
            print(f"best so far: {stage}, {best_score} picks per episode", flush=True)

    acting_env = residual_env(training_env, residual_scale) if residual_scale is not None else training_env
    resume = (output / "checkpoint.zip").exists()
    if resume:
        env = VecNormalize.load(str(checkpoint) + "_normalization.pkl", acting_env)
        env.training = True
        model = PPO.load(str(checkpoint) + ".zip", env=env, device="cpu")
        print(f"resuming from {checkpoint} at {model.num_timesteps} steps", flush=True)
    else:
        env = VecNormalize(acting_env, norm_obs=True, norm_reward=True, gamma=0.99)
        model = PPO("MlpPolicy", env, n_steps=256, batch_size=2048, n_epochs=args.n_epochs, learning_rate=args.learning_rate, target_kl=args.target_kl, gamma=0.99,
                    gae_lambda=0.95, clip_range=0.2, ent_coef=0.001, policy_kwargs=dict(net_arch=[256, 256]), seed=args.seed, device="cpu", verbose=0)
        if residual_scale is not None:
            # No correction to begin with: the policy starts as the scripted controller, exploring around it
            with torch.no_grad():
                model.policy.action_net.weight.zero_()
                model.policy.action_net.bias.zero_()
                model.policy.log_std.fill_(args.initial_log_std)
        def log(controller, result, steps=0):
            print(f"{controller} on validation trees: {result}", flush=True)
            with open(log_path, "a") as f:
                f.write(json.dumps({"steps": steps, "controller": controller, **result}) + "\n")

        baseline = validate(scripted_actions)
        log("scripted", baseline)
        if args.imitate and residual_scale is None:
            observations, labels = collect(env, args.imitate)
            set_normalization(env, observations)
            fit_policy(model, env, observations, labels)
            deterministic = lambda o: model.predict(env.normalize_obs(o), deterministic=True)[0]
            result = validate(deterministic)
            log("imitation", result)
            keep_if_best(model, env, result, "imitation")
            # DAgger: while the imitation picks much less than the scripted controller, label the states it visits and imitate again on everything
            for iteration in range(args.dagger_iterations):
                if result["picks_per_episode"] >= args.dagger_target * baseline["picks_per_episode"]:
                    break
                visited, visited_labels = collect(env, args.dagger_steps, act_with=deterministic)
                observations, labels = np.concatenate([observations, visited]), np.concatenate([labels, visited_labels])
                fit_policy(model, env, observations, labels)
                result = validate(deterministic)
                log(f"dagger {iteration + 1}", result)
                keep_if_best(model, env, result, f"dagger {iteration + 1}")
            # The imitation as it stands before PPO, for the final report
            model.save(str(output / "imitation"))
            env.save(str(output / "imitation") + "_normalization.pkl")
            with torch.no_grad():
                model.policy.log_std.fill_(args.initial_log_std)
        if args.value_warmup:
            # Only the value estimate learns at first, so that advantages from an untrained value estimate do not undo the imitation
            for parameter in policy_parameters(model):
                parameter.requires_grad_(False)
            print(f"training the value estimate alone for {args.value_warmup} steps", flush=True)
            model.learn(args.value_warmup, callback=None, reset_num_timesteps=True)
            for parameter in policy_parameters(model):
                parameter.requires_grad_(True)
            result = validate(controller_of(model, env, residual_scale))
            log("after value warm-up", result, int(model.num_timesteps))
            keep_if_best(model, env, result, "after value warm-up")
            resume = True  # the main training continues the step count

    class Progress(BaseCallback):
        """Validates and checkpoints every --eval-every steps, logging with it how PPO's updates went since the last report"""
        UPDATE_STATISTICS = ("approx_kl", "clip_fraction", "explained_variance", "value_loss", "policy_gradient_loss", "entropy_loss")

        def __init__(self):
            super().__init__()
            self.next_report = (model.num_timesteps // args.eval_every + 1) * args.eval_every
            self.start = time.time()
            self.start_steps = model.num_timesteps
            self.updates = []

        def _on_rollout_start(self):
            # PPO's statistics for the update it has just made are still in its logger until it dumps them after this rollout
            values = self.model.logger.name_to_value
            if "train/approx_kl" in values:
                self.updates.append({name: float(values["train/" + name]) for name in self.UPDATE_STATISTICS})
                self.updates[-1]["correction"] = self.mean_correction()

        def mean_correction(self):
            """The mean size of the policy's deterministic action (the correction, in residual mode) over the last rollout's states"""
            observations = self.model.rollout_buffer.observations.reshape(-1, self.model.rollout_buffer.observations.shape[-1])
            with torch.no_grad():
                actions = self.model.policy._predict(torch.as_tensor(observations[::8]), deterministic=True)
            return float(actions.abs().mean())

        def statistics(self):
            """Update statistics averaged since the last report, and the training episodes' mean return"""
            report = {name: float(np.mean([u[name] for u in self.updates])) for name in self.updates[0]} if self.updates else {}
            report["updates"] = len(self.updates)
            if self.model.ep_info_buffer:
                report["training_return"] = float(np.mean([e["r"] for e in self.model.ep_info_buffer]))
            self.updates = []
            return report

        def _on_step(self):
            if self.num_timesteps >= self.next_report:
                self.next_report += args.eval_every
                normalize = self.model.get_vec_normalize_env()
                updates = self.statistics()
                result = validate(controller_of(self.model, normalize, residual_scale))
                rate = (self.num_timesteps - self.start_steps) / (time.time() - self.start)
                shown = "  ".join(f"{k} {v:.4g}" for k, v in updates.items())
                print(f"steps {self.num_timesteps:9d}  {rate:5.0f} steps/s  action std {action_std(self.model):.3f}  updates: {shown}", flush=True)
                print(f"    validation {result}", flush=True)
                with open(log_path, "a") as f:
                    f.write(json.dumps({"steps": int(self.num_timesteps), "controller": "policy", "action_std": action_std(self.model), "time": time.time(),
                                        "updates": updates, **result}) + "\n")
                self.model.save(str(checkpoint))
                normalize.save(str(checkpoint) + "_normalization.pkl")
                keep_if_best(self.model, normalize, result, f"PPO at {self.num_timesteps} steps")
            return True

    remaining = max(0, args.steps - model.num_timesteps)
    model.learn(remaining, callback=Progress(), reset_num_timesteps=not resume)
    final = output / "final"
    model.save(str(final))
    env.save(str(final) + "_normalization.pkl")
    rl.export_policy(model, str(final) + ".onnx", training_env.observation_layout, normalization=env)
    controllers = {"scripted": scripted_actions, "last": controller_of(model, env, residual_scale)}
    if (output / "imitation.zip").exists():
        imitation_model, imitation_normalization, _ = load_policy(output / "imitation")
        controllers["imitation"] = controller_of(imitation_model, imitation_normalization)
    if (output / "best.zip").exists():
        best_model, best_normalization, _ = load_policy(best)
        rl.export_policy(best_model, str(best) + ".onnx", training_env.observation_layout, normalization=best_normalization)
        controllers["best"] = controller_of(best_model, best_normalization, residual_scale)
    training_env.close()
    validation_env.close()
    # The test trees are used only here: every controller on the same trees and episodes
    test_env = make_env(test_trees, 1, args.threads, args.seed + 2000)
    report = paired_report(test_env, controllers, [args.seed + 3000 + k for k in range(args.final_episodes)])
    if "best" in report:
        report["best"]["stage"] = json.loads(best_score_path.read_text())["stage"]
    report["trees"] = {"training": training_trees, "validation": validation_trees, "test": test_trees}
    (output / "final_report.json").write_text(json.dumps(report, indent=1))
    print(f"final, {args.final_episodes} episodes on each of {len(test_trees)} test trees: {json.dumps(report)}", flush=True)
    test_env.close()


def evaluate(args):
    env = make_env(parse_seeds(args.trees), args.copies, args.threads, args.seed)
    if args.controller == "scripted":
        controller = scripted_actions
    elif args.controller == "random":
        rng = np.random.default_rng(0)
        controller = lambda o: rng.uniform(-1, 1, (o.shape[0], env.action_space.shape[0])).astype(np.float32)
    else:
        _, _, controller = load_policy(args.controller)
    print(json.dumps(evaluate_controller(env, controller, args.episodes), indent=1))
    env.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("train")
    p.add_argument("--task", choices=list(TASKS), default="two_arm", help="the harvester to train")
    p.add_argument("--train-trees", default="1-40", help="seeds to screen for training trees")
    p.add_argument("--train-count", type=int, default=16, help="training trees to use: the first usable seeds")
    p.add_argument("--validation-trees", default="201-220", help="seeds to screen for the trees the best policy is chosen on")
    p.add_argument("--validation-count", type=int, default=6)
    p.add_argument("--validation-seeds", type=int, default=1, help="episodes on each validation tree each time a policy is validated")
    p.add_argument("--test-trees", default="101-160", help="seeds to screen for the trees of the final report")
    p.add_argument("--test-count", type=int, default=20)
    p.add_argument("--copies", type=int, default=1, help="copies of each training tree")
    p.add_argument("--mode", choices=["imitate", "residual"], default="imitate",
                   help="imitate the scripted controller and fine-tune with PPO, or train a residual correction to it with PPO")
    p.add_argument("--residual-scale", type=float, default=0.3, help="with --mode residual, the largest correction, as a share of each action's range")
    p.add_argument("--threads", type=int, default=16)
    p.add_argument("--steps", type=int, default=3_000_000)
    p.add_argument("--imitate", type=int, default=1_000_000, help="transitions of the scripted controller to imitate before training (0: none)")
    p.add_argument("--dagger-iterations", type=int, default=6, help="most rounds of DAgger after the imitation")
    p.add_argument("--dagger-steps", type=int, default=300_000, help="states the imitated policy visits in each round of DAgger")
    p.add_argument("--dagger-target", type=float, default=1.0, help="stop DAgger once the imitation picks this share of what the scripted controller picks")
    p.add_argument("--learning-rate", type=float, default=3e-5, help="PPO learning rate (small, so that PPO refines the imitated policy rather than overriding it)")
    p.add_argument("--target-kl", type=float, default=0.02, help="stop each PPO update early once the policy has moved this far (KL divergence) from the previous one")
    p.add_argument("--n-epochs", type=int, default=4, help="PPO epochs per update")
    p.add_argument("--value-warmup", type=int, default=200_000, help="steps of training at the start in which only the value estimate learns")
    p.add_argument("--initial-log-std", type=float, default=-1.6, help="log standard deviation of the actions after imitation")
    p.add_argument("--eval-every", type=int, default=100_000)
    p.add_argument("--final-episodes", type=int, default=3, help="episodes of each controller on each test tree in the final report")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--output", default="runs/two_arm")
    p = sub.add_parser("evaluate")
    p.add_argument("--task", choices=list(TASKS), default="two_arm")
    p.add_argument("--trees", default="101-104")
    p.add_argument("--controller", default="scripted", help="scripted, random, or the path of a policy saved by train (without .zip)")
    p.add_argument("--copies", type=int, default=1)
    p.add_argument("--episodes", type=int, default=3)
    p.add_argument("--threads", type=int, default=8)
    p.add_argument("--seed", type=int, default=2000)
    args = parser.parse_args()
    select_task(args.task)
    (train if args.command == "train" else evaluate)(args)


if __name__ == "__main__":
    main()
