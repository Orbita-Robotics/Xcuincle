"""Kinematic MuJoCo visualisation of a program (needs the optional `viz` extra and a unitree_mujoco checkout).

    git clone https://github.com/unitreerobotics/unitree_mujoco.git ~/unitree_mujoco
    export UNITREE_MUJOCO_DIR=~/unitree_mujoco

    python -m scripts.mujoco_view program.json --out run.mp4     # offscreen, works over SSH (MUJOCO_GL=egl)
    python -m scripts.mujoco_view program.json --out run.gif
    python -m scripts.mujoco_view program.json                   # interactive window (needs a display)
    python -m scripts.mujoco_view program.json --trigger t2      # a voice trigger instead of on_start

The robot's base follows the same simulation as the 3D preview; joints use hand-tuned keyframes per
mode and gesture. There is no physics: walking is not simulated, only drawn.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("program", help="program.json")
    ap.add_argument("--model", help="unitree_mujoco checkout, its unitree_robots/go2 folder, or go2.xml")
    ap.add_argument("--out", help=".mp4 or .gif to write instead of opening a window")
    ap.add_argument("--trigger", help="trigger id to simulate (default: all on_start triggers)")
    ap.add_argument("--fps", type=int, default=20)
    args = ap.parse_args(argv)

    from app.program.model import Program
    from app.program.simulate import simulate
    from app.program.validator import validate_program

    try:
        program = Program.model_validate(json.loads(Path(args.program).read_text()))
    except (OSError, ValueError) as exc:
        out(f"error: cannot read {args.program}: {exc}")
        return 2
    errors = validate_program(program)
    if errors:
        for e in errors:
            out(f"invalid program: block {e.id}: {e.message}")
        return 1
    frames = [f.as_dict() for f in simulate(program, args.trigger)]

    try:
        from app.viz.mujoco_player import find_go2_xml, render_video, view_live

        xml = find_go2_xml(args.model)
        if args.out:
            n = render_video(xml, frames, args.out, fps=args.fps)
            out(f"wrote {n} frames to {args.out}")
        else:
            view_live(xml, frames)
    except FileNotFoundError as exc:
        out(f"error: {exc}")
        return 2
    except ImportError as exc:
        out(f"error: {exc}. Install the optional extra: pip install -e 'backend[viz]'")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
