"""Flatten a program into timed steps (feeds the timeline and the 3D preview)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.drivers import timings

from .model import ActionStep, OnStartTrigger, Program, RepeatStep, Step, WaitStep

MAX_PLANNED_STEPS = 2000


@dataclass
class PlannedStep:
    id: str
    trigger_id: str
    kind: str  # action name, or "wait"
    params: dict[str, Any]
    t_start: float
    t_end: float
    iteration: list[int] = field(default_factory=list)  # repeat indexes, outermost first


def action_duration(step: ActionStep) -> float:
    a, p = step.action, step.params
    if a == "stand_up":
        return timings.STAND_UP_S
    if a == "sit_down":
        return timings.SIT_DOWN_S
    if a in ("walk", "turn"):
        return float(p.get("seconds", 0) or 0)
    if a == "gesture":
        return timings.GESTURE_S.get(str(p.get("name")), 0.0)
    if a == "set_light":
        return timings.LIGHT_S
    if a == "play_sound":
        return timings.SOUND_S
    return 0.0


def body_duration(body: list[Step]) -> float:
    """Total seconds, computed without expanding repeats."""
    total = 0.0
    for step in body:
        if isinstance(step, ActionStep):
            total += action_duration(step)
        elif isinstance(step, WaitStep):
            total += max(step.seconds, 0.0)
        elif isinstance(step, RepeatStep):
            total += max(step.times, 0) * body_duration(step.body)
    return total


def plan_body(body: list[Step], trigger_id: str, t0: float = 0.0) -> list[PlannedStep]:
    out: list[PlannedStep] = []

    def walk(steps: list[Step], t: float, path: list[int]) -> float:
        for step in steps:
            if len(out) > MAX_PLANNED_STEPS:
                raise ValueError("Program expands to too many steps")
            if isinstance(step, RepeatStep):
                for i in range(max(step.times, 0)):
                    t = walk(step.body, t, path + [i])
            else:
                dur = body_duration([step])
                kind = step.action if isinstance(step, ActionStep) else "wait"
                params = dict(step.params) if isinstance(step, ActionStep) else {"seconds": step.seconds}
                out.append(PlannedStep(step.id, trigger_id, kind, params, t, t + dur, list(path)))
                t += dur
        return t

    walk(body, t0, [])
    return out


def plan_program(program: Program) -> list[PlannedStep]:
    """Plan the on_start triggers back to back; voice triggers are planned separately."""
    steps: list[PlannedStep] = []
    t = 0.0
    for trig in program.triggers:
        if isinstance(trig, OnStartTrigger):
            part = plan_body(trig.body, trig.id, t)
            steps.extend(part)
            if part:
                t = part[-1].t_end
    return steps


def plan_trigger(program: Program, trigger_id: str) -> list[PlannedStep]:
    for trig in program.triggers:
        if trig.id == trigger_id:
            return plan_body(trig.body, trig.id)
    raise KeyError(trigger_id)
