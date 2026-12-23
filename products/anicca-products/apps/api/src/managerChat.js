import { lookup } from 'node:dns';
import { Agent } from 'undici';
import { jwtVerify } from 'jose';
import { z } from 'zod';
import requireAuth from './middleware/requireAuth.js';

const TRANSIENT = new Set(['EAI_AGAIN', 'ETIMEDOUT', 'ETIMEOUT']);
const MAX_AGE_MS = 60_000;

// Per configured HTTPS origin. Always resolve first, including on a warm cache.
// Node can ask for either a scalar or the full IPv4/IPv6 list for autoSelectFamily.
export function managerLookup(host, resolve = lookup, now = () => performance.now()) {
  const cache = new Map();
  return (name, options, callback) => {
    if (name !== host) return callback(new Error('Unexpected Manager hostname'));
    const key = [options.family ?? 0, options.all === true, options.hints ?? 0].join('/');
    let settled = false;
    const timer = setTimeout(() => finish(Object.assign(new Error('DNS timeout'), { code: 'ETIMEDOUT' })), 800);
    function finish(error, address, family) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      const previous = cache.get(key);
      if (error) {
        if (TRANSIENT.has(error.code) && previous && now() < previous.expires) {
          return callback(null, previous.address, previous.family);
        }
        cache.delete(key);
        return callback(error);
      }
      cache.set(key, { address, family, expires: now() + MAX_AGE_MS });
      callback(null, address, family);
    }
    resolve(name, options, finish);
  };
}

const memberId = z.string().uuid();

export async function verifyApiMember(req, secret) {
  const auth = req.headers.authorization || '';
  if (!secret || !auth.startsWith('Bearer ')) return null;
  try {
    const { payload } = await jwtVerify(auth.slice(7).trim(), Buffer.from(secret), {
      algorithms: ['HS256'], issuer: 'anicca-proxy', audience: 'anicca-mobile',
      requiredClaims: ['exp', 'sub'],
    });
    if (!memberId.safeParse(payload.sub).success) return null;
    return { sub: payload.sub, raw: payload, tokenType: 'member' };
  } catch {
    return null;
  }
}

export async function scopedUser(req, res, secret) {
  if (secret && secret === process.env.PROXY_GUEST_JWT_SECRET) {
    res.status(503).json({ error: 'Manager unavailable', retryable: false });
    return null;
  }
  const member = await verifyApiMember(req, secret);
  // Device-only legacy records lack the consent checks required for an account.
  if (member && req.method === 'POST' && req.path === '/decision-records'
      && !['v2', 'voice-report-v1'].includes(req.body?.record?.schema_version)) {
    res.status(401).json({ error: 'Account-scoped record required' });
    return null;
  }
  if (member) return member;
  // The general API key must never substitute for a route-specific setting.
  const user = await requireAuth(req, res);
  if (!user || user.tokenType === 'guest') return user;
  res.status(401).json({ error: 'Invalid token' });
  return null;
}

// ChatClient waits 18 s per request (12 s on older clients). Keep the existing Manager auth and
// status contract, but never repeat an ambiguous POST after a transport error.
export function createManagerChat() {
  const base = process.env.MANAGER_PRODUCT_URL;
  const token = process.env.MANAGER_SERVICE_TOKEN;
  let endpoint;
  let dispatcher;
  if (base && URL.canParse('/manager/chat', base)) {
    endpoint = new URL('/manager/chat', base);
    if (endpoint.protocol === 'https:') {
      dispatcher = new Agent({ connect: { lookup: managerLookup(endpoint.hostname) } });
    }
  }
  return async (req, res, next) => {
    if (req.method !== 'POST' || req.path !== '/chat') return next();
    let auth = 'unverified';
    res.once('close', () => {
      const result = !res.writableFinished ? 'aborted' : res.statusCode === 200 ? 'http_200' : 'non_200';
      console.info(JSON.stringify({ event: 'manager_chat', auth, result }));
    });
    let response;
    try {
      const user = await scopedUser(req, res, process.env.ANICCA_CHAT_MEMBER_JWT_SECRET);
      if (!user) return;
      if (!Number.isFinite(user.raw?.exp) || user.raw.exp <= Date.now() / 1000) {
        return res.status(401).json({ error: 'Expired or missing token expiry' });
      }
      auth = user.tokenType === 'member' ? 'member' : 'guest';
      if (!endpoint || !token) return res.status(503).json({ error: 'Manager unavailable', retryable: false });
      response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token,
          'X-Manager-Subject': String(user.sub) },
        body: JSON.stringify(req.body),
        signal: AbortSignal.timeout(11_000),
        redirect: 'error',
        dispatcher,
      });
      const body = await response.json();
      return res.status(response.status).json(body);
    } catch (error) {
      // A reset or timeout can happen after the upstream accepted a POST.
      const retryable = !response && error?.cause?.code === 'EAI_AGAIN';
      return res.status(503).json({ error: 'Manager unavailable', retryable });
    }
  };
}
