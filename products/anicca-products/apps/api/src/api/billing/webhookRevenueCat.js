import { processRevenueCatEvent, requiresSubscriber } from '../../services/revenuecat/webhookHandler.js';
import logger from '../../utils/logger.js';
import { BILLING_CONFIG } from '../../config/environment.js';
import crypto from 'crypto';
import { query } from '../../lib/db.js';

// https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields
const otherStores = new Set([
  'AMAZON', 'MAC_APP_STORE', 'PADDLE', 'PLAY_STORE', 'PROMOTIONAL',
  'RC_BILLING', 'ROKU', 'STRIPE', 'TEST_STORE',
]);

export default async function webhookRevenueCat(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    // RevenueCat webhook認証: AuthorizationヘッダーまたはX-RevenueCat-Webhook-Signatureヘッダーを確認
    const authHeader = req.headers['authorization'];
    const signatureHeader = req.headers['x-revenuecat-webhook-signature'];

    let secret = null;
    if (authHeader && authHeader.startsWith('Bearer ')) {
      secret = authHeader.replace('Bearer ', '');
    } else if (signatureHeader) {
      secret = signatureHeader;
    }

    if (!secret) {
      logger.warn('RevenueCat webhook: Missing authorization header');
      return res.status(401).json({ error: 'Unauthorized' });
    }

    if (!BILLING_CONFIG.REVENUECAT_WEBHOOK_SECRET.trim() || secret !== BILLING_CONFIG.REVENUECAT_WEBHOOK_SECRET) {
      logger.warn('RevenueCat webhook: Invalid webhook secret');
      return res.status(401).json({ error: 'Unauthorized' });
    }

    const raw = Buffer.isBuffer(req.body);
    const rawBodyString = raw ? req.body.toString('utf8') : JSON.stringify(req.body);
    let payload = req.body;
    if (raw) {
      try {
        payload = JSON.parse(rawBodyString);
      } catch {
        return res.status(400).json({ error: 'Invalid JSON' });
      }
    }

    // Do not mix scope or identity fields from different envelopes.
    const legacy = typeof payload?.event === 'string';
    const notification = legacy ? payload : payload?.event;
    const type = legacy ? payload.event : notification?.type;
    if (typeof type !== 'string' || !type.trim() || type !== type.trim()) {
      return res.status(400).json({ error: 'Invalid event type' });
    }
    const target = BILLING_CONFIG.REVENUECAT_IOS_APP_ID;
    if (!target) return res.status(503).json({ error: 'Webhook scope unavailable' });
    const { app_id, environment, store } = notification;
    const otherApp = typeof app_id === 'string' && app_id.length > 0 &&
      app_id === app_id.trim() && app_id !== target;
    // Some excluded events omit the app ID, environment or store.
    if (type === 'VIRTUAL_CURRENCY_TRANSACTION' || environment === 'SANDBOX' ||
        otherStores.has(store) || otherApp) {
      return res.status(200).json({ ignored: true, received: false });
    }
    if (app_id !== target) {
      return res.status(400).json({ error: 'Invalid app ID' });
    }
    const userId = notification.app_user_id ?? null;
    if (environment !== 'PRODUCTION' || (store != null && store !== 'APP_STORE') ||
        (requiresSubscriber(type) && (!userId || store !== 'APP_STORE')) ||
        (userId !== null && (typeof userId !== 'string' || !userId.trim() || userId !== userId.trim()))) {
      return res.status(400).json({ error: 'Invalid webhook payload' });
    }

    // Persist only in-scope events.
    // event_id is a stable hash of the raw body to avoid relying on provider-specific ids.
    try {
      const eventId = crypto
        .createHash('sha256')
        .update(rawBodyString)
        .digest('hex');
      await query(
        `insert into subscription_events (event_id, user_id, type, provider, payload, created_at)
         values ($1, $2, $3, 'revenuecat', $4::jsonb, timezone('utc', now()))
         on conflict (event_id) do nothing`,
        [eventId, userId, type, rawBodyString]
      );
    } catch {
      logger.warn('[RevenueCat] Audit unavailable');
      return res.status(500).json({ error: 'Audit unavailable' });
    }

    await processRevenueCatEvent({ event: type, app_user_id: userId });
    res.status(200).json({ received: true });
  } catch {
    logger.error('RevenueCat webhook processing failed');
    res.status(500).json({ error: 'Internal server error' });
  }
}
