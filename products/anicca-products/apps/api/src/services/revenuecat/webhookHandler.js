import { BILLING_CONFIG } from '../../config/environment.js';
import { fetchCustomerEntitlements } from './api.js';
import { normalizePlanForResponse, getEntitlementState, ENTITLEMENT_SOURCE } from '../subscriptionStore.js';
import { query } from '../../lib/db.js';

const RC_EVENTS = new Set([
  'INITIAL_PURCHASE', 'RENEWAL', 'UNCANCELLATION',
  'BILLING_ISSUE', 'CANCELLATION', 'EXPIRATION', 'PRODUCT_CHANGE'
]);

export const requiresSubscriber = type => RC_EVENTS.has(type);

function buildSubscriptionMetadata({ revenuecatAppUserId, deviceId } = {}) {
  const metadata = {};
  if (revenuecatAppUserId) metadata.revenuecat_app_user_id = String(revenuecatAppUserId);
  if (deviceId) metadata.device_id = String(deviceId);
  return metadata;
}

async function findProfileIdByRevenueCatAppUserId(revenuecatAppUserId) {
  const raw = String(revenuecatAppUserId || '').trim();
  if (!raw) return null;
  const r = await query(
    `select user_id
       from user_subscriptions
      where metadata->>'revenuecat_app_user_id' = $1
      order by updated_at desc
      limit 1`,
    [raw]
  );
  return r.rows?.[0]?.user_id ? String(r.rows[0].user_id) : null;
}

export async function refreshRevenueCatEntitlement(userId, revenuecatAppUserId, deviceId) {
  // Order requests across workers without holding a pool connection during fetch.
  const { rows } = await query('select pg_current_xact_id()::text as refresh_order');
  const order = rows[0]?.refresh_order;
  if (typeof order !== 'string' || !/^[1-9][0-9]*$/.test(order)) {
    throw new Error('RevenueCat refresh order unavailable');
  }

  const entitlements = await fetchCustomerEntitlements(revenuecatAppUserId);
  const targetId = BILLING_CONFIG.REVENUECAT_ENTITLEMENT_ID;
  const entitlement = entitlements[targetId];
  const active = entitlement?.is_active &&
    (entitlement.expires_at === null || entitlement.expires_at > Date.now());
  const metadata = buildSubscriptionMetadata({ revenuecatAppUserId, deviceId });
  metadata.revenuecat_refresh_order = order;

  await query(
    `insert into user_subscriptions
     (user_id, plan, status, current_period_end, entitlement_source, revenuecat_entitlement_id, revenuecat_original_transaction_id, entitlement_payload, metadata, updated_at)
     values ($1,$2,$3,$4,$5,$6,$7,$8,$9::jsonb, timezone('utc', now()))
     on conflict (user_id)
     do update set
       plan=excluded.plan,
       status=excluded.status,
       current_period_end=excluded.current_period_end,
       entitlement_source=excluded.entitlement_source,
       revenuecat_entitlement_id=excluded.revenuecat_entitlement_id,
       revenuecat_original_transaction_id=excluded.revenuecat_original_transaction_id,
       entitlement_payload=excluded.entitlement_payload,
       metadata = coalesce(user_subscriptions.metadata, '{}'::jsonb) || excluded.metadata,
       updated_at=excluded.updated_at
     where coalesce((user_subscriptions.metadata->>'revenuecat_refresh_order')::numeric, 0)
           < (excluded.metadata->>'revenuecat_refresh_order')::numeric`,
    [
      userId, active ? 'pro' : 'free', active ? 'active' : 'free', active ? entitlement.expires_date : null,
      ENTITLEMENT_SOURCE.REVENUECAT, targetId, null,
      entitlement ? JSON.stringify(entitlement) : null, JSON.stringify(metadata)
    ]
  );
}

export async function processRevenueCatEvent(event) {
  const type = event?.event;
  if (!requiresSubscriber(type)) return;
  const appUserId = event?.app_user_id;
  if (!appUserId) return;
  // Webhook payload only has RevenueCat app_user_id; map it to Anicca profileId(UUID) via user_subscriptions.metadata.
  // If mapping not found yet, fall back to appUserId (will not affect APNs sender until mapping exists).
  const mappedProfileId = await findProfileIdByRevenueCatAppUserId(appUserId);
  await refreshRevenueCatEntitlement(mappedProfileId || appUserId, appUserId);
}

export { normalizePlanForResponse, getEntitlementState };
