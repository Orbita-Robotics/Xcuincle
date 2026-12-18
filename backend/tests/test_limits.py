from app.config import Settings
from app.safety import limits

S = Settings()


def test_velocity_is_clamped():
    assert limits.clamp_velocity(2.0, -3.0, 9.0, S) == (0.5, -0.5, 1.0)


def test_nan_becomes_zero():
    assert limits.clamp(float("nan"), -1, 1) == 0.0


def test_walk_speed_2_is_limited_to_half():
    assert limits.walk_velocity("forward", 2.0, S) == (0.5, 0.0, 0.0)
    assert limits.walk_velocity("backward", 2.0, S) == (-0.5, 0.0, 0.0)


def test_turn_direction_sign():
    assert limits.turn_velocity("left", None, S)[2] > 0
    assert limits.turn_velocity("right", None, S)[2] < 0


def test_duration_and_light_clamp():
    assert limits.clamp_duration(99, S) == S.max_step_s
    assert limits.clamp_duration(-1, S) == 0.0
    assert limits.clamp_light(50) == 10
    assert limits.clamp_light(-3) == 0
