import { expect, test } from "@playwright/test";
import type { Program } from "../src/api/program.types";
import { programToState } from "../src/blocks/serializer";

const program: Program = {
  version: 1, robot: "go2", name: "Programa del operador", team: "Equipo Coyotes",
  triggers: [{ id: "t1", type: "on_start", body: [
    { id: "s1", type: "action", action: "stand_up" },
    { id: "s2", type: "action", action: "walk", params: { direction: "forward", seconds: 5 } },
    { id: "s3", type: "action", action: "walk", params: { direction: "backward", seconds: 5 } },
    { id: "s4", type: "action", action: "sit_down" },
  ] }],
};

test("team sends, operator approves, runs in mock and presses STOP", async ({ browser, request }) => {
  // Team: open the editor with the program and send it.
  const team = await browser.newPage();
  await team.addInitScript((s) => localStorage.setItem("robobloques.workspace", JSON.stringify(s)),
    { team: program.team, name: program.name, state: programToState(program) });
  await team.goto("/");
  await team.getByRole("button", { name: "Enviar al operador" }).click();
  await expect(team.locator("#messages .ok")).toContainText("Enviado");

  // Operator.
  const op = await browser.newPage();
  await op.goto("/#/operator");
  await expect(op.locator("#conn")).toHaveText("Conectado");
  await op.locator(".card", { hasText: "Programa del operador" }).click();
  await expect(op.locator(".card.sel .st")).toHaveText("Pendiente");

  // Cannot run before approval, and not without the full checklist.
  await expect(op.locator("#run")).toBeDisabled();
  await op.getByRole("button", { name: "Aprobar" }).click();
  await expect(op.locator(".card.sel .st")).toHaveText("Aprobado");
  await expect(op.locator("#run")).toBeDisabled();
  const boxes = op.locator(".checklist input");
  for (let i = 0; i < 3; i++) await boxes.nth(i).check();
  await expect(op.locator("#progress")).toHaveText("3/4");
  await expect(op.locator("#run")).toBeDisabled();
  await boxes.nth(3).check();
  await expect(op.locator("#progress")).toHaveText("4/4");
  await expect(op.locator("#run")).toBeEnabled();

  // Run, then STOP in the middle.
  await op.locator("#run").click();
  await expect(op.locator(".card.sel .st")).toHaveText("En ejecución");
  await expect.poll(async () => (await (await request.get("http://localhost:8000/state")).json()).mode).toBe("moving");
  await op.screenshot({ path: "test-results/operator.png" });
  await op.getByRole("button", { name: "DETENER" }).click();
  await expect(op.locator("#estop-banner")).toBeVisible();
  await expect(op.locator(".card.sel .st")).toHaveText("Cancelado");
  const state = await (await request.get("http://localhost:8000/state")).json();
  expect(state.running).toBe(false);
  expect(state.mode).not.toBe("moving");
  // The checklist resets: the next run needs a fresh 4/4.
  await expect(op.locator("#progress")).toHaveText("0/4");
});
