# RoboBloques (Xcuincle)

Low-code web app where students build programs for a **Unitree Go2 EDU** with Spanish blocks.
An adult operator reviews each program, runs the safety checklist and runs it. Everything works
against a simulator today; the day the robot arrives only the driver changes (`DRIVER=go2`).

## Run it (mock mode, no robot)

```bash
docker compose up --build
```

or, without Docker (needs `uv` and Node 22):

```bash
make install && make dev
```

| What | URL |
|---|---|
| Block editor (students) | http://localhost:5173 |
| Operator screen | http://localhost:5173/#/operator |
| Phone voice control | http://localhost:5173/#/voice |

Phone voice needs HTTPS (browser rule): run `make dev-phone`, open `https://<laptop-ip>:5173/#/voice`
on the phone and accept the certificate.

## Tests

```bash
make install            # once
make test               # backend (pytest) + frontend (vitest)
make test-e2e           # Playwright: team -> operator -> run -> STOP
make install-sdk        # optional: lets the Go2 driver tests run against the fake robot
```

## MuJoCo view (optional, kinematic)

A more faithful 3D render of a program with the real Go2 model from
[unitree_mujoco](https://github.com/unitreerobotics/unitree_mujoco). The base follows the same
simulation as the preview; the joints use hand-tuned keyframes per gesture. There is **no physics**:
the walk is drawn, not simulated (a real gait would need an RL policy).

```bash
make install-viz
git clone https://github.com/unitreerobotics/unitree_mujoco.git ~/unitree_mujoco
export UNITREE_MUJOCO_DIR=~/unitree_mujoco
cd backend
MUJOCO_GL=egl .venv/bin/python -m scripts.mujoco_view program.json --out run.mp4   # works over SSH
.venv/bin/python -m scripts.mujoco_view program.json                               # interactive window
```

## Layout

- `shared/program.schema.json`: the one program format (source of truth).
- `backend/`: FastAPI, validator, planner, interpreter, safety, drivers (`mock`, `go2_sdk`, `fake_sport_server`).
- `frontend/`: Vite + TypeScript + Blockly + three.js.
- `docs/ROBOT_DAY.md`: checklist for the first day with the real robot.
- `docs/DECISIONS.md`: where and why we deviated from the brief.

Spanish text for students lives only in `frontend/src/i18n/es.ts` and `backend/app/i18n/es.py`.
