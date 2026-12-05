import express from 'express';
import crypto from 'crypto';
import { z } from 'zod';
import { signJwtHs256 } from '../../utils/jwt.js';
import baseLogger from '../../utils/logger.js';

const router = express.Router();
const logger = baseLogger.withContext('GuestAuth');

const guestSchema = z.object({
  device_id: z.string().min(8).max(128),
});

/**
 * POST /auth/guest
 * v13 anonymous session. The device id is a random UUID the app generates on
 * first launch; it carries no personal data and only scopes the guest subject.
 * Issues a 30-day guest JWT (PROXY_GUEST_JWT_SECRET) accepted by requireAuth.
 */
router.post('/', (req, res) => {
  try {
    const secret = process.env.PROXY_GUEST_JWT_SECRET;
    if (!secret) {
      logger.error('PROXY_GUEST_JWT_SECRET not configured');
      return res.status(500).json({ error: 'server_not_configured' });
    }
    const parsed = guestSchema.safeParse({
      device_id: req.body?.device_id ?? req.body?.deviceId,
    });
    if (!parsed.success) {
      return res.status(400).json({ error: 'invalid_request' });
    }
    const now = Math.floor(Date.now() / 1000);
    const exp = now + 30 * 24 * 3600;
    const sub = 'guest:' + crypto.createHash('sha256')
      .update(parsed.data.device_id).digest('hex').slice(0, 32);
    const token = signJwtHs256({ sub, iat: now, exp, plan: 'guest' }, secret);
    return res.json({ token, expires_at: exp });
  } catch (e) {
    logger.error('guest token issue failed', e);
    return res.status(500).json({ error: 'server_error' });
  }
});

export default router;
