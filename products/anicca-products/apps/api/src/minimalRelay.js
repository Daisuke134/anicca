// DB不要の最小中継(Render無料枠用)。v13アプリのチャットだけを Manager に中継する。
// 公開ルート: GET /health, POST /api/auth/guest, /api/manager/{chat,decide,outcomes,health}。
// 起動時に DB・マイグレーション・Prisma は使わない。既存の server.js と既存ルートは変更しない。
// 環境変数: PROXY_GUEST_JWT_SECRET / MANAGER_PRODUCT_URL / MANAGER_SERVICE_TOKEN / PORT
import express from 'express';
import guestAuthRouter from './routes/auth/guest.js';
import managerRouter from './routes/manager.js';
import { createManagerChat } from './managerChat.js';

export function createMinimalRelay() {
  const app = express();
  const chat = createManagerChat();
  app.disable('x-powered-by');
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
