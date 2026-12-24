import * as Blockly from "blockly/core";
import * as Es from "blockly/msg/es";
import { ApiError, api } from "./api/client";
import type { BlockError } from "./api/events";
import { registerBlocks, toolbox } from "./blocks/definitions";
import { Preview } from "./preview/preview";
import { stateToProgram, type WorkspaceState } from "./blocks/serializer";
import { shell, ui, views } from "./i18n/es";
import { nav } from "./shell";
import { theme } from "./blocks/theme";
import { flowchartSvg } from "./views/flowchart";
import { treeHtml } from "./views/tree";

const STORAGE_KEY = "robobloques.workspace";

export function mountEditor(root: HTMLElement): { workspace: Blockly.WorkspaceSvg } {
  Blockly.setLocale(Es as unknown as Record<string, string>);
  registerBlocks();

  root.innerHTML = `
    <div class="shell">
      ${nav("editor")}
      <div class="page">
        <header class="top">
          <div class="grow">
            <input id="pname" class="title-input" placeholder="${ui.programName}" aria-label="${ui.programName}" />
            <input id="team" class="team-input" placeholder="${ui.teamName}" aria-label="${ui.teamName}" />
          </div>
          <div class="actions-top">
            <button id="play">${ui.play}</button>
            <button id="validate">${ui.validate}</button>
            <button id="send" class="primary">${ui.sendToOperator}</button>
          </div>
        </header>
        <main class="editor">
          <section class="surface prog">
            <h2>${shell.yourProgram}</h2>
            <div id="workspace"></div>
          </section>
          <aside class="surface side">
            <nav class="tabs">
              <button data-tab="preview" class="active">${views.tabs.preview}</button>
              <button data-tab="tree">${views.tabs.tree}</button>
              <button data-tab="flow">${views.tabs.flowchart}</button>
            </nav>
            <div id="preview" class="panel" aria-label="${ui.preview}"></div>
            <div id="tree" class="panel scroll" hidden></div>
            <div id="flow" class="panel scroll" hidden></div>
            <div id="messages" aria-live="polite"></div>
          </aside>
        </main>
      </div>
    </div>`;

  const $ = <T extends HTMLElement>(id: string) => root.querySelector<T>(`#${id}`)!;
  const workspace = Blockly.inject($("workspace"), {
    toolbox,
    theme,
    renderer: "zelos",
    media: "/blockly-media/",
    trashcan: true,
    grid: { spacing: 24, length: 2, colour: "#dcdce8", snap: true },
    zoom: { controls: true, wheel: true, startScale: 0.9 },
  });

  // Restore the last session (students may reload the page).
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      const s = JSON.parse(saved) as { team: string; name: string; state: WorkspaceState };
      $<HTMLInputElement>("team").value = s.team;
      $<HTMLInputElement>("pname").value = s.name;
      Blockly.serialization.workspaces.load(s.state, workspace);
    }
  } catch {
    /* ignore corrupt storage */
  }

  const currentProgram = () =>
    stateToProgram(Blockly.serialization.workspaces.save(workspace) as unknown as WorkspaceState, {
      name: $<HTMLInputElement>("pname").value.trim() || ui.defaultProgramName,
      team: $<HTMLInputElement>("team").value.trim() || undefined,
    });

  const renderViews = () => {
    const program = currentProgram();
    $("tree").innerHTML = treeHtml(program);
    $("flow").innerHTML = flowchartSvg(program);
  };
  root.querySelectorAll<HTMLButtonElement>(".tabs button").forEach((btn) => {
    btn.onclick = () => {
      root.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("active", b === btn));
      for (const id of ["preview", "tree", "flow"]) $(id).hidden = id !== btn.dataset.tab;
      if (btn.dataset.tab !== "preview") renderViews();
    };
  });

  const persist = () => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({
        team: $<HTMLInputElement>("team").value,
        name: $<HTMLInputElement>("pname").value,
        state: Blockly.serialization.workspaces.save(workspace),
      }));
    } catch {
      /* storage may be unavailable */
    }
  };
  workspace.addChangeListener((e) => {
    if (!e.isUiEvent) persist();
  });

  const messages = $("messages");
  const say = (html: string) => (messages.innerHTML = html);

  const showErrors = (errors: BlockError[]) => {
    for (const b of workspace.getAllBlocks(false)) b.setWarningText(null);
    for (const e of errors) workspace.getBlockById(e.id)?.setWarningText(e.message);
    say(`<ul class="err">${errors.map((e) => `<li>${e.message}</li>`).join("")}</ul>`);
  };

  const check = async (): Promise<boolean> => {
    const res = await api.validate(currentProgram());
    if (res.ok) {
      showErrors([]);
      say(`<p class="ok">${ui.valid}</p>`);
    } else {
      showErrors(res.errors);
    }
    return res.ok;
  };

  const guard = (fn: () => Promise<void>) => async () => {
    try {
      await fn();
    } catch (err) {
      if (err instanceof ApiError && err.blockErrors.length) showErrors(err.blockErrors);
      else say(`<p class="err">${ui.backendDown}</p>`);
    }
  };

  $("validate").onclick = guard(async () => void (await check()));
  $("send").onclick = guard(async () => {
    if (!(await check())) return;
    await api.submit(currentProgram());
    say(`<p class="ok">${ui.sent}</p>`);
  });

  const preview = new Preview($("preview"));
  let lit: string | null = null;
  preview.onStep = (id) => {
    if (lit && lit !== id) workspace.highlightBlock(lit, false);
    if (id && id !== lit) workspace.highlightBlock(id, true);
    lit = id;
  };
  $("play").onclick = guard(async () => {
    if (!(await check())) return;
    const plan = await api.plan(currentProgram());
    preview.play(plan.frames);
  });

  window.addEventListener("resize", () => Blockly.svgResize(workspace));
  return { workspace };
}
