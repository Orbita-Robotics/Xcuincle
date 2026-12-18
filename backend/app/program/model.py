"""Pydantic models aligned with shared/program.schema.json.

The models are intentionally lenient about action names and params: the JSON Schema
lists only whitelisted actions, but here `action` is a free string so the validator
can report a per-block error instead of failing the whole parse.
"""
from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ActionStep(_Base):
    id: str
    type: Literal["action"]
    action: str
    params: dict[str, Any] = Field(default_factory=dict)


class WaitStep(_Base):
    id: str
    type: Literal["wait"]
    seconds: float


class RepeatStep(_Base):
    id: str
    type: Literal["repeat"]
    times: int
    body: list["Step"]


Step = Annotated[Union[ActionStep, WaitStep, RepeatStep], Field(discriminator="type")]


class OnStartTrigger(_Base):
    id: str
    type: Literal["on_start"]
    body: list[Step]


class OnVoiceTrigger(_Base):
    id: str
    type: Literal["on_voice"]
    phrase: str
    body: list[Step]


Trigger = Annotated[Union[OnStartTrigger, OnVoiceTrigger], Field(discriminator="type")]


class Program(_Base):
    version: Literal[1]
    robot: str
    name: str
    team: str | None = None
    triggers: list[Trigger]


RepeatStep.model_rebuild()
Program.model_rebuild()
