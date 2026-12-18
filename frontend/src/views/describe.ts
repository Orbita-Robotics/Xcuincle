import type { Step } from "../api/program.types";
import { blocks, views } from "../i18n/es";

const dirs = blocks.directions as Record<string, string>;
const gestures = blocks.gestures as Record<string, string>;
const sounds = blocks.sounds as Record<string, string>;

/** One-line Spanish description of a non-repeat step. */
export function describeStep(step: Exclude<Step, { type: "repeat" }>): string {
  if (step.type === "wait") return views.wait(step.seconds);
  switch (step.action) {
    case "stand_up": return views.standUp;
    case "sit_down": return views.sitDown;
    case "walk": return views.walk(dirs[step.params.direction], step.params.seconds);
    case "turn": return views.turn(dirs[step.params.direction], step.params.seconds);
    case "gesture": return views.gesture(gestures[step.params.name]);
    case "set_light": return views.setLight(step.params.level);
    case "play_sound": return views.playSound(sounds[step.params.sound_id] ?? step.params.sound_id);
  }
}

export function esc(text: string): string {
  return text.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
}
