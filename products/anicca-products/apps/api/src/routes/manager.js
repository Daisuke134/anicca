import express from 'express';
import requireAuth from '../middleware/requireAuth.js';

// The private Python service owns decisions and evidence; never use catalogue fallback.
// v13 iOS contract aliases (#1385): the app calls /manager/decide, /manager/outcomes
// and /manager/chat; they map onto the same handlers as /manager/decisions,
// /manager/observations and the new /manager/chat.
// 位置のリアルタイム受け口 (オーナー指示 12/9 23:51, anicca-ops #1412)。
// アプリが数秒おきに現在地+向きを POST し、エージェントが GET で最新を読む。
// 最新1件+直近200件のリングをメモリに保持 (無料枠=1インスタンス。再起動で消えるのは仕様)。
const locationStore = new Map(); // subject -> {latest, ring: []}
const LOCATION_RING_MAX = 200;

function handleLocation(req, res, user) {
  const subject = String(user.sub);
  if (req.method === 'POST') {
    const b = req.body || {};
    const lat = Number(b.lat), lon = Number(b.lon);
    if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
      return res.status(422).json({ error: 'invalid location' });
    }
    const fix = {
      lat, lon,
      accuracy: Number.isFinite(Number(b.accuracy)) ? Number(b.accuracy) : null,
      heading: Number.isFinite(Number(b.heading)) ? Number(b.heading) : null,
      speed: Number.isFinite(Number(b.speed)) ? Number(b.speed) : null,
      observed_at: typeof b.observed_at === 'string' ? b.observed_at : new Date().toISOString(),
      received_at: new Date().toISOString(),
    };
    const entry = locationStore.get(subject) || { latest: null, ring: [] };
    entry.latest = fix;
    entry.ring.push(fix);
    if (entry.ring.length > LOCATION_RING_MAX) entry.ring.shift();
    locationStore.set(subject, entry);
    return res.status(200).json({ ok: true, received_at: fix.received_at });
  }
  if (req.method === 'GET') {
    const entry = locationStore.get(subject);
    if (!entry || !entry.latest) return res.status(404).json({ error: 'no location yet' });
    const tail = Math.min(Number(req.query.tail) || 1, LOCATION_RING_MAX);
    return res.status(200).json({ latest: entry.latest, recent: entry.ring.slice(-tail) });
  }
  return res.sendStatus(404);
}

// エージェント読み取り用: サービストークンで ?subject= を指定して任意主体の最新位置を読む。
function handleLocationService(req, res) {
  const token = process.env.MANAGER_SERVICE_TOKEN;
  const auth = req.headers.authorization || '';
  if (!token || auth !== 'Bearer ' + token) return res.status(401).json({ error: 'unauthorized' });
  const subject = String(req.query.subject || '');
  const tail = Math.min(Number(req.query.tail) || 1, LOCATION_RING_MAX);
  if (subject) {
    const entry = locationStore.get(subject);
    if (!entry || !entry.latest) return res.status(404).json({ error: 'no location yet' });
    return res.status(200).json({ subject, latest: entry.latest, recent: entry.ring.slice(-tail) });
  }
  // subject 未指定: 全主体でいちばん新しい1件 (今夜の道案内は報告主体が本人1人のため)
  let best = null;
  for (const [sub, entry] of locationStore) {
    if (entry.latest && (!best || entry.latest.received_at > best.entry.latest.received_at)) best = { sub, entry };
  }
  if (!best) return res.status(404).json({ error: 'no location yet' });
  return res.status(200).json({ subject: best.sub, latest: best.entry.latest, recent: best.entry.ring.slice(-tail) });
}

const ROUTES = {
  '/location': ['POST|GET', null],
  '/location-latest': ['GET', null],
  '/health': ['GET', '/health'],
  '/decisions': ['POST', '/decisions'],
  '/observations': ['POST', '/observations'],
  '/evidence': ['DELETE', '/evidence'],
  '/decision-records': ['POST', '/decision-records'],
  '/decision-records/summary': ['GET', '/decision-records/summary'],
  '/decide': ['POST', '/decisions'],
  '/outcomes': ['POST', '/observations'],
  '/chat': ['POST', '/chat'],
  '/twin': ['GET|POST', '/twin'],
  '/ui-copy': ['POST', '/ui-copy'],
  '/elder-plan': ['POST', '/elder-plan'],
  '/practice': ['POST|GET', '/practice'],
};

// Mounted only by the minimal relay. Do not enable member access on unrelated routes.
export function voiceRouter(verifyMember) {
  const router = express.Router({ strict: true, caseSensitive: true });
  router.use((_req, res, next) => {
    res.set('Cache-Control', 'private, no-store');
    next();
  });

  async function forward(req, res) {
    const start = req.path === '/session';
    const failure = () => {
      if (!res.destroyed) res.status(503).json({ error: 'Voice unavailable' });
    };
    try {
      const secret = process.env.ANICCA_VOICE_MEMBER_JWT_SECRET;
      if (!secret || secret === process.env.PROXY_GUEST_JWT_SECRET) return failure();
      const member = await verifyMember(req, secret);
      if (!member) return res.status(401).json({ error: 'Member required' });

      // Revocation needs the current revision even while new grants are paused.
      if (req.method === 'PUT' && typeof req.body?.granted !== 'boolean') {
        return res.status(422).json({ error: 'Invalid consent change' });
      }
      const grant = req.method === 'PUT' && req.body.granted;
      const service = process.env.MANAGER_SERVICE_TOKEN;
      const live = process.env.MANAGER_LIVE_RELAY_TOKEN;
      const eligible = member.sub === process.env.ANICCA_VOICE_MEMBER_SUBJECT &&
        !!live && live === live.trim() && live !== service;
      const canGrant = eligible && process.env.MANAGER_LIVE_CONSENT === '1';
      const canStart = canGrant && process.env.ANICCA_VOICE_START_ENABLED === '1';
      if ((grant && !canGrant) || (start && !canStart)) return failure();

      const base = process.env.MANAGER_PRODUCT_URL;
      const token = start || grant || (req.method === 'GET' && eligible) ? live : service;
      if (!base || !service) return failure();
      if (res.destroyed && (start || grant || req.method === 'GET')) return;
      const send = (path, method, body, credential, signal) => fetch(new URL('/manager/voice/live' + path, base), {
        method, signal, redirect: 'error',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + credential,
          'X-Manager-Subject': member.sub },
        body: method === 'GET' ? undefined : JSON.stringify(body),
      });
      // Session creation allows 8s for the provider, then 5s to attach stop control.
      let signal = AbortSignal.timeout(start ? 15_000 : 12_000);
      let cancelSetup;
      if (start) {
        const client = new AbortController();
        cancelSetup = () => { if (!res.writableFinished) client.abort(); };
        res.once('close', cancelSetup);
        signal = AbortSignal.any([signal, client.signal]);
      }
      // Never replay a possibly accepted write. Stop and withdrawal outlive client disconnect.
      const response = await send(req.path, req.method, req.body, token, signal);
      const created = start && response.status === 201;
      // Once accepted, keep the original deadline but let the returned ID reach the relay.
      if (created) res.off('close', cancelSetup);
      const data = await response.json();
      const id = data?.session_id;
      if (created && typeof id === 'string' && /^[\x21-\x7e]{1,256}$/.test(id)) {
        const stopIfUnsent = () => {
          if (res.writableFinished) return;
          // Manager's watchdog remains responsible for confirming provider shutdown.
          void send('/stop', 'POST', { session_id: id }, service, AbortSignal.timeout(12_000))
            .then(reply => reply.body?.cancel()).catch(() => {});
        };
        if (res.destroyed) stopIfUnsent();
        else res.once('close', stopIfUnsent);
      }
      if (req.method === 'GET' && req.path === '/consent' && response.status === 200) {
        data.call_available = canStart && response.headers.get('x-anicca-voice-start-enabled') === '1';
      }
      if (!res.destroyed) res.status(response.status).json(data);
    } catch {
      failure();
    }
  }

  const standard = express.json({ limit: '64kb' });
  router.get('/consent', (req, res) => req.method === 'GET' ? forward(req, res) : res.sendStatus(404));
  router.put('/consent', standard, forward);
  router.post('/session', express.json({ limit: 70000 }), forward);
  router.post('/stop', standard, forward);
  router.use((err, _req, res, _next) => {
    res.status(err.status === 413 ? 413 : 400).json({ error: 'Invalid voice request' });
  });
  return router;
}

export function managerRouter(authenticate = requireAuth) {
  const router = express.Router();
  router.get('/elder-plan/:planId/voice', async (req, res) => {
    const planId = String(req.params.planId || '');
    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(planId)) {
      return res.status(422).json({ error: 'Invalid plan ID' });
    }
    try {
      const user = await authenticate(req, res);
      if (!user) return;
      if (!Number.isFinite(user.raw?.exp) || user.raw.exp <= Date.now() / 1000) {
        return res.status(401).json({ error: 'Expired or missing token expiry' });
      }
      const base = process.env.MANAGER_PRODUCT_URL;
      const token = process.env.MANAGER_SERVICE_TOKEN;
      if (!base || !token) return res.status(503).json({ error: 'Manager unavailable' });
      const response = await fetch(new URL('/manager/elder-plan/' + planId + '/voice', base), {
        method: 'GET',
        headers: { Authorization: 'Bearer ' + token, 'X-Manager-Subject': String(user.sub) },
        signal: AbortSignal.timeout(30000),
        redirect: 'error',
      });
      if (response.status === 200) {
        const buf = Buffer.from(await response.arrayBuffer());
        res.set('Content-Type', response.headers.get('content-type') || 'audio/mp4');
        res.set('Cache-Control', 'private, no-store');
        return res.status(200).send(buf);
      }
      if (response.status === 202) return res.sendStatus(202);
      return res.status(response.status).json({ error: 'Voice unavailable' });
    } catch {
      return res.status(503).json({ error: 'Manager unavailable' });
    }
  });

  router.use(async (req, res) => {
    const route = ROUTES[req.path];
    if (!route || !route[0].split('|').includes(req.method)) return res.sendStatus(404);
    try {
      if (req.path === '/location-latest') return handleLocationService(req, res);
      const user = await authenticate(req, res);
      if (!user) return;
      if (req.path === '/location') return handleLocation(req, res, user);
      if (!Number.isFinite(user.raw?.exp) || user.raw.exp <= Date.now() / 1000) {
        return res.status(401).json({ error: 'Expired or missing token expiry' });
      }
      const base = process.env.MANAGER_PRODUCT_URL;
      const token = process.env.MANAGER_SERVICE_TOKEN;
      if (!base || !token) return res.status(503).json({ error: 'Manager unavailable' });
      // Free-tier upstream spins down; cold start can exceed 60s, so allow 75s and retry once.
      let response;
      for (let attempt = 0; attempt < 2; attempt++) {
        try {
          response = await fetch(new URL('/manager' + route[1], base), {
            method: req.method,
            headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token,
              'X-Manager-Subject': String(user.sub) },
            body: req.method === 'POST' ? JSON.stringify(req.body) : undefined,
            signal: AbortSignal.timeout(75000),
            redirect: 'error',
          });
          break;
        } catch (e) {
          // A lost ACK can follow durable acceptance of a record or withdrawal.
          if (route[1] === '/decision-records' || attempt === 1) throw e;
        }
      }
      const body = await response.json();
      return res.status(response.status).json(body);
    } catch {
      return res.status(503).json({ error: 'Manager unavailable' });
    }
  });
  return router;
}
export default managerRouter();
