"""
Exporting trained policies to ONNX, so that they run from C++ (or any ONNX runtime) without Python.
"""

import json
from typing import Optional, Sequence, Tuple

from ._deps import require


def export_policy(model, path: str, observation_layout: Optional[Sequence[Tuple[str, int]]] = None, normalization=None) -> None:
    """
    Write a Stable-Baselines3 policy's deterministic action as an ONNX model: input "observation" (batch, observation size), output
    "action" (batch, action size), clipped to the action space.

    Args:
        model: A trained Stable-Baselines3 model with a continuous (Box) action space, such as PPO, SAC or TD3
        path: The .onnx file to write
        observation_layout: Each named observation and its size (HeliosVecEnv.observation_layout), saved in the model's metadata so that
            a mismatched observation can be caught when the policy is loaded
        normalization: A VecNormalize whose observation statistics the policy was trained with; they are built into the model
    """
    torch = require("torch", "export_policy()")
    onnx = require("onnx", "export_policy()")
    require("onnxscript", "export_policy()")
    import numpy as np

    # Exported on the CPU in evaluation mode; the policy's device and training mode are restored afterward
    policy = model.policy
    original_device = next(policy.parameters()).device
    original_training = policy.training
    policy.to("cpu").eval()
    try:
        _export(model, policy, path, observation_layout, normalization, torch, onnx, np)
    finally:
        policy.to(original_device)
        policy.train(original_training)


def _export(model, policy, path, observation_layout, normalization, torch, onnx, np) -> None:
    space = model.action_space
    low = torch.as_tensor(np.asarray(space.low, np.float32))
    high = torch.as_tensor(np.asarray(space.high, np.float32))
    mean = var = None
    clip_obs = None
    epsilon = 1e-8
    if normalization is not None and getattr(normalization, "norm_obs", False):
        mean = torch.as_tensor(np.asarray(normalization.obs_rms.mean, np.float32))
        var = torch.as_tensor(np.asarray(normalization.obs_rms.var, np.float32))
        clip_obs = float(normalization.clip_obs)
        epsilon = float(normalization.epsilon)

    from stable_baselines3.common.policies import ActorCriticPolicy, BaseModel

    # The deterministic action, computed without building a probability distribution (which the ONNX exporter cannot trace).
    # SAC's actor also has the mu layer that TD3's has, so it must be recognized first.
    if isinstance(policy, ActorCriticPolicy):
        def deterministic_action(observation):
            features = BaseModel.extract_features(policy, observation, policy.pi_features_extractor)
            mean_actions = policy.action_net(policy.mlp_extractor.forward_actor(features))
            # With squash_output (gSDE), the distribution's mode is the squashed mean
            return torch.tanh(mean_actions) if policy.squash_output else mean_actions
    elif hasattr(policy, "actor") and hasattr(policy.actor, "get_action_dist_params"):
        def deterministic_action(observation):
            # SAC: the squashed mean
            mean_actions, _, _ = policy.actor.get_action_dist_params(observation)
            return torch.tanh(mean_actions)
    elif hasattr(policy, "actor") and hasattr(policy.actor, "mu"):
        def deterministic_action(observation):
            # TD3 and DDPG: the actor's output, squashed to [-1, 1]
            return policy.actor(observation)
    else:
        raise NotImplementedError(f"export_policy() supports actor-critic (PPO, A2C), TD3, DDPG and SAC policies, not {type(policy).__name__}")
    squashed = bool(getattr(policy, "squash_output", False)) or not isinstance(policy, ActorCriticPolicy)

    class DeterministicPolicy(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.policy = policy

        def forward(self, observation):
            if mean is not None:
                observation = torch.clamp((observation - mean) / torch.sqrt(var + epsilon), -clip_obs, clip_obs)
            action = deterministic_action(observation)
            if squashed:
                action = low + 0.5 * (action + 1.0) * (high - low)
            return torch.clamp(action, low, high)

    size = int(np.prod(model.observation_space.shape))
    example = torch.zeros((1, size), dtype=torch.float32)
    with torch.no_grad():
        # One self-contained file (weights inside it), with any batch size
        torch.onnx.export(DeterministicPolicy().eval(), (example,), str(path), input_names=["observation"], output_names=["action"],
                          dynamic_shapes={"observation": {0: torch.export.Dim("batch")}}, external_data=False)
    exported = onnx.load(str(path))
    entries = {"producer": "pyhelios.robotlearning", "observation_size": str(size), "action_size": str(int(np.prod(space.shape)))}
    if observation_layout is not None:
        entries["observation_layout"] = json.dumps([[name, int(n)] for name, n in observation_layout])
    for key, value in entries.items():
        prop = exported.metadata_props.add()
        prop.key = key
        prop.value = value
    onnx.save(exported, str(path))


def read_policy_metadata(path: str) -> dict:
    """The metadata export_policy() saved in an ONNX model, with the observation layout decoded"""
    onnx = require("onnx", "read_policy_metadata()")
    metadata = {p.key: p.value for p in onnx.load(str(path)).metadata_props}
    if "observation_layout" in metadata:
        metadata["observation_layout"] = [tuple(entry) for entry in json.loads(metadata["observation_layout"])]
    return metadata


def check_observation_layout(path: str, env) -> None:
    """Raise if a policy exported with export_policy() was trained on a different observation layout than env's"""
    saved = read_policy_metadata(path).get("observation_layout")
    if saved is None:
        return
    current = [tuple(entry) for entry in env.observation_layout]
    if saved != current:
        raise ValueError(f"The policy in {path} was trained on observations {saved}, but this environment gives {current}")
