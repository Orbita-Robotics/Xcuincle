import asyncio

import pytest

from app.drivers.mock import MockDriver
from scripts import check_network, smoke_real

IP_OUT = "2: enp3s0    inet 192.168.123.99/24 brd 192.168.123.255 scope global enp3s0\n"


# -- check_network ----------------------------------------------------------------------

def test_parse_ipv4_addrs():
    assert check_network.parse_ipv4_addrs(IP_OUT) == ["192.168.123.99"]
    assert check_network.parse_ipv4_addrs("") == []


def test_ip_check_accepts_robot_subnet_and_rejects_others():
    assert check_network.check_ip("enp3s0", lambda cmd: IP_OUT).ok
    bad = check_network.check_ip("enp3s0", lambda cmd: "inet 10.0.0.5/24")
    assert not bad.ok and "192.168.123.99/24" in bad.detail  # tells the operator what to set


def test_ping_check_uses_the_runner():
    assert check_network.check_ping("192.168.123.161", lambda cmd: "ok").ok

    def boom(cmd):
        raise RuntimeError

    assert not check_network.check_ping("192.168.123.161", boom).ok


def test_interface_checks_with_a_fake_sysfs(tmp_path):
    (tmp_path / "eth9").mkdir()
    (tmp_path / "eth9" / "carrier").write_text("1\n")
    assert check_network.check_interface_exists("eth9", str(tmp_path)).ok
    assert check_network.check_link_up("eth9", str(tmp_path)).ok
    missing = check_network.check_interface_exists("enp3s0", str(tmp_path))
    assert not missing.ok and "eth9" in missing.detail


def test_dry_run_lists_checks_and_touches_nothing():
    lines: list[str] = []

    def runner(cmd):
        raise AssertionError("dry run must not run commands")

    assert check_network.main(["--dry-run"], runner, lines.append) == 0
    assert any("DRY RUN" in l for l in lines)
    assert sum(1 for l in lines if l.strip()[:2] in {f"{i}." for i in range(1, 9)}) == 5


def test_missing_interface_fails_fast():
    lines: list[str] = []
    code = check_network.main(["--iface", "definitely-not-an-iface"], lambda c: "", lines.append)
    assert code == 1
    assert any("FAIL" in l for l in lines) and not any("ping" in l.lower() for l in lines)


# -- smoke_real -------------------------------------------------------------------------

async def _smoke(answers):
    driver = MockDriver(time_scale=200)
    prompts = []
    it = iter(answers)

    def confirm(prompt):
        prompts.append(prompt)
        return next(it)

    ok = await smoke_real.run_smoke(driver, confirm, lambda _m: None)
    return ok, driver, prompts


async def test_smoke_runs_all_steps_when_confirmed():
    ok, driver, prompts = await _smoke([True] * 5)
    assert ok and len(prompts) == 5  # one confirmation per step
    names = [c[0] for c in driver.calls]
    assert names[0] == "stand_up" and names[-1] == "sit_down"
    assert ("move", 0.2, 0.0, 0.0, 1.5) in driver.calls


async def test_smoke_asks_before_every_step_and_stops_on_no():
    ok, driver, prompts = await _smoke([True, True, False])
    assert not ok and len(prompts) == 3
    names = [c[0] for c in driver.calls]
    assert "move" not in names and "sit_down" not in names
    assert names[-1] == "stop"
    assert "WALK FORWARD" in prompts[2] and "[y/N]" in prompts[2]


def test_dry_run_main_with_yes():
    assert smoke_real.main(["--dry-run", "--yes"], out=lambda _m: None) == 0


def test_dry_run_main_declining_exits_nonzero():
    assert smoke_real.main(["--dry-run"], input_fn=lambda _p: "n", out=lambda _m: None) == 1


def test_yes_is_refused_on_the_real_robot():
    assert smoke_real.main(["--yes"], out=lambda _m: None) == 2
