import asyncio
import time

from app.config import Settings
from app.drivers.mock import MockDriver
from app.program.interpreter import Interpreter
from app.program.model import Program
from app.safety.estop import EStop
from app.safety.watchdog import Watchdog

WALK = {
    "version": 1, "robot": "go2", "name": "w",
    "triggers": [{"id": "t", "type": "on_start", "body": [
        {"id": "w", "type": "action", "action": "walk", "params": {"direction": "forward", "seconds": 5}},
    ]}],
}


async def setup():
    driver = MockDriver(time_scale=1.0)
    await driver.connect()
    interp = Interpreter(driver, Settings())
    events = []

    async def emit(e):
        events.append(e)

    return driver, interp, EStop(driver, interp, emit), events


async def test_estop_mid_walk_reaches_driver_under_100ms():
    driver, interp, estop, events = await setup()
    interp.start(Program.model_validate(WALK))
    await asyncio.sleep(0.3)
    stops_before = driver.stop_calls
    t0 = time.monotonic()
    await estop.trigger()
    assert estop.last_latency_s < 0.1
    assert time.monotonic() - t0 < 0.2
    assert driver.stop_calls > stops_before
    assert not interp.running
    assert {"type": "estop", "reason": "operator"} in events
    assert driver.state().x < 0.5 * 5  # did not finish the walk


async def test_stop_twice_does_not_raise():
    driver, *_ = await setup()
    await driver.stop()
    await driver.stop()


async def test_estop_with_nothing_running_is_safe():
    driver, interp, estop, _ = await setup()
    await estop.trigger()
    await estop.trigger()
    assert driver.stop_calls == 2


async def test_missing_heartbeat_triggers_estop():
    driver, interp, estop, events = await setup()
    interp.start(Program.model_validate(WALK))
    wd = Watchdog(estop.trigger, timeout_s=0.3)
    wd.start()
    await asyncio.sleep(0.15)
    wd.beat()  # still alive
    assert estop.triggered_count == 0
    await asyncio.sleep(0.7)  # heartbeat stops
    await wd.stop()
    assert estop.triggered_count == 1  # fires once, not repeatedly
    assert {"type": "estop", "reason": "heartbeat_timeout"} in events
    assert not interp.running


async def test_connection_lost_triggers_estop():
    driver, interp, estop, events = await setup()
    wd = Watchdog(estop.trigger, timeout_s=1.0)
    await wd.connection_lost()
    await wd.connection_lost()
    assert estop.triggered_count == 1
    assert {"type": "estop", "reason": "connection_lost"} in events
