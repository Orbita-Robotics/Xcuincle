import json
from pathlib import Path

import jsonschema
import pytest

from app.program.model import Program

SCHEMA = json.loads((Path(__file__).parents[2] / "shared" / "program.schema.json").read_text())

EXAMPLE = {
    "version": 1,
    "robot": "go2",
    "name": "Coreografía de bienvenida",
    "team": "Equipo Coyotes",
    "triggers": [
        {"id": "t1", "type": "on_start", "body": [
            {"id": "s1", "type": "action", "action": "stand_up"},
            {"id": "s2", "type": "action", "action": "walk", "params": {"direction": "forward", "seconds": 3}},
            {"id": "s3", "type": "action", "action": "gesture", "params": {"name": "hello"}},
            {"id": "s4", "type": "repeat", "times": 2, "body": [
                {"id": "s5", "type": "action", "action": "gesture", "params": {"name": "dance1"}},
                {"id": "s6", "type": "wait", "seconds": 1},
            ]},
            {"id": "s7", "type": "action", "action": "sit_down"},
        ]},
        {"id": "t2", "type": "on_voice", "phrase": "dame la pata", "body": [
            {"id": "s8", "type": "action", "action": "gesture", "params": {"name": "hello"}},
            {"id": "s9", "type": "action", "action": "play_sound", "params": {"sound_id": "ladrido_sofi"}},
        ]},
    ],
}


def test_example_matches_schema_and_model():
    jsonschema.validate(EXAMPLE, SCHEMA)
    program = Program.model_validate(EXAMPLE)
    assert program.triggers[0].body[3].type == "repeat"
    assert program.model_dump(exclude_none=True)["name"] == EXAMPLE["name"]


def test_schema_rejects_forbidden_action_but_model_parses_it():
    bad = json.loads(json.dumps(EXAMPLE))
    bad["triggers"][0]["body"][0] = {"id": "x", "type": "action", "action": "front_flip"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, SCHEMA)
    # The model stays lenient so the validator can point at block "x".
    assert Program.model_validate(bad).triggers[0].body[0].action == "front_flip"


def test_model_rejects_unknown_step_type():
    bad = json.loads(json.dumps(EXAMPLE))
    bad["triggers"][0]["body"][0] = {"id": "x", "type": "jump"}
    with pytest.raises(Exception):
        Program.model_validate(bad)
