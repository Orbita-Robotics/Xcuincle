import * as Blockly from "blockly/core";
import "blockly/blocks";
import { blocks as t } from "../i18n/es";

export const COLORS = {
  body: "#111111",
  tricks: "#4f46e5",
  voice: "#16a34a",
  light: "#f59e0b",
  control: "#52525b",
  events: "#1e1b4b",
} as const;

const dropdown = (labels: Record<string, string>) => Object.entries(labels).map(([v, l]) => [l, v]);
const seconds = (def = 1) => ({ type: "field_number", name: "SECONDS", value: def, min: 0.5, max: 5, precision: 0.5 });
const stack = { previousStatement: null, nextStatement: null };

let registered = false;
export function registerBlocks(): void {
  if (registered) return;
  registered = true;
  Blockly.common.defineBlocksWithJsonArray([
    {
      type: "rb_on_start", message0: t.onStart,
      message1: "%1", args1: [{ type: "input_statement", name: "DO" }],
      colour: COLORS.events, hat: "cap",
    },
    {
      type: "rb_on_voice", message0: t.onVoice, args0: [{ type: "field_input", name: "PHRASE", text: "dame la pata" }],
      message1: "%1", args1: [{ type: "input_statement", name: "DO" }],
      colour: COLORS.voice, hat: "cap",
    },
    { type: "rb_stand_up", message0: t.standUp, ...stack, colour: COLORS.body },
    { type: "rb_sit_down", message0: t.sitDown, ...stack, colour: COLORS.body },
    {
      type: "rb_walk", message0: t.walk,
      args0: [{ type: "field_dropdown", name: "DIR", options: dropdown(t.directions) }, seconds(3)],
      ...stack, colour: COLORS.body,
    },
    {
      type: "rb_turn", message0: t.turn,
      args0: [
        { type: "field_dropdown", name: "DIR", options: [[t.directions.left, "left"], [t.directions.right, "right"]] },
        seconds(1),
      ],
      ...stack, colour: COLORS.body,
    },
    {
      type: "rb_gesture", message0: t.gesture,
      args0: [{ type: "field_dropdown", name: "NAME", options: dropdown(t.gestures) }],
      ...stack, colour: COLORS.tricks,
    },
    {
      type: "rb_play_sound", message0: t.playSound,
      args0: [{ type: "field_dropdown", name: "SOUND", options: dropdown(t.sounds) }],
      ...stack, colour: COLORS.tricks,
    },
    {
      type: "rb_set_light", message0: t.setLight,
      args0: [{ type: "field_number", name: "LEVEL", value: 5, min: 0, max: 10, precision: 1 }],
      ...stack, colour: COLORS.light,
    },
    {
      type: "rb_repeat", message0: t.repeat, args0: [
        { type: "field_number", name: "TIMES", value: 2, min: 1, max: 5, precision: 1 },
      ],
      message1: "%1", args1: [{ type: "input_statement", name: "DO" }],
      ...stack, colour: COLORS.control,
    },
    { type: "rb_wait", message0: t.wait, args0: [seconds(1)], ...stack, colour: COLORS.control },
  ]);
}

export const toolbox = {
  kind: "categoryToolbox",
  contents: [
    { kind: "category", name: t.categories.events, colour: COLORS.events, contents: [
      { kind: "block", type: "rb_on_start" }, { kind: "block", type: "rb_on_voice" },
    ]},
    { kind: "category", name: t.categories.body, colour: COLORS.body, contents: [
      { kind: "block", type: "rb_stand_up" }, { kind: "block", type: "rb_walk" },
      { kind: "block", type: "rb_turn" }, { kind: "block", type: "rb_sit_down" },
    ]},
    { kind: "category", name: t.categories.tricks, colour: COLORS.tricks, contents: [
      { kind: "block", type: "rb_gesture" }, { kind: "block", type: "rb_play_sound" },
    ]},
    { kind: "category", name: t.categories.light, colour: COLORS.light, contents: [
      { kind: "block", type: "rb_set_light" },
    ]},
    { kind: "category", name: t.categories.control, colour: COLORS.control, contents: [
      { kind: "block", type: "rb_repeat" }, { kind: "block", type: "rb_wait" },
    ]},
  ],
};
