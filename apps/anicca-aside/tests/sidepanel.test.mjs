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
  const toggle = new EventTarget();
  const onActivated = chromeEvent();
  const onFocusChanged = chromeEvent();
  globalThis.chrome = { windows: { getCurrent, onFocusChanged }, tabs: { onActivated } };
  globalThis.document = Object.assign(new EventTarget(), {
    visibilityState: "visible",
    getElementById: (id) => ({ "status-card": card, "check-btn": button, "pause-btn": toggle })[id],
  });
  t.after(() => {
    delete globalThis.chrome;
    delete globalThis.document;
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
    toggle() {
      toggle.dispatchEvent(new Event("click"));
      return toggle.textContent;
    },
    button,
    check() {
      button.dispatchEvent(new Event("click"));
      return card.textContent;
    },
    card,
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

test("the installed extension needs only sidePanel and excludes incognito", async () => {
  const manifest = JSON.parse(await readFile(new URL("../manifest.json", import.meta.url)));
  assert.deepEqual(manifest.permissions, ["sidePanel"]);
  assert.equal(manifest.incognito, "not_allowed");
  assert.deepEqual(manifest.host_permissions ?? [], []);
});

test("pausing clears suggestions and counters until a fresh explicit resume", async (t) => {
  const panel = await openPanel(t);
  for (let i = 0; i < 12; i++) panel.activate();
  assert.match(panel.check(), /switch/i);
  assert.equal(panel.toggle(), "Resume counting");
  assert.equal(panel.button.disabled, true);
  assert.match(panel.card.textContent, /paused/i);
  panel.focus(-1);
  panel.focus(7);
  panel.visibility("hidden");
  panel.visibility("visible");
  panel.advance(900_000);
  for (let i = 0; i < 12; i++) panel.activate();
  assert.match(panel.check(), /paused/i);
  assert.equal(panel.toggle(), "Pause counting");
  assert.equal(panel.button.disabled, false);
  assert.match(panel.check(), /quiet/i);
  panel.advance(900_000);
  assert.match(panel.check(), /15 minutes/);
});
