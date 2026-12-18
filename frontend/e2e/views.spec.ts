import { expect, test } from "@playwright/test";
import type { Program } from "../src/api/program.types";
import { programToState } from "../src/blocks/serializer";

const program: Program = {
  version: 1, robot: "go2", name: "Vistas", team: "T",
  triggers: [{ id: "t1", type: "on_start", body: [
    { id: "s1", type: "action", action: "stand_up" },
    { id: "s4", type: "repeat", times: 2, body: [
      { id: "s5", type: "action", action: "gesture", params: { name: "dance1" } },
      { id: "s6", type: "wait", seconds: 1 },
    ] },
    { id: "s7", type: "action", action: "sit_down" },
  ] }],
};

test("tree and flowchart tabs show the program", async ({ page }) => {
  await page.addInitScript((s) => localStorage.setItem("robobloques.workspace", JSON.stringify(s)),
    { team: "T", name: "Vistas", state: programToState(program) });
  await page.goto("/");
  await page.getByRole("button", { name: "Árbol" }).click();
  await expect(page.locator("#tree")).toContainText("Repetir 2 veces");
  await page.getByRole("button", { name: "Diagrama" }).click();
  await expect(page.locator("#flow svg")).toBeVisible();
  await expect(page.locator("#flow")).toContainText("¿Ya repetí 2 veces?");
  await page.screenshot({ path: "test-results/flowchart.png" });
});
