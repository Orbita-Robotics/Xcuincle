"""Uniform way to drive and observe either driver, so one behaviour suite covers both."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

SCALE = 20.0  # both drivers run 20x faster than real time in tests

_GO2_NAMES = {
    "standup": "stand_up", "standdown": "sit_down", "stopmove": "stop",
    "hello": "gesture:hello", "stretch": "gesture:stretch", "content": "gesture:content",
    "heart": "gesture:heart", "dance1": "gesture:dance1", "dance2": "gesture:dance2",
}


@dataclass
class Harness:
    name: str
    driver: Any
    pose_tolerance: float
    _fake: Any = None

    async def sleep(self, sim_seconds: float) -> None:
        await asyncio.sleep(sim_seconds / SCALE)

    async def settle(self) -> None:
        """Let state topics / the last stop reach the observer."""
        await asyncio.sleep(0.3)

    def commands(self) -> list[str]:
        """High-level command log, normalised: runs of move calls collapse into one 'move'."""
        raw: list[str] = []
        if self.name == "mock":
            for c in self.driver.calls:
                if c[0] == "gesture":
                    raw.append(f"gesture:{c[1]}")
                elif c[0] == "set_light":
                    raw.append(f"set_light:{c[1]}")
                else:
                    raw.append(c[0])
        else:
            for c in self._fake.calls:
                if c.name == "balancestand":
                    continue  # implementation detail of stand_up on the Go2
                if c.name == "setbrightness":
                    raw.append(f"set_light:{c.params['brightness']}")
                else:
                    raw.append(_GO2_NAMES.get(c.name, c.name))
        out: list[str] = []
        for cmd in raw:
            if cmd == "move" and out and out[-1] == "move":
                continue
            out.append(cmd)
        return out

    def velocities(self) -> list[tuple[float, float, float]]:
        """Distinct velocity commands sent to the robot, in order."""
        if self.name == "mock":
            return [(c[1], c[2], c[3]) for c in self.driver.calls if c[0] == "move"]
        seen: list[tuple[float, float, float]] = []
        for c in self._fake.calls:
            if c.name == "move":
                v = (c.params["x"], c.params["y"], c.params["z"])
                if not seen or seen[-1] != v:
                    seen.append(v)
        return seen

    def move_calls(self) -> int:
        if self.name == "mock":
            return len([c for c in self.driver.calls if c[0] == "move"])
        return len([c for c in self._fake.calls if c.name == "move"])
