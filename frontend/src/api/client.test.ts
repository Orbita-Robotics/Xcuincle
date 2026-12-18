import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "./client";
import type { Program } from "./program.types";

const program: Program = {
  version: 1, robot: "go2", name: "x",
  triggers: [{ id: "t", type: "on_start", body: [{ id: "s", type: "action", action: "stand_up" }] }],
};

function mockFetch(status: number, body: unknown) {
  const fn = vi.fn().mockResolvedValue({ ok: status < 400, status, json: async () => body });
  vi.stubGlobal("fetch", fn);
  return fn;
}

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
  it("posts the program as JSON", async () => {
    const fn = mockFetch(200, { ok: true, errors: [] });
    await api.validate(program);
    const [url, init] = fn.mock.calls[0];
    expect(url).toMatch(/\/programs\/validate$/);
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual(program);
  });

  it("exposes block errors from a 422", async () => {
    mockFetch(422, { ok: false, errors: [{ id: "s4", code: "repeat_too_many", message: "mucho" }] });
    const err = await api.submit(program).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(422);
    expect(err.blockErrors[0].id).toBe("s4");
  });

  it("estop is a bare POST", async () => {
    const fn = mockFetch(200, { ok: true });
    await api.estop();
    expect(fn.mock.calls[0][1].body).toBeUndefined();
  });
});
