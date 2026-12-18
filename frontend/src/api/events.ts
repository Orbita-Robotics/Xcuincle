// Types for REST responses and WebSocket events (these are not part of program.schema.json).
export interface RobotState {
  x: number;
  y: number;
  yaw: number;
  mode: "sitting" | "standing" | "moving" | "gesture";
  battery: number;
  connected: boolean;
  light: number;
  last_error: string | null;
}

export type ServerEvent =
  | ({ type: "robot_state" } & RobotState)
  | { type: "step_started"; id: string; iteration: number[] }
  | { type: "step_finished"; id: string; iteration: number[] }
  | { type: "step_skipped"; id: string; missing: string }
  | { type: "program_done" }
  | { type: "estop"; reason: string }
  | { type: "error"; message: string };

export interface BlockError {
  id: string;
  code: string;
  message: string;
}

export interface ValidateResponse {
  ok: boolean;
  errors: BlockError[];
}

export interface PlannedStep {
  id: string;
  trigger_id: string;
  kind: string;
  params: Record<string, unknown>;
  t_start: number;
  t_end: number;
  iteration: number[];
}

export interface PlanResponse {
  ok: boolean;
  total_seconds: number;
  steps: PlannedStep[];
  frames: import("../preview/frames").Frame[];
}

export type QueueStatus = "pending" | "approved" | "rejected" | "running" | "done" | "failed" | "cancelled";

export interface QueueItem {
  id: string;
  name: string;
  team?: string | null;
  status: QueueStatus;
  submitted_at: number;
  program: import("./program.types").Program;
}
