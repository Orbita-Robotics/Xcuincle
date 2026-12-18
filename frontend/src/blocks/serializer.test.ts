import { describe, expect, it } from "vitest";
import * as Blockly from "blockly/core";
import type { Program } from "../api/program.types";
import { registerBlocks } from "./definitions";
import { programToState, stateToProgram, type WorkspaceState } from "./serializer";

const example: Program = {
  version: 1,
  robot: "go2",
  name: "Coreografía de bienvenida",
  team: "Equipo Coyotes",
  triggers: [
    {
      id: "t1", type: "on_start",
      body: [
        { id: "s1", type: "action", action: "stand_up" },
        { id: "s2", type: "action", action: "walk", params: { direction: "forward", seconds: 3 } },
        { id: "s3", type: "action", action: "gesture", params: { name: "hello" } },
        {
          id: "s4", type: "repeat", times: 2,
          body: [
            { id: "s5", type: "action", action: "gesture", params: { name: "dance1" } },
            { id: "s6", type: "wait", seconds: 1 },
          ],
        },
        { id: "s10", type: "action", action: "turn", params: { direction: "left", seconds: 1 } },
        { id: "s11", type: "action", action: "set_light", params: { level: 7 } },
        { id: "s7", type: "action", action: "sit_down" },
      ],
    },
    {
      id: "t2", type: "on_voice", phrase: "dame la pata",
      body: [
        { id: "s8", type: "action", action: "gesture", params: { name: "hello" } },
        { id: "s9", type: "action", action: "play_sound", params: { sound_id: "ladrido_sofi" } },
      ],
    },
  ],
};
const meta = { name: example.name, team: example.team };

describe("blockly <-> program.json", () => {
  it("round trips through the pure converters", () => {
    expect(stateToProgram(programToState(example), meta)).toEqual(example);
  });

  it("round trips through a real (headless) Blockly workspace", () => {
    registerBlocks();
    const ws = new Blockly.Workspace();
    Blockly.serialization.workspaces.load(programToState(example), ws);
    const saved = Blockly.serialization.workspaces.save(ws) as unknown as WorkspaceState;
    expect(stateToProgram(saved, meta)).toEqual(example);
    ws.dispose();
  });

  it("ignores loose blocks that are not inside a trigger", () => {
    const state: WorkspaceState = {
      blocks: { languageVersion: 0, blocks: [{ type: "rb_stand_up", id: "x", x: 0, y: 0 }] },
    };
    expect(() => stateToProgram(state, meta)).not.toThrow();
    expect(stateToProgram(state, meta).triggers).toEqual([]);
  });

  it("an empty workspace gives no triggers", () => {
    expect(stateToProgram(undefined, { name: "x" }).triggers).toEqual([]);
  });
});
