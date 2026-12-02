"use strict";

const crypto = require("node:crypto");
const { mapOnboardingToSim, postSim, readJson } = require("./web-sim.js");

// Anicca iOS -> Maritime per-user simulation. The app POSTs its onboarding
// answers; the server (not the app binary) calls the Maritime /chat relay, so
// it works without an App Store release or an iOS review. The call goes through
// /chat so Maritime records an end-user.
const MOBILE_SIM_PATH = "/api/mobile/sim";
const MOBILE_UID_RE = /^[A-Za-z0-9_-]{8,128}$/;
// iOS onboarding values the Run-2 engine rejects. Explicit approximation onto the
// nearest engine value; the response says which answers were approximated.
const DESIRED_APPROX = { self_love: "confidence", letting_go: "calm" };
const PAIN_APPROX = { procrastination: "self_doubt" };
const RATE_WINDOW_MS = 60_000;
const RATE_MAX = 30;
const hits = new Map();

function rateOk(key, now) {
  const recent = (hits.get(key) || []).filter((t) => now - t < RATE_WINDOW_MS);
  if (recent.length >= RATE_MAX) { hits.set(key, recent); return false; }
  recent.push(now);
  hits.set(key, recent);
  if (hits.size > 5000) hits.clear();
  return true;
}

function normalizeAnswers(body) {
  const approximated = [];
  const answers = { ...body };
  const desired = answers.desired_state !== undefined ? answers.desired_state : answers.desiredState;
  if (typeof desired === "string" && DESIRED_APPROX[desired]) {
    approximated.push({ field: "desired_state", from: desired, to: DESIRED_APPROX[desired] });
    answers.desired_state = DESIRED_APPROX[desired];
    delete answers.desiredState;
  }
  const rawPains = answers.pain_point_ids !== undefined ? answers.pain_point_ids : answers.painPointIds;
  const pains = Array.isArray(rawPains) ? rawPains : (answers.pain_point || answers.painPoint ? [answers.pain_point || answers.painPoint] : null);
  if (pains) {
    const engine = ["stress", "anxiety", "sleep", "self_doubt"];
    delete answers.painPointIds; delete answers.pain_point; delete answers.painPoint;
    if (pains.some((id) => engine.includes(id))) {
      answers.pain_point_ids = pains; // web-sim picks the first exact engine value
    } else {
      answers.pain_point_ids = pains.map((id) => {
        if (typeof id === "string" && PAIN_APPROX[id]) {
          approximated.push({ field: "pain_point", from: id, to: PAIN_APPROX[id] });
          return PAIN_APPROX[id];
        }
        return id;
      });
    }
  }
  return { answers, approximated };
}

function send(res, status, body, extra = {}) {
  res.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    ...extra,
  });
  res.end(JSON.stringify(body));
}

async function handleMobileSimRequest(req, res, options = {}) {
  const url = new URL(String(req.url || "/"), "http://life-manager.local");
  if (url.pathname !== MOBILE_SIM_PATH) return send(res, 404, { ok: false, error: "not_found" });
  if (req.method !== "POST") return send(res, 405, { ok: false, error: "method_not_allowed" }, { allow: "POST" });
  const now = options.now ? options.now() : new Date();
  const ip = String((req.headers && req.headers["x-forwarded-for"]) || (req.socket && req.socket.remoteAddress) || "").split(",")[0].trim();
  if (!rateOk(ip || "unknown", now.getTime())) return send(res, 429, { ok: false, error: "rate_limited" });
  const parsed = await readJson(req);
  if (parsed.error) return send(res, 400, { ok: false, error: parsed.error });
  const uid = parsed.body.uid;
  if (typeof uid !== "string" || !MOBILE_UID_RE.test(uid)) return send(res, 400, { ok: false, error: "uid_invalid" });
  const { answers, approximated } = normalizeAnswers(parsed.body);
  const mapped = mapOnboardingToSim(answers, now);
  if (!mapped.ok) return send(res, 200, { ok: false, error: mapped.error.endsWith("_unmapped") ? "answers_unmapped" : mapped.error });
  // Server derives the person id; the raw app uid is not forwarded.
  const personId = `ios_${crypto.createHash("sha256").update(uid).digest("hex").slice(0, 32)}`;
  const result = await postSim(personId, mapped.profile, options);
  if (!result.ok) return send(res, 200, { ok: false, error: "sim_unavailable" });
  return send(res, 200, { ok: true, decision: result.decision, approximated });
}

module.exports = { MOBILE_SIM_PATH, MOBILE_UID_RE, normalizeAnswers, handleMobileSimRequest };
