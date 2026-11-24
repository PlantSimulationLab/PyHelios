"""
Movies of recorded runs, drawn by the Visualizer.
"""

from pathlib import Path
from typing import Optional

import numpy as np

from ._deps import require
from ..wrappers.DataTypes import vec3
from .recording import load_recording


def render_movie(env, recording: str, output: str, copy: int = 0, eye: vec3 = None, look_at: vec3 = None, width: int = 640, height: int = 480, fps: int = 25,
                 camera_parameters=None) -> int:
    """
    Draw one copy of a recording made by record() as a movie (.mp4, .gif) or, for any other output, a directory of PNG frames.

    The scene drawn is the environment's own: a HeliosVecEnv's Context with a RobotCamera, or a FruitHarvestVecEnv's movie camera
    (build the environment with show_arm=True to see the arm). Drawing leaves the copy in the poses shown, so an environment used
    for this should only be used for showing. Call it on the thread that will draw.

    Args:
        env: The environment the recording was made from (or one built the same way)
        recording: The .npz file record() wrote
        output: A .mp4 or .gif file, or a directory for PNG frames
        copy: The copy to draw
        eye, look_at: The camera
        width, height: Image size in pixels
        fps: Frames per second of the movie
        camera_parameters: RobotCameraParameters (field of view, anti-aliasing, shadows) of a task environment's camera

    Returns:
        The number of frames drawn
    """
    imageio = require("imageio", "render_movie()")
    import imageio.v3  # noqa: F401  (the v3 API, for GIFs)
    meta, arrays = load_recording(recording)
    if not 0 <= copy < meta["copies"]:
        raise ValueError(f"copy must be from 0 to {meta['copies'] - 1}, got {copy}")
    eye = eye if eye is not None else vec3(-3.0, 0.0, 1.5)
    look_at = look_at if look_at is not None else vec3(0.0, 0.0, 1.0)
    frames = []
    if meta["kind"] == "fruit_harvest":
        task = env.task
        if task._movie_image_size is None:
            task.enableMovieCamera(width, height)
        elif task._movie_image_size != (height, width):
            enabled_height, enabled_width = task._movie_image_size
            raise ValueError(f"This FruitHarvestVecEnv's movie camera was enabled at {enabled_width} x {enabled_height} pixels and cannot change size; "
                             f"render at that size, or build another environment for {width} x {height}.")
        per_tree = meta["copies_per_tree"]
        tree, within = divmod(copy, per_tree)
        poses = arrays[f"poses_{tree}"][:, within]
        joints = arrays[f"joints_{tree}"][:, within]
        for k in range(poses.shape[0]):
            frames.append(task.renderMovieFrame(copy, poses[k], joints[k], eye, look_at))
    else:
        from ..Robotics import RobotCamera
        variant = meta["copy_variants"][copy]
        instance = meta["copy_instances"][copy]
        rows = [c for c, v in enumerate(meta["copy_variants"]) if v == variant]
        poses = arrays[f"poses_{variant}"][:, rows.index(copy)]
        scene = env.scenes[variant]
        camera = getattr(scene, "_movie_camera", None)
        settings = (width, height, repr(camera_parameters))
        if camera is not None and getattr(scene, "_movie_camera_settings", None) != settings:
            camera.destroy()
            camera = None
        if camera is None:
            camera = RobotCamera(scene.engine, scene.context, width, height, camera_parameters)
            scene._movie_camera = camera
            scene._movie_camera_settings = settings
        camera.setPose(eye, look_at)
        camera.prepare(instance)
        for k in range(poses.shape[0]):
            scene.engine.showDisplayBodyPoses(poses[k], instance)
            camera.draw()
            frames.append(camera.getColorImage())

    output_path = Path(output)
    if output_path.suffix.lower() in (".mp4", ".gif"):
        if output_path.suffix.lower() == ".mp4":
            require("imageio_ffmpeg", "render_movie() to .mp4")
            imageio.mimwrite(str(output_path), frames, fps=fps)
        else:
            # imageio's v3 API gives GIF frame durations in milliseconds (its older API took seconds)
            imageio.v3.imwrite(str(output_path), np.stack(frames), duration=1000.0 / fps, loop=0)
    else:
        output_path.mkdir(parents=True, exist_ok=True)
        for k, frame in enumerate(frames):
            imageio.imwrite(str(output_path / f"frame_{k:05d}.png"), frame)
    return len(frames)
