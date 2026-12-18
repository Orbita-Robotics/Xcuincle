"""The fake server is exercised with the SDK's own clients, exactly like the real robot would be."""
import time

import pytest

pytest.importorskip("unitree_sdk2py")

from unitree_sdk2py.go2.sport.sport_client import SportClient  # noqa: E402
from unitree_sdk2py.go2.vui.vui_client import VuiClient  # noqa: E402


@pytest.fixture
def clients(fake_robot):
    sport = SportClient()
    sport.SetTimeout(3.0)
    sport.Init()
    vui = VuiClient()
    vui.SetTimeout(3.0)
    vui.Init()
    time.sleep(0.5)
    return sport, vui


def test_sport_calls_are_recorded_with_params(fake_robot, clients):
    sport, vui = clients
    assert sport.StandUp() == 0
    assert sport.Hello() == 0
    assert sport.Move(0.3, 0.0, -0.2) == 0
    time.sleep(0.2)
    assert sport.StopMove() == 0
    assert vui.SetBrightness(7) == 0
    assert fake_robot.names("sport") == ["standup", "hello", "move", "stopmove"]
    move = [c for c in fake_robot.calls if c.name == "move"][0]
    assert move.params == {"x": 0.3, "y": 0.0, "z": -0.2}
    assert fake_robot.names("vui") == ["setbrightness"]
    assert fake_robot.brightness == 7


def test_injected_failure_comes_back_as_error_code(fake_robot, clients):
    sport, _ = clients
    fake_robot.fail_next(1016, 3204)
    assert sport.Hello() == 3204
    assert sport.Hello() == 0


def test_pose_integrates_move_and_stops_without_resend(fake_robot, clients):
    sport, _ = clients
    sport.StandUp()
    for _ in range(10):  # 1 s at 10 Hz
        sport.Move(0.4, 0, 0)
        time.sleep(0.1)
    sport.StopMove()
    assert fake_robot.x == pytest.approx(0.4, abs=0.1)
    x = fake_robot.x
    time.sleep(0.3)
    assert fake_robot.x == pytest.approx(x, abs=1e-6)  # stopped


def test_robot_times_out_if_move_is_not_resent(fake_robot, clients):
    sport, _ = clients
    sport.Move(0.4, 0, 0)
    time.sleep(1.5)
    x = fake_robot.x
    assert 0.1 < x < 0.5  # moved for ~1 s at most, then the fake dropped the velocity
    time.sleep(0.3)
    assert fake_robot.x == pytest.approx(x, abs=1e-6)
