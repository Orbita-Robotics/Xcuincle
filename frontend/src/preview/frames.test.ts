import { describe, expect, it } from "vitest";
import { poseAt, toScene, type Frame } from "./frames";

const f = (t: number, x: number, mode = "moving", step_id = "s"): Frame => ({ t, x, y: 0, yaw: 0, mode, light: 0, step_id });
const frames = [f(0, 0), f(1, 1), f(2, 3)];

describe("poseAt", () => {
  it("interpolates between frames", () => {
    expect(poseAt(frames, 0.5).pose.x).toBeCloseTo(0.5);
    expect(poseAt(frames, 1.5).pose.x).toBeCloseTo(2);
  });
  it("clamps at both ends and reports done", () => {
    expect(poseAt(frames, -1).pose.x).toBe(0);
    const end = poseAt(frames, 99);
    expect(end.pose.x).toBe(3);
    expect(end.done).toBe(true);
    expect(poseAt(frames, 1).done).toBe(false);
  });
  it("handles an empty list", () => {
    expect(poseAt([], 0).done).toBe(true);
  });
});

describe("toScene", () => {
  it("maps robot left (+y) to scene -z", () => {
    expect(toScene(1, 2, 0.5)).toEqual({ x: 1, z: -2, rotY: 0.5 });
  });
});
