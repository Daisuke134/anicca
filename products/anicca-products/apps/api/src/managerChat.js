import { lookup } from 'node:dns';
import { Agent } from 'undici';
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
    let response;
    try {
      const user = await requireAuth(req, res);
      if (!user) return;
      if (!Number.isFinite(user.raw?.exp) || user.raw.exp <= Date.now() / 1000) {
        return res.status(401).json({ error: 'Expired or missing token expiry' });
      }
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
