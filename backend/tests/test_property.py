"""The interpreter never hands the driver out-of-range values, even for unvalidated input."""
import asyncio

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from app.config import Settings
from app.program.interpreter import Interpreter
from app.program.model import Program

S = Settings()
nums = st.floats(allow_nan=True, allow_infinity=True, width=32) | st.integers(-10**6, 10**6)

walk = st.fixed_dictionaries({
    "id": st.just("s"), "type": st.just("action"), "action": st.just("walk"),
    "params": st.fixed_dictionaries(
        {"direction": st.sampled_from(["forward", "backward", "left", "right", "bogus"]), "seconds": nums},
        optional={"speed": nums}),
})
turn = st.fixed_dictionaries({
    "id": st.just("s"), "type": st.just("action"), "action": st.just("turn"),
    "params": st.fixed_dictionaries(
        {"direction": st.sampled_from(["left", "right", "bogus"]), "seconds": nums},
        optional={"speed": nums}),
})
light = st.fixed_dictionaries({
    "id": st.just("s"), "type": st.just("action"), "action": st.just("set_light"),
    "params": st.fixed_dictionaries({"level": st.integers(-1000, 1000)}),
})
wait = st.fixed_dictionaries({"id": st.just("s"), "type": st.just("wait"), "seconds": nums})
leaf = st.one_of(walk, turn, light, wait)
repeat = st.fixed_dictionaries({
    "id": st.just("r"), "type": st.just("repeat"), "times": st.integers(-5, 10**6),
    "body": st.lists(leaf, max_size=3),
})
steps = st.lists(st.one_of(leaf, repeat), max_size=6)


class Recorder:
    capabilities: set[str] = set()

    def __init__(self):
        self.moves, self.lights = [], []

    async def move(self, vx, vy, vyaw, duration_s):
        self.moves.append((vx, vy, vyaw, duration_s))

    async def set_light(self, level):
        self.lights.append(level)

    async def stop(self):
        pass


@settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(steps)
def test_driver_never_sees_out_of_range_values(body):
    program = Program.model_validate({
        "version": 1, "robot": "go2", "name": "p",
        "triggers": [{"id": "t", "type": "on_start", "body": body}],
    })
    rec = Recorder()

    async def no_sleep(_):
        return None

    asyncio.run(Interpreter(rec, S, sleep=no_sleep).run(program))
    for vx, vy, vyaw, dur in rec.moves:
        assert abs(vx) <= S.max_vx and abs(vy) <= S.max_vy and abs(vyaw) <= S.max_vyaw
        assert 0 <= dur <= S.max_step_s
    assert all(0 <= lvl <= 10 for lvl in rec.lights)
