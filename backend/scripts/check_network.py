"""Check the laptop <-> robot network before touching the robot.

    python -m scripts.check_network --iface enp3s0
    python -m scripts.check_network --iface enp3s0 --dry-run   # only list what would be checked

Exit code 0 only if every check passes.
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from typing import Callable

ROBOT_SUBNET = ipaddress.ip_network("192.168.123.0/24")
DEFAULT_ROBOT_IP = "192.168.123.161"
SUGGESTED_IP = "192.168.123.99/24"


@dataclass
class Result:
    ok: bool
    detail: str


def parse_ipv4_addrs(ip_output: str) -> list[str]:
    """Addresses from `ip -4 -o addr show dev X` output."""
    return re.findall(r"inet (\d+\.\d+\.\d+\.\d+)/\d+", ip_output)


def check_interface_exists(iface: str, sys_net: str = "/sys/class/net") -> Result:
    if os.path.isdir(os.path.join(sys_net, iface)):
        return Result(True, f"{iface} exists")
    names = ", ".join(sorted(os.listdir(sys_net))) if os.path.isdir(sys_net) else "?"
    return Result(False, f"{iface} not found. Interfaces here: {names}")


def check_link_up(iface: str, sys_net: str = "/sys/class/net") -> Result:
    try:
        carrier = open(os.path.join(sys_net, iface, "carrier")).read().strip()
    except OSError:
        return Result(False, f"{iface} is down or has no cable (no carrier)")
    return Result(carrier == "1", "cable connected" if carrier == "1" else "no cable detected")


def check_ip(iface: str, run: Callable[..., str]) -> Result:
    out = run(["ip", "-4", "-o", "addr", "show", "dev", iface])
    addrs = parse_ipv4_addrs(out)
    good = [a for a in addrs if ipaddress.ip_address(a) in ROBOT_SUBNET]
    if good:
        return Result(True, f"{good[0]} is in {ROBOT_SUBNET}")
    return Result(False, f"no 192.168.123.x address (has: {addrs or 'none'}). Set a static IP: {SUGGESTED_IP}")


def check_ping(robot_ip: str, run: Callable[..., str]) -> Result:
    try:
        run(["ping", "-c", "2", "-W", "1", robot_ip])
    except Exception:
        return Result(False, f"no reply from {robot_ip}. Is the robot on and the cable plugged in?")
    return Result(True, f"{robot_ip} answers ping")


def check_dds(iface: str, domain: int, timeout_s: float = 5.0) -> Result:
    try:
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
        from unitree_sdk2py.idl.unitree_go.msg.dds_ import SportModeState_
    except ImportError:
        return Result(False, "unitree_sdk2py is not installed")
    try:
        ChannelFactoryInitialize(domain, iface)
        sub = ChannelSubscriber("rt/sportmodestate", SportModeState_)
        sub.Init()
        msg = sub.Read(timeout_s)
    except Exception as exc:
        return Result(False, f"DDS error: {exc}")
    if msg is None:
        return Result(False, f"no rt/sportmodestate within {timeout_s:g}s. Wrong interface/domain, or the robot is not publishing")
    return Result(True, "receiving rt/sportmodestate from the robot")


def _run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=10).stdout


def build_checks(iface: str, robot_ip: str, domain: int, run: Callable[..., str] = _run):
    return [
        ("Interface exists", lambda: check_interface_exists(iface)),
        ("Cable / link is up", lambda: check_link_up(iface)),
        (f"Has a 192.168.123.x IP", lambda: check_ip(iface, run)),
        (f"Robot answers ping ({robot_ip})", lambda: check_ping(robot_ip, run)),
        ("DDS: robot state topic visible", lambda: check_dds(iface, domain)),
    ]


def main(argv: list[str] | None = None, run: Callable[..., str] = _run, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iface", default="enp3s0")
    ap.add_argument("--robot-ip", default=DEFAULT_ROBOT_IP)
    ap.add_argument("--domain", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true", help="list the checks without running them")
    args = ap.parse_args(argv)

    checks = build_checks(args.iface, args.robot_ip, args.domain, run)
    if args.dry_run:
        out("DRY RUN: nothing is touched. These checks would run, in order:")
        for i, (name, _) in enumerate(checks, 1):
            out(f"  {i}. {name}")
        return 0

    failed = 0
    for name, fn in checks:
        try:
            res = fn()
        except Exception as exc:
            res = Result(False, f"unexpected error: {exc}")
        out(f"[{'OK' if res.ok else 'FAIL'}] {name}: {res.detail}")
        if not res.ok:
            failed += 1
            if name.startswith("Interface") or name.startswith("Cable"):
                break  # later checks cannot pass
    out("All good." if not failed else f"{failed} check(s) failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
