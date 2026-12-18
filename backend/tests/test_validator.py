import copy

from app.config import Settings
from app.program.model import Program
from app.program.validator import validate_program

S = Settings()


def check(d):
    return validate_program(Program.model_validate(d), S)


def body(d):
    return d["triggers"][0]["body"]


def test_example_is_valid(example):
    assert validate_program(example, S) == []


def test_front_flip_rejected_with_block_id(example_dict):
    body(example_dict)[0] = {"id": "x", "type": "action", "action": "front_flip"}
    errs = check(example_dict)
    assert [(e.id, e.code) for e in errs] == [("x", "forbidden_action")]
    assert "front_flip" in errs[0].message


def test_unknown_action_and_gesture(example_dict):
    body(example_dict)[0] = {"id": "a", "type": "action", "action": "fly"}
    body(example_dict)[2] = {"id": "b", "type": "action", "action": "gesture", "params": {"name": "pounce"}}
    codes = {e.id: e.code for e in check(example_dict)}
    assert codes == {"a": "unknown_action", "b": "forbidden_action"}


def test_step_and_program_limits(example_dict):
    body(example_dict)[1]["params"]["seconds"] = 9
    assert [e.code for e in check(example_dict)] == ["step_too_long"]
    d = copy.deepcopy(example_dict)
    body(d)[1]["params"]["seconds"] = 3
    body(d)[3]["times"] = 5  # 5 * 13s of dance -> well over 60s
    assert [e.code for e in check(d)] == ["program_too_long"]


def test_repeat_limit_and_depth(example_dict):
    body(example_dict)[3]["times"] = 6
    assert [e.code for e in check(example_dict)] == ["repeat_too_many"]
    inner = {"id": "r3", "type": "repeat", "times": 1, "body": [{"id": "w", "type": "wait", "seconds": 1}]}
    nested = {"id": "r2", "type": "repeat", "times": 1, "body": [inner]}
    deep = {"id": "r1", "type": "repeat", "times": 1, "body": [{"id": "r0", "type": "repeat", "times": 1, "body": [nested]}]}
    example_dict["triggers"][1]["body"] = [deep]
    assert "too_deep" in {e.code for e in check(example_dict)}


def test_duplicate_ids_and_empty_phrase(example_dict):
    example_dict["triggers"][1]["body"][0]["id"] = "s1"
    example_dict["triggers"][1]["phrase"] = "  "
    codes = sorted(e.code for e in check(example_dict))
    assert codes == ["duplicate_id", "empty_phrase"]


def test_bad_params_are_reported(example_dict):
    body(example_dict)[1]["params"] = {"direction": "up", "seconds": -1}
    assert sorted(e.code for e in check(example_dict)) == ["bad_param", "bad_seconds"]
