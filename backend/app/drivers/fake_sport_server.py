"""Fake Go2 over real DDS, for testing Go2SdkDriver end to end without a robot.

It uses the SDK's own RPC `Server` class, so the SDK's real `SportClient` / `VuiClient`
talk to it exactly as they would to the robot: same service names, same api ids.
Every call is recorded. Run it standalone with:

    python -m app.drivers.fake_sport_server --iface lo --domain 1

Gaps versus the real robot (document, do not trust blindly): the real robot's response
timing for gestures, its Move timeout and its state-topic names are unverified.
"""
from __future__ import annotations

import argparse
import json
import math
import threading
import time
from dataclasses import dataclass, field
from typing import Any

SPORT_STATE_TOPIC = "rt/sportmodestate"
LOW_STATE_TOPIC = "rt/lowstate"
MOVE_TIMEOUT_S = 1.0  # velocity is dropped if no Move arrives for this long (assumed)


@dataclass
class Call:
    service: str
    api_id: int
    name: str
    params: dict[str, Any]
    t: float = field(default_factory=time.monotonic)


class FakeRobot:
    """Sport + vui services and state publishers. One instance per process (DDS singleton)."""

    def __init__(self, gesture_blocks: bool = False, time_scale: float = 1.0):
        # lazy imports: unitree_sdk2py is optional
        from unitree_sdk2py.go2.sport import sport_api as sa
        from unitree_sdk2py.go2.vui import vui_api as va
        from unitree_sdk2py.rpc.server import Server

        self._sa, self._va = sa, va
        self.gesture_blocks = gesture_blocks
        self.time_scale = time_scale
        self.calls: list[Call] = []
        self._failures: dict[int, list[int]] = {}
        self._lock = threading.Lock()
        self.x = self.y = self.yaw = 0.0
        self.vel = (0.0, 0.0, 0.0)
        self._vel_at = time.monotonic()
        self._last_move_at = 0.0
        self.battery = 87
        self.brightness = 0
        self.volume = 0
        self.mode = "sitting"

        names = {v: k[len("SPORT_API_ID_"):].lower() for k, v in vars(sa).items() if k.startswith("SPORT_API_ID_")}
        vnames = {v: k[len("VUI_API_ID_"):].lower() for k, v in vars(va).items() if k.startswith("VUI_API_ID_")}

        class _Sport(Server):
            pass

        class _Vui(Server):
            pass

        self.sport = _Sport(sa.SPORT_SERVICE_NAME)
        self.sport._SetApiVersion(sa.SPORT_API_VERSION)
        for api_id, name in names.items():
            self.sport._RegistHandler(api_id, self._handler("sport", api_id, name), False)
        self.vui = _Vui(va.VUI_SERVICE_NAME)
        self.vui._SetApiVersion(va.VUI_API_VERSION)
        for api_id, name in vnames.items():
            self.vui._RegistHandler(api_id, self._handler("vui", api_id, name), False)
        self._stop = threading.Event()

    # -- test controls --------------------------------------------------
    def reset(self) -> None:
        with self._lock:
            self.calls.clear()
            self._failures.clear()
            self.x = self.y = self.yaw = 0.0
            self.vel = (0.0, 0.0, 0.0)
            self.mode = "sitting"

    def fail_next(self, api_id: int, code: int, times: int = 1) -> None:
        """Make the next `times` calls to api_id return an error code."""
        with self._lock:
            self._failures.setdefault(api_id, []).extend([code] * times)

    def names(self, service: str | None = None) -> list[str]:
        with self._lock:
            return [c.name for c in self.calls if service in (None, c.service)]

    # -- handlers -------------------------------------------------------
    def _handler(self, service: str, api_id: int, name: str):
        def handle(parameter: str):
            try:
                params = json.loads(parameter) if parameter else {}
            except json.JSONDecodeError:
                params = {}
            with self._lock:
                self.calls.append(Call(service, api_id, name, params))
                failures = self._failures.get(api_id)
                if failures:
                    return failures.pop(0), ""
                self._apply(service, name, params)
            if self.gesture_blocks and name in _GESTURE_SECONDS:
                time.sleep(_GESTURE_SECONDS[name] / self.time_scale)
            return 0, ""

        return handle

    def _advance(self) -> None:
        now = time.monotonic()
        if self.vel != (0.0, 0.0, 0.0) and (now - self._last_move_at) * self.time_scale > MOVE_TIMEOUT_S:
            self.vel = (0.0, 0.0, 0.0)  # the robot stops if Move is not resent
            if self.mode == "moving":
                self.mode = "standing"
        dt = (now - self._vel_at) * self.time_scale
        vx, vy, vyaw = self.vel
        self.x += (vx * math.cos(self.yaw) - vy * math.sin(self.yaw)) * dt
        self.y += (vx * math.sin(self.yaw) + vy * math.cos(self.yaw)) * dt
        self.yaw += vyaw * dt
        self._vel_at = now

    def _apply(self, service: str, name: str, p: dict[str, Any]) -> None:
        if service == "vui":
            if name == "setbrightness":
                self.brightness = int(p.get("brightness", 0))
            elif name == "setvolume":
                self.volume = int(p.get("volume", 0))
            return
        self._advance()
        if name == "move":
            self.vel = (float(p.get("x", 0)), float(p.get("y", 0)), float(p.get("z", 0)))
            self._last_move_at = time.monotonic()
            self.mode = "moving"
        elif name == "stopmove":
            self.vel = (0.0, 0.0, 0.0)
            self.mode = "standing" if self.mode == "moving" else self.mode
        elif name in ("standup", "balancestand", "recoverystand"):
            self.mode = "standing"
        elif name in ("standdown", "sit", "damp"):
            self.vel = (0.0, 0.0, 0.0)
            self.mode = "sitting"

    # -- lifecycle ------------------------------------------------------
    def start(self, domain: int = 1, iface: str = "lo") -> "FakeRobot":
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher
        from unitree_sdk2py.idl.default import unitree_go_msg_dds__LowState_, unitree_go_msg_dds__SportModeState_
        from unitree_sdk2py.idl.unitree_go.msg.dds_ import LowState_, SportModeState_

        ChannelFactoryInitialize(domain, iface)
        self.sport.Init()
        self.sport.Start()
        self.vui.Init()
        self.vui.Start()
        sport_pub = ChannelPublisher(SPORT_STATE_TOPIC, SportModeState_)
        sport_pub.Init()
        low_pub = ChannelPublisher(LOW_STATE_TOPIC, LowState_)
        low_pub.Init()

        def publish() -> None:
            while not self._stop.is_set():
                with self._lock:
                    self._advance()
                    s = unitree_go_msg_dds__SportModeState_()
                    s.position[0], s.position[1], s.imu_state.rpy[2] = self.x, self.y, self.yaw
                    s.velocity[0], s.velocity[1], s.yaw_speed = self.vel
                    low = unitree_go_msg_dds__LowState_()
                    low.bms_state.soc = self.battery
                sport_pub.Write(s)
                low_pub.Write(low)
                time.sleep(0.05)

        threading.Thread(target=publish, name="fake_state", daemon=True).start()
        return self

    def close(self) -> None:
        self._stop.set()


# Seconds a blocking gesture takes (only used when gesture_blocks=True).
_GESTURE_SECONDS = {"hello": 3.0, "stretch": 4.0, "content": 3.0, "heart": 4.0, "dance1": 12.0, "dance2": 12.0, "sit": 2.0,
                    "standup": 2.0, "standdown": 2.0}


def main() -> None:
    ap = argparse.ArgumentParser(description="Fake Go2 sport/vui services over DDS")
    ap.add_argument("--iface", default="lo")
    ap.add_argument("--domain", type=int, default=1)
    ap.add_argument("--blocking", action="store_true", help="gesture calls block for their duration")
    args = ap.parse_args()
    robot = FakeRobot(gesture_blocks=args.blocking).start(args.domain, args.iface)
    print(f"Fake Go2 running on domain {args.domain}, interface {args.iface}. Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        robot.close()


if __name__ == "__main__":
    main()
