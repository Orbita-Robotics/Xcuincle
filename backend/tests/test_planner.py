import pytest

from app.drivers import timings
from app.program.planner import plan_program, plan_trigger


def test_plan_has_contiguous_times(example):
    steps = plan_program(example)
    assert steps[0].t_start == 0
    for a, b in zip(steps, steps[1:]):
        assert b.t_start == pytest.approx(a.t_end)


def test_repeat_is_expanded_with_iteration_index(example):
    steps = plan_program(example)
    dance = [s for s in steps if s.id == "s5"]
    assert [s.iteration for s in dance] == [[0], [1]]


def test_total_duration(example):
    expected = (
        timings.STAND_UP_S + 3 + timings.GESTURE_S["hello"]
        + 2 * (timings.GESTURE_S["dance1"] + 1) + timings.SIT_DOWN_S
    )
    assert plan_program(example)[-1].t_end == pytest.approx(expected)


def test_voice_trigger_plan(example):
    steps = plan_trigger(example, "t2")
    assert [s.id for s in steps] == ["s8", "s9"]
    assert steps[0].t_start == 0
