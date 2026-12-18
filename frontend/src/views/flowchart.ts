// Read-only flowchart (SVG), generated from program.json.
// A repeat is a diamond "Have I repeated N times?": No -> body -> back; Yes -> continue.
import type { Program, Step } from "../api/program.types";
import { views } from "../i18n/es";
import { describeStep, esc } from "./describe";

const W = 200, H = 40, GAP = 28, DW = 230, DH = 64, INDENT = 250;

class Canvas {
  parts: string[] = [];
  maxX = 0;
  box(cx: number, y: number, text: string, cls: string, id?: string) {
    this.maxX = Math.max(this.maxX, cx + W / 2);
    const attr = id ? ` data-id="${esc(id)}"` : "";
    this.parts.push(
      `<g class="${cls}"${attr}><rect x="${cx - W / 2}" y="${y}" width="${W}" height="${H}" rx="${cls === "terminal" ? 20 : 6}"/>` +
        `<text x="${cx}" y="${y + H / 2 + 5}" text-anchor="middle">${esc(text)}</text></g>`,
    );
  }
  diamond(cx: number, y: number, text: string, id: string) {
    this.maxX = Math.max(this.maxX, cx + DW / 2);
    const cy = y + DH / 2;
    this.parts.push(
      `<g class="decision" data-id="${esc(id)}"><polygon points="${cx},${y} ${cx + DW / 2},${cy} ${cx},${y + DH} ${cx - DW / 2},${cy}"/>` +
        `<text x="${cx}" y="${cy + 5}" text-anchor="middle">${esc(text)}</text></g>`,
    );
  }
  path(d: string, arrow = true) {
    this.parts.push(`<path d="${d}" class="edge"${arrow ? ' marker-end="url(#arrow)"' : ""}/>`);
  }
  label(x: number, y: number, text: string) {
    this.parts.push(`<text x="${x}" y="${y}" class="edge-label">${esc(text)}</text>`);
  }
}

/** Draws steps in a column centred at cx starting at y.
 *  Returns the y where the next node would start and the bottom of the last node (for linking). */
function column(c: Canvas, steps: Step[], cx: number, y: number): { y: number; last: number | null } {
  let last: number | null = null;
  for (const step of steps) {
    if (last !== null) c.path(`M${cx},${last} L${cx},${y}`);
    if (step.type !== "repeat") {
      c.box(cx, y, describeStep(step), "step", step.id);
      last = y + H;
      y += H + GAP;
      continue;
    }
    // Repeat: diamond; "No" -> body on the right, then loop back above the diamond; "Yes" -> continue down.
    const cy = y + DH / 2;
    c.diamond(cx, y, views.repeatQuestion(step.times), step.id);
    let extent = y + DH;
    if (step.body.length) {
      const bx = cx + INDENT;
      c.path(`M${cx + DW / 2},${cy} L${bx - W / 2},${cy}`);
      c.label(cx + DW / 2 + 8, cy - 6, views.no);
      const inner = column(c, step.body, bx, cy - H / 2);
      const bodyBottom = inner.last ?? cy;
      extent = Math.max(extent, inner.y - GAP);
      const loopX = Math.max(bx + W / 2 + 30, c.maxX + 20);
      const top = y - GAP / 2;
      const under = extent + 14;
      c.path(`M${bx},${bodyBottom} L${bx},${under} L${loopX},${under} L${loopX},${top} L${cx},${top} L${cx},${y}`);
      c.maxX = Math.max(c.maxX, loopX);
      extent = under;
    }
    c.label(cx + 8, y + DH + 16, views.yes);
    last = y + DH;
    y = extent + GAP;
  }
  return { y, last };
}

export function flowchartSvg(program: Program): string {
  if (program.triggers.length === 0) return `<p class="empty">${views.emptyProgram}</p>`;
  const c = new Canvas();
  const cx = W / 2 + 20;
  let y = 20;
  for (const t of program.triggers) {
    c.box(cx, y, t.type === "on_start" ? views.onStart : views.onVoice(t.phrase), "terminal", t.id);
    y += H;
    c.path(`M${cx},${y} L${cx},${y + GAP}`);
    y += GAP;
    const inner = column(c, t.body, cx, y);
    if (inner.last !== null) {
      c.path(`M${cx},${inner.last} L${cx},${inner.y}`);
      y = inner.y;
    }
    c.box(cx, y, views.end, "terminal");
    y += H + GAP * 2;
  }
  const width = Math.max(c.maxX + 40, 260);
  return (
    `<svg class="flowchart" viewBox="0 0 ${width} ${y}" xmlns="http://www.w3.org/2000/svg">` +
    `<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">` +
    `<path d="M0,0 L10,5 L0,10 z" fill="#1e1b4b"/></marker></defs>${c.parts.join("")}</svg>`
  );
}
