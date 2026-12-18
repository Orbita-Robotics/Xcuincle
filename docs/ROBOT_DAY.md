# Robot day checklist

First day with the real Go2 EDU. Work top to bottom; do not skip a step because the previous one
"looked fine". Everything here was tested against a simulator only, so section 6 lists what is
still **unverified** and must be checked on the robot.

## 0. Before the day (at home, no robot)

- [ ] **Do NOT update the robot's firmware** (or the Unitree app) before the event. The SDK and this
      driver were written against the current firmware; an update can change service names or behaviour.
- [ ] Battery charged. The robot's battery should be above 30 % for the whole session.
- [ ] `make install && make install-sdk && make test`: everything green, including the Go2 driver tests
      (they run against the fake robot).
- [ ] Print this page. Keep the robot's official remote controller within reach of the operator.

## 1. Set up the space and the robot

- [ ] Dry, flat floor with at least 2 m free around the robot. Nobody in front of it.
- [ ] For the **first** run put the robot on its **harness or on a stand/base with the feet off the floor**.
- [ ] Power the robot on and wait until it finishes booting.

## 2. Network

- [ ] Plug the Ethernet cable between the laptop and the robot.
- [ ] Find the interface name: `ip -br link` (for example `enp3s0`).
- [ ] Set a static IP on that interface: **192.168.123.99/24** (no gateway). With NetworkManager:
      ```bash
      nmcli con add type ethernet ifname enp3s0 con-name robot ipv4.method manual ipv4.addresses 192.168.123.99/24
      nmcli con up robot
      ```
- [ ] `ip -4 addr show dev enp3s0` shows `192.168.123.99/24`.
- [ ] `ping 192.168.123.161` answers (the Go2's usual address).

## 3. Check the connection (no movement yet)

```bash
cd backend
python -m scripts.check_network --iface enp3s0 --dry-run   # lists the checks only
python -m scripts.check_network --iface enp3s0             # runs them
```

- [ ] All five checks say `OK`, including **"DDS: robot state topic visible"**.
- [ ] If the DDS check fails but ping works: wrong interface name, a firewall (`sudo ufw status`), or
      the topic name differs on this firmware (see section 6).

## 4. Smoke test

```bash
python -m scripts.smoke_real --dry-run --yes     # same flow against the mock: confirms the script itself
python -m scripts.smoke_real --iface enp3s0      # the real robot; asks y/N before EVERY step
```

Steps: StandUp, Hello, short walk (0.2 m/s for 1.5 s), StopMove, StandDown. Answer anything but `y`
and the robot is stopped and the test ends.

- [ ] First on the harness/stand: the legs move, the robot does not travel.
- [ ] Then on the floor with 2 m clear.
- [ ] Write down the **"SDK call durations"** the script prints at the end (section 5).

## 5. Calibrate (while the robot is still in the smoke test)

- [ ] **Gesture and posture durations.** Open `backend/app/drivers/timings.py`. For each of
      `STAND_UP_S`, `SIT_DOWN_S`, and every entry of `GESTURE_S`, time the real action and update the
      constant. The mock, the planner, the timeline and the 3D preview all read this one file.
      - If a call duration printed by the smoke test is about the same as the action, the SDK call
        blocks until the action ends; if it is near 0 s, it returns immediately. The driver handles both.
- [ ] **Walking speed.** Walk 3 s at the default 0.3 m/s and measure the distance on the floor. If it is
      not about 0.9 m, adjust expectations (the preview assumes the commanded speed is achieved).
- [ ] Re-run `make test` after changing `timings.py`.

## 6. Unverified assumptions: confirm each one

Record the result next to each item and fix `docs/DECISIONS.md` if reality differs.

- [ ] **`Move` must be resent?** The driver resends it at 10 Hz. Optional experiment on the harness:
      send a single `Move` from a Python shell and see whether the robot keeps walking or stops by itself.
- [ ] **`StandUp` then `BalanceStand`** is the right sequence before walking (the driver does both).
- [ ] **State topic names**: `rt/sportmodestate` (pose) and `rt/lowstate` (battery). If the DDS check or the
      preview shows no pose or battery, change `SPORT_STATE_TOPIC` / `LOW_STATE_TOPIC` in `go2_sdk.py`.
- [ ] **Battery**: `bms_state.soc` is a percentage (0-100).
- [ ] **Light**: `SetBrightness(0..10)` changes the robot's front light.
- [ ] **STOP during a walk** stops the robot immediately. Press it with a harmless slow walk first.
- [ ] **STOP during a gesture does NOT interrupt it** (only `Damp` would, and the robot would collapse).
      Know this before an audience is watching a dance.
- [ ] **No sound.** The Go2 SDK has no audio-playback API, so `play_sound` blocks are skipped with a
      warning. Decide with the instructors what to do about that.
- [ ] Gestures actually available on this unit: `hello`, `stretch`, `content`, `heart`, `dance1`, `dance2`.
      Remove from the toolbox any that does nothing.

## 7. Run the app with the robot

```bash
cd backend && DRIVER=go2 IFACE=enp3s0 .venv/bin/uvicorn app.main:app --port 8000
cd frontend && npm run dev          # or:  make dev-phone   for HTTPS on the phone
```

or with Docker: `IFACE=enp3s0 docker compose -f docker-compose.yml -f docker-compose.robot.yml up --build`.

- [ ] The operator opens `/#/operator`. The pill says **Conectado**. **Keep this tab open**: closing or
      reloading it triggers an emergency stop by design.
- [ ] Run a trivial program first (stand up, wait, sit down), then something with walking.
- [ ] Voice from the phone: `https://<laptop-ip>:5173/#/voice` (accept the certificate), turn on
      "Modo voz" on the operator screen first.

## 8. Rules during the workshop

- Every run needs the operator's 4/4 checklist: dry floor, 2 m free, battery over 30 %, nobody in front.
- The red **DETENER** button is always visible. The operator keeps a hand near it and the remote at hand.
- Limits enforced in code: 0.5 m/s, 1 rad/s turn, 5 s per step, 60 s per program, 5 repeats, 3 levels.
  Flips, jumps, pounce and handstand cannot be expressed in a program and cannot reach the robot.
- Never use `Damp` as a routine stop.

## 9. Troubleshooting

| Symptom | Likely cause |
|---|---|
| `check_network` fails at "Interface exists" | Wrong `--iface`. The error lists the interfaces it sees. |
| Ping works, DDS check fails | Firewall, wrong interface, or different topic name (section 6). |
| App says "El robot no respondió a tiempo" (3104) | Cable, robot busy/asleep, or another controller owns the robot. |
| "Otro control tiene el mando del robot" (3205) | The phone app or another client has control. Close it. |
| Backend will not start with `DRIVER=go2` | SDK missing: `make install-sdk`. |
| Phone voice says unsupported | Use Chrome, over HTTPS (`make dev-phone`). |
