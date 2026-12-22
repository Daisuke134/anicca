import { decideAsideAction, normalizeLocale, SWITCH_THRESHOLD } from "./intervention_policy.js";

const card = document.getElementById("status-card");
const btn = document.getElementById("check-btn");
const toggle = document.getElementById("pause-btn");
const checkIn = document.getElementById("check-in");
const acknowledge = document.getElementById("acknowledge");
const answers = document.getElementById("answers");
const locale = normalizeLocale(navigator.language);
const copy = {
  en: {
    quiet: "Quiet for now.", unavailable: "Quiet. Window information unavailable. Reopen the panel to try again.",
    paused: "Counting paused. Counts cleared.", pause: "Pause counting", resume: "Resume counting",
  },
  ja: {
    intro: "このパネルを表示してウィンドウを操作している間だけ、タブの切り替え回数と滞在時間を計測します。一時停止すると両方を消去します。保存や送信はしません。",
    quiet: "今は提案がありません。", unavailable: "ウィンドウを確認できません。パネルを開き直してください。",
    paused: "計測を一時停止し、回数と時間を消去しました。", pause: "計測を一時停止", resume: "計測を再開",
    check: "今すぐ確認", ack: "提案を読み、今の様子を振り返ります。",
    erase: "回答は任意です。チェックを外すと消去します。",
    tried: "試してみましたか？", feeling: "今の気分はどうですか？",
    skip: "回答しない", yes: "はい", no: "いいえ", lighter: "軽くなった", same: "変わらない", worse: "悪くなった",
  },
  es: {
    intro: "Solo contamos los cambios de pestaña y el tiempo en la pestaña actual cuando este panel está visible y la ventana está activa. Al pausar, se borran ambos datos. No se guarda ni se envía nada.",
    quiet: "No hay sugerencias por ahora.", unavailable: "No se pudo consultar la ventana. Vuelve a abrir el panel.",
    paused: "Recuento en pausa. Se borraron los datos.", pause: "Pausar el recuento", resume: "Reanudar el recuento",
    check: "Consultar ahora", ack: "He leído la sugerencia y quiero reflexionar un momento.",
    erase: "Responder es opcional. Desmarca la casilla para borrar tus respuestas.",
    tried: "¿Lo probaste?", feeling: "¿Cómo te sientes ahora?",
    skip: "Omitir", yes: "Sí", no: "No", lighter: "Con más alivio", same: "Igual", worse: "Peor",
  },
  fr: {
    intro: "Nous mesurons les changements d’onglet et le temps passé sur l’onglet actif uniquement si ce panneau est visible et la fenêtre active. La pause efface les deux mesures. Rien n’est enregistré ni envoyé.",
    quiet: "Aucune suggestion pour le moment.", unavailable: "Fenêtre inaccessible. Rouvrez le panneau.",
    paused: "Suivi en pause. Mesures effacées.", pause: "Suspendre le suivi", resume: "Reprendre le suivi",
    check: "Vérifier maintenant", ack: "J’ai lu la suggestion et je souhaite faire le point.",
    erase: "Répondre est facultatif. Décochez la case pour effacer vos réponses.",
    tried: "Avez-vous essayé ?", feeling: "Comment vous sentez-vous maintenant ?",
    skip: "Passer", yes: "Oui", no: "Non", lighter: "Plus de soulagement", same: "Comme avant", worse: "Moins bien",
  },
}[locale];

document.documentElement.lang = locale;
for (const el of document.querySelectorAll("[data-copy]")) {
  el.textContent = copy[el.dataset.copy] ?? el.textContent;
}
toggle.textContent = copy.pause;
// A focus event during the lookup is newer than Chrome's initial snapshot.
let current;
let focusedWindowId;
chrome.windows.onFocusChanged.addListener((windowId) => {
  focusedWindowId = windowId;
  if (current) resetSession();
});
current = await chrome.windows.getCurrent().catch(() => null);
const quiet = current ? copy.quiet : copy.unavailable;
let paused = false;
let dwellStart = null;
let switches = [];

function resetCheckIn(offered = false) {
  checkIn.hidden = !offered;
  acknowledge.checked = false;
  answers.hidden = true;
  document.getElementById("tried").value = "";
  document.getElementById("change").value = "";
}

acknowledge.addEventListener("change", () => {
  if (checkIn.hidden) return;
  if (acknowledge.checked) answers.hidden = false;
  else resetCheckIn(true);
});

function resetSession() {
  resetCheckIn();
  const focused = current && (focusedWindowId === undefined ? current.focused : focusedWindowId === current.id);
  dwellStart = !paused && focused && document.visibilityState === "visible" ? performance.now() : null;
  switches = [];
  const status = paused ? copy.paused : quiet;
  if (card.textContent !== status) card.textContent = status;
}

resetSession();
if (current) {
  toggle.disabled = false;
  toggle.addEventListener("click", () => {
    paused = !paused;
    btn.disabled = paused;
    toggle.textContent = paused ? copy.resume : copy.pause;
    resetSession();
  });
  document.addEventListener("visibilitychange", resetSession);
  chrome.tabs.onActivated.addListener(({ windowId }) => {
    if (windowId !== current.id || dwellStart === null) return;
    resetCheckIn();
    dwellStart = performance.now();
    // Older activations expire before any of the most recent 12.
    switches.push(dwellStart);
    if (switches.length > SWITCH_THRESHOLD) switches.shift();
    if (card.textContent !== quiet) card.textContent = quiet;
  });
}

btn.addEventListener("click", () => {
  if (paused) return;
  const now = performance.now();
  switches = switches.filter((time) => now - time < 60_000);
  const decision = decideAsideAction({
    dwellSeconds: dwellStart === null ? 0 : (now - dwellStart) / 1000,
    tabSwitchesPerMin: switches.length,
    locale,
  });
  const offered = decision.tool === "send_message";
  card.textContent = offered ? decision.content : quiet;
  resetCheckIn(offered);
});
