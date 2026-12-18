import { describe, expect, it } from "vitest";
import schema from "../../../shared/program.schema.json";
import type { Program } from "./program.types";
import { es } from "../i18n/es";

const example: Program = {
  version: 1,
  robot: "go2",
  name: "Demo",
  triggers: [
    {
      id: "t1",
      type: "on_start",
      body: [
        { id: "s1", type: "action", action: "stand_up" },
        { id: "s2", type: "action", action: "walk", params: { direction: "forward", seconds: 3 } },
        { id: "s3", type: "repeat", times: 2, body: [{ id: "s4", type: "wait", seconds: 1 }] },
      ],
    },
  ],
};

describe("program contract", () => {
  it("schema declares the same top-level fields as the TS type", () => {
    expect(Object.keys(schema.properties).sort()).toEqual(
      ["name", "robot", "team", "triggers", "version"],
    );
    expect(Object.keys(example).every((k) => k in schema.properties)).toBe(true);
  });

  it("does not whitelist forbidden actions", () => {
    const text = JSON.stringify(schema);
    for (const bad of ["front_flip", "back_flip", "handstand", "pounce", "jump"]) {
      expect(text).not.toContain(bad);
    }
  });

  it("has an app title", () => {
    expect(es.appTitle).toBe("RoboBloques");
  });
});
