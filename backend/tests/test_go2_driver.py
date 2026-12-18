"""Go2SdkDriver behaviours that only make sense for the real driver."""
import asyncio
import sys

import pytest

from app.drivers.base import DriverError
from app.drivers.factory import create_driver
from app.drivers.go2_sdk import GESTURE_METHODS, Go2SdkDriver, translate_code
from app.config import Settings


def test_error_codes_translate_to_spanish():
    assert "no respondió" in translate_code(3104)
    assert "cable" in translate_code(3102)
    assert "9999" in translate_code(9999)


def test_no_forbidden_gesture_is_mapped():
    assert not {"front_flip", "back_flip", "left_flip", "handstand", "front_jump", "front_pounce"} & set(GESTURE_METHODS)


async def test_missing_sdk_gives_a_clear_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "unitree_sdk2py", None)
    monkeypatch.setitem(sys.modules, "unitree_sdk2py.core.channel", None)
    d = Go2SdkDriver()
    with pytest.raises(DriverError, match="SDK"):
        await d.connect()
    assert d.state().connected is False


def test_factory_refuses_go2_without_sdk(monkeypatch):
    import importlib.util

    monkeypatch.setattr(importlib.util, "find_spec", lambda name, *a: None)
    with pytest.raises(RuntimeError, match="unitree_sdk2py"):
        create_driver(Settings(driver="go2"))


def test_factory_default_is_mock():
    assert type(create_driver(Settings())).__name__ == "MockDriver"


async def test_commands_before_connect_fail_cleanly():
    d = Go2SdkDriver()
    with pytest.raises(DriverError, match="no está conectado"):
        await d.stand_up()
    await d.stop()  # stop never raises, even when not connected


# -- the tests below talk to the fake robot over DDS ------------------------------------

@pytest.fixture
async def driver(fake_robot):
    pytest.importorskip("unitree_sdk2py")
    d = Go2SdkDriver(iface="lo", domain_id=1, time_scale=20.0, timeout_s=5.0)
    await d.connect()
    yield d
    await d.disconnect()


async def test_robot_error_becomes_a_clear_driver_error(fake_robot, driver):
    fake_robot.fail_next(1016, 3104)  # Hello -> timeout
    with pytest.raises(DriverError) as exc:
        await driver.gesture("hello")
    assert "no respondió" in str(exc.value)
    assert exc.value.code == 3104
    assert driver.state().last_error == str(exc.value)
    assert driver.state().mode != "gesture"


async def test_blocking_gestures_are_not_waited_twice(fake_robot, driver):
    fake_robot.gesture_blocks = True
    fake_robot.time_scale = 20.0
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    await driver.gesture("dance1")  # 12 simulated seconds
    assert loop.time() - t0 < 12 / 20 * 1.6  # real 0.6 s, not 0.6 + another 0.6


async def test_stop_error_is_recorded_not_raised(fake_robot, driver):
    fake_robot.fail_next(1003, 3204)
    await driver.stop()
    assert "rechazó" in (driver.state().last_error or "")


async def test_state_comes_from_dds_topics(fake_robot, driver):
    fake_robot.time_scale = 20.0
    await driver.stand_up()
    await driver.move(0.4, 0, 0, 2.0)
    await asyncio.sleep(0.4)
    s = driver.state()
    assert s.x == pytest.approx(0.8, abs=0.2)
    assert s.battery == 87
    assert driver.stop_calls >= 1


def test_whole_app_with_the_go2_driver_and_estop(fake_robot):
    """REST -> interpreter -> Go2SdkDriver -> DDS -> fake robot, and back with an estop."""
    import time

    from starlette.testclient import TestClient

    from app.main import create_app

    walk = {
        "version": 1, "robot": "go2", "name": "w",
        "triggers": [{"id": "t", "type": "on_start", "body": [
            {"id": "s1", "type": "action", "action": "stand_up"},
            {"id": "w", "type": "action", "action": "walk", "params": {"direction": "forward", "seconds": 5}},
        ]}],
    }
    driver = Go2SdkDriver(iface="lo", domain_id=1, timeout_s=5.0)
    with TestClient(create_app(Settings(driver="go2", dds_domain=1, iface="lo"), driver)) as c:
        item = c.post("/queue", json=walk).json()
        c.post(f"/queue/{item['id']}/approve")
        c.post(f"/queue/{item['id']}/run")
        deadline = time.time() + 10
        while "move" not in fake_robot.names("sport") and time.time() < deadline:
            time.sleep(0.05)
        assert "move" in fake_robot.names("sport")
        t0 = time.monotonic()
        assert c.post("/estop").json() == {"ok": True}
        latency = time.monotonic() - t0
        names = fake_robot.names("sport")
        assert names[-1] == "stopmove"
        assert latency < 0.5  # includes the DDS round trip and the task unwinding
        assert c.get("/queue").json()[0]["status"] == "cancelled"
        n = len(names)
        time.sleep(0.5)
        assert "move" not in fake_robot.names("sport")[n:]  # nothing is sent after the stop
