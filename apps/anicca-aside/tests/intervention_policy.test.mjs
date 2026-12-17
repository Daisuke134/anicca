import test from "node:test";
import assert from "node:assert/strict";
import { decideAsideAction, createDecisionRecord } from "../intervention_policy.js";

test("passes silently when no friction, focusMode, or paused is enabled", () => {
  assert.equal(decideAsideAction({ dwellSeconds: 120, tabSwitchesPerMin: 2, locale: "en" }).tool, "pass");
  assert.equal(decideAsideAction({ dwellSeconds: 1500, focusMode: true, locale: "ja" }).tool, "pass");
  const pausedRes = decideAsideAction({ dwellSeconds: 1500, tabSwitchesPerMin: 20, paused: true, locale: "en" });
  assert.equal(pausedRes.tool, "pass");
  assert.equal(pausedRes.reason, "paused_by_user");
});

test("sends localized message with zero Japanese leakage for all 5 non-JA locales", () => {
  for (const loc of ["en-US", "fr-FR", "es-MX", "de-DE", "pt-BR"]) {
    const res = decideAsideAction({ dwellSeconds: 1200, locale: loc });
    assert.equal(res.tool, "send_message");
    assert.equal(/[\u3040-\u309F\u30A0-\u30FF]/.test(res.content), false);
  }
  const ja = decideAsideAction({ tabSwitchesPerMin: 15, locale: "ja-JP" });
  assert.equal(ja.tool, "send_message");
  assert.equal(ja.locale, "ja");
});

test("messages describe tab activity without inferring scrolling or mental state across 6 locales", () => {
  for (const locale of ["en", "ja", "es", "fr", "de", "pt"]) {
    const dwell = decideAsideAction({ dwellSeconds: 900, locale });
    assert.equal(dwell.trigger, "long_dwell");
    assert.match(dwell.content, /15/);
    const switches = decideAsideAction({ tabSwitchesPerMin: 12, locale });
    assert.equal(switches.trigger, "frequent_switches");
    assert.match(switches.content, /switch|切り替|cambiad|changé|gewechselt|trocou/i);
  }
});

test("createDecisionRecord fails closed without explicit consent and emits v2 schema when consented", () => {
  const decision = decideAsideAction({ dwellSeconds: 950, locale: "ja" });
  assert.equal(createDecisionRecord({ decision, dwellSeconds: 950, consented: false }), null);
  assert.equal(createDecisionRecord({ decision, dwellSeconds: 950 }), null);

  const rec = createDecisionRecord({
    decision,
    dwellSeconds: 950.4,
    tabSwitchesPerMin: 3,
    consented: true,
    outcome: "helpful",
    decisionId: "aside-test-1",
    timestamp: "2026-12-17T02:40:00.000Z",
  });
  assert.deepEqual(rec, {
    schema_version: "v2",
    surface: "chrome_aside",
    is_synthetic: false,
    decision_id: "aside-test-1",
    timestamp: "2026-12-17T02:40:00.000Z",
    locale: "ja",
    tool: "send_message",
    trigger: "long_dwell",
    reason: null,
    dwell_seconds: 950,
    tab_switches_per_min: 3,
    outcome: "helpful",
  });
});
