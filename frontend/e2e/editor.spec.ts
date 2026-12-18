import { expect, test } from "@playwright/test";
import type { Program } from "../src/api/program.types";
import { programToState } from "../src/blocks/serializer";

const program: Program = {
  version: 1, robot: "go2", name: "Coreografía de prueba", team: "Equipo Coyotes",
  triggers: [
    {
      id: "t1", type: "on_start",
      body: [
        { id: "s1", type: "action", action: "stand_up" },
        { id: "s2", type: "action", action: "walk", params: { direction: "forward", seconds: 3 } },
        { id: "s3", type: "action", action: "gesture", params: { name: "hello" } },
        { id: "s4", type: "repeat", times: 2, body: [
          { id: "s5", type: "action", action: "gesture", params: { name: "dance1" } },
          { id: "s6", type: "wait", seconds: 1 },
        ] },
        { id: "s7", type: "action", action: "sit_down" },
      ],
    },
    {
      id: "t2", type: "on_voice", phrase: "dame la pata",
      body: [{ id: "s8", type: "action", action: "gesture", params: { name: "hello" } }],
    },
  ],
};

test.beforeEach(async ({ page }) => {
  const saved = { team: program.team, name: program.name, state: programToState(program) };
  await page.addInitScript((s) => localStorage.setItem("robobloques.workspace", JSON.stringify(s)), saved);
});

test("student sees the program move in the preview and sends it to the operator", async ({ page, request }) => {
  await page.goto("/");
  await expect(page.locator("#workspace .blocklyMainBackground")).toBeVisible();
  await expect(page.locator(".blocklyDraggable").first()).toBeVisible();

  await page.getByRole("button", { name: "Ver en la vista previa" }).click();
  await expect(page.locator("#messages .ok")).toContainText("válido");
  await expect(page.locator("#preview canvas")).toBeVisible();
  await page.screenshot({ path: "test-results/editor.png" });

  await page.getByRole("button", { name: "Enviar al operador" }).click();
  await expect(page.locator("#messages .ok")).toContainText("Enviado");

  const queue = await (await request.get("http://localhost:8000/queue")).json();
  expect(queue).toHaveLength(1);
  expect(queue[0].name).toBe("Coreografía de prueba");
  expect(queue[0].status).toBe("pending");
});

test("shows the validation error on the block", async ({ page }) => {
  const bad = structuredClone(program);
  (bad.triggers[0].body[3] as { times: number }).times = 9;
  const saved = { team: "x", name: "malo", state: programToState(bad) };
  await page.addInitScript((s) => localStorage.setItem("robobloques.workspace", JSON.stringify(s)), saved);
  await page.goto("/");
  await page.getByRole("button", { name: "Revisar" }).click();
  await expect(page.locator("#messages .err")).toContainText("máximo es 60 s");
});
