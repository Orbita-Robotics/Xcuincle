"""Pure clamping helpers. Everything the driver receives passes through here."""
from __future__ import annotations

import math

from app.config import Settings
from app.drivers import timings


def clamp(value: float, low: float, high: float) -> float:
    if math.isnan(value):
        return 0.0
    return max(low, min(high, value))


def clamp_velocity(vx: float, vy: float, vyaw: float, s: Settings) -> tuple[float, float, float]:
    return (
        clamp(vx, -s.max_vx, s.max_vx),
        clamp(vy, -s.max_vy, s.max_vy),
        clamp(vyaw, -s.max_vyaw, s.max_vyaw),
    )


def clamp_duration(seconds: float, s: Settings) -> float:
    return clamp(seconds, 0.0, s.max_step_s)


def clamp_light(level: int) -> int:
    return int(clamp(level, 0, 10))


def walk_velocity(direction: str, speed: float | None, s: Settings) -> tuple[float, float, float]:
    v = abs(speed) if speed is not None else timings.DEFAULT_WALK_SPEED
    table = {
        "forward": (v, 0.0, 0.0),
        "backward": (-v, 0.0, 0.0),
        "left": (0.0, v, 0.0),
        "right": (0.0, -v, 0.0),
    }
    vx, vy, vyaw = table.get(direction, (0.0, 0.0, 0.0))
    return clamp_velocity(vx, vy, vyaw, s)


def turn_velocity(direction: str, speed: float | None, s: Settings) -> tuple[float, float, float]:
    w = abs(speed) if speed is not None else timings.DEFAULT_TURN_SPEED
    vyaw = w if direction == "left" else -w if direction == "right" else 0.0
    return clamp_velocity(0.0, 0.0, vyaw, s)
