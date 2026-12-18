from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import asdict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import Settings, get_settings
from app.drivers.base import RobotDriver
from app.operator.queue import QueueError
from app.program.model import Program
from app.program.planner import plan_program
from app.program.simulate import simulate
from app.program.validator import validate_program
from app.runtime import Runtime

STATUS = {"not_found": 404, "bad_state": 409, "busy": 409, "voice_off": 409}


class VoiceIn(BaseModel):
    text: str


class VoiceMode(BaseModel):
    enabled: bool


def create_app(settings: Settings | None = None, driver: RobotDriver | None = None) -> FastAPI:
    settings = settings or get_settings()
    rt = Runtime(settings, driver)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await rt.startup()
        yield
        await rt.shutdown()

    app = FastAPI(title="RoboBloques", lifespan=lifespan)
    app.state.runtime = rt
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
    )

    @app.exception_handler(QueueError)
    async def queue_error(_req, exc: QueueError):
        return JSONResponse({"code": exc.code, "message": str(exc)}, status_code=STATUS.get(exc.code, 400))

    def check(program: Program) -> list[dict]:
        return [e.as_dict() for e in validate_program(program, settings)]

    @app.post("/programs/validate")
    async def validate(program: Program):
        errors = check(program)
        return {"ok": not errors, "errors": errors}

    @app.post("/programs/plan")
    async def plan(program: Program):
        errors = check(program)
        if errors:
            return JSONResponse({"ok": False, "errors": errors}, status_code=422)
        steps = plan_program(program)
        return {
            "ok": True,
            "total_seconds": steps[-1].t_end if steps else 0.0,
            "frames": [f.as_dict() for f in simulate(program, settings=settings)],
            "steps": [
                {"id": s.id, "trigger_id": s.trigger_id, "kind": s.kind, "params": s.params,
                 "t_start": s.t_start, "t_end": s.t_end, "iteration": s.iteration}
                for s in steps
            ],
        }

    @app.post("/queue", status_code=201)
    async def submit(program: Program):
        errors = check(program)
        if errors:
            return JSONResponse({"ok": False, "errors": errors}, status_code=422)
        return rt.queue.submit(program).as_dict()

    @app.get("/queue")
    async def list_queue():
        return [i.as_dict() for i in rt.queue.list()]

    @app.post("/queue/{item_id}/approve")
    async def approve(item_id: str):
        return rt.queue.approve(item_id).as_dict()

    @app.post("/queue/{item_id}/reject")
    async def reject(item_id: str):
        return rt.queue.reject(item_id).as_dict()

    @app.post("/queue/{item_id}/run")
    async def run(item_id: str):
        return rt.run_item(item_id).as_dict()

    @app.post("/estop")
    async def estop():
        await rt.estop.trigger("operator")
        return {"ok": True}

    @app.post("/voice")
    async def voice(body: VoiceIn):
        return rt.dispatch_voice(body.text)

    @app.post("/voice/mode")
    async def voice_mode(body: VoiceMode):
        rt.voice_enabled = body.enabled
        return {"enabled": rt.voice_enabled}

    @app.get("/state")
    async def state():

        return {**asdict(rt.driver.state()), "voice_enabled": rt.voice_enabled,
                "running": rt.interpreter.running}

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket, role: str = "viewer"):
        await ws.accept()
        rt.hub.clients.add(ws)
        is_operator = role == "operator"
        if is_operator:
            rt.operator_connected()
        try:
            while True:
                msg = await ws.receive_json()
                kind = msg.get("type") if isinstance(msg, dict) else None
                if kind == "heartbeat" and is_operator:
                    rt.watchdog.beat()
                elif kind == "estop":
                    await rt.estop.trigger("operator")
        except WebSocketDisconnect:
            pass
        finally:
            rt.hub.clients.discard(ws)
            if is_operator:
                await rt.operator_disconnected()

    return app


app = create_app()
