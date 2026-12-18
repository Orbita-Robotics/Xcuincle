"""Offline kinematic simulation of a program: pose frames for the 3D preview.

Uses the same limits and integration as MockDriver, but in simulated time, so
previewing never touches the robot.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings, get_settings
from app.drivers.base import RobotState
from app.drivers.kinematics import integrate
from app.safety import limits

from .model import Program
from .planner import PlannedStep, plan_program, plan_trigger


@dataclass
class Frame:
    t: float
    x: float
    y: float
    yaw: float
    mode: str
    light: int
    step_id: str | None
    gesture: str | None = None

    def as_dict(self) -> dict:
        return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in self.__dict__.items()}


def simulate(
    program: Program, trigger_id: str | None = None, hz: float = 20.0, settings: Settings | None = None
) -> list[Frame]:
    s = settings or get_settings()
    steps: list[PlannedStep] = plan_trigger(program, trigger_id) if trigger_id else plan_program(program)
    state = RobotState(mode="sitting", connected=True)
    dt = 1.0 / hz
    frames: list[Frame] = []

    gesture: str | None = None

    def snap(t: float, step_id: str | None) -> None:
        frames.append(Frame(t, state.x, state.y, state.yaw, state.mode, state.light, step_id, gesture))

    t = 0.0
    snap(t, None)
    for step in steps:
        vel = (0.0, 0.0, 0.0)
        if step.kind == "walk":
            vel = limits.walk_velocity(str(step.params.get("direction")), _num(step.params.get("speed")), s)
        elif step.kind == "turn":
            vel = limits.turn_velocity(str(step.params.get("direction")), _num(step.params.get("speed")), s)
        mode_during = {"walk": "moving", "turn": "moving", "gesture": "gesture"}.get(step.kind)
        if step.kind == "set_light":
            state.light = limits.clamp_light(int(step.params.get("level", 0)))
        duration = limits.clamp_duration(step.t_end - step.t_start, s) if step.kind in ("walk", "turn", "wait") \
            else step.t_end - step.t_start
        if mode_during:
            state.mode = mode_during
        if step.kind == "stand_up":
            state.mode = "standing"  # posture changes at the start of the step (the preview animates it)
        elif step.kind == "sit_down":
            state.mode = "sitting"
        gesture = str(step.params.get("name")) if step.kind == "gesture" else None
        elapsed = 0.0
        while elapsed < duration - 1e-9:
            d = min(dt, duration - elapsed)
            integrate(state, *vel, d)
            elapsed += d
            t += d
            snap(t, step.id)
        if mode_during:
            state.mode = "standing"
        gesture = None
        snap(t, step.id)
    return frames


def _num(v: object) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
