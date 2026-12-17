import { decideAsideAction, createDecisionRecord, SWITCH_THRESHOLD } from "./intervention_policy.js";

const card = document.getElementById("status-card");
const btn = document.getElementById("check-btn");
const pauseBtn = document.getElementById("pause-btn");
const consentToggle = document.getElementById("consent-toggle");
const helpfulBtn = document.getElementById("helpful-btn");
const dismissBtn = document.getElementById("dismiss-btn");
const outcomeRow = document.getElementById("outcome-row");
const recordCount = document.getElementById("record-count");

const current = await chrome.windows.getCurrent().catch(() => null);
const quiet = current ? "Quiet for now." : "Quiet. Window information unavailable. Reopen the panel to try again.";
const pausedMessage = "Paused. Resume when you want Aside to check again.";

let focused = current?.focused ?? false;
let paused = false;
let consented = false;
let dwellStart = null;
let switches = [];
const sessionRecords = [];

function updateRecordCount() {
  if (!recordCount) return;
  recordCount.textContent = consented
    ? `Session records: ${sessionRecords.length} (on)`
    : "Session records: 0 (off)";
}

function setOutcomeVisible(visible) {
  if (outcomeRow) outcomeRow.hidden = !visible;
}

function resetSession() {
  dwellStart = !paused && focused && document.visibilityState === "visible" ? performance.now() : null;
  switches = [];
  setOutcomeVisible(false);
  const nextText = paused ? pausedMessage : quiet;
  if (card.textContent !== nextText) card.textContent = nextText;
}

resetSession();
updateRecordCount();

if (current) {
  document.addEventListener("visibilitychange", resetSession);
  chrome.windows.onFocusChanged.addListener((windowId) => {
    focused = windowId === current.id;
    resetSession();
  });
  chrome.tabs.onActivated.addListener(({ windowId }) => {
    if (paused || windowId !== current.id || dwellStart === null) return;
    dwellStart = performance.now();
    // Older activations expire before any of the most recent 12.
    switches.push(dwellStart);
    if (switches.length > SWITCH_THRESHOLD) switches.shift();
    if (card.textContent !== quiet) card.textContent = quiet;
  });
}

if (pauseBtn) {
  pauseBtn.addEventListener("click", () => {
    paused = !paused;
    pauseBtn.textContent = paused ? "Resume" : "Pause";
    if (typeof pauseBtn.setAttribute === "function") {
      pauseBtn.setAttribute("aria-pressed", String(paused));
    }
    resetSession();
  });
}

if (consentToggle) {
  consentToggle.checked = false;
  consentToggle.addEventListener("change", () => {
    consented = Boolean(consentToggle.checked);
    if (!consented) {
      // Immediate withdrawal clears any in-memory session records.
      sessionRecords.length = 0;
    }
    updateRecordCount();
  });
}

function recordOutcome(outcome) {
  setOutcomeVisible(false);
  if (!consented || sessionRecords.length === 0) return;
  sessionRecords[sessionRecords.length - 1].outcome = outcome;
  updateRecordCount();
}

if (helpfulBtn) helpfulBtn.addEventListener("click", () => recordOutcome("helpful"));
if (dismissBtn) dismissBtn.addEventListener("click", () => recordOutcome("dismissed"));

btn.addEventListener("click", () => {
  const now = performance.now();
  switches = paused ? [] : switches.filter((time) => now - time < 60_000);
  const dwellSeconds = paused || dwellStart === null ? 0 : (now - dwellStart) / 1000;
  const decision = decideAsideAction({
    dwellSeconds,
    tabSwitchesPerMin: switches.length,
    paused,
    locale: navigator.language,
  });
  if (paused) {
    card.textContent = pausedMessage;
    setOutcomeVisible(false);
  } else if (decision.tool === "send_message") {
    card.textContent = decision.content;
    setOutcomeVisible(true);
  } else {
    card.textContent = quiet;
    setOutcomeVisible(false);
  }
  const record = createDecisionRecord({
    decision,
    dwellSeconds,
    tabSwitchesPerMin: switches.length,
    consented,
  });
  if (record) {
    sessionRecords.push(record);
    updateRecordCount();
  }
});

globalThis.__aniccaAsideSession = {
  get records() {
    return sessionRecords.map((item) => ({ ...item }));
  },
  get paused() {
    return paused;
  },
  get consented() {
    return consented;
  },
};
