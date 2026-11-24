"""
Train, evaluate and export a policy for the two-arm gantry harvester (pyhelios.robotlearning.tasks.two_arm_harvest).

Two suction arms on a gantry pick as many apples as they can from a fruiting wall in 30 s. Each mature apple tree takes about a minute
and 0.7 GB to build.

    # The scripted controller on held-out trees
    python docs/examples/two_arm_harvest.py evaluate --trees 101-104 --controller scripted

    # Train (resumable: run again with the same --output to continue from its last checkpoint)
    python docs/examples/two_arm_harvest.py train --train-trees 1-8 --held-out 101-104 --steps 3000000 --threads 16 --output runs/two_arm

    # A trained policy on held-out trees, and its export to ONNX
    python docs/examples/two_arm_harvest.py evaluate --trees 101-104 --controller runs/two_arm/final

Needs the robotics plug-in (build_scripts/build_helios) and pip install pyhelios3d[rl].
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from pyhelios import robotlearning as rl
from pyhelios.robotlearning.tasks.two_arm_harvest import scripted_actions  # registers "two_arm_apple_harvest"


def parse_seeds(text):
    seeds = []
    for part in text.split(","):
        low, _, high = part.partition("-")
        seeds.extend(range(int(low), int(high or low) + 1))
    return seeds


def make_env(seeds, copies, threads, seed):
    return rl.make_vec_env("two_arm_apple_harvest", variants=seeds, copies_per_variant=copies, threads=threads, seed=seed)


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
    checkpoint = output / "checkpoint"
    log_path = output / "progress.jsonl"
    torch.set_num_threads(2)

    start = time.time()
    training_env = make_env(parse_seeds(args.train_trees), args.copies, args.threads, args.seed)
    held_out_env = make_env(parse_seeds(args.held_out), 1, args.threads, args.seed + 1000)
    print(f"built {training_env.num_envs} training and {held_out_env.num_envs} held-out simulations in {time.time() - start:.0f} s", flush=True)

    best = output / "best"
    best_score_path = output / "best_score.json"
    best_score = json.loads(best_score_path.read_text())["picks_per_episode"] if best_score_path.exists() else -1.0

    def keep_if_best(model, normalization, result, stage):
        """Save the policy if it picks the most fruit on the held-out trees so far"""
        nonlocal best_score
        if result["picks_per_episode"] > best_score:
            best_score = result["picks_per_episode"]
            model.save(str(best))
            normalization.save(str(best) + "_normalization.pkl")
            best_score_path.write_text(json.dumps({"stage": stage, **result}))
            print(f"best so far: {stage}, {best_score} picks per episode", flush=True)

    resume = (output / "checkpoint.zip").exists()
    if resume:
        env = VecNormalize.load(str(checkpoint) + "_normalization.pkl", training_env)
        env.training = True
        model = PPO.load(str(checkpoint) + ".zip", env=env, device="cpu")
        print(f"resuming from {checkpoint} at {model.num_timesteps} steps", flush=True)
    else:
        env = VecNormalize(training_env, norm_obs=True, norm_reward=True, gamma=0.99)
        model = PPO("MlpPolicy", env, n_steps=256, batch_size=2048, n_epochs=args.n_epochs, learning_rate=args.learning_rate, target_kl=args.target_kl, gamma=0.99,
                    gae_lambda=0.95, clip_range=0.2, ent_coef=0.001, policy_kwargs=dict(net_arch=[256, 256]), seed=args.seed, device="cpu", verbose=0)
        def log(controller, result, steps=0):
            print(f"{controller} on held-out trees: {result}", flush=True)
            with open(log_path, "a") as f:
                f.write(json.dumps({"steps": steps, "controller": controller, **result}) + "\n")

        baseline = evaluate_controller(held_out_env, scripted_actions, 1)
        log("scripted", baseline)
        if args.imitate:
            observations, labels = collect(env, args.imitate)
            set_normalization(env, observations)
            fit_policy(model, env, observations, labels)
            deterministic = lambda o: model.predict(env.normalize_obs(o), deterministic=True)[0]
            result = evaluate_controller(held_out_env, deterministic, 1)
            log("imitation", result)
            keep_if_best(model, env, result, "imitation")
            # DAgger: while the imitation picks much less than the scripted controller, label the states it visits and imitate again on everything
            for iteration in range(args.dagger_iterations):
                if result["picks_per_episode"] >= args.dagger_target * baseline["picks_per_episode"]:
                    break
                visited, visited_labels = collect(env, args.dagger_steps, act_with=deterministic)
                observations, labels = np.concatenate([observations, visited]), np.concatenate([labels, visited_labels])
                fit_policy(model, env, observations, labels)
                result = evaluate_controller(held_out_env, deterministic, 1)
                log(f"dagger {iteration + 1}", result)
                keep_if_best(model, env, result, f"dagger {iteration + 1}")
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
            result = evaluate_controller(held_out_env, lambda o: model.predict(env.normalize_obs(o), deterministic=True)[0], 1)
            log("after value warm-up", result, int(model.num_timesteps))
            keep_if_best(model, env, result, "after value warm-up")
            resume = True  # the main training continues the step count

    class Progress(BaseCallback):
        def __init__(self):
            super().__init__()
            self.next_report = (model.num_timesteps // args.eval_every + 1) * args.eval_every
            self.start = time.time()
            self.start_steps = model.num_timesteps

        def _on_step(self):
            if self.num_timesteps >= self.next_report:
                self.next_report += args.eval_every
                normalize = self.model.get_vec_normalize_env()
                result = evaluate_controller(held_out_env, lambda o: self.model.predict(normalize.normalize_obs(o), deterministic=True)[0], 1)
                rate = (self.num_timesteps - self.start_steps) / (time.time() - self.start)
                print(f"steps {self.num_timesteps:9d}  {rate:5.0f} steps/s  action std {action_std(self.model):.3f}  held-out {result}", flush=True)
                with open(log_path, "a") as f:
                    f.write(json.dumps({"steps": int(self.num_timesteps), "controller": "policy", "action_std": action_std(self.model), **result}) + "\n")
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
    report = {"scripted": evaluate_controller(held_out_env, scripted_actions, args.final_episodes),
              "last": evaluate_controller(held_out_env, lambda o: model.predict(env.normalize_obs(o), deterministic=True)[0], args.final_episodes)}
    if (output / "best.zip").exists():
        best_model, best_normalization, best_controller = load_policy(best)
        rl.export_policy(best_model, str(best) + ".onnx", training_env.observation_layout, normalization=best_normalization)
        report["best"] = {"stage": json.loads(best_score_path.read_text())["stage"], **evaluate_controller(held_out_env, best_controller, args.final_episodes)}
    (output / "final_report.json").write_text(json.dumps(report, indent=1))
    print(f"final, {args.final_episodes} episodes per held-out simulation: {report}", flush=True)
    training_env.close()
    held_out_env.close()


def evaluate(args):
    env = make_env(parse_seeds(args.trees), args.copies, args.threads, args.seed)
    if args.controller == "scripted":
        controller = scripted_actions
    elif args.controller == "random":
        rng = np.random.default_rng(0)
        controller = lambda o: rng.uniform(-1, 1, (o.shape[0], 8)).astype(np.float32)
    else:
        _, _, controller = load_policy(args.controller)
    print(json.dumps(evaluate_controller(env, controller, args.episodes), indent=1))
    env.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("train")
    p.add_argument("--train-trees", default="1-8")
    p.add_argument("--held-out", default="101-104")
    p.add_argument("--copies", type=int, default=2, help="copies of each training tree")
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
    p.add_argument("--final-episodes", type=int, default=3)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--output", default="runs/two_arm")
    p = sub.add_parser("evaluate")
    p.add_argument("--trees", default="101-104")
    p.add_argument("--controller", default="scripted", help="scripted, random, or the path of a policy saved by train (without .zip)")
    p.add_argument("--copies", type=int, default=1)
    p.add_argument("--episodes", type=int, default=3)
    p.add_argument("--threads", type=int, default=8)
    p.add_argument("--seed", type=int, default=2000)
    args = parser.parse_args()
    (train if args.command == "train" else evaluate)(args)


if __name__ == "__main__":
    main()
