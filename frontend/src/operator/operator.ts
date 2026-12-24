import { api, connectWs, type Connection } from "../api/client";
import type { QueueItem, RobotState } from "../api/events";
import { operator as t, shell } from "../i18n/es";
import { nav } from "../shell";
import { Preview } from "../preview/preview";
import { esc } from "../views/describe";
import { flowchartSvg } from "../views/flowchart";
import { treeHtml } from "../views/tree";
import { canApprove, canReject, canRun } from "./rules";

export function mountOperator(root: HTMLElement): () => void {
  root.innerHTML = `
    <div class="shell">
      ${nav("operator")}
      <div class="page">
        <header class="top">
          <div class="grow"><h1>${t.title}</h1></div>
          <div class="actions-top">
            <span id="conn" class="pill off">${t.disconnected}</span>
            <label class="switch"><input id="voice" type="checkbox" /> ${t.voiceMode}</label>
          </div>
        </header>
        <div id="estop-banner" hidden>${t.estopBanner}</div>
        <main class="operator">
          <section class="surface queue">
            <h2>${t.queue}</h2>
            <div id="items"></div>
          </section>
          <section class="surface detail">
            <div id="detail"><p class="empty">${t.select}</p></div>
          </section>
          <aside class="side-col">
            <div id="op-preview" class="panel"></div>
            <div id="robot-info" class="surface"></div>
          </aside>
        </main>
      </div>
    </div>
    <button id="stop" class="stop" aria-label="${t.stop}">${t.stop}</button>`;

  const $ = <T extends HTMLElement>(id: string) => root.querySelector<T>(`#${id}`)!;
  const preview = new Preview($("op-preview"));
  let items: QueueItem[] = [];
  let selected: string | undefined;
  let checks = [false, false, false, false];

  const conn: Connection = connectWs(
    "operator",
    (e) => {
      if (e.type === "robot_state") {
        preview.update(e);
        renderInfo(e);
      } else if (e.type === "estop") {
        $("estop-banner").hidden = false;
        void refresh();
      } else if (e.type === "program_done" || e.type === "error") {
        void refresh();
      }
    },
    (ok) => {
      const pill = $("conn");
      pill.textContent = ok ? t.connected : t.disconnected;
      pill.className = `pill ${ok ? "on" : "off"}`;
    },
  );

  function renderInfo(s: RobotState) {
    const pct = Math.max(0, Math.min(100, Math.round(s.battery)));
    $("robot-info").innerHTML = `
      <div class="tile"><small>${shell.position}</small><b>${s.x.toFixed(2)} m, ${s.y.toFixed(2)} m</b></div>
      <div class="tile"><small>${shell.mode}</small><b>${esc(s.mode)}</b></div>
      <div class="tile wide"><small>${shell.battery} · ${pct}%</small><span class="meter"><i style="width:${pct}%"></i></span></div>`;
  }

  const current = () => items.find((i) => i.id === selected);
  const running = () => items.some((i) => i.status === "running");

  function renderQueue() {
    $("items").innerHTML = items.length
      ? items
          .map(
            (i) => `<button class="card ${i.id === selected ? "sel" : ""}" data-id="${i.id}">
              <strong>${esc(i.name)}</strong><span>${esc(i.team ?? "")}</span>
              <em class="st ${i.status}">${t.status[i.status]}</em></button>`,
          )
          .join("")
      : `<p class="empty">${t.emptyQueue}</p>`;
    root.querySelectorAll<HTMLButtonElement>(".card").forEach((b) => {
      b.onclick = () => {
        if (selected !== b.dataset.id) checks = [false, false, false, false];
        selected = b.dataset.id;
        render();
      };
    });
  }

  function renderDetail() {
    const item = current();
    if (!item) {
      $("detail").innerHTML = `<p class="empty">${t.select}</p>`;
      return;
    }
    const n = checks.filter(Boolean).length;
    $("detail").innerHTML = `
      <h2>${esc(item.name)} <small>${esc(item.team ?? "")}</small></h2>
      <div class="actions">
        <button id="approve" class="primary" ${canApprove(item) ? "" : "disabled"}>${t.approve}</button>
        <button id="reject" ${canReject(item) ? "" : "disabled"}>${t.reject}</button>
      </div>
      <div class="checklist">
        <h3>${t.checklistTitle} <b id="progress">${t.checklistProgress(n)}</b></h3>
        ${t.checklist
          .map((label, i) => `<label><input type="checkbox" data-i="${i}" ${checks[i] ? "checked" : ""}/> ${label}</label>`)
          .join("")}
        <button id="run" class="primary big" ${canRun(checks, item, running()) ? "" : "disabled"}>${t.run}</button>
      </div>
      <div class="views"><div class="tree-wrap">${treeHtml(item.program)}</div>
      <div class="flow-wrap">${flowchartSvg(item.program)}</div></div>`;

    $("approve").onclick = () => act(() => api.approve(item.id));
    $("reject").onclick = () => act(() => api.reject(item.id));
    $("run").onclick = () =>
      act(async () => {
        await api.run(item.id);
        checks = [false, false, false, false]; // every run needs a fresh check
        $("estop-banner").hidden = true;
      });
    root.querySelectorAll<HTMLInputElement>(".checklist input").forEach((box) => {
      box.onchange = () => {
        checks[Number(box.dataset.i)] = box.checked;
        // update only the counter and the run button, so focus is not lost
        $("progress").textContent = t.checklistProgress(checks.filter(Boolean).length);
        $<HTMLButtonElement>("run").disabled = !canRun(checks, current(), running());
      };
    });
  }

  const render = () => {
    renderQueue();
    renderDetail();
  };

  async function act(fn: () => Promise<unknown>) {
    try {
      await fn();
    } catch {
      /* the next refresh shows the real state */
    }
    await refresh();
  }

  async function refresh() {
    try {
      items = await api.queue();
      // keep the detail panel stable while the operator ticks the checklist
      renderQueue();
      const item = current();
      if (item && document.activeElement?.closest(".checklist")) {
        $<HTMLButtonElement>("run").disabled = !canRun(checks, item, running());
      } else {
        renderDetail();
      }
    } catch {
      /* backend offline: connection pill already shows it */
    }
  }

  $("stop").onclick = () => {
    conn.send({ type: "estop" });
    void api.estop().then(refresh, refresh);
  };
  $<HTMLInputElement>("voice").onchange = (ev) => void api.voiceMode((ev.target as HTMLInputElement).checked);

  void refresh();
  const poll = setInterval(refresh, 1000);
  return () => {
    clearInterval(poll);
    conn.close();
    preview.dispose();
  };
}
