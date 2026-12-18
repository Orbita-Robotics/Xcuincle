# Decisions

Deviations from the original brief and choices made along the way.

## Phase 0

- **Lenient backend model, strict schema.** `program.schema.json` lists only whitelisted
  actions. The pydantic models accept any action string so the validator can report a
  Spanish error per block id (e.g. `front_flip`) instead of failing the whole parse.
- **Added actions `turn` and `set_light`.** `turn` (left/right, seconds, optional speed)
  and `set_light` (level 0-10; the Go2 `VuiClient` only exposes brightness).
- **`walk` directions:** `forward`, `backward`, `left`, `right` (strafe). Rotation is `turn`.
- **Estop posture:** the estop cancels the interpreter and calls `driver.stop()` (`StopMove` on
  the Go2), which leaves the robot in whatever posture it was in. It does not force
  `BalanceStand` (that would stand a seated robot up next to people) and never calls `Damp`.
- **Python env via `uv`.** `python3-venv` is not installed on the dev laptop, so `make install`
  uses `uv venv` and `uv pip`.

## Phase 1

- **Estop order:** the interpreter task is cancelled and `driver.stop()` is awaited right away,
  in parallel with the task unwinding, so the stop reaches the driver in a few ms.
- **Gesture durations are fixed per gesture** (see `drivers/timings.py`) and are not subject to the
  5 s per-step limit, which applies to `walk`, `turn` and `wait`. The 60 s program limit is
  computed per trigger.
- **Depth limit:** the trigger body is level 1 and each nested `repeat` adds one; max 3.
- **Out-of-range speeds are clamped, not rejected** (`speed: 2.0` runs at 0.5 m/s).
