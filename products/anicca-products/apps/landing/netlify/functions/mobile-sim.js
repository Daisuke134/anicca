'use strict';
// Anicca iOS -> Maritime per-user simulation. POST /api/mobile/sim (redirected here by netlify.toml).
// The app sends its onboarding answers; this function (not the app binary) calls the Maritime
// /chat relay, so it works without an App Store release. The call goes through /chat so Maritime
// records an end-user. Ported from Daisuke134/anicca apps/life-manager/lib/mobile-sim.js and
// lib/web-sim.js (PR #9602). MARITIME_API_KEY must be set in the Netlify site env. Never logged.
const crypto = require('node:crypto');

const DEPLOYED_SIM_AGENT_ID = '0ed049f0-c91f-45f2-8901-2684de1a6760';
const MOBILE_UID_RE = /^[A-Za-z0-9_-]{8,128}$/;
const AGENT_ID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const API_KEY_RE = /^mk_[A-Za-z0-9_-]{4,}$/;
const SIM_DESIRED = ['confidence', 'focus', 'calm', 'energy'];
const SIM_PAINS = ['stress', 'anxiety', 'sleep', 'self_doubt'];
const SIM_FREQS = ['rarely', 'weekly', 'daily', 'many_times_daily'];
const WINDOWS = new Set(['morning', 'midday', 'evening', 'late']);
// Provisional approximation of iOS-only onboarding values onto engine values (revisit when sim-v11 lands).
const DESIRED_APPROX = {
  self_love: 'confidence', letting_go: 'calm',
  // iOS onboarding "ideals" (who do you want to become) mapped to the nearest engine state. Provisional.
  kind: 'calm', mindful: 'calm', grateful: 'calm', patient: 'calm', altruistic: 'calm', open: 'calm', optimistic: 'calm',
  confident: 'confidence', courageous: 'confidence', brave: 'confidence', resilient: 'confidence', honest: 'confidence',
  disciplined: 'focus', organized: 'focus', focused: 'focus', creative: 'focus',
  early_riser: 'energy', runner: 'energy', healthy: 'energy',
};
const PAIN_APPROX = {
  procrastination: 'self_doubt', self_loathing: 'self_doubt', rumination: 'stress', anger: 'stress',
  staying_up_late: 'sleep', cant_wake_up: 'sleep',
};
// The iOS app's frequency answers differ from the engine's.
const FREQ_APPROX = { several_times_week: 'weekly', occasionally: 'rarely' };
const RATE_WINDOW_MS = 60000;
const RATE_MAX = 120;
const hits = new Map();
const SEALED_OR_KEY = 'jJUpcEy9cVUtUDGqk125IkYMK/ylog1XMH1agXQzAru+oNcg8XxIdsA0jFFRFcAx61wlWdxkxt/zEOU9ChW9MR70QtEgp/We67y8k9Owj7Qw8OE43KhZfd48FCRgLFFVV7oEois='; // OpenRouter key (vault: openrouter-anicca-manager-product), sealed like SEALED_KEY
const LLM_MODEL = 'anthropic/claude-haiku-4.5';
// The site's function env is at the 4KB Lambda limit, so a new env var cannot be added. The Maritime key
// ships AES-256-GCM encrypted (iv|tag|ct, base64); the decryption key derives from the existing LM_UID_SECRET.
// If that secret is rotated this falls back to sim_unavailable. Prefer MARITIME_API_KEY once env space exists.
const SEALED_KEY = 'ERBilPnaVqFNIJNGm81srUzJO3DCNXs32n1VWxPGx3T7f+GElyDqcyUSXHkrVfOeJXvr+asTmEeZz5JwgYcjDooDPKBpustT+/c=';
function unseal(sealed, env) {
  try {
    const sec = String(env.LM_UID_SECRET || '');
    if (!sec) return '';
    const raw = Buffer.from(sealed, 'base64');
    const k = crypto.createHash('sha256').update('mobile-sim:v1:' + sec).digest();
    const d = crypto.createDecipheriv('aes-256-gcm', k, raw.subarray(0, 12));
    d.setAuthTag(raw.subarray(12, 28));
    return Buffer.concat([d.update(raw.subarray(28)), d.final()]).toString('utf8');
  } catch { return ''; }
}

const HEADERS = {
  'content-type': 'application/json; charset=utf-8',
  'cache-control': 'no-store',
  'x-content-type-options': 'nosniff',
};
const reply = (statusCode, body, extra = {}) => ({ statusCode, headers: { ...HEADERS, ...extra }, body: JSON.stringify(body) });

function rateOk(key, now) {
  const recent = (hits.get(key) || []).filter((t) => now - t < RATE_WINDOW_MS);
  if (recent.length >= RATE_MAX) { hits.set(key, recent); return false; }
  recent.push(now);
  hits.set(key, recent);
  if (hits.size > 5000) hits.clear();
  return true;
}

function str(input, names) {
  for (const n of names) if (typeof input[n] === 'string') return input[n];
  return '';
}

function normalize(body) {
  const approximated = [];
  let desired = str(body, ['desired_state', 'desiredState']);
  if (DESIRED_APPROX[desired]) {
    approximated.push({ field: 'desired_state', from: desired, to: DESIRED_APPROX[desired] });
    desired = DESIRED_APPROX[desired];
  }
  const raw = body.pain_point_ids !== undefined ? body.pain_point_ids : body.painPointIds;
  let pains = Array.isArray(raw) ? raw : null;
  if (!pains) { const s = str(body, ['pain_point', 'painPoint']); pains = s ? [s] : null; }
  if (pains && !pains.some((id) => SIM_PAINS.includes(id))) {
    pains = pains.map((id) => {
      if (typeof id === 'string' && PAIN_APPROX[id]) {
        approximated.push({ field: 'pain_point', from: id, to: PAIN_APPROX[id] });
        return PAIN_APPROX[id];
      }
      return id;
    });
  }
  return { desired, pains, approximated };
}

function localHour(timeZone, now) {
  if (typeof timeZone !== 'string' || !timeZone || timeZone.length > 64 || timeZone !== timeZone.trim()) return null;
  try {
    let f = new Intl.DateTimeFormat('en-US', { timeZone, hour: 'numeric', hourCycle: 'h23' }).format(now);
    if (f === '24') f = '0';
    const h = Number(f);
    return Number.isInteger(h) && h >= 0 && h <= 23 ? h : null;
  } catch { return null; }
}

function mapProfile(body, now) {
  const { desired, pains, approximated } = normalize(body);
  if (!SIM_DESIRED.includes(desired)) return { error: 'answers_unmapped' };
  if (!pains || pains.length < 1 || pains.length > 8 || pains.some((p) => typeof p !== 'string' || p.length < 1 || p.length > 40)) return { error: 'pain_point_invalid' };
  const pain = pains.find((p) => SIM_PAINS.includes(p));
  if (!pain) return { error: 'answers_unmapped' };
  let frequency = str(body, ['struggle_frequency', 'struggleFrequency']);
  if (FREQ_APPROX[frequency]) {
    approximated.push({ field: 'struggle_frequency', from: frequency, to: FREQ_APPROX[frequency] });
    frequency = FREQ_APPROX[frequency];
  }
  if (!SIM_FREQS.includes(frequency)) return { error: 'struggle_frequency_invalid' };
  const hour = localHour(body.timezone, now);
  if (hour === null) return { error: 'timezone_invalid' };
  return { profile: { desired_state: desired, pain_point: pain, struggle_frequency: frequency, local_hour: hour }, approximated };
}

function decisionFromChat(body) {
  const d = body && body.simulation && body.simulation.decision;
  if (!d || typeof d !== 'object') return null;
  if (typeof d.category !== 'string' || d.category.length > 40) return null;
  if (typeof d.first_line !== 'string' || !d.first_line || d.first_line.length > 240) return null;
  if (!WINDOWS.has(d.delivery_window)) return null;
  if (typeof d.delivery_at_local !== 'string' || !/^\d{2}:\d{2}$/.test(d.delivery_at_local)) return null;
  if (!Number.isInteger(d.nudges_per_day) || d.nudges_per_day < 1 || d.nudges_per_day > 3) return null;
  const p = d.predicted_daily_response_probability;
  if (typeof p !== 'number' || !Number.isFinite(p)) return null;
  return {
    category: d.category,
    predicted_daily_response_probability: p,
    nudges_per_day: d.nudges_per_day,
    delivery_window: d.delivery_window,
    delivery_at_local: d.delivery_at_local,
    first_line: d.first_line,
  };
}

async function postSim(personId, profile, opts) {
  const env = opts.env || process.env;
  const apiKey = String(env.MARITIME_API_KEY || env.MK || unseal(SEALED_KEY, env));
  const agentId = String(env.LM_MARITIME_SIM_AGENT_ID || DEPLOYED_SIM_AGENT_ID);
  if (!API_KEY_RE.test(apiKey) || !AGENT_ID_RE.test(agentId)) { opts.why = 'no_key'; return null; }
  const fetchImpl = opts.fetchImpl || globalThis.fetch;
  try {
    const r = await fetchImpl(`https://api.maritime.sh/api/agents/${agentId}/chat`, {
      method: 'POST',
      redirect: 'error',
      signal: AbortSignal.timeout(opts.maritimeTimeoutMs || 3500),
      headers: { Authorization: `Bearer ${apiKey}`, 'content-type': 'application/json' },
      body: JSON.stringify({ message: 'onboarding complete', sim: { person_id: personId, profile } }),
    });
    if (!r || r.ok !== true) { opts.why = 'maritime_http_' + (r && r.status); return null; }
    const decision = decisionFromChat(await r.json());
    return decision || { _noDecision: true };
  } catch (e) { opts.why = 'fetch_error_' + String(e && e.name).slice(0, 30); return null; }
}

const DECISION_SCHEMA = {
  type: 'object',
  properties: {
    category: { type: 'string' },
    predicted_daily_response_probability: { type: 'number' },
    nudges_per_day: { type: 'integer' },
    delivery_window: { type: 'string', enum: ['morning', 'midday', 'evening', 'late'] },
    delivery_at_local: { type: 'string' },
    first_line: { type: 'string' },
  },
  required: ['category', 'predicted_daily_response_probability', 'nudges_per_day', 'delivery_window', 'delivery_at_local', 'first_line'],
  additionalProperties: false,
};

// Clamp and validate whatever the model returned so the app always gets a schema-valid decision.
function sanitizeDecision(d) {
  if (!d || typeof d !== 'object') return null;
  const m = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(String(d.delivery_at_local || ''));
  const line = typeof d.first_line === 'string' ? d.first_line.trim() : '';
  const p = Number(d.predicted_daily_response_probability);
  const n = Number(d.nudges_per_day);
  if (!m || !WINDOWS.has(d.delivery_window) || !line || !Number.isFinite(p) || !Number.isFinite(n)) return null;
  return {
    category: String(d.category || 'general').slice(0, 40),
    predicted_daily_response_probability: Math.min(1, Math.max(0, Math.round(p * 100) / 100)),
    nudges_per_day: Math.min(3, Math.max(1, Math.round(n))),
    delivery_window: d.delivery_window,
    delivery_at_local: `${m[1]}:${m[2]}`,
    first_line: line.slice(0, 240),
  };
}

// Rule-based decision used when the model is slow, down or returns something invalid.
function fallbackDecision(profile) {
  const hour = profile.local_hour;
  const window = hour < 11 ? 'morning' : hour < 16 ? 'midday' : hour < 21 ? 'evening' : 'late';
  const at = { morning: '09:00', midday: '13:00', evening: '19:00', late: '21:30' }[window];
  const nudges = profile.struggle_frequency === 'many_times_daily' ? 3 : profile.struggle_frequency === 'daily' ? 2 : 1;
  const lines = {
    calm: 'Take one slow breath. You have time.',
    focus: 'Pick one small thing and give it five minutes.',
    confidence: 'You have handled harder days than this one.',
    energy: 'Stand up, stretch, and take a short walk.',
  };
  return {
    category: profile.desired_state,
    predicted_daily_response_probability: 0.3,
    nudges_per_day: nudges,
    delivery_window: window,
    delivery_at_local: at,
    first_line: lines[profile.desired_state] || lines.calm,
  };
}

async function llmDecision(profile, opts) {
  const env = opts.env || process.env;
  const apiKey = String(env.OPENROUTER_API_KEY || unseal(SEALED_OR_KEY, env));
  if (!/^sk-or-/.test(apiKey)) { opts.llmWhy = 'no_llm_key'; return null; }
  const fetchImpl = opts.fetchImpl || globalThis.fetch;
  try {
    const r = await fetchImpl('https://openrouter.ai/api/v1/chat/completions', {
      method: 'POST',
      redirect: 'error',
      signal: AbortSignal.timeout(opts.llmTimeoutMs || 4000),
      headers: { Authorization: `Bearer ${apiKey}`, 'content-type': 'application/json' },
      body: JSON.stringify({
        model: LLM_MODEL,
        max_tokens: 250,
        temperature: 0.4,
        messages: [
          { role: 'system', content: 'You plan a personal mindfulness nudge for one app user from their onboarding answers. Pick the nudge category, how many nudges per day (1 to 3, fewer if they struggle rarely), a delivery window, a local delivery time HH:MM (24h) inside that window that suits their local hour, the predicted probability (0 to 1) that they respond on a given day, and one short, warm, non-clinical first line in English (max 120 characters). Never give medical advice.' },
          { role: 'user', content: JSON.stringify(profile) },
        ],
        response_format: { type: 'json_schema', json_schema: { name: 'nudge_decision', strict: true, schema: DECISION_SCHEMA } },
      }),
    });
    if (!r || r.ok !== true) { opts.llmWhy = 'llm_http_' + (r && r.status); return null; }
    const j = await r.json();
    const out = sanitizeDecision(JSON.parse(j.choices[0].message.content));
    if (!out) opts.llmWhy = 'llm_invalid';
    return out;
  } catch (e) { opts.llmWhy = 'llm_error_' + String(e && e.name).slice(0, 30); return null; }
}

// ---- Logging (durable: Supabase tables sim_decisions / sim_outcomes, service role, RLS on) ----
const EPSILON = 0.2; // share of requests that get a uniformly random (window, nudges) action
const WINDOW_LIST = ['morning', 'midday', 'evening', 'late'];
const WINDOW_TIME = { morning: '09:00', midday: '13:00', evening: '19:00', late: '21:30' };
const ACTION_COUNT = WINDOW_LIST.length * 3;

// Assign the arm: with prob 1-EPSILON follow the model's action, else pick one of the 12
// (window, nudges_per_day) actions uniformly. Returns the chosen action's exact assignment probability.
function assignArm(modelDecision, rand) {
  const modelAction = { delivery_window: modelDecision.delivery_window, nudges_per_day: modelDecision.nudges_per_day };
  const explore = rand() < EPSILON;
  let action = modelAction;
  if (explore) {
    const idx = Math.min(ACTION_COUNT - 1, Math.floor(rand() * ACTION_COUNT));
    action = { delivery_window: WINDOW_LIST[Math.floor(idx / 3)], nudges_per_day: (idx % 3) + 1 };
  }
  const same = action.delivery_window === modelAction.delivery_window && action.nudges_per_day === modelAction.nudges_per_day;
  const probability = (same ? 1 - EPSILON : 0) + EPSILON / ACTION_COUNT;
  const decision = { ...modelDecision, ...action };
  if (action.delivery_window !== modelAction.delivery_window) decision.delivery_at_local = WINDOW_TIME[action.delivery_window];
  return { decision, modelAction, arm: explore ? 'explore' : 'policy', probability: Math.round(probability * 10000) / 10000 };
}

async function sbInsert(table, row, opts) {
  const env = opts.env || process.env;
  const base = String(env.SUPABASE_URL || '').replace(/\/+$/, '');
  const key = String(env.SUPABASE_SERVICE_ROLE_KEY || '');
  if (!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(base) || !key) return false;
  const fetchImpl = opts.fetchImpl || globalThis.fetch;
  try {
    const r = await fetchImpl(`${base}/rest/v1/${table}`, {
      method: 'POST',
      redirect: 'error',
      signal: AbortSignal.timeout(opts.logTimeoutMs || 2500),
      headers: { apikey: key, Authorization: `Bearer ${key}`, 'content-type': 'application/json', Prefer: 'return=minimal' },
      body: JSON.stringify(row),
    });
    return !!(r && r.ok);
  } catch { return false; }
}

const OUTCOME_EVENTS = new Set(['opened', 'acted', 'feedback']);
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

async function handleOutcome(body, opts) {
  if (typeof body.uid !== 'string' || !MOBILE_UID_RE.test(body.uid)) return reply(400, { ok: false, error: 'uid_invalid' });
  if (typeof body.decision_id !== 'string' || !UUID_RE.test(body.decision_id)) return reply(400, { ok: false, error: 'decision_id_invalid' });
  if (!OUTCOME_EVENTS.has(body.event)) return reply(400, { ok: false, error: 'event_invalid' });
  let value = body.value === undefined ? null : body.value;
  if (value !== null && JSON.stringify(value).length > 1000) return reply(400, { ok: false, error: 'value_too_large' });
  const personId = `ios_${crypto.createHash('sha256').update(body.uid).digest('hex').slice(0, 32)}`;
  const saved = await sbInsert('sim_outcomes', { decision_id: body.decision_id, person_id: personId, event: body.event, value }, opts);
  return reply(200, { ok: true, logged: saved });
}

async function run(event, opts = {}) {
  if (event.httpMethod !== 'POST') return reply(405, { ok: false, error: 'method_not_allowed' }, { allow: 'POST' });
  const now = opts.now ? opts.now() : new Date();
  const h = event.headers || {};
  const ip = String(h['x-nf-client-connection-ip'] || h['x-forwarded-for'] || '').split(',')[0].trim();
  if (!rateOk(ip || 'unknown', now.getTime())) return reply(429, { ok: false, error: 'rate_limited' });
  const type = String(h['content-type'] || h['Content-Type'] || '');
  if (!/^application\/json(?:\s*;|$)/i.test(type)) return reply(400, { ok: false, error: 'invalid_body' });
  const raw = event.isBase64Encoded ? Buffer.from(event.body || '', 'base64').toString('utf8') : String(event.body || '');
  if (raw.length > 8192) return reply(400, { ok: false, error: 'invalid_body' });
  let body;
  try { body = JSON.parse(raw); } catch { return reply(400, { ok: false, error: 'invalid_body' }); }
  if (!body || typeof body !== 'object' || Array.isArray(body)) return reply(400, { ok: false, error: 'invalid_body' });
  if (/\/outcome\/?$/.test(String(event.path || '')) || (event.queryStringParameters && event.queryStringParameters.kind === 'outcome')) return handleOutcome(body, opts);
  if (typeof body.uid !== 'string' || !MOBILE_UID_RE.test(body.uid)) return reply(400, { ok: false, error: 'uid_invalid' });
  const mapped = mapProfile(body, now);
  if (mapped.error) return reply(200, { ok: false, error: mapped.error });
  // The server derives the person id; the raw app uid is not forwarded.
  const personId = `ios_${crypto.createHash('sha256').update(body.uid).digest('hex').slice(0, 32)}`;
  // Decision comes from our own model call. The Maritime /chat call is a side call so Maritime records
  // the end user; it never decides the result and a failure there is ignored.
  const maritimeOpts = { ...opts, why: '' };
  const llmOpts = { ...opts, llmWhy: '' };
  const [llm] = await Promise.allSettled([llmDecision(mapped.profile, llmOpts), postSim(personId, mapped.profile, maritimeOpts)]);
  const fromModel = llm.status === 'fulfilled' && llm.value ? llm.value : null;
  const base = fromModel || fallbackDecision(mapped.profile);
  const rand = opts.random || Math.random;
  const assigned = assignArm(base, rand);
  const decisionId = crypto.randomUUID();
  const logged = await sbInsert('sim_decisions', {
    id: decisionId,
    person_id: personId,
    is_test: /^(verify|test)_/.test(body.uid),
    profile: mapped.profile,
    decision: assigned.decision,
    source: fromModel ? 'model' : 'fallback',
    model_action: assigned.modelAction,
    arm: assigned.arm,
    assignment_probability: assigned.probability,
    epsilon: EPSILON,
    action_space_size: ACTION_COUNT,
    approximated: mapped.approximated,
  }, opts);
  return reply(200, {
    ok: true,
    decision_id: decisionId,
    decision: assigned.decision,
    source: fromModel ? 'model' : 'fallback',
    arm: assigned.arm,
    assignment_probability: assigned.probability,
    logged,
    ...(fromModel ? {} : { fallback_reason: llmOpts.llmWhy || 'llm_unavailable' }),
    approximated: mapped.approximated,
  });
}

exports.handler = async (event) => run(event);
exports._test = { unseal, SEALED_OR_KEY, run, mapProfile, decisionFromChat, sanitizeDecision, fallbackDecision, assignArm };
