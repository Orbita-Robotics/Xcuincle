"""Real Go2 driver on top of unitree_sdk2py (SportClient + VuiClient).

Nothing outside `drivers/` imports unitree_sdk2py, and even here it is imported lazily in
`connect()`, so this module loads on machines without the SDK.

SDK facts this driver relies on (read from unitree_sdk2_python @ 814556d, see docs/DECISIONS.md):
- Every SportClient method returns an int code, 0 = OK.
- `Move` is a no-reply call: success only means "sent". The driver resends it at ~10 Hz.
- `StopMove`, `StandUp`, `StandDown`, gestures are request/response calls that block the
  calling thread, so they run in worker threads.
- The SDK has no audio-playback API for the Go2 (VuiClient: switch, volume, brightness only).
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

from app.config import get_settings
from app.i18n import es
from app.safety import limits

from . import timings
from .base import DriverError, RobotState

SPORT_STATE_TOPIC = "rt/sportmodestate"
LOW_STATE_TOPIC = "rt/lowstate"

# Gesture name -> SportClient method. Anything not listed here can never reach the robot,
# in particular flips, jumps, pounce and handstand.
GESTURE_METHODS = {
    "hello": "Hello",
    "stretch": "Stretch",
    "content": "Content",
    "heart": "Heart",
    "dance1": "Dance1",
    "dance2": "Dance2",
    "sit": "Sit",
}


def translate_code(code: int) -> str:
    """Operator-facing Spanish message for an SDK error code."""
    return es.ROBOT_ERRORS.get(code) or es.ROBOT_UNKNOWN_CODE.format(code=code)


class Go2SdkDriver:
    capabilities = {"walk", "turn", "light"} | {f"gesture:{g}" for g in GESTURE_METHODS if g != "sit"}

    def __init__(
        self,
        iface: str = "enp3s0",
        domain_id: int = 0,
        timeout_s: float = 10.0,
        stop_timeout_s: float = 1.0,
        resend_hz: float = 10.0,
        time_scale: float = 1.0,
    ):
        self.iface = iface
        self.domain_id = domain_id
        self.timeout_s = timeout_s
        self.stop_timeout_s = stop_timeout_s
        self.resend_hz = resend_hz
        self.time_scale = time_scale  # > 1 shortens waits and move loops (tests only)
        self.stop_calls = 0
        self.call_times: dict[str, float] = {}  # SDK call duration per method, for calibration
        self._state = RobotState()
        self._sport: Any = None
        self._stop_client: Any = None  # separate client with a short timeout, so STOP never waits long
        self._vui: Any = None
        self._subs: list[Any] = []
        self._origin: tuple[float, float, float] | None = None
        self._pose = (0.0, 0.0, 0.0)
        self._battery: float | None = None

    # -- helpers --------------------------------------------------------
    def _fail(self, message: str, code: int | None = None) -> DriverError:
        self._state.last_error = message
        err = DriverError(message)
        err.code = code  # type: ignore[attr-defined]
        return err

    async def _call(self, method: str, *args: Any, client: str = "_sport") -> None:
        """Run a blocking SDK call in a worker thread and raise DriverError on a non-zero code."""
        target = getattr(self, client)
        if target is None:
            raise self._fail(es.ROBOT_NOT_CONNECTED)
        t0 = time.monotonic()
        try:
            code = await asyncio.to_thread(getattr(target, method), *args)
            self.call_times[method] = time.monotonic() - t0
        except Exception as exc:  # DDS / SDK exception
            raise self._fail(es.ROBOT_CONNECT_FAILED.format(detail=exc)) from exc
        if code != 0:
            raise self._fail(translate_code(code), code)

    async def _sleep(self, sim_seconds: float) -> None:
        if sim_seconds > 0:
            await asyncio.sleep(sim_seconds / self.time_scale)

    async def _wait_remaining(self, expected_s: float, started: float) -> None:
        """Calls may return immediately or block until done; either way wait out the action."""
        elapsed_sim = (time.monotonic() - started) * self.time_scale
        await self._sleep(expected_s - elapsed_sim)

    # -- RobotDriver ----------------------------------------------------
    async def connect(self) -> None:
        try:
            from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
            from unitree_sdk2py.go2.sport.sport_client import SportClient
            from unitree_sdk2py.go2.vui.vui_client import VuiClient
            from unitree_sdk2py.idl.unitree_go.msg.dds_ import LowState_, SportModeState_
        except ImportError as exc:
            raise self._fail(es.ROBOT_SDK_MISSING) from exc

        def setup() -> int:
            ChannelFactoryInitialize(self.domain_id, self.iface)
            sport = SportClient()
            sport.SetTimeout(self.timeout_s)
            sport.Init()
            stop = SportClient()
            stop.SetTimeout(self.stop_timeout_s)
            stop.Init()
            vui = VuiClient()
            vui.SetTimeout(self.timeout_s)
            vui.Init()
            self._sport, self._stop_client, self._vui = sport, stop, vui
            for topic, typ, handler in (
                (SPORT_STATE_TOPIC, SportModeState_, self._on_sport_state),
                (LOW_STATE_TOPIC, LowState_, self._on_low_state),
            ):
                sub = ChannelSubscriber(topic, typ)
                sub.Init(handler, 10)
                self._subs.append(sub)
            # Reachability check: ask the sport service for its API version (internal call).
            code, _ = sport.GetServerApiVersion()
            return code

        try:
            code = await asyncio.to_thread(setup)
        except Exception as exc:
            self._sport = None
            raise self._fail(es.ROBOT_CONNECT_FAILED.format(detail=exc)) from exc
        if code != 0:
            self._sport = None
            raise self._fail(translate_code(code), code)
        self._state.connected = True
        self._state.last_error = None

    async def disconnect(self) -> None:
        await self.stop()
        for sub in self._subs:
            try:
                sub.Close()
            except Exception:
                pass
        self._subs.clear()
        self._state.connected = False

    async def stand_up(self) -> None:
        started = time.monotonic()
        await self._call("StandUp")
        await self._wait_remaining(timings.STAND_UP_S, started)
        # After StandUp the Go2 is in a locked stand; BalanceStand enables Move. Verify on robot day.
        await self._call("BalanceStand")
        self._state.mode = "standing"

    async def sit_down(self) -> None:
        started = time.monotonic()
        await self._call("StandDown")
        await self._wait_remaining(timings.SIT_DOWN_S, started)
        self._state.mode = "sitting"

    async def move(self, vx: float, vy: float, vyaw: float, duration_s: float) -> None:
        if self._sport is None:
            raise self._fail(es.ROBOT_NOT_CONNECTED)
        s = get_settings()
        vx, vy, vyaw = limits.clamp_velocity(vx, vy, vyaw, s)
        duration_s = limits.clamp_duration(duration_s, s)
        period = 1.0 / self.resend_hz
        sent = 0.0
        self._state.mode = "moving"
        try:
            while sent < duration_s - 1e-9:
                await self._call("Move", vx, vy, vyaw)
                step = min(period, duration_s - sent)
                await self._sleep(step)
                sent += step
        finally:
            # Finished, failed or cancelled: always end with a stop, even if cancelled again.
            await asyncio.shield(self.stop())

    async def gesture(self, name: str) -> None:
        method = GESTURE_METHODS.get(name)
        if method is None:
            raise self._fail(es.ROBOT_FORBIDDEN_GESTURE.format(name=name))
        started = time.monotonic()
        self._state.mode = "gesture"
        try:
            await self._call(method)
            await self._wait_remaining(timings.GESTURE_S[name], started)
        finally:
            if self._state.mode == "gesture":
                self._state.mode = "standing"

    async def set_light(self, level: int) -> None:
        level = limits.clamp_light(level)
        await self._call("SetBrightness", level, client="_vui")
        self._state.light = level

    async def play_sound(self, sound_id: str) -> None:
        raise self._fail("Audio playback is not available on the Go2 SDK")

    async def stop(self) -> None:
        """Soft stop (StopMove). Idempotent, never raises, never damps."""
        self.stop_calls += 1
        if self._stop_client is None:
            return
        try:
            code = await asyncio.to_thread(self._stop_client.StopMove)
            if code != 0:
                self._state.last_error = translate_code(code)
        except Exception as exc:
            self._state.last_error = es.ROBOT_CONNECT_FAILED.format(detail=exc)
        if self._state.mode == "moving":
            self._state.mode = "standing"

    def state(self) -> RobotState:
        s = self._state.copy()
        s.x, s.y, s.yaw = self._pose
        if self._battery is not None:
            s.battery = self._battery
        return s

    # -- DDS state callbacks (run in SDK threads) -----------------------
    def _on_sport_state(self, msg: Any) -> None:
        x, y, yaw = float(msg.position[0]), float(msg.position[1]), float(msg.imu_state.rpy[2])
        if self._origin is None:
            self._origin = (x, y, yaw)
        ox, oy, oyaw = self._origin
        self._pose = (x - ox, y - oy, yaw - oyaw)

    def _on_low_state(self, msg: Any) -> None:
        self._battery = float(msg.bms_state.soc)
