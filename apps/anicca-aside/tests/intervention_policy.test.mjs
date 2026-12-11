import test from "node:test";
import assert from "node:assert/strict";
import { decideAsideAction } from "../intervention_policy.js";

test("passes silently when no friction or focusMode is enabled", () => {
  assert.equal(decideAsideAction({ dwellSeconds: 120, tabSwitchesPerMin: 2, locale: "en" }).tool, "pass");
  assert.equal(decideAsideAction({ dwellSeconds: 1500, focusMode: true, locale: "ja" }).tool, "pass");
});

test("sends localized message with zero Japanese leakage for non-JA locales", () => {
  for (const loc of ["en-US", "fr-FR", "es-MX"]) {
    const res = decideAsideAction({ dwellSeconds: 1200, locale: loc });
    assert.equal(res.tool, "send_message");
    assert.equal(/[\u3040-\u309F\u30A0-\u30FF]/.test(res.content), false);
  }
  const ja = decideAsideAction({ tabSwitchesPerMin: 15, locale: "ja-JP" });
  assert.equal(ja.tool, "send_message");
  assert.equal(ja.locale, "ja");
});
