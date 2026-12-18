"""Animate the Go2 MJCF from unitree_mujoco with the program's simulated frames.

Purely kinematic: the base pose comes from the planner/mock simulation and the joints from
per-mode / per-gesture keyframes (see go2_pose.py). There is no physics and no gait controller;
a physical walk would need an RL policy and is out of scope.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from .go2_pose import JOINT_NAMES, STAND, STAND_Z, STRIDE_M, quat_from_rpy, target_pose

SMOOTHING_S = 0.18  # time constant for posture transitions (sit <-> stand, gesture start/end)


def find_go2_xml(path: str | os.PathLike | None = None) -> Path:
    """Accepts the unitree_mujoco repo root, its unitree_robots/go2 folder, or go2.xml itself."""
    raw = path or os.environ.get("UNITREE_MUJOCO_DIR")
    if not raw:
        raise FileNotFoundError("Pass --model or set UNITREE_MUJOCO_DIR to a unitree_mujoco checkout")
    p = Path(raw).expanduser()
    for candidate in (p, p / "go2.xml", p / "unitree_robots" / "go2" / "go2.xml"):
        if candidate.is_file() and candidate.name == "go2.xml":
            return candidate
    raise FileNotFoundError(f"go2.xml not found under {p}")


def _smooth(current: np.ndarray, target: np.ndarray, dt: float) -> np.ndarray:
    k = 1.0 - math.exp(-dt / SMOOTHING_S)
    return current + (target - current) * k


class Go2Player:
    def __init__(self, go2_xml: str | os.PathLike, width: int = 640, height: int = 480):
        import mujoco

        self._mj = mujoco
        spec = mujoco.MjSpec.from_file(str(go2_xml))
        spec.add_texture(
            name="grid", type=mujoco.mjtTexture.mjTEXTURE_2D, builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER,
            rgb1=[0.82, 0.84, 0.92], rgb2=[0.66, 0.69, 0.82], mark=mujoco.mjtMark.mjMARK_EDGE,
            markrgb=[0.45, 0.48, 0.65], width=300, height=300,
        )
        floor_mat = spec.add_material(name="grid", texrepeat=[6, 6], texuniform=True)
        floor_mat.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "grid"
        spec.worldbody.add_geom(
            name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[0, 0, 0.05], material="grid",
        )
        spec.visual.headlight.ambient = [0.55, 0.55, 0.55]
        spec.visual.headlight.diffuse = [0.7, 0.7, 0.7]
        self.model = spec.compile()
        self.data = mujoco.MjData(self.model)
        self.width, self.height = width, height
        self._renderer: Any = None
        self._qadr = [
            self.model.jnt_qposadr[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in JOINT_NAMES
        ]
        self.reset()

    def reset(self) -> None:
        self._joints = STAND.copy()
        self._body = np.array([STAND_Z, 0.0, 0.0, 0.0])  # z, roll, pitch, yaw offset
        self._phase = 0.0
        self._prev: dict | None = None
        self._gesture: str | None = None
        self._gesture_t0 = 0.0

    # -- animation ------------------------------------------------------
    def apply(self, frame: dict) -> None:
        """Pose the model for one simulation frame (dict with the Frame fields)."""
        prev = self._prev
        dt = max(frame["t"] - prev["t"], 1e-3) if prev else 0.05
        if prev:
            dist = math.hypot(frame["x"] - prev["x"], frame["y"] - prev["y"])
            turned = abs(frame["yaw"] - prev["yaw"])
            self._phase += 2 * math.pi * (dist + 0.3 * turned) / STRIDE_M
        gesture = frame.get("gesture") if frame["mode"] == "gesture" else None
        if gesture != self._gesture:
            self._gesture, self._gesture_t0 = gesture, frame["t"]
        tgt = target_pose(frame["mode"], gesture, frame["t"] - self._gesture_t0, self._phase)
        self._joints = _smooth(self._joints, tgt.joints, dt)
        self._body = _smooth(self._body, np.array([tgt.z, tgt.roll, tgt.pitch, tgt.yaw_offset]), dt)
        z, roll, pitch, yaw_off = self._body

        d = self.data
        d.qpos[0:3] = [frame["x"], frame["y"], z]
        d.qpos[3:7] = quat_from_rpy(roll, pitch, frame["yaw"] + yaw_off)
        for adr, angle in zip(self._qadr, self._joints):
            d.qpos[adr] = angle
        self._mj.mj_forward(self.model, d)
        self._prev = frame

    def base_position(self) -> np.ndarray:
        return self.data.qpos[0:3].copy()

    # -- rendering ------------------------------------------------------
    def render(self, azimuth: float = 135.0, elevation: float = -28.0, distance: float = 1.6) -> np.ndarray:
        mj = self._mj
        if self._renderer is None:
            self._renderer = mj.Renderer(self.model, self.height, self.width)
        cam = mj.MjvCamera()
        cam.type = mj.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = [self.data.qpos[0], self.data.qpos[1], 0.2]
        cam.distance, cam.azimuth, cam.elevation = distance, azimuth, elevation
        self._renderer.update_scene(self.data, camera=cam)
        return self._renderer.render()

    def close(self) -> None:
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None


def render_video(go2_xml: str | os.PathLike, frames: Iterable[dict], out: str | os.PathLike, fps: int = 20,
                 size: tuple[int, int] = (640, 480)) -> int:
    """Render the frames to .mp4 or .gif. Returns the number of frames written."""
    import imageio.v2 as imageio

    player = Go2Player(go2_xml, *size)
    n = 0
    try:
        with imageio.get_writer(str(out), fps=fps) as writer:
            for f in frames:
                player.apply(f)
                writer.append_data(player.render())
                n += 1
    finally:
        player.close()
    return n


def view_live(go2_xml: str | os.PathLike, frames: list[dict]) -> None:
    """Open the interactive MuJoCo viewer and play the frames in real time (needs a display)."""
    import time

    import mujoco.viewer

    player = Go2Player(go2_xml)
    with mujoco.viewer.launch_passive(player.model, player.data) as viewer:
        t0 = time.monotonic()
        for f in frames:
            while time.monotonic() - t0 < f["t"] and viewer.is_running():
                time.sleep(0.005)
            if not viewer.is_running():
                break
            player.apply(f)
            viewer.cam.lookat[:] = [player.data.qpos[0], player.data.qpos[1], 0.2]
            viewer.sync()
