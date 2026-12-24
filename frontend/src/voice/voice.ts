import { api } from "../api/client";
import { voiceUi as t } from "../i18n/es";
import { nav } from "../shell";

type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: { resultIndex: number; results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }> }) => void) | null;
  onend: (() => void) | null;
  onerror: (() => void) | null;
  start(): void;
  stop(): void;
};

/** Sends a recognized phrase to the backend and returns the message to show. */
export async function handleTranscript(text: string, send: typeof api.voice = api.voice): Promise<string> {
  try {
    const res = await send(text);
    return res.matched ? t.matched : t.notMatched;
  } catch (err) {
    const body = (err as { body?: { code?: string } }).body;
    if (body?.code === "voice_off") return t.voiceOff;
    if (body?.code === "busy") return t.busy;
    return t.notMatched;
  }
}

export function mountVoice(root: HTMLElement): () => void {
  const w = window as unknown as { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition };
  const Ctor = w.SpeechRecognition ?? w.webkitSpeechRecognition;
  root.innerHTML = `
    <div class="shell">
      ${nav("voice")}
      <div class="page">
        <header class="top"><div class="grow"><h1>${t.title}</h1></div></header>
        <main class="voice surface">
          <button id="mic" class="orb">${t.start}</button>
          <div class="said">
            <p id="heard" aria-live="polite"></p>
            <p id="result" aria-live="polite"></p>
          </div>
        </main>
      </div>
    </div>`;
  const mic = root.querySelector<HTMLButtonElement>("#mic")!;
  const heard = root.querySelector<HTMLElement>("#heard")!;
  const result = root.querySelector<HTMLElement>("#result")!;
  if (!Ctor) {
    mic.disabled = true;
    result.textContent = t.unsupported;
    return () => {};
  }
  const rec = new Ctor();
  rec.lang = "es-MX";
  rec.continuous = true;
  rec.interimResults = false;
  let on = false;
  rec.onresult = async (e) => {
    for (let i = e.resultIndex; i < e.results.length; i++) {
      if (!e.results[i].isFinal) continue;
      const text = e.results[i][0].transcript.trim();
      heard.textContent = t.heard(text);
      result.textContent = await handleTranscript(text);
    }
  };
  rec.onend = () => on && rec.start(); // browsers stop after silence; keep listening
  rec.onerror = () => {};
  mic.onclick = () => {
    on = !on;
    if (on) rec.start();
    else rec.stop();
    mic.textContent = on ? t.stop : t.start;
    mic.classList.toggle("listening", on);
    if (on) heard.textContent = t.listening;
  };
  return () => {
    on = false;
    rec.stop();
  };
}
