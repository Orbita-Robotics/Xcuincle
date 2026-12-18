"""Action durations in seconds. Single place to tune on robot day.

Used by the mock driver (to simulate time) and by the planner (to build the timeline).
Values are estimates until measured on the real Go2.
"""

STAND_UP_S = 2.0
SIT_DOWN_S = 2.0
LIGHT_S = 0.1
SOUND_S = 1.0

GESTURE_S: dict[str, float] = {
    "hello": 3.0,
    "stretch": 4.0,
    "content": 3.0,
    "heart": 4.0,
    "dance1": 12.0,
    "dance2": 12.0,
    "sit": 2.0,
}

DEFAULT_WALK_SPEED = 0.3  # m/s when a walk step has no explicit speed
DEFAULT_TURN_SPEED = 0.6  # rad/s when a turn step has no explicit speed
