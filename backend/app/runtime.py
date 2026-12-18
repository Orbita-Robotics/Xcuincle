"""Wires driver, interpreter, safety, queue and the WebSocket hub together."""
from __future__ import annotations

import asyncio
from dataclasses import asdict
from typing import Any

from fastapi import WebSocket

from app.config import Settings
from app.drivers.base import RobotDriver
from app.drivers.factory import create_driver
from app.operator import queue as q
from app.program.interpreter import Interpreter
from app.program.model import OnVoiceTrigger, Program
from app.safety.estop import EStop
from app.safety.watchdog import Watchdog
from app.voice import matcher


class Hub:
    def __init__(self) -> None:
        self.clients: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def broadcast(self, event: dict[str, Any]) -> None:
        async with self._lock:
            for ws in list(self.clients):
                try:
                    await ws.send_json(event)
                except Exception:
                    self.clients.discard(ws)


class Runtime:
    def __init__(self, settings: Settings, driver: RobotDriver | None = None):
        self.settings = settings
        self.driver = driver or create_driver(settings)
        self.hub = Hub()
        self.queue = q.ProgramQueue()
        self.voice_enabled = False
        self.active_item: q.QueueItem | None = None  # program whose voice triggers are live
        self.running_item: q.QueueItem | None = None
        scale = float(getattr(self.driver, "time_scale", 1.0))

        async def scaled_sleep(seconds: float) -> None:
            await asyncio.sleep(seconds / scale)

        self.interpreter = Interpreter(self.driver, settings, self._on_event, sleep=scaled_sleep)
        self.estop = EStop(self.driver, self.interpreter, self._on_estop)
        self.watchdog = Watchdog(self.estop.trigger, settings.heartbeat_timeout_s)
        self.operators = 0
        self._state_task: asyncio.Task | None = None

    # -- lifecycle ------------------------------------------------------
    async def startup(self) -> None:
        await self.driver.connect()
        self._state_task = asyncio.create_task(self._state_loop())

    async def shutdown(self) -> None:
        await self.watchdog.stop()
        await self.interpreter.cancel()
        if self._state_task:
            self._state_task.cancel()
            await asyncio.gather(self._state_task, return_exceptions=True)
        await self.driver.stop()
        await self.driver.disconnect()

    async def _state_loop(self) -> None:
        period = 1.0 / self.settings.state_hz
        while True:
            if self.hub.clients:
                await self.hub.broadcast({"type": "robot_state", **asdict(self.driver.state())})
            await asyncio.sleep(period)

    # -- events ---------------------------------------------------------
    async def _on_event(self, event: dict[str, Any]) -> None:
        item = self.running_item
        if item is not None:
            if event["type"] == "program_done":
                self.queue.finish(item.id, q.DONE)
                self.running_item = None
            elif event["type"] == "error":
                self.queue.finish(item.id, q.FAILED)
                self.running_item = None
        await self.hub.broadcast(event)

    async def _on_estop(self, event: dict[str, Any]) -> None:
        if self.running_item is not None:
            self.queue.finish(self.running_item.id, q.CANCELLED)
            self.running_item = None
        await self.hub.broadcast(event)

    # -- operator connection --------------------------------------------
    def operator_connected(self) -> None:
        self.operators += 1
        self.watchdog.start()

    async def operator_disconnected(self) -> None:
        self.operators = max(0, self.operators - 1)
        if self.operators == 0:
            await self.watchdog.stop()
            await self.watchdog.connection_lost()

    # -- running programs -----------------------------------------------
    def run_item(self, item_id: str) -> q.QueueItem:
        if self.interpreter.running:
            raise q.QueueError("busy", "A program is already running")
        item = self.queue.mark_running(item_id)
        self.running_item = item
        self.active_item = item
        self.interpreter.start(item.program)
        return item

    def dispatch_voice(self, text: str) -> dict[str, Any]:
        if not self.voice_enabled:
            raise q.QueueError("voice_off", "Voice mode is off")
        if self.interpreter.running:
            raise q.QueueError("busy", "A program is already running")
        program: Program | None = self.active_item.program if self.active_item else None
        if program is None:
            return {"matched": False}
        phrases = {t.id: t.phrase for t in program.triggers if isinstance(t, OnVoiceTrigger)}
        hit = matcher.match(text, phrases)
        if hit is None:
            return {"matched": False}
        trigger_id, score = hit
        self.interpreter.start(program, trigger_id)
        return {"matched": True, "trigger_id": trigger_id, "score": round(score, 3)}
