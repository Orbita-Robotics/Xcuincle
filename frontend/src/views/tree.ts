// Read-only tree view, generated from program.json.
import type { Program, Step } from "../api/program.types";
import { views } from "../i18n/es";
import { describeStep, esc } from "./describe";

function stepsHtml(steps: Step[]): string {
  return `<ul>${steps.map(stepHtml).join("")}</ul>`;
}

function stepHtml(step: Step): string {
  if (step.type === "repeat") {
    return `<li data-id="${esc(step.id)}" class="repeat"><span>${esc(views.repeatTree(step.times))}</span>${stepsHtml(step.body)}</li>`;
  }
  return `<li data-id="${esc(step.id)}"><span>${esc(describeStep(step))}</span></li>`;
}

export function treeHtml(program: Program): string {
  if (program.triggers.length === 0) return `<p class="empty">${views.emptyProgram}</p>`;
  const items = program.triggers.map((t) => {
    const label = t.type === "on_start" ? views.onStart : views.onVoice(t.phrase);
    return `<li data-id="${esc(t.id)}" class="trigger ${t.type}"><strong>${esc(label)}</strong>${stepsHtml(t.body)}</li>`;
  });
  return `<div class="tree"><h3>${esc(program.name)}</h3><ul class="root">${items.join("")}</ul></div>`;
}
