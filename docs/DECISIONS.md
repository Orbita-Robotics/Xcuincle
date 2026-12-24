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

## Phase 3-4 (web)

- **Preview does not use the live robot.** `POST /programs/plan` also returns simulated pose
  `frames` (same integration code as the mock driver), so students preview before approval without
  moving the robot. The operator screen uses the live `robot_state` instead.
- **One origin for the browser.** The Vite dev server proxies the API and `/ws` to the backend, so
  HTTPS works on the phone (speech recognition needs a secure context) with no mixed content.
- **Closing the operator tab triggers an estop** (watchdog: connection lost). Intended.
- The 4/4 safety checklist is enforced in the operator screen, not by the server's `/run`.

## Phase 5 (real driver)

SDK facts, read from `unitree_sdk2_python` @ `814556d` (the pinned commit; the package is not on PyPI):

- Every `SportClient` method returns an int code (0 = OK). Gestures are request/response and block
  the calling thread, so the driver runs them in worker threads and, after the call returns, waits out
  whatever is left of the expected duration (works whether the robot's call blocks or returns at once).
  `Go2SdkDriver.call_times` records the real call durations; `smoke_real` prints them for calibration.
- **`Move` is a no-reply call.** The SDK code does not say whether it must be resent, so the driver
  resends it at ~10 Hz for `duration_s` and always finishes with `StopMove`. Verify on robot day.
- **No audio API on the Go2 SDK** (`VuiClient` has switch/volume/brightness only). The driver does not
  advertise `sound`; the interpreter skips `play_sound` steps with a `step_skipped` event instead of failing.
- Light = `VuiClient.SetBrightness(0-10)` (brightness, not color).
- `stand_up()` = `StandUp` then `BalanceStand` (so `Move` works). Unverified: check on the robot.
- `sit_down()` = `StandDown` (as specified). The `sit` gesture maps to `Sit` but is not exposed to blocks.
- **STOP uses its own `SportClient` with a 1 s timeout**, so an estop never waits behind a slow call.
- `StopMove` does not cancel a gesture already in progress, so the estop stops walking but cannot
  interrupt a dance. Only `Damp` would, and it is never used by default (the robot would collapse).
- The driver clamps velocity, duration and light level itself (second line of defence after the
  interpreter). `MockDriver` does the same, so both behave identically.
- State topics `rt/sportmodestate` (pose) and `rt/lowstate` (battery) are used for `state()`. Their
  names come from memory of Unitree docs, **not from SDK code**: `check_network.py` verifies the first one.
- `fake_sport_server.py` uses the SDK's own `rpc.Server`, so the real `SportClient` talks to it. Gaps:
  the fake handles requests one at a time and its gesture timing, Move timeout (1 s) and topic names
  are assumptions. `ChannelFactoryInitialize` is a per-process singleton, so tests share one fake robot
  on domain 1 / `lo`.
- The contract suite (`tests/contract`) runs identical behaviour tests on `MockDriver` and on
  `Go2SdkDriver` + fake server. The Go2 pose tolerance is wider (0.15 m) because it is measured through DDS.

## Phase 6 (MuJoCo visualisation)

- **Kinematic only.** `app/viz/go2_pose.py` gives joint angles and base attitude per mode/gesture; the
  base x/y/yaw come from the same simulation as the 3D preview (`simulate()`), and the joints are
  smoothed (0.18 s) so sit/stand/gesture transitions look continuous. The angles are hand-tuned
  approximations, checked against the MJCF joint limits in tests. No physics, no walking controller.
- **Model not vendored.** The mesh assets are large and Unitree's; `UNITREE_MUJOCO_DIR` / `--model`
  points at a checkout (tested against `unitree_mujoco` @ `1eb6642`). The scene is built with `MjSpec`
  (flat checker floor), not the repo's `scene.xml` (which has stairs and obstacles).
- **Optional dependency.** `pip install -e 'backend[viz]'` (mujoco, imageio, imageio-ffmpeg). The MuJoCo
  tests skip without it and without `UNITREE_MUJOCO_DIR`, so CI does not run them.
- **`simulate()` changed slightly:** frames now carry `gesture`, and `stand_up`/`sit_down` change the
  posture at the start of the step instead of at the end, so animations have the right target while the
  step plays. `MockDriver` still changes mode when the action finishes.

## UI redesign (visual only)

The editor, operator and voice screens follow the team's mockup: grey background, white rounded cards,
black and violet (`--blue` in `frontend/src/base.css`), a shared side menu (`frontend/src/shell.ts`),
Plus Jakarta Sans for headings and Inter for text, and Blockly's `zelos` renderer with a custom theme.

Scope: restyle only. Everything in the mockup that the system does not do yet was left out on purpose:
timeline view, custom sounds and recording, the humanoid selector, the movements palette, challenges,
home and settings pages, and the safety checklist in the editor. The operator's own checklist is unchanged.
Element ids, class names that tests use (`.card` for queue items) and all Spanish texts were kept.
