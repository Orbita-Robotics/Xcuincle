"""Fires the estop if the operator heartbeat stops or the connection drops."""
from __future__ import annotations

import asyncio
import time
from typing import Awaitable, Callable


class Watchdog:
    def __init__(self, on_timeout: Callable[[str], Awaitable[None]], timeout_s: float = 1.0):
        self.on_timeout = on_timeout
        self.timeout_s = timeout_s
        self._last_beat = time.monotonic()
        self._task: asyncio.Task | None = None
        self._fired = False

    def beat(self) -> None:
        self._last_beat = time.monotonic()
        self._fired = False

    def start(self) -> None:
        self.beat()
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None

    async def connection_lost(self) -> None:
        await self._fire("connection_lost")

    async def _fire(self, reason: str) -> None:
        if self._fired:
            return
        self._fired = True
        await self.on_timeout(reason)

    async def _loop(self) -> None:
        interval = self.timeout_s / 5
        while True:
            await asyncio.sleep(interval)
            if time.monotonic() - self._last_beat > self.timeout_s:
                await self._fire("heartbeat_timeout")
