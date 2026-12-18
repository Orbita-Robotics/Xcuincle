"""Emergency stop: cancel the interpreter, then stop the robot. Never damps."""
from __future__ import annotations

import asyncio
import time
from typing import Any, Awaitable, Callable

from app.drivers.base import RobotDriver
from app.program.interpreter import Interpreter

Emit = Callable[[dict[str, Any]], Awaitable[None]]


class EStop:
    def __init__(self, driver: RobotDriver, interpreter: Interpreter, emit: Emit | None = None):
        self.driver = driver
        self.interpreter = interpreter
        self.emit = emit
        self.triggered_count = 0
        self.last_latency_s: float | None = None

    async def trigger(self, reason: str = "operator") -> None:
        t0 = time.monotonic()
        self.triggered_count += 1
        task = self.interpreter.cancel_nowait()
        # Stop first, in parallel with the task unwinding: this is the safety-critical call.
        await self.driver.stop()
        self.last_latency_s = time.monotonic() - t0
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)
        if self.emit is not None:
            await self.emit({"type": "estop", "reason": reason})
