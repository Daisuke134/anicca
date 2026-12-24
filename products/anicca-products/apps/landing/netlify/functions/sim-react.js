'use strict';
// Demo-only: an LLM plays one synthetic persona and says whether they open / act on a nudge.
// Output is MODELLED behavior, never real user data. The page labels it "simulated".
const sim = require('./mobile-sim.js')._test;
const HEADERS = { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' };
const reply = (s, b) => ({ statusCode: s, headers: HEADERS, body: JSON.stringify(b) });
const hits = new Map();
const CONDITIONS = {
  normal: 'An ordinary week.',
  deadline: 'A heavy deadline week: the person is overloaded, short on sleep, and skims notifications.',
  travel: 'The person is travelling across time zones, routines are broken, sleep is off.',
  quiet: 'A calm, low-pressure week with spare time.',
};
const SCHEMA = {
  type: 'object',
  properties: {
    opened: { type: 'boolean' },
    acted: { type: 'boolean' },
    thought: { type: 'string' },
  },
  required: ['opened', 'acted', 'thought'],
  additionalProperties: false,
};
exports.handler = async (event) => {
  if (event.httpMethod !== 'POST') return reply(405, { ok: false, error: 'method_not_allowed' });
  const ip = String((event.headers || {})['x-nf-client-connection-ip'] || '').trim() || 'u';
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < 60000);
  if (recent.length >= 40) return reply(429, { ok: false, error: 'rate_limited' });
  recent.push(now); hits.set(ip, recent); if (hits.size > 2000) hits.clear();
  let b;
  try { b = JSON.parse(String(event.body || '')); } catch { return reply(400, { ok: false, error: 'invalid_body' }); }
  if (!b || typeof b !== 'object' || !b.persona || !b.decision) return reply(400, { ok: false, error: 'invalid_body' });
  const p = b.persona, d = b.decision;
  const cond = CONDITIONS[b.condition] || CONDITIONS.normal;
  const key = String(process.env.OPENROUTER_API_KEY || sim.unseal(sim.SEALED_OR_KEY, process.env));
  if (!/^sk-or-/.test(key)) return reply(200, { ok: false, error: 'no_llm_key' });
  try {
    const r = await fetch('https://openrouter.ai/api/v1/chat/completions', {
      method: 'POST', redirect: 'error', signal: AbortSignal.timeout(7000),
      headers: { Authorization: `Bearer ${key}`, 'content-type': 'application/json' },
      body: JSON.stringify({
        model: 'anthropic/claude-haiku-4.5', max_tokens: 160, temperature: 0.9,
        messages: [
          { role: 'system', content: 'You role-play ONE synthetic person for a behavior simulation. Given the persona, the week condition, and the mindfulness nudge they receive, decide honestly whether they open it and whether they actually do the suggested action. Many people ignore nudges; do not be optimistic by default. Reply with opened, acted (acted implies opened), and a first-person thought of at most 120 characters.' + (b.lang === 'ja' ? ' Write the thought in Japanese.' : '') },
          { role: 'user', content: JSON.stringify({
            persona: { name: String(p.name || '').slice(0, 40), age: Number(p.age) || null, goal: String(p.desired_state || '').slice(0, 20), main_struggle: String(p.pain_point || '').slice(0, 20), struggle_frequency: String(p.struggle_frequency || '').slice(0, 20), bio: String(p.bio || '').slice(0, 200) },
            condition: cond,
            nudge: { window: String(d.delivery_window || '').slice(0, 10), time: String(d.delivery_at_local || '').slice(0, 5), per_day: Number(d.nudges_per_day) || 1, text: String(d.first_line || '').slice(0, 240) },
          }) },
        ],
        response_format: { type: 'json_schema', json_schema: { name: 'reaction', strict: true, schema: SCHEMA } },
      }),
    });
    if (!r.ok) return reply(200, { ok: false, error: 'llm_http_' + r.status });
    const j = await r.json();
    const o = JSON.parse(j.choices[0].message.content);
    const opened = !!o.opened;
    return reply(200, { ok: true, opened, acted: opened && !!o.acted, thought: String(o.thought || '').slice(0, 160), modelled: true });
  } catch (e) { return reply(200, { ok: false, error: 'llm_error_' + String(e && e.name).slice(0, 20) }); }
};
