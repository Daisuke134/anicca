// Node.js 20+ native fetch (no node-fetch needed)
import { BILLING_CONFIG } from '../../config/environment.js';
import logger from '../../utils/logger.js';

// V2 APIを使用（PROJECT_ID必須）
const BASE_URL = 'https://api.revenuecat.com/v2';

function parseActiveEntitlements(json) {
  if (json?.object !== 'list' || !Array.isArray(json.items) || json.next_page !== null) {
    throw new Error('Incomplete RevenueCat response');
  }
  const result = Object.create(null);
  const now = Date.now();
  for (const item of json.items) {
    const id = item?.entitlement_id;
    const expires = item?.expires_at;
    if (typeof id !== 'string' || !id.trim() || id !== id.trim() || Object.hasOwn(result, id) ||
        item.object !== 'customer.active_entitlement' ||
        (expires !== null && (!Number.isSafeInteger(expires) || expires <= 0))) {
      throw new Error('Invalid RevenueCat entitlement');
    }
    result[id] = {
      entitlement_id: id,
      is_active: expires === null || expires > now,
      expires_at: expires,
      expires_date: expires === null ? null : new Date(expires).toISOString(),
    };
  }
  return result;
}

export async function fetchCustomerEntitlements(appUserId) {
  const key = BILLING_CONFIG.REVENUECAT_REST_API_KEY;
  const projectId = BILLING_CONFIG.REVENUECAT_PROJECT_ID;
  if (!key.trim() || !projectId.trim() || !BILLING_CONFIG.REVENUECAT_ENTITLEMENT_ID) {
    throw new Error('Missing RevenueCat configuration');
  }
  const url = `${BASE_URL}/projects/${projectId}/customers/${encodeURIComponent(appUserId)}/active_entitlements`;
  const resp = await fetch(url, {
    headers: { Authorization: `Bearer ${key}`, Accept: 'application/json' }
  });
  if (resp.status !== 200) throw new Error(`RevenueCat API error: ${resp.status}`);
  return parseActiveEntitlements(await resp.json());
}

// Guideline 5.1.1(v)対応: アカウント削除時にRevenueCatのSubscriberを削除
export async function deleteSubscriber(appUserId) {
  const key = BILLING_CONFIG.REVENUECAT_REST_API_KEY;
  const projectId = BILLING_CONFIG.REVENUECAT_PROJECT_ID;
  
  if (!key || !projectId) {
    logger.error('[RevenueCat] Missing API Key or Project ID for subscriber deletion', { 
      hasKey: !!key, 
      hasProjectId: !!projectId 
    });
    throw new Error('Missing RevenueCat configuration');
  }
  
  // DELETE /v2/projects/{project_id}/customers/{customer_id}
  const url = `${BASE_URL}/projects/${projectId}/customers/${encodeURIComponent(appUserId)}`;
  
  logger.info('[RevenueCat] Deleting subscriber', { appUserId, url });
  
  try {
    const resp = await fetch(url, {
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${key}`,
        Accept: 'application/json'
      }
    });
    
    if (!resp.ok) {
      const txt = await resp.text().catch(() => '');
      // 404は既に削除済みとして扱う（エラーをthrowしない）
      if (resp.status === 404) {
        logger.info('[RevenueCat] Subscriber already deleted', { appUserId });
        return;
      }
      logger.warn('[RevenueCat] Failed to delete subscriber', { 
        status: resp.status, 
        appUserId, 
        error: txt 
      });
      throw new Error(`RevenueCat API error: ${resp.status} ${txt}`);
    }
    
    logger.info('[RevenueCat] Subscriber deleted successfully', { appUserId });
  } catch (err) {
    logger.error('[RevenueCat] Error deleting subscriber', { 
      error: err.message, 
      appUserId 
    });
    throw err;
  }
}


