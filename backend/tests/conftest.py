import copy

import pytest

from app.program.model import Program

EXAMPLE = {
    "version": 1,
    "robot": "go2",
    "name": "Welcome",
    "team": "Team",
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


@pytest.fixture
def example_dict():
    return copy.deepcopy(EXAMPLE)


@pytest.fixture
def example(example_dict):
    return Program.model_validate(example_dict)


@pytest.fixture(scope="session")
def _fake_robot_session():
    """One fake Go2 on DDS domain 1 / lo for the whole test run (the SDK factory is a singleton)."""
    pytest.importorskip("unitree_sdk2py")
    from app.drivers.fake_sport_server import FakeRobot

    return FakeRobot().start(domain=1, iface="lo")


@pytest.fixture
def fake_robot(_fake_robot_session):
    _fake_robot_session.reset()
    _fake_robot_session.gesture_blocks = False
    _fake_robot_session.time_scale = 1.0
    return _fake_robot_session


@pytest.fixture(params=["mock", "go2"])
async def harness(request):
    """The same behaviour suite runs against MockDriver and Go2SdkDriver + fake DDS server."""
    from tests.contract.harness import SCALE, Harness

    if request.param == "mock":
        from app.drivers.mock import MockDriver

        driver = MockDriver(time_scale=SCALE)
        await driver.connect()
        yield Harness("mock", driver, pose_tolerance=0.05)
        await driver.disconnect()
    else:
        fake = request.getfixturevalue("fake_robot")
        from app.drivers.go2_sdk import Go2SdkDriver

        fake.time_scale = SCALE
        driver = Go2SdkDriver(iface="lo", domain_id=1, time_scale=SCALE, timeout_s=5.0)
        await driver.connect()
        yield Harness("go2", driver, pose_tolerance=0.15, _fake=fake)
        await driver.disconnect()
