import asyncio
import math

import pytest

from app.config import Settings
from app.drivers.mock import MockDriver
from app.program.interpreter import Interpreter
from app.program.model import Program
from app.program.planner import plan_program


async def make(time_scale=300.0, events=None):
    driver = MockDriver(time_scale=time_scale)
    await driver.connect()

    async def emit(e):
        if events is not None:
            events.append(e)

    async def fast_sleep(s):
        await asyncio.sleep(s / time_scale)

    return driver, Interpreter(driver, Settings(), emit, sleep=fast_sleep)


async def test_valid_program_runs_and_ends_at_expected_pose(example):
    events = []
    driver, interp = await make(events=events)
    assert await interp.run(example) is True
    s = driver.state()
    assert s.x == pytest.approx(0.3 * 3, rel=0.05)  # default walk speed 0.3 m/s for 3 s
    assert s.y == pytest.approx(0.0, abs=0.05)
    assert s.mode == "sitting"
    assert events[-1] == {"type": "program_done"}
    started = [e["id"] for e in events if e["type"] == "step_started"]
    assert started == [st.id for st in plan_program(example)]


async def test_velocity_above_limit_is_clamped(example_dict):
    example_dict["triggers"][0]["body"] = [
        {"id": "w", "type": "action", "action": "walk",
         "params": {"direction": "forward", "seconds": 1, "speed": 2.0}},
    ]
    driver, interp = await make()
    await interp.run(Program.model_validate(example_dict))
    move = next(c for c in driver.calls if c[0] == "move")
    assert move[1] == 0.5


async def test_voice_trigger_runs_only_that_trigger(example):
    driver, interp = await make()
    await interp.run(example, "t2")
    assert [c[0] for c in driver.calls] == ["gesture", "play_sound"]


async def test_cancel_stops_driver(example_dict):
    example_dict["triggers"][0]["body"] = [
        {"id": "w", "type": "action", "action": "walk", "params": {"direction": "forward", "seconds": 5}},
    ]
    driver, interp = await make(time_scale=1.0)
    interp.start(Program.model_validate(example_dict))
    await asyncio.sleep(0.2)
    await interp.cancel()
    assert not interp.running
    assert driver.stop_calls >= 1
    assert driver.state().x < 0.5 * 5


async def test_cannot_start_twice(example):
    driver, interp = await make(time_scale=1.0)
    interp.start(example)
    with pytest.raises(RuntimeError):
        interp.start(example)
    await interp.cancel()


async def test_steps_the_driver_cannot_do_are_skipped(example):
    events = []
    driver, interp = await make(events=events)
    driver.capabilities = driver.capabilities - {"sound"}
    await interp.run(example, "t2")
    assert [c[0] for c in driver.calls] == ["gesture"]  # play_sound was not called
    assert {"type": "step_skipped", "id": "s9", "missing": "sound"} in events
    assert events[-1] == {"type": "program_done"}
