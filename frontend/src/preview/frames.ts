// Pure helpers for the preview: frame interpolation and coordinate mapping.
export interface Frame {
  t: number;
  x: number;
  y: number;
  yaw: number;
  mode: string;
  light: number;
  step_id: string | null;
}

export interface Pose {
  x: number;
  y: number;
  yaw: number;
  mode: string;
  light: number;
}

const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

/** Pose at time t (seconds), linearly interpolated between the two surrounding frames. */
export function poseAt(frames: Frame[], t: number): { pose: Pose; stepId: string | null; done: boolean } {
  if (frames.length === 0) return { pose: { x: 0, y: 0, yaw: 0, mode: "sitting", light: 0 }, stepId: null, done: true };
  const last = frames[frames.length - 1];
  if (t >= last.t) return { pose: last, stepId: last.step_id, done: true };
  // binary search for the first frame with f.t > t
  let lo = 0;
  let hi = frames.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (frames[mid].t > t) hi = mid;
    else lo = mid + 1;
  }
  const b = frames[lo];
  const a = frames[Math.max(0, lo - 1)];
  const k = b.t === a.t ? 1 : (t - a.t) / (b.t - a.t);
  return {
    pose: { x: lerp(a.x, b.x, k), y: lerp(a.y, b.y, k), yaw: lerp(a.yaw, b.yaw, k), mode: b.mode, light: b.light },
    stepId: b.step_id,
    done: false,
  };
}

/** Robot frame (x forward, y left, z up) -> three.js (x right, y up, z toward camera). */
export function toScene(x: number, y: number, yaw: number): { x: number; z: number; rotY: number } {
  return { x, z: -y, rotY: yaw };
}
