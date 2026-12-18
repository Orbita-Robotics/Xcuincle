import "./style.css";
import { mountEditor } from "./editor";
import { mountOperator } from "./operator/operator";
import { mountVoice } from "./voice/voice";

const root = document.querySelector<HTMLDivElement>("#app")!;
let unmount: (() => void) | undefined;

function route() {
  unmount?.();
  root.innerHTML = "";
  const page = location.hash.replace(/^#\/?/, "");
  if (page === "operator") unmount = mountOperator(root);
  else if (page === "voice") unmount = mountVoice(root);
  else {
    mountEditor(root);
    unmount = undefined;
  }
}

window.addEventListener("hashchange", route);
route();
