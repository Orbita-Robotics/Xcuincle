"""Async, cancellable program executor. Talks only to RobotDriver."""
from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from app.config import Settings, get_settings
from app.drivers.base import DriverError, RobotDriver
from app.safety import limits

from .model import ActionStep, OnStartTrigger, Program, RepeatStep, Step, Trigger, WaitStep

Emit = Callable[[dict[str, Any]], Awaitable[None]]
Sleep = Callable[[float], Awaitable[None]]


async def _noop_emit(_event: dict[str, Any]) -> None:
    return None


class Interpreter:
    def __init__(
        self,
        driver: RobotDriver,
        settings: Settings | None = None,
        emit: Emit | None = None,
        sleep: Sleep = asyncio.sleep,
    ):
        self.driver = driver
        self.settings = settings or get_settings()
        self.emit = emit or _noop_emit
        self._sleep = sleep
        self.task: asyncio.Task | None = None

    # -- control --------------------------------------------------------
    @property
    def running(self) -> bool:
        return self.task is not None and not self.task.done()

    def start(self, program: Program, trigger_id: str | None = None) -> asyncio.Task:
        """Run in the background. trigger_id=None runs all on_start triggers."""
        if self.running:
            raise RuntimeError("A program is already running")
        self.task = asyncio.create_task(self.run(program, trigger_id))
        return self.task

    def cancel_nowait(self) -> asyncio.Task | None:
        task = self.task
        if task is not None and not task.done():
            task.cancel()
        return task

    async def cancel(self) -> None:
        task = self.cancel_nowait()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)

    # -- execution ------------------------------------------------------
    async def run(self, program: Program, trigger_id: str | None = None) -> bool:
        triggers: list[Trigger]
        if trigger_id is None:
            triggers = [t for t in program.triggers if isinstance(t, OnStartTrigger)]
        else:
            triggers = [t for t in program.triggers if t.id == trigger_id]
        try:
            for trig in triggers:
                await self._run_body(trig.body, depth=1, path=[])
        except DriverError as exc:
            await self.driver.stop()
            await self.emit({"type": "error", "message": str(exc)})
            return False
        await self.emit({"type": "program_done"})
        return True

    async def _run_body(self, body: list[Step], depth: int, path: list[int]) -> None:
        for step in body:
            if isinstance(step, RepeatStep):
                if depth >= self.settings.max_depth:
                    continue  # defensive: the validator already rejects this
                times = int(limits.clamp(step.times, 0, self.settings.max_repeat))
                for i in range(times):
                    await self._run_body(step.body, depth + 1, path + [i])
                continue
            await self.emit({"type": "step_started", "id": step.id, "iteration": path})
            if isinstance(step, WaitStep):
                await self._sleep(limits.clamp_duration(step.seconds, self.settings))
            elif (missing := self._missing_capability(step)) is not None:
                await self.emit({"type": "step_skipped", "id": step.id, "missing": missing})
            else:
                await self._do_action(step)
            await self.emit({"type": "step_finished", "id": step.id, "iteration": path})

    def _missing_capability(self, step: ActionStep) -> str | None:
        a, p = step.action, step.params
        needed = {
            "walk": "walk", "turn": "turn", "set_light": "light", "play_sound": "sound",
        }.get(a)
        if a == "gesture":
            needed = f"gesture:{p.get('name')}"
        return needed if needed and needed not in self.driver.capabilities else None

    async def _do_action(self, step: ActionStep) -> None:
        s, p, d = self.settings, step.params, self.driver
        a = step.action
        if a == "stand_up":
            await d.stand_up()
        elif a == "sit_down":
            await d.sit_down()
        elif a == "walk":
            vx, vy, vyaw = limits.walk_velocity(str(p.get("direction")), _num(p.get("speed")), s)
            await d.move(vx, vy, vyaw, limits.clamp_duration(_num(p.get("seconds")) or 0.0, s))
        elif a == "turn":
            vx, vy, vyaw = limits.turn_velocity(str(p.get("direction")), _num(p.get("speed")), s)
            await d.move(vx, vy, vyaw, limits.clamp_duration(_num(p.get("seconds")) or 0.0, s))
        elif a == "gesture":
            await d.gesture(str(p.get("name")))
        elif a == "set_light":
            await d.set_light(limits.clamp_light(int(_num(p.get("level")) or 0)))
        elif a == "play_sound":
            await d.play_sound(str(p.get("sound_id")))
        else:
            raise DriverError(f"Action not allowed: {a}")


def _num(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)
