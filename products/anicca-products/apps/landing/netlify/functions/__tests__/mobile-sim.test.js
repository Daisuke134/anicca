'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { _test } = require('../mobile-sim.js');

const ev = (body) => ({ httpMethod: 'POST', headers: { 'content-type': 'application/json', 'x-forwarded-for': '1.2.3.4' }, body: JSON.stringify(body) });
const answers = { uid: 'user_12345678', desiredState: 'calm', painPointIds: ['stress'], struggleFrequency: 'daily', timezone: 'Asia/Tokyo' };
const good = { category: 'calm', first_line: 'Take one slow breath.', delivery_window: 'evening', delivery_at_local: '20:30', nudges_per_day: 2, predicted_daily_response_probability: 0.31 };
const env = { OPENROUTER_API_KEY: 'sk-or-test', MARITIME_API_KEY: 'mk_testkey1234' };

function router(llm, maritime) {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push(url);
    if (url.includes('openrouter')) return llm(init);
    return maritime(init);
  };
  return { fetchImpl, calls };
}

test('model decision is returned and Maritime is called as a side call with a hashed id', async () => {
  let sent;
  const { fetchImpl, calls } = router(
    () => ({ ok: true, json: async () => ({ choices: [{ message: { content: JSON.stringify(good) } }] }) }),
    (init) => { sent = JSON.parse(init.body); return { ok: true, json: async () => ({ response: 'hi' }) }; },
  );
  const r = await _test.run(ev(answers), { env, fetchImpl, random: () => 0.9 });
  const b = JSON.parse(r.body);
  assert.equal(b.ok, true);
  assert.equal(b.source, 'model');
  assert.deepEqual(b.decision, good);
  assert.equal(calls.length, 2);
  assert.match(sent.sim.person_id, /^ios_[0-9a-f]{32}$/);
  assert.ok(!JSON.stringify(sent).includes('user_12345678'));
});

test('fallback decision when the model fails, Maritime down too: still ok:true', async () => {
  const { fetchImpl } = router(() => ({ ok: false, status: 500 }), () => { throw new Error('down'); });
  const b = JSON.parse((await _test.run(ev({ ...answers, uid: 'user_fallback1' }), { env, fetchImpl })).body);
  assert.equal(b.ok, true);
  assert.equal(b.source, 'fallback');
  assert.equal(b.fallback_reason, 'llm_http_500');
  assert.deepEqual(_test.sanitizeDecision(b.decision), b.decision);
});

test('invalid model output (bad time) falls back', async () => {
  const bad = { ...good, delivery_at_local: '25:99' };
  const { fetchImpl } = router(() => ({ ok: true, json: async () => ({ choices: [{ message: { content: JSON.stringify(bad) } }] }) }), () => ({ ok: true, json: async () => ({}) }));
  const b = JSON.parse((await _test.run(ev({ ...answers, uid: 'user_badtime01' }), { env, fetchImpl })).body);
  assert.equal(b.source, 'fallback');
});

test('sanitize clamps values', () => {
  const d = _test.sanitizeDecision({ ...good, nudges_per_day: 9, predicted_daily_response_probability: 7 });
  assert.equal(d.nudges_per_day, 3);
  assert.equal(d.predicted_daily_response_probability, 1);
});

test('approximates iOS-only values and reports it', async () => {
  const { fetchImpl } = router(() => ({ ok: false, status: 500 }), () => ({ ok: false, status: 500 }));
  const b = JSON.parse((await _test.run(ev({ ...answers, uid: 'user_abcdefgh', desiredState: 'self_love', painPointIds: ['procrastination'] }), { env, fetchImpl })).body);
  assert.equal(b.approximated.length, 2);
});

test('rejects bad method and bad uid', async () => {
  assert.equal((await _test.run({ httpMethod: 'GET', headers: {} })).statusCode, 405);
  assert.equal(JSON.parse((await _test.run(ev({ ...answers, uid: 'x' }))).body).error, 'uid_invalid');
});

test('maps iOS app values (self_loathing, several_times_week)', async () => {
  const { fetchImpl } = router(() => ({ ok: false, status: 500 }), () => ({ ok: false, status: 500 }));
  const b = JSON.parse((await _test.run(ev({ ...answers, uid: 'user_iosvals01', painPointIds: ['self_loathing'], struggleFrequency: 'several_times_week' }), { env, fetchImpl })).body);
  assert.equal(b.ok, true);
  assert.ok(b.approximated.some((a) => a.field === 'struggle_frequency'));
});

test('assignArm: probabilities are exact and sum to 1 over the action space', () => {
  const d = { ...good, delivery_window: 'evening', nudges_per_day: 2 };
  assert.equal(_test.assignArm(d, () => 0.5).arm, 'policy');
  assert.equal(_test.assignArm(d, () => 0.5).probability, 0.8167);
  const ex = _test.assignArm(d, (() => { let i = 0; return () => [0.1, 0.0][i++ % 2]; })());
  assert.equal(ex.arm, 'explore');
  assert.equal(ex.decision.delivery_window, 'morning');
  assert.equal(ex.decision.nudges_per_day, 1);
  assert.equal(ex.probability, 0.0167);
});

test('decision and outcome rows are written to Supabase', async () => {
  const rows = [];
  const fetchImpl = async (url, init) => {
    if (url.includes('supabase')) { rows.push({ url, row: JSON.parse(init.body) }); return { ok: true }; }
    if (url.includes('openrouter')) return { ok: true, json: async () => ({ choices: [{ message: { content: JSON.stringify(good) } }] }) };
    return { ok: true, json: async () => ({}) };
  };
  const e = { ...env, SUPABASE_URL: 'https://abc.supabase.co', SUPABASE_SERVICE_ROLE_KEY: 'k' };
  const b = JSON.parse((await _test.run(ev({ ...answers, uid: 'verify_log00001' }), { env: e, fetchImpl, random: () => 0.9 })).body);
  assert.equal(b.logged, true);
  assert.equal(b.arm, 'policy');
  assert.equal(rows[0].row.is_test, true);
  assert.equal(rows[0].row.id, b.decision_id);
  assert.ok(rows[0].url.endsWith('/rest/v1/sim_decisions'));
  const o = JSON.parse((await _test.run({ ...ev({ uid: 'verify_log00001', decision_id: b.decision_id, event: 'opened' }), path: '/api/mobile/sim/outcome' }, { env: e, fetchImpl })).body);
  assert.equal(o.logged, true);
  assert.ok(rows[1].url.endsWith('/rest/v1/sim_outcomes'));
  assert.equal(rows[1].row.event, 'opened');
});
