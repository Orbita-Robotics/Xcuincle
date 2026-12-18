"""In-memory queue of programs submitted by teams."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.program.model import Program

PENDING, APPROVED, REJECTED, RUNNING, DONE, FAILED, CANCELLED = (
    "pending", "approved", "rejected", "running", "done", "failed", "cancelled",
)


class QueueError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class QueueItem:
    program: Program
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    status: str = PENDING
    submitted_at: float = field(default_factory=time.time)

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.program.name,
            "team": self.program.team,
            "status": self.status,
            "submitted_at": self.submitted_at,
            "program": self.program.model_dump(mode="json", exclude_none=True),
        }


class ProgramQueue:
    def __init__(self) -> None:
        self._items: dict[str, QueueItem] = {}

    def submit(self, program: Program) -> QueueItem:
        item = QueueItem(program)
        self._items[item.id] = item
        return item

    def get(self, item_id: str) -> QueueItem:
        try:
            return self._items[item_id]
        except KeyError:
            raise QueueError("not_found", "Item not found") from None

    def list(self) -> list[QueueItem]:
        return sorted(self._items.values(), key=lambda i: i.submitted_at)

    def _transition(self, item_id: str, allowed: set[str], new: str) -> QueueItem:
        item = self.get(item_id)
        if item.status not in allowed:
            raise QueueError("bad_state", f"Cannot go from {item.status} to {new}")
        item.status = new
        return item

    def approve(self, item_id: str) -> QueueItem:
        return self._transition(item_id, {PENDING}, APPROVED)

    def reject(self, item_id: str) -> QueueItem:
        return self._transition(item_id, {PENDING, APPROVED}, REJECTED)

    def mark_running(self, item_id: str) -> QueueItem:
        return self._transition(item_id, {APPROVED, DONE, FAILED, CANCELLED}, RUNNING)

    def finish(self, item_id: str, status: str) -> None:
        item = self._items.get(item_id)
        if item and item.status == RUNNING:
            item.status = status
