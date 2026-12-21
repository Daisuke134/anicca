import { decideAsideAction, SWITCH_THRESHOLD } from "./intervention_policy.js";

const card = document.getElementById("status-card");
const btn = document.getElementById("check-btn");
const toggle = document.getElementById("pause-btn");
const checkIn = document.getElementById("check-in");
const acknowledge = document.getElementById("acknowledge");
const answers = document.getElementById("answers");
const current = await chrome.windows.getCurrent().catch(() => null);
const quiet = current ? "Quiet for now." : "Quiet. Window information unavailable. Reopen the panel to try again.";
let paused = false;
let focused = current?.focused ?? false;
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
  dwellStart = !paused && focused && document.visibilityState === "visible" ? performance.now() : null;
  switches = [];
  const status = paused ? "Counting paused. Counts cleared." : quiet;
  if (card.textContent !== status) card.textContent = status;
}

resetSession();
if (current) {
  toggle.disabled = false;
  toggle.addEventListener("click", () => {
    paused = !paused;
    btn.disabled = paused;
    toggle.textContent = paused ? "Resume counting" : "Pause counting";
    resetSession();
  });
  document.addEventListener("visibilitychange", resetSession);
  chrome.windows.onFocusChanged.addListener((windowId) => {
    focused = windowId === current.id;
    resetSession();
  });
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
    locale: navigator.language,
  });
  const offered = decision.tool === "send_message";
  card.textContent = offered ? decision.content : quiet;
  resetCheckIn(offered);
});
