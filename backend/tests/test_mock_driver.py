import asyncio
import math

import pytest

from app.drivers.base import DriverError, RobotDriver
from app.drivers.mock import MockDriver


@pytest.fixture
async def driver():
    d = MockDriver(time_scale=200)
    await d.connect()
    return d


def test_mock_satisfies_protocol():
    assert isinstance(MockDriver(), RobotDriver)


async def test_walk_forward_integrates_pose(driver):
    await driver.move(0.3, 0, 0, 3.0)
    s = driver.state()
    assert s.x == pytest.approx(0.9, rel=0.05)
    assert s.y == pytest.approx(0.0, abs=1e-6)
    assert driver.stop_calls == 1


async def test_turn_then_walk_follows_heading(driver):
    await driver.move(0, 0, 1.0, math.pi / 2)  # 90 degrees left at the 1 rad/s limit
    await driver.move(0.5, 0, 0, 2.0)
    s = driver.state()
    assert s.yaw == pytest.approx(math.pi / 2, rel=0.05)
    assert s.y == pytest.approx(1.0, rel=0.05)
    assert s.x == pytest.approx(0.0, abs=0.05)


async def test_cancel_mid_move_stops_and_keeps_partial_pose():
    d = MockDriver(time_scale=1.0)
    await d.connect()
    task = asyncio.create_task(d.move(0.5, 0, 0, 5.0))
    await asyncio.sleep(0.3)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert d.stop_calls >= 1
    assert 0 < d.state().x < 1.0


async def test_stop_is_idempotent(driver):
    await driver.stop()
    await driver.stop()
    assert driver.state().mode in ("sitting", "standing")


async def test_commands_require_connection():
    d = MockDriver(time_scale=200)
    with pytest.raises(DriverError):
        await d.stand_up()


async def test_unknown_gesture_rejected(driver):
    with pytest.raises(DriverError):
        await driver.gesture("front_flip")


async def test_driver_level_clamp(driver):
    await driver.move(2.0, -3.0, 9.0, 99.0)
    _, vx, vy, vyaw, dur = [c for c in driver.calls if c[0] == "move"][0]
    assert (vx, vy, vyaw, dur) == (0.5, -0.5, 1.0, 5.0)
