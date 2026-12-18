// Pure converters between Blockly's JSON workspace state and program.json.
// No Blockly import here, so they are trivially testable.
import type { Program, Step } from "../api/program.types";

export interface BlockState {
  type: string;
  id?: string;
  x?: number;
  y?: number;
  fields?: Record<string, string | number>;
  inputs?: Record<string, { block?: BlockState }>;
  next?: { block?: BlockState };
}

export interface WorkspaceState {
  blocks: { languageVersion: number; blocks: BlockState[] };
}

export interface ProgramMeta {
  name: string;
  team?: string;
}

let counter = 0;
const newId = () => `b${Date.now().toString(36)}${(counter++).toString(36)}`;

function chain(first: BlockState | undefined): BlockState[] {
  const out: BlockState[] = [];
  for (let b = first; b; b = b.next?.block) out.push(b);
  return out;
}

function stepFromBlock(b: BlockState): Step | null {
  const id = b.id ?? newId();
  const f = b.fields ?? {};
  switch (b.type) {
    case "rb_stand_up":
      return { id, type: "action", action: "stand_up" };
    case "rb_sit_down":
      return { id, type: "action", action: "sit_down" };
    case "rb_walk":
      return {
        id, type: "action", action: "walk",
        params: { direction: f.DIR as "forward", seconds: Number(f.SECONDS) },
      };
    case "rb_turn":
      return {
        id, type: "action", action: "turn",
        params: { direction: f.DIR as "left", seconds: Number(f.SECONDS) },
      };
    case "rb_gesture":
      return { id, type: "action", action: "gesture", params: { name: f.NAME as "hello" } };
    case "rb_set_light":
      return { id, type: "action", action: "set_light", params: { level: Number(f.LEVEL) } };
    case "rb_play_sound":
      return { id, type: "action", action: "play_sound", params: { sound_id: String(f.SOUND) } };
    case "rb_repeat":
      return { id, type: "repeat", times: Number(f.TIMES), body: bodyOf(b, "DO") };
    case "rb_wait":
      return { id, type: "wait", seconds: Number(f.SECONDS) };
    default:
      return null;
  }
}

function bodyOf(b: BlockState, input: string): Step[] {
  return chain(b.inputs?.[input]?.block)
    .map(stepFromBlock)
    .filter((s): s is Step => s !== null);
}

export function stateToProgram(state: WorkspaceState | undefined, meta: ProgramMeta): Program {
  const top = state?.blocks?.blocks ?? [];
  const triggers: Program["triggers"] = [] as unknown as Program["triggers"];
  // Visual order: top to bottom, then left to right.
  const ordered = [...top].sort((a, b) => (a.y ?? 0) - (b.y ?? 0) || (a.x ?? 0) - (b.x ?? 0));
  for (const b of ordered) {
    const id = b.id ?? newId();
    if (b.type === "rb_on_start") {
      triggers.push({ id, type: "on_start", body: bodyOf(b, "DO") });
    } else if (b.type === "rb_on_voice") {
      triggers.push({ id, type: "on_voice", phrase: String(b.fields?.PHRASE ?? ""), body: bodyOf(b, "DO") });
    }
  }
  const program: Program = { version: 1, robot: "go2", name: meta.name, triggers };
  if (meta.team) program.team = meta.team;
  return program;
}

function blockFromStep(step: Step): BlockState {
  if (step.type === "wait") {
    return { type: "rb_wait", id: step.id, fields: { SECONDS: step.seconds } };
  }
  if (step.type === "repeat") {
    return {
      type: "rb_repeat", id: step.id, fields: { TIMES: step.times },
      inputs: { DO: stackOf(step.body) },
    };
  }
  switch (step.action) {
    case "stand_up":
      return { type: "rb_stand_up", id: step.id };
    case "sit_down":
      return { type: "rb_sit_down", id: step.id };
    case "walk":
      return { type: "rb_walk", id: step.id, fields: { DIR: step.params.direction, SECONDS: step.params.seconds } };
    case "turn":
      return { type: "rb_turn", id: step.id, fields: { DIR: step.params.direction, SECONDS: step.params.seconds } };
    case "gesture":
      return { type: "rb_gesture", id: step.id, fields: { NAME: step.params.name } };
    case "set_light":
      return { type: "rb_set_light", id: step.id, fields: { LEVEL: step.params.level } };
    case "play_sound":
      return { type: "rb_play_sound", id: step.id, fields: { SOUND: step.params.sound_id } };
  }
}

function stackOf(steps: Step[]): { block?: BlockState } {
  let next: { block?: BlockState } | undefined;
  for (let i = steps.length - 1; i >= 0; i--) {
    const block = blockFromStep(steps[i]);
    if (next) block.next = next;
    next = { block };
  }
  return next ?? {};
}

export function programToState(program: Program): WorkspaceState {
  const blocks = program.triggers.map((t, i): BlockState => {
    const base = { id: t.id, x: 30, y: 30 + i * 360, inputs: { DO: stackOf(t.body) } };
    return t.type === "on_start"
      ? { type: "rb_on_start", ...base }
      : { type: "rb_on_voice", ...base, fields: { PHRASE: t.phrase } };
  });
  return { blocks: { languageVersion: 0, blocks } };
}
