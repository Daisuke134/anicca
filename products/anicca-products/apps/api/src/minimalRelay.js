// Database-free relay. See MINIMAL_RELAY.md and src/VOICE_RELAY.md.
import express from 'express';
import { z } from 'zod';
import guestAuthRouter from './routes/auth/guest.js';
import requireAuth from './middleware/requireAuth.js';
import { managerRouter, voiceRouter } from './routes/manager.js';
import { createManagerChat, scopedUser, verifyApiMember } from './managerChat.js';

const withdrawal = z.object({
  record_id: z.string().regex(/^[a-f0-9]{64}$/),
  record: z.object({
    schema_version: z.literal('v2'),
    event: z.literal('consent_revoked'),
    case_id: z.string().min(1),
    delivery_id: z.string().optional(),
    observed_at: z.number().finite().positive(),
  }).strict().refine(row => row.case_id === 'account-withdrawal'
    ? row.delivery_id === undefined : row.delivery_id === row.case_id),
}).strict();

const dailyHome = z.object({
  delivery_id: z.string().regex(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i),
  context: z.object({
    source: z.literal('daily_home'),
    language: z.enum(['ja', 'en', 'es', 'fr', 'de', 'pt-BR']),
    time_band: z.enum(['morning', 'day', 'evening', 'night']),
    desired_state: z.enum(['calm', 'confidence', 'focus', 'self_love', 'letting_go', 'unknown']),
  }).strict(),
}).strict();

export function createMinimalRelay() {
  const app = express();
  const chat = createManagerChat();
  const manager = managerRouter(async (req, res) => {
    if (req.method === 'POST' && req.path === '/decisions') {
      const user = await scopedUser(req, res, process.env.ANICCA_CHAT_MEMBER_JWT_SECRET);
      if (!user || user.tokenType === 'guest') return user;
      if (!['/api/manager/decisions', '/manager/decisions'].includes(req.originalUrl)
          || !dailyHome.safeParse(req.body).success) {
        res.status(403).json({ error: 'Daily home decision required' });
        return null;
      }
      return user;
    }
    if (req.path === '/elder-plan') return scopedUser(req, res, process.env.ANICCA_CHAT_MEMBER_JWT_SECRET);
    if (req.route?.path === '/elder-plan/:planId/voice') {
      // Express can also match HEAD against a GET handler. Playback is GET only.
      if (req.method !== 'GET') {
        res.sendStatus(404);
        return null;
      }
      return scopedUser(req, res, process.env.ANICCA_CHAT_MEMBER_JWT_SECRET);
    }
    if (req.method !== 'POST' || req.path !== '/decision-records') return requireAuth(req, res);
    const secret = process.env.ANICCA_RECORD_MEMBER_JWT_SECRET
      || (withdrawal.safeParse(req.body).success ? process.env.ANICCA_WITHDRAWAL_MEMBER_JWT_SECRET : undefined);
    const user = await scopedUser(req, res, secret);
    // A legacy device-wide queue can contain another account's withdrawal.
    if (user?.tokenType === 'member' && req.get('X-Anicca-Record-Scope') !== 'account-v2') {
      res.status(401).json({ error: 'Account-scoped queue required' });
      return null;
    }
    return user;
  });
  app.disable('x-powered-by');
  app.use(['/api/manager/voice/live', '/manager/voice/live'], voiceRouter(verifyApiMember));
  app.use(express.json({ limit: '64kb' }));
  app.get('/health', (_req, res) => res.json({ ok: true, service: 'anicca-minimal-relay' }));
  for (const prefix of ['', '/api']) {
    app.use(prefix + '/auth/guest', guestAuthRouter);
    app.use(prefix + '/manager', chat, manager);
  }
  app.use((_req, res) => res.sendStatus(404));
  return app;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const port = Number(process.env.PORT || 3000);
  createMinimalRelay().listen(port, () => {
    const { MANAGER_SERVICE_TOKEN: service, MANAGER_LIVE_RELAY_TOKEN: live } = process.env;
    console.log(JSON.stringify({
      event: 'voice_relay_startup',
      memberConfigured: !!process.env.ANICCA_VOICE_MEMBER_SUBJECT?.trim(),
      tokenSeparated: !!service?.trim() && !!live && live === live.trim() && live !== service,
      consentEnabled: process.env.MANAGER_LIVE_CONSENT === '1',
      startEnabled: process.env.ANICCA_VOICE_START_ENABLED === '1',
    }));
  });
}
