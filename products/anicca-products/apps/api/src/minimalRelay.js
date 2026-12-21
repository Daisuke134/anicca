// Database-free relay. See MINIMAL_RELAY.md and src/VOICE_RELAY.md.
import express from 'express';
import guestAuthRouter from './routes/auth/guest.js';
import managerRouter, { voiceRouter } from './routes/manager.js';
import { createManagerChat, verifyApiMember } from './managerChat.js';

export function createMinimalRelay() {
  const app = express();
  const chat = createManagerChat();
  app.disable('x-powered-by');
  app.use(['/api/manager/voice/live', '/manager/voice/live'], voiceRouter(verifyApiMember));
  app.use(express.json({ limit: '64kb' }));
  app.get('/health', (_req, res) => res.json({ ok: true, service: 'anicca-minimal-relay' }));
  for (const prefix of ['', '/api']) {
    app.use(prefix + '/auth/guest', guestAuthRouter);
    app.use(prefix + '/manager', chat, managerRouter);
  }
  app.use((_req, res) => res.sendStatus(404));
  return app;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const port = Number(process.env.PORT || 3000);
  createMinimalRelay().listen(port, () => console.log(`minimal relay on :${port}`));
}
