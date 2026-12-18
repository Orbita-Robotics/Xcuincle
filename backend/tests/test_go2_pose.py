import math

import numpy as np
import pytest

from app.viz import go2_pose as gp

# Joint ranges from unitree_mujoco go2.xml (abduction, thigh, calf); front and rear thighs differ.
HIP = (-1.0472, 1.0472)
THIGH_FRONT = (-1.5708, 3.4907)
THIGH_REAR = (-0.5236, 4.5379)
CALF = (-2.7227, -0.83776)
GESTURES = ["hello", "stretch", "content", "heart", "dance1", "dance2"]


def within_limits(joints: np.ndarray) -> bool:
    for i, leg in enumerate(gp.LEGS):
        hip, thigh, calf = joints[i * 3 : i * 3 + 3]
        t_lo, t_hi = THIGH_FRONT if leg.startswith("F") else THIGH_REAR
        if not (HIP[0] <= hip <= HIP[1] and t_lo <= thigh <= t_hi and CALF[0] <= calf <= CALF[1]):
            return False
    return True


def test_joint_order_matches_the_mjcf():
    assert gp.JOINT_NAMES[:3] == ["FL_hip_joint", "FL_thigh_joint", "FL_calf_joint"]
    assert len(gp.JOINT_NAMES) == 12 and gp.STAND.shape == (12,)


def test_stand_and_sit_are_reachable():
    assert within_limits(gp.STAND)
    assert within_limits(gp.sit_pose().joints)
    assert gp.sit_pose().z < gp.STAND_Z


@pytest.mark.parametrize("name", GESTURES)
def test_every_gesture_keyframe_stays_inside_joint_limits(name):
    for t in np.linspace(0, 12, 241):
        pose = gp.gesture_pose(name, float(t))
        assert within_limits(pose.joints), (name, t, pose.joints)
        assert 0.1 < pose.z < 0.4


def test_walk_cycle_stays_inside_limits_and_is_periodic():
    for phase in np.linspace(0, 4 * math.pi, 200):
        assert within_limits(gp.walk_pose(float(phase)).joints)
    a, b = gp.walk_pose(1.0), gp.walk_pose(1.0 + 2 * math.pi)
    assert np.allclose(a.joints, b.joints)


def test_gait_alternates_diagonal_pairs():
    pose = gp.walk_pose(math.pi / 2)
    fl, fr = pose.joints[1], pose.joints[4]
    assert fl != pytest.approx(fr)


def test_unknown_or_missing_gesture_falls_back_to_standing():
    assert np.allclose(gp.target_pose("gesture", None, 0, 0).joints, gp.STAND)
    assert np.allclose(gp.gesture_pose("nope", 1.0).joints, gp.STAND)


def test_quaternion_is_unit_and_encodes_yaw():
    q = gp.quat_from_rpy(0.1, -0.2, 1.3)
    assert np.linalg.norm(q) == pytest.approx(1.0)
    yaw_only = gp.quat_from_rpy(0, 0, math.pi / 2)
    assert yaw_only == pytest.approx([math.cos(math.pi / 4), 0, 0, math.sin(math.pi / 4)])
