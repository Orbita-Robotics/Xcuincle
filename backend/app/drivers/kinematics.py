import math

from .base import RobotState


def integrate(s: RobotState, vx: float, vy: float, vyaw: float, dt: float) -> None:
    """Advance the pose by dt seconds with body-frame velocities."""
    s.x += (vx * math.cos(s.yaw) - vy * math.sin(s.yaw)) * dt
    s.y += (vx * math.sin(s.yaw) + vy * math.cos(s.yaw)) * dt
    s.yaw += vyaw * dt
