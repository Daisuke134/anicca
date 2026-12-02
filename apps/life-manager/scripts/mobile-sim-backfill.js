#!/usr/bin/env node
"use strict";
// Run the Maritime per-user sim once for each existing Anicca iOS user, using the
// onboarding answers the app already synced to mobile_profiles.profile.personalization
// (desiredState, painPointIds, struggleFrequency, timezone). No app release needed.
//
// 1) Export rows (read-only), one JSON object per line:
//    psql "$DATABASE_URL" -At -c "SELECT json_build_object('device_id',device_id,'personalization',profile->'personalization') FROM mobile_profiles WHERE profile ? 'personalization'" > rows.jsonl
// 2) Dry run (no network):  node scripts/mobile-sim-backfill.js rows.jsonl
// 3) Apply:                 MARITIME_API_KEY=... node scripts/mobile-sim-backfill.js rows.jsonl --apply
// Each user is a real synced device with their own answers; state file prevents repeats.
// person_id = same sha256(uid) scheme as POST /api/mobile/sim, uid = device_id.

const fs = require("node:fs");
const crypto = require("node:crypto");
const { mapOnboardingToSim, postSim } = require("../lib/web-sim.js");
const { normalizeAnswers } = require("../lib/mobile-sim.js");

async function main() {
  const args = process.argv.slice(2);
  const file = args.find((a) => !a.startsWith("--"));
  const apply = args.includes("--apply");
  const statePath = (args.find((a) => a.startsWith("--state=")) || "--state=mobile-sim-backfill.state.jsonl").slice(8);
  const delayMs = Number((args.find((a) => a.startsWith("--delay-ms=")) || "--delay-ms=300").slice(11));
  if (!file) { console.error("usage: mobile-sim-backfill.js rows.jsonl [--apply] [--state=path] [--delay-ms=300]"); process.exit(2); }
  const done = new Set();
  if (fs.existsSync(statePath)) for (const l of fs.readFileSync(statePath, "utf8").split("\n").filter(Boolean)) { try { done.add(JSON.parse(l).person_id); } catch {} }
  const counts = { rows: 0, skipped_done: 0, unmapped: 0, ok: 0, failed: 0 };
  const reasons = {};
  for (const line of fs.readFileSync(file, "utf8").split("\n").filter(Boolean)) {
    let row; try { row = JSON.parse(line); } catch { continue; }
    counts.rows += 1;
    const uid = String(row.device_id || "");
    const p = row.personalization;
    if (!/^[A-Za-z0-9_-]{8,128}$/.test(uid) || !p || typeof p !== "object") { counts.unmapped += 1; reasons.bad_row = (reasons.bad_row || 0) + 1; continue; }
    const { answers } = normalizeAnswers({ ...p });
    const mapped = mapOnboardingToSim(answers, new Date());
    if (!mapped.ok) { counts.unmapped += 1; reasons[mapped.error] = (reasons[mapped.error] || 0) + 1; continue; }
    const personId = `ios_${crypto.createHash("sha256").update(uid).digest("hex").slice(0, 32)}`;
    if (done.has(personId)) { counts.skipped_done += 1; continue; }
    if (!apply) { counts.ok += 1; continue; }
    const r = await postSim(personId, mapped.profile, { env: process.env });
    if (r.ok) { counts.ok += 1; fs.appendFileSync(statePath, JSON.stringify({ person_id: personId, at: new Date().toISOString() }) + "\n"); }
    else counts.failed += 1;
    await new Promise((res) => setTimeout(res, delayMs));
  }
  console.log(JSON.stringify({ apply, ...counts, unmapped_reasons: reasons }));
}
main().catch(() => { console.error("backfill_failed"); process.exit(1); });
