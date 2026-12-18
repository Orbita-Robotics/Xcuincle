import copy
import time

import pytest
from starlette.testclient import TestClient

from app.config import Settings
from app.main import create_app

from .conftest import EXAMPLE


def make_client(**kw):
    settings = Settings(mock_time_scale=kw.pop("scale", 300.0), **kw)
    return TestClient(create_app(settings))


def recv_until(ws, type_, limit=400):
    for _ in range(limit):
        msg = ws.receive_json()
        if msg["type"] == type_:
            return msg
    raise AssertionError(f"never received {type_}")


def collect_until(ws, type_, limit=400):
    seen = []
    for _ in range(limit):
        msg = ws.receive_json()
        seen.append(msg)
        if msg["type"] == type_:
            return seen
    raise AssertionError(f"never received {type_}")


def long_walk():
    d = copy.deepcopy(EXAMPLE)
    d["triggers"] = [{"id": "t", "type": "on_start", "body": [
        {"id": "w", "type": "action", "action": "walk", "params": {"direction": "forward", "seconds": 5}},
    ]}]
    return d


def test_validate_ok_and_errors():
    with make_client() as c:
        assert c.post("/programs/validate", json=EXAMPLE).json() == {"ok": True, "errors": []}
        bad = copy.deepcopy(EXAMPLE)
        bad["triggers"][0]["body"][0] = {"id": "x", "type": "action", "action": "front_flip"}
        body = c.post("/programs/validate", json=bad).json()
        assert body["ok"] is False
        assert body["errors"][0]["id"] == "x" and "front_flip" in body["errors"][0]["message"]


def test_plan_returns_timed_steps():
    with make_client() as c:
        body = c.post("/programs/plan", json=EXAMPLE).json()
        assert body["steps"][0]["t_start"] == 0
        assert body["total_seconds"] == pytest.approx(body["steps"][-1]["t_end"])
        assert body["frames"][0]["mode"] == "sitting" and len(body["frames"]) > 100
        bad = copy.deepcopy(EXAMPLE)
        bad["triggers"][0]["body"][1]["params"]["seconds"] = 99
        assert c.post("/programs/plan", json=bad).status_code == 422


def test_submit_rejects_invalid_program():
    with make_client() as c:
        bad = copy.deepcopy(EXAMPLE)
        bad["triggers"][0]["body"][3]["times"] = 9
        r = c.post("/queue", json=bad)
        assert r.status_code == 422 and r.json()["errors"][0]["id"] == "s4"
        assert c.get("/queue").json() == []


def test_submit_approve_run_and_events_over_ws():
    with make_client() as c, c.websocket_connect("/ws") as ws:
        item = c.post("/queue", json=EXAMPLE).json()
        assert item["status"] == "pending"
        assert c.post(f"/queue/{item['id']}/run").status_code == 409  # not approved yet
        assert c.post(f"/queue/{item['id']}/approve").json()["status"] == "approved"
        assert c.post(f"/queue/{item['id']}/run").json()["status"] == "running"
        events = collect_until(ws, "program_done")
        types = {e["type"] for e in events}
        assert {"robot_state", "step_started", "step_finished", "program_done"} <= types
        started = [e["id"] for e in events if e["type"] == "step_started"]
        assert started[0] == "s1" and started[-1] == "s7"
        time.sleep(0.05)
        assert c.get("/queue").json()[0]["status"] == "done"
        assert c.get("/state").json()["x"] == pytest.approx(0.9, rel=0.05)


def test_reject():
    with make_client() as c:
        item = c.post("/queue", json=EXAMPLE).json()
        assert c.post(f"/queue/{item['id']}/reject").json()["status"] == "rejected"
        assert c.post(f"/queue/{item['id']}/approve").status_code == 409
        assert c.post("/queue/nope/approve").status_code == 404


def test_cannot_run_two_programs_at_once():
    with make_client(scale=1.0) as c:
        a = c.post("/queue", json=long_walk()).json()
        b = c.post("/queue", json=long_walk()).json()
        for i in (a, b):
            c.post(f"/queue/{i['id']}/approve")
        assert c.post(f"/queue/{a['id']}/run").status_code == 200
        assert c.post(f"/queue/{b['id']}/run").status_code == 409
        c.post("/estop")


def test_estop_over_rest_cancels_running_program():
    with make_client(scale=1.0) as c, c.websocket_connect("/ws") as ws:
        item = c.post("/queue", json=long_walk()).json()
        c.post(f"/queue/{item['id']}/approve")
        c.post(f"/queue/{item['id']}/run")
        recv_until(ws, "step_started")
        assert c.post("/estop").json() == {"ok": True}
        assert recv_until(ws, "estop")["reason"] == "operator"
        time.sleep(0.05)
        assert c.get("/queue").json()[0]["status"] == "cancelled"
        assert c.get("/state").json()["running"] is False


def test_estop_over_ws():
    with make_client(scale=1.0) as c, c.websocket_connect("/ws") as ws:
        item = c.post("/queue", json=long_walk()).json()
        c.post(f"/queue/{item['id']}/approve")
        c.post(f"/queue/{item['id']}/run")
        recv_until(ws, "step_started")
        ws.send_json({"type": "estop"})
        assert recv_until(ws, "estop")["reason"] == "operator"
        assert c.get("/state").json()["running"] is False


def test_operator_without_heartbeat_triggers_estop():
    with make_client(scale=1.0, heartbeat_timeout_s=0.3) as c:
        with c.websocket_connect("/ws?role=operator") as ws:
            assert recv_until(ws, "estop", limit=100)["reason"] == "heartbeat_timeout"


def test_operator_with_heartbeat_stays_alive():
    with make_client(scale=1.0, heartbeat_timeout_s=0.3) as c:
        with c.websocket_connect("/ws?role=operator") as ws:
            for _ in range(8):
                ws.send_json({"type": "heartbeat"})
                time.sleep(0.1)
            assert c.get("/state").json()["connected"] is True
            events = []
            ws.send_json({"type": "heartbeat"})
            for _ in range(5):
                events.append(ws.receive_json()["type"])
            assert "estop" not in events


def test_voice_requires_mode_and_matches_trigger():
    with make_client() as c, c.websocket_connect("/ws") as ws:
        assert c.post("/voice", json={"text": "dame la pata"}).status_code == 409  # voice mode off
        item = c.post("/queue", json=EXAMPLE).json()
        c.post(f"/queue/{item['id']}/approve")
        c.post(f"/queue/{item['id']}/run")
        recv_until(ws, "program_done")
        c.post("/voice/mode", json={"enabled": True})
        assert c.post("/voice", json={"text": "hola"}).json() == {"matched": False}
        hit = c.post("/voice", json={"text": "Dame la pata"}).json()
        assert hit["matched"] and hit["trigger_id"] == "t2"
        ids = [e["id"] for e in collect_until(ws, "program_done") if e["type"] == "step_started"]
        assert ids == ["s8", "s9"]
