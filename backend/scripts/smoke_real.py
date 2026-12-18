"""First-day smoke test on the real robot. Asks y/N before every movement.

    python -m scripts.smoke_real --iface enp3s0            # real robot (put it on the harness/stand first)
    python -m scripts.smoke_real --dry-run                 # same flow against the mock, no robot
    python -m scripts.smoke_real --dry-run --yes           # no prompts (used by tests)

Sequence: connect, StandUp, Hello, short Move, StopMove, StandDown.
Answering anything but y stops the robot (StopMove) and ends the test.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from typing import Any, Awaitable, Callable

Confirm = Callable[[str], bool]


def build_steps(driver: Any) -> list[tuple[str, Callable[[], Awaitable[None]]]]:
    return [
        ("STAND UP (robot will rise; keep hands clear)", driver.stand_up),
        ("SAY HELLO (a front paw wave)", lambda: driver.gesture("hello")),
        ("WALK FORWARD slowly: 0.2 m/s for 1.5 s (about 30 cm; needs 1 m of free floor)",
         lambda: driver.move(0.2, 0.0, 0.0, 1.5)),
        ("STOP (StopMove)", driver.stop),
        ("SIT DOWN (StandDown)", driver.sit_down),
    ]


async def run_smoke(driver: Any, confirm: Confirm, out: Callable[[str], None] = print) -> bool:
    """Returns True if every step ran. Any 'no' (or an error) stops the robot and ends the run."""
    await driver.connect()
    out(f"Connected. State: {driver.state()}")
    try:
        for i, (label, action) in enumerate(build_steps(driver), 1):
            if not confirm(f"Step {i}: {label}. Continue? [y/N] "):
                out("Cancelled by the operator. Stopping the robot.")
                await driver.stop()
                return False
            out(f"  running step {i}...")
            await action()
            out(f"  done. State: mode={driver.state().mode} x={driver.state().x:.2f} y={driver.state().y:.2f}")
    except Exception as exc:
        out(f"ERROR: {exc}. Stopping the robot.")
        await driver.stop()
        return False
    finally:
        times = getattr(driver, "call_times", None)
        if times:
            out("SDK call durations (compare with drivers/timings.py to calibrate gestures):")
            for name, secs in sorted(times.items()):
                out(f"  {name}: {secs:.2f} s")
        await driver.disconnect()
    out("Smoke test finished OK.")
    return True


def main(argv: list[str] | None = None, input_fn: Callable[[str], str] = input, out: Callable[[str], None] = print) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iface", default="enp3s0")
    ap.add_argument("--domain", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true", help="use the mock driver; no robot is touched")
    ap.add_argument("--yes", action="store_true", help="answer yes to every prompt (only with --dry-run)")
    args = ap.parse_args(argv)
    if args.yes and not args.dry_run:
        out("--yes is only allowed with --dry-run: on the real robot every movement needs a human 'y'.")
        return 2

    if args.dry_run:
        from app.drivers.mock import MockDriver

        driver: Any = MockDriver(time_scale=20.0)
        out("DRY RUN: using the mock driver, no robot is involved.")
    else:
        from app.drivers.go2_sdk import Go2SdkDriver

        driver = Go2SdkDriver(iface=args.iface, domain_id=args.domain)
        out("REAL ROBOT. Make sure it is on the harness or a stand, with clear floor around it.")

    confirm: Confirm = (lambda _p: True) if args.yes else (lambda p: input_fn(p).strip().lower() in ("y", "yes"))
    ok = asyncio.run(run_smoke(driver, confirm, out))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
