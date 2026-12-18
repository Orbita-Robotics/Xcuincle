"""Program validation. Errors are Spanish and keyed by block id."""
from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings, get_settings
from app.i18n.es import ERRORS

from .model import ActionStep, OnVoiceTrigger, Program, RepeatStep, Step, WaitStep
from .planner import body_duration

ALLOWED_ACTIONS = {"stand_up", "sit_down", "walk", "turn", "gesture", "set_light", "play_sound"}
FORBIDDEN_ACTIONS = {
    "front_flip", "back_flip", "left_flip", "right_flip", "flip",
    "front_jump", "jump", "front_pounce", "pounce", "handstand", "hand_stand",
}
ALLOWED_GESTURES = {"hello", "stretch", "content", "heart", "dance1", "dance2"}
WALK_DIRECTIONS = {"forward", "backward", "left", "right"}
TURN_DIRECTIONS = {"left", "right"}


@dataclass
class ValidationError:
    id: str
    code: str
    message: str

    def as_dict(self) -> dict:
        return {"id": self.id, "code": self.code, "message": self.message}


def validate_program(program: Program, settings: Settings | None = None) -> list[ValidationError]:
    s = settings or get_settings()
    errors: list[ValidationError] = []
    seen: set[str] = set()

    def err(id_: str, code: str, **kw) -> None:
        errors.append(ValidationError(id_, code, ERRORS[code].format(**kw)))

    def check_id(id_: str) -> None:
        if id_ in seen:
            err(id_, "duplicate_id", id=id_)
        seen.add(id_)

    def check_seconds(step_id: str, seconds: object) -> None:
        if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or seconds <= 0:
            err(step_id, "bad_seconds")
        elif seconds > s.max_step_s:
            err(step_id, "step_too_long", seconds=seconds, max=s.max_step_s)

    def check_action(step: ActionStep) -> None:
        a, p = step.action, step.params
        if a in FORBIDDEN_ACTIONS:
            err(step.id, "forbidden_action", action=a)
        elif a not in ALLOWED_ACTIONS:
            err(step.id, "unknown_action", action=a)
        elif a == "walk":
            if p.get("direction") not in WALK_DIRECTIONS:
                err(step.id, "bad_param", param="direction")
            check_seconds(step.id, p.get("seconds"))
        elif a == "turn":
            if p.get("direction") not in TURN_DIRECTIONS:
                err(step.id, "bad_param", param="direction")
            check_seconds(step.id, p.get("seconds"))
        elif a == "gesture":
            name = p.get("name")
            if name in FORBIDDEN_ACTIONS:
                err(step.id, "forbidden_action", action=name)
            elif name not in ALLOWED_GESTURES:
                err(step.id, "unknown_gesture", name=name)
        elif a == "set_light":
            lvl = p.get("level")
            if not isinstance(lvl, int) or isinstance(lvl, bool) or not 0 <= lvl <= 10:
                err(step.id, "bad_light")
        elif a == "play_sound":
            if not isinstance(p.get("sound_id"), str) or not p.get("sound_id"):
                err(step.id, "bad_param", param="sound_id")

    def walk(steps: list[Step], depth: int) -> None:
        for step in steps:
            check_id(step.id)
            if isinstance(step, ActionStep):
                check_action(step)
            elif isinstance(step, WaitStep):
                check_seconds(step.id, step.seconds)
            elif isinstance(step, RepeatStep):
                if step.times < 1:
                    err(step.id, "repeat_too_few")
                elif step.times > s.max_repeat:
                    err(step.id, "repeat_too_many", times=step.times, max=s.max_repeat)
                if depth + 1 > s.max_depth:
                    err(step.id, "too_deep", max=s.max_depth)
                else:
                    walk(step.body, depth + 1)

    if program.robot != "go2":
        err(program.triggers[0].id if program.triggers else "program", "bad_robot", robot=program.robot)

    for trig in program.triggers:
        check_id(trig.id)
        if isinstance(trig, OnVoiceTrigger) and not trig.phrase.strip():
            err(trig.id, "empty_phrase")
        before = len(errors)
        walk(trig.body, 1)
        if len(errors) == before:
            total = body_duration(trig.body)
            if total > s.max_program_s:
                err(trig.id, "program_too_long", seconds=total, max=s.max_program_s)
    return errors
