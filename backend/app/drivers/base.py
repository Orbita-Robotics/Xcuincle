from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class RobotState:
    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0
    mode: str = "sitting"  # sitting | standing | moving | gesture
    battery: float = 100.0
    connected: bool = False
    light: int = 0
    last_error: str | None = None
    extra: dict = field(default_factory=dict)

    def copy(self) -> "RobotState":
        return RobotState(**{**self.__dict__, "extra": dict(self.extra)})


class DriverError(Exception):
    """Raised by a driver when the robot rejects or fails a command."""


@runtime_checkable
class RobotDriver(Protocol):
    capabilities: set[str]

    async def connect(self) -> None: ...
    async def disconnect(self) -> None: ...
    async def stand_up(self) -> None: ...
    async def sit_down(self) -> None: ...
    async def move(self, vx: float, vy: float, vyaw: float, duration_s: float) -> None:
        """Move for duration_s, resending periodically, and always stop at the end."""
        ...
    async def gesture(self, name: str) -> None: ...
    async def set_light(self, level: int) -> None: ...
    async def play_sound(self, sound_id: str) -> None: ...
    async def stop(self) -> None:
        """Soft, idempotent stop. Never damps the motors."""
        ...
    def state(self) -> RobotState: ...
