import express from 'express';
import requireAuth from '../middleware/requireAuth.js';

// The private Python service owns decisions and evidence; never use catalogue fallback.
// v13 iOS contract aliases (#1385): the app calls /manager/decide, /manager/outcomes
// and /manager/chat; they map onto the same handlers as /manager/decisions,
// /manager/observations and the new /manager/chat.
const ROUTES = {
  '/health': ['GET', '/health'],
  '/decisions': ['POST', '/decisions'],
  '/observations': ['POST', '/observations'],
  '/evidence': ['DELETE', '/evidence'],
  '/decision-records': ['POST', '/decision-records'],
  '/decide': ['POST', '/decisions'],
  '/outcomes': ['POST', '/observations'],
  '/chat': ['POST', '/chat'],
  '/twin': ['GET|POST', '/twin'],
  '/twin/forget': ['POST', '/twin/forget'],
};

export function managerRouter(authenticate = requireAuth) {
  const router = express.Router();
  router.use(async (req, res) => {
    const route = ROUTES[req.path];
    if (!route || !route[0].split('|').includes(req.method)) return res.sendStatus(404);
    try {
      const user = await authenticate(req, res);
      if (!user) return;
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
          if (attempt === 1) throw e;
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
