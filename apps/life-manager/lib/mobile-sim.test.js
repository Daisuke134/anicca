"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { handleMobileSimRequest, normalizeAnswers } = require("./mobile-sim.js");

const KEY = "mk_testkey1234";
const AGENT = "0ed049f0-c91f-45f2-8901-2684de1a6760";

function req(body, extra = {}) {
  const raw = Buffer.from(JSON.stringify(body));
  return {
    method: "POST", url: "/api/mobile/sim",
    headers: { "content-type": "application/json", "x-forwarded-for": "9.9.9." + Math.floor(Math.random() * 250) },
    async *[Symbol.asyncIterator]() { yield raw; }, ...extra,
  };
}
function res() {
  return { status: 0, body: "", writeHead(s) { this.status = s; }, end(b) { this.body = b; } };
}

test("ios-only answers are approximated and flagged", () => {
  const { answers, approximated } = normalizeAnswers({ desired_state: "self_love", pain_point_ids: ["procrastination"] });
  assert.equal(answers.desired_state, "confidence");
  assert.deepEqual(answers.pain_point_ids, ["self_doubt"]);
  assert.equal(approximated.length, 2);
});

test("exact pain point wins over approximation", () => {
  const { answers, approximated } = normalizeAnswers({ desired_state: "focus", pain_point_ids: ["procrastination", "stress"] });
  assert.deepEqual(answers.pain_point_ids, ["procrastination", "stress"]);
  assert.equal(approximated.length, 0);
});

test("valid ios onboarding goes to Maritime /chat with a hashed person id", async () => {
  let call = null;
  const decision = { category: "confidence", predicted_daily_response_probability: 0.5, nudges_per_day: 1, delivery_window: "morning", delivery_at_local: "07:30", first_line: "x" };
  const r = res();
  await handleMobileSimRequest(req({ uid: "ios-user-abcdef12", desired_state: "self_love", pain_point_ids: ["procrastination"], struggle_frequency: "daily", timezone: "Asia/Tokyo" }), r, {
    env: { MARITIME_API_KEY: KEY, LM_MARITIME_SIM_AGENT_ID: AGENT },
    fetchImpl: async (url, init) => { call = { url, body: JSON.parse(init.body) }; return { ok: true, json: async () => ({ simulation: { decision } }) }; },
  });
  const out = JSON.parse(r.body);
  assert.equal(out.ok, true);
  assert.equal(call.url, `https://api.maritime.sh/api/agents/${AGENT}/chat`);
  assert.match(call.body.sim.person_id, /^ios_[0-9a-f]{32}$/);
  assert.equal(call.body.sim.profile.desired_state, "confidence");
  assert.doesNotMatch(JSON.stringify(call.body), /ios-user-abcdef12/);
});

test("bad uid and wrong method are rejected", async () => {
  const r = res();
  await handleMobileSimRequest(req({ uid: "x" }), r, {});
  assert.equal(r.status, 400);
  const r2 = res();
  await handleMobileSimRequest(req({}, { method: "GET" }), r2, {});
  assert.equal(r2.status, 405);
});
