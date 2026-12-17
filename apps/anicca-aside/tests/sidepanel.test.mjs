import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

function chromeEvent() {
  const listeners = new Set();
  return {
    addListener: (fn) => listeners.add(fn),
    emit: (data) => listeners.forEach((fn) => fn(data)),
  };
}

// Run the actual panel entry point, replacing only browser APIs and the clock.
async function openPanel(t, getCurrent = async () => ({ id: 7, focused: true })) {
  let now = 0;
  t.mock.method(performance, "now", () => now);
  if (globalThis.navigator) {
    t.mock.getter(navigator, "language", () => "en-US");
  } else {
    globalThis.navigator = { language: "en-US" };
    t.after(() => { delete globalThis.navigator; });
  }
  const card = { textContent: "" };
  const button = new EventTarget();
  const pauseBtn = Object.assign(new EventTarget(), {
    textContent: "Pause",
    attrs: {},
    setAttribute(k, v) { this.attrs[k] = v; },
  });
  const consentToggle = Object.assign(new EventTarget(), { checked: true });
  const helpfulBtn = new EventTarget();
  const dismissBtn = new EventTarget();
  const outcomeRow = { hidden: true };
  const recordCount = { textContent: "" };

  const onActivated = chromeEvent();
  const onFocusChanged = chromeEvent();
  globalThis.chrome = { windows: { getCurrent, onFocusChanged }, tabs: { onActivated } };
  const elements = {
    "status-card": card,
    "check-btn": button,
    "pause-btn": pauseBtn,
    "consent-toggle": consentToggle,
    "helpful-btn": helpfulBtn,
    "dismiss-btn": dismissBtn,
    "outcome-row": outcomeRow,
    "record-count": recordCount,
  };
  globalThis.document = Object.assign(new EventTarget(), {
    visibilityState: "visible",
    getElementById: (id) => elements[id],
  });
  t.after(() => {
    delete globalThis.chrome;
    delete globalThis.document;
    delete globalThis.__aniccaAsideSession;
  });
  await import(`../sidepanel.js?test=${encodeURIComponent(t.name)}`);
  return {
    advance: (ms) => now += ms,
    activate: (windowId = 7) => onActivated.emit({ windowId }),
    focus: (windowId) => onFocusChanged.emit(windowId),
    visibility(state) {
      document.visibilityState = state;
      document.dispatchEvent(new Event("visibilitychange"));
    },
    check() {
      button.dispatchEvent(new Event("click"));
      return card.textContent;
    },
    togglePause() {
      pauseBtn.dispatchEvent(new Event("click"));
      return card.textContent;
    },
    setConsent(value) {
      consentToggle.checked = value;
      consentToggle.dispatchEvent(new Event("change"));
    },
    markHelpful() {
      helpfulBtn.dispatchEvent(new Event("click"));
    },
    markDismissed() {
      dismissBtn.dispatchEvent(new Event("click"));
    },
    session: () => globalThis.__aniccaAsideSession,
    card,
    pauseBtn,
    consentToggle,
    outcomeRow,
    recordCount,
  };
}

test("a fresh panel stays quiet when checked", async (t) => {
  const panel = await openPanel(t);
  assert.match(panel.check(), /quiet/i);
});

test("a change of tab restarts dwell and a suggestion requires a click", async (t) => {
  const panel = await openPanel(t);
  panel.advance(899_999);
  panel.activate();
  panel.advance(899_999);
  const quiet = panel.check();
  assert.match(quiet, /quiet/i);
  panel.advance(1);
  assert.equal(panel.card.textContent, quiet);
  assert.match(panel.check(), /15 minutes/);
});

test("only switches in this window count, and they expire after one minute", async (t) => {
  const panel = await openPanel(t);
  panel.activate();
  panel.advance(59_999);
  for (let i = 0; i < 10; i++) panel.activate();
  panel.activate(8);
  assert.match(panel.check(), /quiet/i);
  panel.activate();
  assert.match(panel.check(), /switch/i);
  panel.advance(1);
  assert.match(panel.check(), /quiet/i);
});

test("focus loss discards switches and time away from this window", async (t) => {
  const panel = await openPanel(t);
  for (let i = 0; i < 11; i++) panel.activate();
  panel.focus(-1);
  panel.activate();
  panel.focus(7);
  panel.activate();
  assert.match(panel.check(), /quiet/i);
  panel.focus(8);
  panel.advance(900_000);
  panel.focus(7);
  assert.match(panel.check(), /quiet/i);
});

test("a hidden panel cannot accrue dwell or switches", async (t) => {
  const panel = await openPanel(t);
  panel.visibility("hidden");
  panel.advance(900_000);
  for (let i = 0; i < 12; i++) panel.activate();
  panel.visibility("visible");
  assert.match(panel.check(), /quiet/i);
});

test("unavailable window information leaves the panel quiet", async (t) => {
  const panel = await openPanel(t, async () => { throw new Error("Window closed"); });
  panel.advance(900_000);
  assert.match(panel.check(), /quiet.*unavailable/i);
});

test("pause stops dwell and switches and resumes cleanly", async (t) => {
  const panel = await openPanel(t);
  assert.match(panel.togglePause(), /paused/i);
  assert.equal(panel.pauseBtn.textContent, "Resume");
  assert.equal(panel.session().paused, true);
  panel.advance(900_000);
  for (let i = 0; i < 15; i++) panel.activate();
  assert.match(panel.check(), /paused/i);
  assert.match(panel.togglePause(), /quiet/i);
  assert.equal(panel.session().paused, false);
  assert.match(panel.check(), /quiet/i);
});

test("consent defaults off, records decisions and outcomes only when opted in, and wipes on withdrawal", async (t) => {
  const panel = await openPanel(t);
  assert.equal(panel.consentToggle.checked, false);
  assert.equal(panel.session().consented, false);

  panel.advance(900_000);
  assert.match(panel.check(), /15 minutes/);
  assert.equal(panel.session().records.length, 0);

  panel.setConsent(true);
  assert.equal(panel.session().consented, true);
  assert.match(panel.check(), /15 minutes/);
  assert.equal(panel.outcomeRow.hidden, false);
  panel.markHelpful();
  assert.equal(panel.outcomeRow.hidden, true);
  const records = panel.session().records;
  assert.equal(records.length, 1);
  assert.equal(records[0].surface, "chrome_aside");
  assert.equal(records[0].is_synthetic, false);
  assert.equal(records[0].tool, "send_message");
  assert.equal(records[0].outcome, "helpful");
  assert.match(panel.recordCount.textContent, /1 \(on\)/);

  // Withdrawing consent wipes existing session records and stops logging.
  panel.setConsent(false);
  assert.equal(panel.session().records.length, 0);
  assert.match(panel.recordCount.textContent, /0 \(off\)/);
  panel.check();
  assert.equal(panel.session().records.length, 0);
});

test("the installed extension needs only sidePanel and excludes incognito", async () => {
  const manifest = JSON.parse(await readFile(new URL("../manifest.json", import.meta.url)));
  assert.deepEqual(manifest.permissions, ["sidePanel"]);
  assert.equal(manifest.incognito, "not_allowed");
  assert.deepEqual(manifest.host_permissions ?? [], []);
});
