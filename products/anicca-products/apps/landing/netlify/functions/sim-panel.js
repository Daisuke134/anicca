'use strict';
// Demo: synthetic panel for any business question. mode=personas builds N synthetic people for an audience;
// mode=respond has one persona react to the options. All output is MODELLED, never real respondents.
const sim = require('./mobile-sim.js')._test;
const HEADERS = { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' };
const reply = (s, b) => ({ statusCode: s, headers: HEADERS, body: JSON.stringify(b) });
const hits = new Map();
const MODEL = 'anthropic/claude-haiku-4.5';
const cut = (s, n) => String(s == null ? '' : s).slice(0, n);
async function llm(key, system, user, schema, o = {}) {
  const r = await fetch('https://openrouter.ai/api/v1/chat/completions', {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(o.ms || 9000),
    headers: { Authorization: `Bearer ${key}`, 'content-type': 'application/json' },
    body: JSON.stringify({ model: MODEL, max_tokens: o.max || 400, temperature: o.t == null ? 0.9 : o.t,
      messages: [{ role: 'system', content: system }, { role: 'user', content: user }],
      response_format: { type: 'json_schema', json_schema: { name: 'out', strict: true, schema } } }),
  });
  if (!r.ok) throw new Error('http_' + r.status);
  const j = await r.json();
  return JSON.parse(j.choices[0].message.content);
}
const PERSONAS = { type: 'object', additionalProperties: false, required: ['personas'], properties: { personas: { type: 'array', items: { type: 'object', additionalProperties: false, required: ['name', 'age', 'job', 'segment', 'bio'], properties: { name: { type: 'string' }, age: { type: 'integer' }, job: { type: 'string' }, segment: { type: 'string' }, bio: { type: 'string' } } } } } };
const RESPONSE = { type: 'object', additionalProperties: false, required: ['choice', 'interest', 'reason'], properties: { choice: { type: 'integer' }, interest: { type: 'integer' }, reason: { type: 'string' } } };
exports.handler = async (event) => {
  if (event.httpMethod !== 'POST') return reply(405, { ok: false, error: 'method_not_allowed' });
  const ip = String((event.headers || {})['x-nf-client-connection-ip'] || '').trim() || 'u';
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < 60000);
  if (recent.length >= 60) return reply(429, { ok: false, error: 'rate_limited' });
  recent.push(now); hits.set(ip, recent); if (hits.size > 2000) hits.clear();
  let b;
  try { b = JSON.parse(String(event.body || '')); } catch { return reply(400, { ok: false, error: 'invalid_body' }); }
  if (!b || typeof b !== 'object') return reply(400, { ok: false, error: 'invalid_body' });
  const key = String(process.env.OPENROUTER_API_KEY || sim.unseal(sim.SEALED_OR_KEY, process.env));
  if (!/^sk-or-/.test(key)) return reply(200, { ok: false, error: 'no_llm_key' });
  const audience = cut(b.audience, 300);
  try {
    if (b.mode === 'personas') {
      const n = Math.max(2, Math.min(12, Number(b.n) || 8));
      const o = await llm(key, 'Create diverse SYNTHETIC people (fictional, not real individuals) for a consumer simulation. Spread ages, jobs, incomes and attitudes realistically within the audience, including skeptics and indifferent people. segment is a 2-3 word label. bio is one sentence about habits and values, max 160 characters. Use common Japanese or international first names matching the audience.' + (b.lang === 'ja' ? ' Write name, job, segment and bio entirely in Japanese (name in kanji or kana, bio max 80 characters).' : ''), JSON.stringify({ audience, count: n }), PERSONAS, { max: 1400, ms: 12000, t: 1 });
      return reply(200, { ok: true, personas: (o.personas || []).slice(0, n).map((p) => ({ name: cut(p.name, 30), age: Number(p.age) || null, job: cut(p.job, 40), segment: cut(p.segment, 30), bio: cut(p.bio, 200) })) });
    }
    if (b.mode === 'respond') {
      const opts = Array.isArray(b.options) ? b.options.slice(0, 4).map((x) => cut(x, 400)) : [];
      if (opts.length < 1 || !b.persona) return reply(400, { ok: false, error: 'invalid_body' });
      const p = b.persona;
      const o = await llm(key, 'You role-play ONE synthetic person in a market simulation. Stay in character. Be realistic: many people are indifferent, price-sensitive or skeptical, and ads often get ignored. choice is the 1-based index of the option they prefer, or 0 if none appeals. interest is 1 (none) to 5 (would act). reason is first person, max 140 characters, in the language of the question.', JSON.stringify({ persona: { name: cut(p.name, 30), age: p.age, job: cut(p.job, 40), bio: cut(p.bio, 200) }, question: cut(b.question, 300), options: opts }), RESPONSE, { max: 200, ms: 9000 });
      const c = Math.max(0, Math.min(opts.length, Math.round(Number(o.choice) || 0)));
      return reply(200, { ok: true, choice: c, interest: Math.max(1, Math.min(5, Math.round(Number(o.interest) || 1))), reason: cut(o.reason, 160), modelled: true });
    }
    return reply(400, { ok: false, error: 'invalid_mode' });
  } catch (e) { return reply(200, { ok: false, error: 'llm_error_' + cut(e && (e.message || e.name), 30) }); }
};
