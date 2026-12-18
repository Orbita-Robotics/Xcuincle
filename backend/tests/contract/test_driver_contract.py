"""Behaviour contract: every RobotDriver must pass this same suite.

Runs against MockDriver and against Go2SdkDriver talking to the fake DDS server.
"""
import asyncio

import pytest

from app.config import Settings
from app.drivers.base import DriverError, RobotDriver
from app.program.interpreter import Interpreter
from app.program.model import Program


def test_satisfies_protocol(harness):
    assert isinstance(harness.driver, RobotDriver)


async def test_connected_state(harness):
    s = harness.driver.state()
    assert s.connected is True
    assert s.mode in ("sitting", "standing")
    await harness.driver.disconnect()
    assert harness.driver.state().connected is False


async def test_stand_up_then_sit_down(harness):
    d = harness.driver
    await d.stand_up()
    assert d.state().mode == "standing"
    await d.sit_down()
    assert d.state().mode == "sitting"
    assert harness.commands() == ["stand_up", "sit_down"]


async def test_move_resends_then_stops(harness):
    d = harness.driver
    await d.stand_up()
    await d.move(0.3, 0.0, 0.0, 2.0)
    await harness.settle()
    assert harness.commands() == ["stand_up", "move", "stop"]
    assert harness.velocities() == [(0.3, 0.0, 0.0)]
    assert d.state().x == pytest.approx(0.6, abs=harness.pose_tolerance)
    assert d.state().y == pytest.approx(0.0, abs=harness.pose_tolerance)
    assert d.state().mode in ("standing",)


async def test_move_is_resent_periodically_on_the_real_driver(harness):
    if harness.name != "go2":
        pytest.skip("only the SDK driver has to resend Move")
    await harness.driver.stand_up()
    await harness.driver.move(0.2, 0, 0, 2.0)  # 2 simulated seconds at 10 Hz
    assert harness.move_calls() >= 15


async def test_driver_clamps_speed(harness):
    await harness.driver.stand_up()
    await harness.driver.move(2.0, -3.0, 9.0, 1.0)
    assert harness.velocities() == [(0.5, -0.5, 1.0)]


async def test_cancel_during_move_stops_the_robot(harness):
    d = harness.driver
    await d.stand_up()
    task = asyncio.create_task(d.move(0.3, 0, 0, 5.0))
    await harness.sleep(1.0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await harness.settle()
    assert harness.commands()[-1] == "stop"
    x = d.state().x
    await harness.sleep(2.0)
    assert d.state().x == pytest.approx(x, abs=0.02)  # no longer moving
    assert 0 < x < 0.3 * 5.0


async def test_stop_is_idempotent(harness):
    await harness.driver.stop()
    await harness.driver.stop()
    await harness.driver.stop()


async def test_gesture(harness):
    d = harness.driver
    await d.stand_up()
    await d.gesture("hello")
    assert harness.commands() == ["stand_up", "gesture:hello"]
    assert d.state().mode == "standing"


@pytest.mark.parametrize("name", ["front_flip", "back_flip", "handstand", "front_pounce", "nope"])
async def test_forbidden_gestures_never_reach_the_robot(harness, name):
    with pytest.raises(DriverError):
        await harness.driver.gesture(name)
    assert harness.commands() == []


async def test_light_level_is_clamped(harness):
    await harness.driver.set_light(5)
    await harness.driver.set_light(99)
    assert harness.commands() == ["set_light:5", "set_light:10"]
    assert harness.driver.state().light == 10


async def test_audio_capability_is_honest(harness):
    d = harness.driver
    if "sound" in d.capabilities:
        await d.play_sound("ladrido_sofi")
    else:
        with pytest.raises(DriverError):
            await d.play_sound("ladrido_sofi")


async def test_full_program_end_to_end(harness, example):
    events = []

    async def emit(e):
        events.append(e)

    interp = Interpreter(harness.driver, Settings(), emit, sleep=harness.sleep)
    assert await interp.run(example) is True
    await harness.settle()
    assert events[-1] == {"type": "program_done"}
    cmds = harness.commands()
    assert cmds[0] == "stand_up" and cmds[-1] == "sit_down"
    assert cmds.count("gesture:dance1") == 2
    assert harness.driver.state().mode == "sitting"
    assert harness.driver.state().x == pytest.approx(0.9, abs=3 * harness.pose_tolerance)


async def test_program_with_unsupported_sound_is_skipped_not_failed(harness, example):
    events = []

    async def emit(e):
        events.append(e)

    interp = Interpreter(harness.driver, Settings(), emit, sleep=harness.sleep)
    await harness.driver.stand_up()
    assert await interp.run(example, "t2") is True  # hello + play_sound
    skipped = [e for e in events if e["type"] == "step_skipped"]
    assert bool(skipped) == ("sound" not in harness.driver.capabilities)
