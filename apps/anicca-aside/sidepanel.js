import { decideAsideAction, SWITCH_THRESHOLD } from "./intervention_policy.js";

const card = document.getElementById("status-card");
const btn = document.getElementById("check-btn");
const current = await chrome.windows.getCurrent().catch(() => null);
const quiet = current ? "Quiet for now." : "Quiet. Window information unavailable. Reopen the panel to try again.";
let focused = current?.focused ?? false;
let dwellStart = null;
let switches = [];

function resetSession() {
  dwellStart = focused && document.visibilityState === "visible" ? performance.now() : null;
  switches = [];
  if (card.textContent !== quiet) card.textContent = quiet;
}

resetSession();
if (current) {
  document.addEventListener("visibilitychange", resetSession);
  chrome.windows.onFocusChanged.addListener((windowId) => {
    focused = windowId === current.id;
    resetSession();
  });
  chrome.tabs.onActivated.addListener(({ windowId }) => {
    if (windowId !== current.id || dwellStart === null) return;
    dwellStart = performance.now();
    // Older activations expire before any of the most recent 12.
    switches.push(dwellStart);
    if (switches.length > SWITCH_THRESHOLD) switches.shift();
    if (card.textContent !== quiet) card.textContent = quiet;
  });
}

btn.addEventListener("click", () => {
  const now = performance.now();
  switches = switches.filter((time) => now - time < 60_000);
  const decision = decideAsideAction({
    dwellSeconds: dwellStart === null ? 0 : (now - dwellStart) / 1000,
    tabSwitchesPerMin: switches.length,
    locale: navigator.language,
  });
  card.textContent = decision.tool === "send_message" ? decision.content : quiet;
});
