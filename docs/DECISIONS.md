# Decisions

Deviations from the original brief and choices made along the way.

## Phase 0

- **Lenient backend model, strict schema.** `program.schema.json` lists only whitelisted
  actions. The pydantic models accept any action string so the validator can report a
  Spanish error per block id (e.g. `front_flip`) instead of failing the whole parse.
- **Added actions `turn` and `set_light`.** `turn` (left/right, seconds, optional speed)
  and `set_light` (level 0-10; the Go2 `VuiClient` only exposes brightness).
- **`walk` directions:** `forward`, `backward`, `left`, `right` (strafe). Rotation is `turn`.
- **Estop posture:** `StopMove` followed by `BalanceStand`. `Damp` is never the default.
- **Python env via `uv`.** `python3-venv` is not installed on the dev laptop, so `make install`
  uses `uv venv` and `uv pip`.
