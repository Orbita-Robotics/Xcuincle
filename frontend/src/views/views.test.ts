import { describe, expect, it } from "vitest";
import type { Program } from "../api/program.types";
import { flowchartSvg } from "./flowchart";
import { treeHtml } from "./tree";

const program: Program = {
  version: 1, robot: "go2", name: "Demo <b>",
  triggers: [
    {
      id: "t1", type: "on_start",
      body: [
        { id: "s1", type: "action", action: "stand_up" },
        { id: "s4", type: "repeat", times: 2, body: [
          { id: "s5", type: "action", action: "gesture", params: { name: "dance1" } },
          { id: "s6", type: "wait", seconds: 1 },
        ] },
        { id: "s7", type: "action", action: "sit_down" },
      ],
    },
    { id: "t2", type: "on_voice", phrase: "dame <la> pata", body: [{ id: "s8", type: "action", action: "gesture", params: { name: "hello" } }] },
  ],
};

describe("tree view", () => {
  const html = treeHtml(program);
  it("lists every block id with Spanish text", () => {
    for (const id of ["t1", "t2", "s1", "s4", "s5", "s6", "s7", "s8"]) expect(html).toContain(`data-id="${id}"`);
    expect(html).toContain("Repetir 2 veces");
    expect(html).toContain("Truco: baile 1");
  });
  it("nests the repeat body", () => {
    expect(html).toMatch(/Repetir 2 veces<\/span><ul><li data-id="s5"/);
  });
  it("escapes student-provided text", () => {
    expect(html).not.toContain("<b>");
    expect(html).toContain("Demo &lt;b&gt;");
    expect(html).toContain("dame &lt;la&gt; pata");
  });
  it("handles an empty program", () => {
    expect(treeHtml({ ...program, triggers: [] as unknown as Program["triggers"] })).toContain("Todavía no hay bloques");
  });
});

describe("flowchart view", () => {
  const svg = flowchartSvg(program);
  it("draws the repeat as a diamond with the question", () => {
    expect(svg).toContain("<polygon");
    expect(svg).toContain("¿Ya repetí 2 veces?");
    expect(svg).toContain(">Sí<");
    expect(svg).toContain(">No<");
  });
  it("has one node per step plus terminals", () => {
    const ids = [...svg.matchAll(/data-id="([^"]+)"/g)].map((m) => m[1]);
    expect(ids).toEqual(expect.arrayContaining(["t1", "t2", "s1", "s4", "s5", "s6", "s7", "s8"]));
    expect((svg.match(/class="terminal"/g) ?? []).length).toBe(4); // start+end per trigger
  });
  it("is well-formed SVG with no unescaped student text", () => {
    expect(svg.startsWith("<svg")).toBe(true);
    expect(svg.endsWith("</svg>")).toBe(true);
    expect(svg).not.toContain("<la>");
  });
  it("nodes do not overlap vertically in the main column", () => {
    const ys = [...svg.matchAll(/<g class="(?:step|terminal)"[^>]*><rect x="(\d+)" y="(\d+)"/g)]
      .filter((m) => Number(m[1]) < 100)
      .map((m) => Number(m[2]));
    for (let i = 1; i < ys.length; i++) expect(ys[i] - ys[i - 1]).toBeGreaterThanOrEqual(40);
  });
});
