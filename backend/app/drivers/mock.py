from __future__ import annotations

import asyncio
import time

from app.config import get_settings
from app.safety import limits

from . import timings
from .base import DriverError, RobotState
from .kinematics import integrate


class MockDriver:
    """Kinematic simulator. Integrates (x, y, yaw) in simulated time.

    `time_scale` > 1 runs faster than real time (tests use large values).
    """

    capabilities = {"walk", "turn", "light", "sound"} | {f"gesture:{g}" for g in timings.GESTURE_S}

    def __init__(self, time_scale: float = 1.0, tick_s: float = 0.05):
        self.time_scale = time_scale
        self.tick_s = tick_s
        self._state = RobotState(battery=100.0)
        self.calls: list[tuple] = []
        self.stop_calls = 0
        self.last_command_at: float | None = None

    # -- helpers --------------------------------------------------------
    async def _sleep(self, sim_seconds: float) -> None:
        await asyncio.sleep(sim_seconds / self.time_scale)

    def _log(self, *call) -> None:
        self.calls.append(call)
        self.last_command_at = time.monotonic()

    def _require_connected(self) -> None:
        if not self._state.connected:
            raise DriverError("Mock driver is not connected")

    # -- RobotDriver ----------------------------------------------------
    async def connect(self) -> None:
        self._state.connected = True

    async def disconnect(self) -> None:
        self._state.connected = False

    async def stand_up(self) -> None:
        self._require_connected()
        self._log("stand_up")
        await self._sleep(timings.STAND_UP_S)
        self._state.mode = "standing"

    async def sit_down(self) -> None:
        self._require_connected()
        self._log("sit_down")
        await self._sleep(timings.SIT_DOWN_S)
        self._state.mode = "sitting"

    async def move(self, vx: float, vy: float, vyaw: float, duration_s: float) -> None:
        self._require_connected()
        vx, vy, vyaw = limits.clamp_velocity(vx, vy, vyaw, get_settings())
        duration_s = limits.clamp_duration(duration_s, get_settings())
        self._log("move", vx, vy, vyaw, duration_s)
        s = self._state
        s.mode = "moving"
        remaining = duration_s
        try:
            while remaining > 1e-9:
                dt = min(self.tick_s, remaining)
                await self._sleep(dt)
                integrate(s, vx, vy, vyaw, dt)
                remaining -= dt
        finally:
            # Cancelled or finished: always end with a stop.
            await self.stop()

    async def gesture(self, name: str) -> None:
        self._require_connected()
        if name not in timings.GESTURE_S:
            raise DriverError(f"Unknown gesture: {name}")
        self._log("gesture", name)
        self._state.mode = "gesture"
        try:
            await self._sleep(timings.GESTURE_S[name])
        finally:
            if self._state.mode == "gesture":
                self._state.mode = "standing"

    async def set_light(self, level: int) -> None:
        self._require_connected()
        level = limits.clamp_light(level)
        self._log("set_light", level)
        await self._sleep(timings.LIGHT_S)
        self._state.light = level

    async def play_sound(self, sound_id: str) -> None:
        self._require_connected()
        self._log("play_sound", sound_id)
        await self._sleep(timings.SOUND_S)

    async def stop(self) -> None:
        self.stop_calls += 1
        self._log("stop")
        if self._state.mode in ("moving", "gesture"):
            self._state.mode = "standing"

    def state(self) -> RobotState:
        return self._state.copy()
