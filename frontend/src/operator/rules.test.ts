import { describe, expect, it } from "vitest";
import type { QueueItem, QueueStatus } from "../api/events";
import { canApprove, canReject, canRun } from "./rules";

const item = (status: QueueStatus) => ({ id: "a", name: "n", status, submitted_at: 0 }) as QueueItem;
const all = [true, true, true, true];

describe("operator rules", () => {
  it("requires all four checks", () => {
    expect(canRun(all, item("approved"), false)).toBe(true);
    for (let i = 0; i < 4; i++) {
      const c = [...all];
      c[i] = false;
      expect(canRun(c, item("approved"), false)).toBe(false);
    }
    expect(canRun([true, true, true], item("approved"), false)).toBe(false);
  });
  it("only runs approved programs", () => {
    expect(canRun(all, item("pending"), false)).toBe(false);
    expect(canRun(all, item("rejected"), false)).toBe(false);
    expect(canRun(all, undefined, false)).toBe(false);
  });
  it("does not run while the robot is busy", () => {
    expect(canRun(all, item("approved"), true)).toBe(false);
  });
  it("approve and reject only from valid states", () => {
    expect(canApprove(item("pending"))).toBe(true);
    expect(canApprove(item("approved"))).toBe(false);
    expect(canReject(item("approved"))).toBe(true);
    expect(canReject(item("done"))).toBe(false);
  });
});
