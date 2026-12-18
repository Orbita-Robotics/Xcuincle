import type { Program } from "./program.types";
import type { BlockError, PlanResponse, QueueItem, ServerEvent, ValidateResponse } from "./events";

// Empty = same origin (the Vite dev server proxies to the backend). Set VITE_API_URL to bypass the proxy.
export const API_URL: string = import.meta.env?.VITE_API_URL ?? "";

export class ApiError extends Error {
  constructor(public status: number, public body: unknown) {
    super(`HTTP ${status}`);
  }
  get blockErrors(): BlockError[] {
    const b = this.body as { errors?: BlockError[] } | undefined;
    return b?.errors ?? [];
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => undefined);
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

export const api = {
  validate: (p: Program) => request<ValidateResponse>("POST", "/programs/validate", p),
  plan: (p: Program) => request<PlanResponse>("POST", "/programs/plan", p),
  submit: (p: Program) => request<QueueItem>("POST", "/queue", p),
  queue: () => request<QueueItem[]>("GET", "/queue"),
  approve: (id: string) => request<QueueItem>("POST", `/queue/${id}/approve`),
  reject: (id: string) => request<QueueItem>("POST", `/queue/${id}/reject`),
  run: (id: string) => request<QueueItem>("POST", `/queue/${id}/run`),
  estop: () => request<{ ok: boolean }>("POST", "/estop"),
  voice: (text: string) => request<{ matched: boolean; trigger_id?: string }>("POST", "/voice", { text }),
  voiceMode: (enabled: boolean) => request<{ enabled: boolean }>("POST", "/voice/mode", { enabled }),
};

export interface Connection {
  send(msg: object): void;
  close(): void;
}

/** WebSocket with auto-reconnect. Operators send a heartbeat every 300 ms. */
export function connectWs(
  role: "viewer" | "operator",
  onEvent: (e: ServerEvent) => void,
  onStatus: (connected: boolean) => void = () => {},
): Connection {
  let ws: WebSocket | undefined;
  let closed = false;
  let beat: ReturnType<typeof setInterval> | undefined;

  const open = () => {
    const base = API_URL
      ? API_URL.replace(/^http/, "ws")
      : `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}`;
    ws = new WebSocket(`${base}/ws?role=${role}`);
    ws.onopen = () => {
      onStatus(true);
      if (role === "operator") {
        beat = setInterval(() => ws?.readyState === 1 && ws.send(JSON.stringify({ type: "heartbeat" })), 300);
      }
    };
    ws.onmessage = (m) => onEvent(JSON.parse(m.data) as ServerEvent);
    ws.onclose = () => {
      clearInterval(beat);
      onStatus(false);
      if (!closed) setTimeout(open, 1000);
    };
  };
  open();

  return {
    send: (msg) => ws?.readyState === 1 && ws.send(JSON.stringify(msg)),
    close: () => {
      closed = true;
      clearInterval(beat);
      ws?.close();
    },
  };
}
