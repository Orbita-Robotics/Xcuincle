import pytest

from app.config import Settings
from app.drivers.mock import MockDriver
from app.program.interpreter import Interpreter
from app.program.planner import plan_program
from app.program.simulate import simulate

S = Settings()


def test_frames_are_ordered_and_cover_the_plan(example):
    frames = simulate(example, settings=S)
    assert frames[0].t == 0 and frames[0].mode == "sitting"
    assert all(b.t >= a.t for a, b in zip(frames, frames[1:]))
    assert frames[-1].t == pytest.approx(plan_program(example)[-1].t_end, abs=0.1)
    assert frames[-1].mode == "sitting"
    assert {"standing", "moving", "gesture"} <= {f.mode for f in frames}


async def test_final_pose_matches_the_mock_driver(example):
    import asyncio

    driver = MockDriver(time_scale=400)
    await driver.connect()

    async def fast(sec):
        await asyncio.sleep(sec / 400)

    await Interpreter(driver, S, sleep=fast).run(example)
    last = simulate(example, settings=S)[-1]
    real = driver.state()
    assert last.x == pytest.approx(real.x, abs=0.02)
    assert last.y == pytest.approx(real.y, abs=0.02)
    assert last.yaw == pytest.approx(real.yaw, abs=0.02)


def test_speed_is_clamped_in_simulation(example_dict):
    from app.program.model import Program

    example_dict["triggers"] = [{"id": "t", "type": "on_start", "body": [
        {"id": "w", "type": "action", "action": "walk",
         "params": {"direction": "forward", "seconds": 2, "speed": 5.0}},
    ]}]
    last = simulate(Program.model_validate(example_dict), settings=S)[-1]
    assert last.x == pytest.approx(0.5 * 2, rel=0.02)


def test_voice_trigger_simulation(example):
    frames = simulate(example, "t2", settings=S)
    assert frames[-1].t == pytest.approx(3.0 + 1.0, abs=0.1)


def test_gesture_name_and_posture_changes_at_step_start(example):
    frames = simulate(example, settings=S)
    assert {f.gesture for f in frames if f.mode == "gesture"} == {"hello", "dance1"}
    assert all(f.gesture is None for f in frames if f.mode != "gesture")
    first_stand = next(f for f in frames if f.step_id == "s1")
    assert first_stand.mode == "standing"  # not "sitting" until the step ends
