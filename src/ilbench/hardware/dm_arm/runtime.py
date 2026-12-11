from __future__ import annotations

from .params import camera_devices, safety_limits


def _camera_objects(config) -> dict:
    from lerobot.cameras.opencv import OpenCVCameraConfig

    result = {}
    for name, device in camera_devices(config).items():
        if device.get("type", "opencv") != "opencv":
            raise ValueError(f"unsupported camera type for {name}: {device['type']}")
        result[name] = OpenCVCameraConfig(
            index_or_path=device["index_or_path"],
            width=int(device["width"]),
            height=int(device["height"]),
            fps=int(device["fps"]),
            backend=device.get("backend"),
        )
    return result


def follower_kwargs(config, with_cameras: bool = False) -> dict:
    kwargs = dict(config.robot.args)
    kwargs.pop("cameras", None)
    kwargs["cameras"] = _camera_objects(config) if with_cameras else {}
    kwargs.update(safety_limits(config))
    return kwargs


def leader_kwargs(config) -> dict:
    return dict(config.teleoperator.args)


def follower_config(config, with_cameras: bool = False):
    from .config import DMFollowerConfig

    return DMFollowerConfig(**follower_kwargs(config, with_cameras))


def leader_config(config):
    from .config import DMLeaderConfig

    return DMLeaderConfig(**leader_kwargs(config))
