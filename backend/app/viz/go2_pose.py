"""Kinematic Go2 poses: joint angles and base attitude per mode / gesture. Pure numpy, no MuJoCo.

Joint order follows the MJCF qpos of unitree_mujoco's go2.xml: FL, FR, RL, RR, each (hip, thigh, calf).
The angles are hand-tuned approximations for visualisation, not physics.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

LEGS = ("FL", "FR", "RL", "RR")
JOINT_NAMES = [f"{leg}_{j}_joint" for leg in LEGS for j in ("hip", "thigh", "calf")]

STAND_Z = 0.27
STAND = np.array([0.0, 0.9, -1.8] * 4)
STRIDE_M = 0.40  # distance per gait cycle used to drive the walking phase


@dataclass
class BodyPose:
    z: float
    roll: float
    pitch: float
    yaw_offset: float
    joints: np.ndarray  # 12 angles


def _leg(joints: np.ndarray, leg: str) -> np.ndarray:
    i = LEGS.index(leg) * 3
    return joints[i : i + 3]  # a view: writes go to `joints`


def sit_pose() -> BodyPose:
    j = STAND.copy()
    for leg in ("RL", "RR"):
        _leg(j, leg)[:] = [0.0, 2.2, -2.7]  # rear legs folded under the body
    for leg in ("FL", "FR"):
        _leg(j, leg)[:] = [0.0, 0.5, -1.2]  # front legs straighter
    return BodyPose(z=0.17, roll=0.0, pitch=-0.55, yaw_offset=0.0, joints=j)


def walk_pose(phase: float, amplitude: float = 1.0) -> BodyPose:
    """Trot: diagonal pairs (FL+RR, FR+RL) in antiphase."""
    j = STAND.copy()
    for leg, offset in (("FL", 0.0), ("RR", 0.0), ("FR", math.pi), ("RL", math.pi)):
        s = math.sin(phase + offset)
        lift = max(0.0, math.cos(phase + offset))  # foot lifts during the forward swing
        leg_j = _leg(j, leg)
        leg_j[1] += 0.35 * s * amplitude
        leg_j[2] += 0.45 * lift * amplitude
    return BodyPose(z=STAND_Z, roll=0.0, pitch=0.02 * math.sin(2 * phase), yaw_offset=0.0, joints=j)


def gesture_pose(name: str, t: float) -> BodyPose:
    """Pose `t` seconds into a gesture."""
    j = STAND.copy()
    z, roll, pitch, yaw = STAND_Z, 0.0, 0.0, 0.0
    w = 2 * math.pi
    if name == "hello":  # raise the front-right paw and wave
        _leg(j, "FR")[:] = [0.35 * math.sin(w * 2.5 * t) + 0.1, -0.6, -1.3]
        roll, pitch = 0.08, -0.08
        z = 0.28
    elif name == "stretch":  # play bow: chest down, rear up
        _leg(j, "FL")[:] = [0.0, 1.9, -1.0]
        _leg(j, "FR")[:] = [0.0, 1.9, -1.0]
        pitch = 0.45 + 0.05 * math.sin(w * 0.8 * t)
        z = 0.22
    elif name == "content":  # happy sway
        roll = 0.15 * math.sin(w * 1.0 * t)
        z = STAND_Z - 0.02 + 0.02 * math.sin(w * 2.0 * t)
        yaw = 0.06 * math.sin(w * 1.0 * t)
    elif name == "heart":  # both front paws out and up, bobbing
        s = 0.5 + 0.5 * math.sin(w * 1.2 * t)
        _leg(j, "FL")[:] = [0.45 * s, -0.2, -1.4]
        _leg(j, "FR")[:] = [-0.45 * s, -0.2, -1.4]
        pitch = -0.25
        z = 0.30 + 0.02 * math.sin(w * 2.4 * t)
    elif name == "dance1":  # bob and wiggle, alternating front paws
        pitch = 0.12 * math.sin(w * 2.0 * t)
        yaw = 0.3 * math.sin(w * 1.0 * t)
        z = STAND_Z - 0.02 + 0.03 * math.sin(w * 2.0 * t)
        up = math.sin(w * 1.0 * t)
        _leg(j, "FL")[:] = [0.0, 0.9 - 1.2 * max(0.0, up), -1.8 + 0.7 * max(0.0, up)]
        _leg(j, "FR")[:] = [0.0, 0.9 - 1.2 * max(0.0, -up), -1.8 + 0.7 * max(0.0, -up)]
    elif name == "dance2":  # sway and step in place
        roll = 0.22 * math.sin(w * 1.5 * t)
        yaw = 0.2 * math.sin(w * 0.75 * t)
        z = STAND_Z + 0.015 * math.sin(w * 3.0 * t)
        step = walk_pose(w * 1.5 * t, 0.8)
        j = step.joints
    return BodyPose(z=z, roll=roll, pitch=pitch, yaw_offset=yaw, joints=j)


def target_pose(mode: str, gesture: str | None, gesture_t: float, walk_phase: float, amplitude: float = 1.0) -> BodyPose:
    if mode == "sitting":
        return sit_pose()
    if mode == "moving":
        return walk_pose(walk_phase, amplitude)
    if mode == "gesture" and gesture:
        return gesture_pose(gesture, gesture_t)
    return BodyPose(STAND_Z, 0.0, 0.0, 0.0, STAND.copy())


def quat_from_rpy(roll: float, pitch: float, yaw: float) -> np.ndarray:
    """(w, x, y, z), ZYX convention (yaw, then pitch, then roll)."""
    cr, sr = math.cos(roll / 2), math.sin(roll / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
    return np.array([
        cr * cp * cy + sr * sp * sy,
        sr * cp * cy - cr * sp * sy,
        cr * sp * cy + sr * cp * sy,
        cr * cp * sy - sr * sp * cy,
    ])
