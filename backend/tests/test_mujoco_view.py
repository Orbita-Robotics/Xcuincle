"""MuJoCo visualisation. The CLI error paths always run; the rest needs the optional `viz` extra and a
unitree_mujoco checkout (set UNITREE_MUJOCO_DIR), and is skipped otherwise (CI has neither)."""
import json
import os

import pytest

from scripts import mujoco_view

from .conftest import EXAMPLE


@pytest.fixture
def program_file(tmp_path):
    p = tmp_path / "program.json"
    p.write_text(json.dumps(EXAMPLE))
    return str(p)


def test_cli_reports_a_missing_model(program_file, monkeypatch):
    monkeypatch.delenv("UNITREE_MUJOCO_DIR", raising=False)
    lines = []
    assert mujoco_view.main([program_file], lines.append) == 2
    assert "UNITREE_MUJOCO_DIR" in lines[0]


def test_cli_reports_a_missing_program(tmp_path):
    assert mujoco_view.main([str(tmp_path / "nope.json")], lambda _m: None) == 2


def test_cli_refuses_an_invalid_program(tmp_path):
    bad = json.loads(json.dumps(EXAMPLE))
    bad["triggers"][0]["body"][0] = {"id": "x", "type": "action", "action": "front_flip"}
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad))
    lines = []
    assert mujoco_view.main([str(p)], lines.append) == 1
    assert "front_flip" in lines[0]


# -- needs MuJoCo + the Go2 model ------------------------------------------------------------

os.environ.setdefault("MUJOCO_GL", "egl")
needs_model = pytest.mark.skipif(not os.environ.get("UNITREE_MUJOCO_DIR"), reason="UNITREE_MUJOCO_DIR not set")


@pytest.fixture
def player():
    pytest.importorskip("mujoco")
    from app.viz.mujoco_player import Go2Player, find_go2_xml

    p = Go2Player(find_go2_xml(), 160, 120)
    yield p
    p.close()


def frames_for_example():
    from app.program.model import Program
    from app.program.simulate import simulate

    return [f.as_dict() for f in simulate(Program.model_validate(EXAMPLE))]


@needs_model
def test_base_follows_the_simulated_pose(player):
    import numpy as np

    for f in frames_for_example()[::10]:
        player.apply(f)
        x, y, _ = player.base_position()
        assert (x, y) == pytest.approx((f["x"], f["y"]), abs=1e-6)
    assert player.base_position()[0] == pytest.approx(0.9, abs=0.05)
    assert np.isfinite(player.data.qpos).all()


@needs_model
def test_joints_stay_inside_the_model_limits_for_the_whole_program(player):
    import mujoco

    m = player.model
    for f in frames_for_example():
        player.apply(f)
        for adr in player._qadr:
            jid = [j for j in range(m.njnt) if m.jnt_qposadr[j] == adr][0]
            lo, hi = m.jnt_range[jid]
            assert lo - 1e-6 <= player.data.qpos[adr] <= hi + 1e-6, (f["t"], mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, jid))


@needs_model
def test_sitting_is_lower_than_standing(player):
    base = dict(x=0.0, y=0.0, yaw=0.0, light=0, step_id=None, gesture=None)
    for t in range(60):
        player.apply({**base, "t": t * 0.05, "mode": "standing"})
    z_stand = player.base_position()[2]
    for t in range(60, 120):
        player.apply({**base, "t": t * 0.05, "mode": "sitting"})
    assert player.base_position()[2] < z_stand - 0.05


@needs_model
def test_render_produces_a_real_image(player):
    player.apply(frames_for_example()[0])
    img = player.render()
    assert img.shape == (120, 160, 3)
    assert img.std() > 5  # not a blank frame


@needs_model
def test_cli_writes_a_video(program_file, tmp_path):
    out = tmp_path / "run.mp4"
    lines = []
    assert mujoco_view.main([program_file, "--out", str(out)], lines.append) == 0
    assert out.stat().st_size > 10_000
    assert "wrote" in lines[0]
