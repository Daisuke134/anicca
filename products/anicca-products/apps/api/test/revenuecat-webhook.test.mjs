// Load billing code in an isolated VM with synthetic storage, identity and provider responses.
// Fixture shape: https://www.revenuecat.com/docs/integrations/webhooks/sample-events
import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs/promises';
import crypto from 'node:crypto';

const dir = new URL('../src/', import.meta.url);
const event = {
  type: 'INITIAL_PURCHASE', app_id: 'fixture-app', environment: 'PRODUCTION',
  store: 'APP_STORE', app_user_id: 'fixture-user', id: 'fixture-event',
};
const syncPlan = options => exercise(null, false, { ...options, sync: true });

async function exercise(payload, asBuffer = false, options = {}) {
  const queries = [], fetchedUsers = [];
  const context = vm.createContext({ Buffer, console, fetch: async url => {
    fetchedUsers.push(decodeURIComponent(url.split('/').at(-2)));
    await options.beforeResponse?.();
    if (options.networkError) throw new Error('offline');
    return { ok: (options.status ?? 200) === 200, status: options.status ?? 200, text: async () => '',
      json: async () => options.response ?? { object: 'list', items: [], next_page: null } };
  } });
  const synthetic = (exports) => new vm.SyntheticModule(Object.keys(exports), function () {
    for (const [key, value] of Object.entries(exports)) this.setExport(key, value);
  }, { context });
  const logger = synthetic({ default: { debug() {}, warn() {}, info() {}, error() {} } });
  context.process = { env: {
    NODE_ENV: 'production', PROXY_BASE_URL: 'https://example.invalid',
    REVENUECAT_PROJECT_ID: 'project', REVENUECAT_REST_API_KEY: 'fixture',
    REVENUECAT_IOS_APP_ID: options.noApp ? '   ' : ' fixture-app ',
    REVENUECAT_WEBHOOK_SECRET: options.noSecret ? '' : 'fixture-secret',
    REVENUECAT_ENTITLEMENT_ID: 'pro', ...options.env,
  } };
  const config = new vm.SourceTextModule(await fs.readFile(new URL('config/environment.js', dir), 'utf8'), { context });
  const db = synthetic({ query: async (sql, params) => {
    if (options.query) return options.query(sql, params);
    if (sql.includes('select * from user_subscriptions')) return { rows: [options.storedRow] };
    if (sql.includes('pg_current_xact_id')) {
      if (options.orderError) throw new Error('order unavailable');
      return { rows: options.emptyOrder ? [] : [{ refresh_order: '1' }] };
    }
    if (options.auditError && sql.includes('subscription_events')) throw new Error('audit failed');
    if (options.lookupError && sql.includes('select user_id')) throw new Error('lookup failed');
    if (options.writeError && sql.includes('insert into user_subscriptions')) throw new Error('write failed');
    queries.push({ sql, params });
    if (sql.includes('subscription_events')) return { rowCount: options.duplicate ? 0 : 1 };
    return { rows: options.profile ? [{ user_id: options.profile }] : [] };
  } });
  const api = new vm.SourceTextModule(await fs.readFile(new URL('services/revenuecat/api.js', dir), 'utf8'), { context });
  await api.link(specifier => {
    if (specifier.endsWith('/logger.js')) return logger;
    if (specifier.endsWith('/environment.js')) return config;
    throw new Error('Unmocked API dependency');
  });
  const store = options.storedRow
    ? new vm.SourceTextModule(await fs.readFile(new URL('services/subscriptionStore.js', dir), 'utf8'), { context })
    : synthetic({
        fetchSubscriptionRow() {},
        normalizePlanForResponse: x => x,
        getEntitlementState: async () => 'existing',
        ENTITLEMENT_SOURCE: { REVENUECAT: 'revenuecat' },
      });
  if (options.storedRow) {
    await store.link(specifier => {
      if (specifier.endsWith('/db.js')) return db;
      throw new Error('Unmocked store dependency');
    });
  }
  const handler = new vm.SourceTextModule(await fs.readFile(new URL('services/revenuecat/webhookHandler.js', dir), 'utf8'), { context });

  await handler.link(specifier => {
    if (specifier.endsWith('/logger.js')) return logger;
    if (specifier.endsWith('/environment.js')) return config;
    if (specifier.endsWith('/db.js')) return db;
    if (specifier.endsWith('/api.js')) return api;
    if (specifier.endsWith('/subscriptionStore.js')) return store;
    throw new Error(`Unmocked dependency: ${specifier}`);
  });
  const response = { code: null, body: null, status(code) { this.code = code; return this; }, json(body) { this.body = body; return this; } };
  if (options.sync) {
    const sync = new vm.SourceTextModule(await fs.readFile(new URL('api/billing/revenuecatSync.js', dir), 'utf8'), { context });
    await sync.link(specifier => {
      if (specifier.endsWith('/api.js')) return api;
      if (specifier.endsWith('/webhookHandler.js')) return handler;
      if (specifier.endsWith('/subscriptionStore.js')) return store;
      if (specifier.endsWith('/userIdResolver.js')) return synthetic({
        ensureDeviceProfileId() {}, resolveProfileId: async () => 'profile'
      });
      throw new Error('Unmocked sync dependency');
    });
    await sync.evaluate();
    await sync.namespace.default({ method: 'POST', auth: { sub: 'fixture-user' }, get: () => '' }, response);
    return { queries, fetchedUsers, entitlement: response.body.entitlement };
  }
  const route = new vm.SourceTextModule(await fs.readFile(new URL('api/billing/webhookRevenueCat.js', dir), 'utf8'), { context });
  await route.link(specifier => {
    if (specifier.endsWith('/webhookHandler.js')) return handler;
    if (specifier.endsWith('/logger.js')) return logger;
    if (specifier.endsWith('/environment.js')) return config;
    if (specifier.endsWith('/db.js')) return db;
    if (specifier === 'crypto') return synthetic({ default: crypto });
    throw new Error(`Unmocked dependency: ${specifier}`);
  });
  await route.evaluate();
  const headers = options.headers ?? { authorization: 'Bearer fixture-secret' };
  const body = asBuffer ? Buffer.from(JSON.stringify(payload)) : payload;
  await route.namespace.default({ method: 'POST', headers, body }, response);
  return { code: response.code, body: response.body, queries, fetchedUsers };
}

const writes = result => result.queries.filter(q => q.sql.includes('insert into user_subscriptions'));
const list = (...items) => ({ object: 'list', items, next_page: null });
const active = { object: 'customer.active_entitlement', entitlement_id: 'pro', expires_at: null };
const failures = {
  offline: { networkError: true }, forbidden: { status: 403 }, missing: { status: 404 },
  unavailable: { status: 503 }, partialStatus: { status: 206 },
  missingPage: { response: { object: 'list', items: [] } },
  malformed: { response: {} }, partial: { response: { ...list(), next_page: 'more' } },
  paddedId: { response: list({ ...active, entitlement_id: ' pro ' }) },
  invalidItem: { response: list({}) }, duplicate: { response: list(active, active) },
  invalidExpiry: { response: list({ ...active, expires_at: 'unknown' }) },
  blankKey: { env: { REVENUECAT_REST_API_KEY: '  ' } },
  noKey: { env: { REVENUECAT_REST_API_KEY: '' } },
  noProject: { env: { REVENUECAT_PROJECT_ID: '' } },
  noTarget: { env: { REVENUECAT_ENTITLEMENT_ID: '' } },
};
for (const [name, options] of Object.entries(failures)) {
  test('sync preserves the stored subscription on ' + name, async () => {
    const result = await syncPlan(options);
    assert.equal(result.entitlement, 'existing');
    assert.equal(writes(result).length, 0);
  });
}
for (const [name, response, plan] of [
  ['empty', list(), 'free'],
  ['other entitlement', list({ ...active, entitlement_id: 'other' }), 'free'],
  ['expired', list({ ...active, expires_at: Date.now() - 60000 }), 'free'],
  ['current', list({ ...active, expires_at: Date.now() + 60000 }), 'pro'],
  ['permanent', list(active), 'pro'],
]) {
  test('sync applies a complete list with ' + name, async () => {
    const result = await syncPlan({ response });
    assert.deepEqual(result.fetchedUsers, ['fixture-user']);
    assert.equal(writes(result).length, 1);
    assert.equal(writes(result)[0].params[0], 'profile');
    assert.equal(writes(result)[0].params[1], plan);
  });
}

test('legacy flat fixture reaches entitlement refresh (control)', async () => {
  const result = await exercise({ ...event, event: 'INITIAL_PURCHASE' });
  assert.equal(result.code, 200);
  assert.deepEqual(result.fetchedUsers, ['fixture-user']);
});
for (const asBuffer of [false, true]) {
  test(`documented nested webhook refreshes entitlement (${asBuffer ? 'raw Buffer' : 'object'})`, async () => {
    const result = await exercise({ event, api_version: '1.0' }, asBuffer);
    assert.equal(result.code, 200);
    assert.deepEqual(result.fetchedUsers, ['fixture-user'], 'HTTP 200 must not silently skip entitlement refresh');
  });
}
test('documented nested webhook audit preserves type and user', async () => {
  const result = await exercise({ event, api_version: '1.0' });
  const audit = result.queries.find(q => q.sql.includes('insert into subscription_events'));
  assert.ok(audit);
  assert.equal(audit.params[1], 'fixture-user');
  assert.equal(audit.params[2], 'INITIAL_PURCHASE');
});

test('resuming auto-renew preserves UNCANCELLATION without reporting a RENEWAL', async () => {
  const payload = { api_version: '1.0', event: { ...event, type: 'UNCANCELLATION' } };
  const result = await exercise(payload, true);
  assert.equal(result.code, 200);
  const audit = result.queries.filter(q => q.sql.includes('insert into subscription_events'));
  assert.equal(audit.length, 1);
  assert.equal(audit[0].params[2], 'UNCANCELLATION');
  assert.deepEqual(JSON.parse(audit[0].params[3]), payload);
  assert.deepEqual(result.fetchedUsers, ['fixture-user']);
});
test('renewal keeps unmodified audit envelope and uses verified entitlement', async () => {
  const payload = { api_version: '1.0', event: { ...event, type: 'RENEWAL', is_trial_conversion: true } };
  const result = await exercise(payload, true, { response: { object: 'list', next_page: null,
    items: [{ object: 'customer.active_entitlement', entitlement_id: 'pro', expires_at: null }] } });
  assert.equal(result.code, 200);
  const audit = result.queries.find(q => q.sql.includes('insert into subscription_events'));
  assert.deepEqual(JSON.parse(audit.params[3]), payload);
  assert.equal(audit.params[0], crypto.createHash('sha256').update(JSON.stringify(payload)).digest('hex'));
  assert.equal(audit.params[2], 'RENEWAL');
  assert.equal(writes(result).length, 1);
  assert.equal(writes(result)[0].params[1], 'pro');
});
test('confirmed empty list permits free state', async () => {
  const result = await exercise({ event });
  assert.equal(result.code, 200);
  assert.equal(writes(result)[0].params[1], 'free');
});
for (const [name, options] of Object.entries({
  ...failures, audit: { auditError: true }, lookup: { lookupError: true }, write: { writeError: true }
})) {
  test(name + ' fails the webhook without a successful plan write', async () => {
    const result = await exercise({ event }, true, options);
    assert.equal(result.code, 500);
    assert.equal(writes(result).length, 0);
    if (options.auditError || options.lookupError) assert.deepEqual(result.fetchedUsers, []);
  });
}
test('missing authorization configuration stops before audit', async () => {
  const result = await exercise({ event }, true, { noSecret: true });
  assert.equal(result.code, 401);
  assert.equal(result.queries.length, 0);
});
test('malformed nested notification cannot fall back to outer fields', async () => {
  const result = await exercise({ event: {}, app_user_id: 'outer' });
  assert.equal(result.code, 400);
  assert.equal(result.queries.length, 0);
});
test('supported notification without subscriber must not silently succeed', async () => {
  const result = await exercise({ event: { ...event, app_user_id: null } });
  assert.equal(result.code, 400);
  assert.equal(writes(result).length, 0);
});
test('non-subscription notification without subscriber remains auditable', async () => {
  const result = await exercise({ event: { type: 'TRANSFER', app_id: event.app_id, environment: 'PRODUCTION' } });
  assert.equal(result.code, 200);
  assert.equal(result.queries.length, 1);
  assert.deepEqual(result.fetchedUsers, []);
});
for (const [name, fields, code] of [
  ['another app', { app_id: 'other' }, 200],
  ['sandbox', { environment: 'SANDBOX' }, 200],
  ['another store', { store: 'PLAY_STORE' }, 200],
  ['other store without app', { store: 'STRIPE', app_id: undefined }, 200],
  ['promotional without app', { store: 'PROMOTIONAL', app_id: undefined }, 200],
  ['sandbox without app', { environment: 'SANDBOX', app_id: undefined }, 200],
  ['currency without scope', { type: 'VIRTUAL_CURRENCY_TRANSACTION', store: undefined, environment: undefined }, 200],
  ['currency with scope', { type: 'VIRTUAL_CURRENCY_TRANSACTION' }, 200],
  ['missing app', { app_id: undefined }, 400],
  ['padded target app', { app_id: ' ' + event.app_id }, 400],
  ['missing app with unknown store', { app_id: undefined, store: 'UNRECOGNIZED' }, 400],
  ['non-string store', { store: {} }, 400],
  ['blank store', { store: ' ' }, 400],
  ['padded store', { store: ' APP_STORE' }, 400],
  ['unknown store', { store: 'UNRECOGNIZED' }, 400],
  ['missing store', { store: undefined }, 400],
  ['missing environment', { environment: undefined }, 400],
]) {
  test(name + ' cannot reach audit, lookup or subscription state', async () => {
    for (const payload of [{ ...event, event: { ...event, ...fields } },
                           { ...event, ...fields, event: fields.type ?? event.type }]) {
      const result = await exercise(payload, true);
      assert.equal(result.code, code);
      if (code === 200) assert.deepEqual({ ...result.body }, { ignored: true, received: false });
      assert.deepEqual(result.queries, []);
      assert.deepEqual(result.fetchedUsers, []);
    }
  });
}
test('excluded events still require authentication, type and configured scope', async () => {
  for (const [fields, options, code] of [
    [{ type: 'VIRTUAL_CURRENCY_TRANSACTION' }, { headers: {} }, 401],
    [{ store: 'PLAY_STORE' }, { noSecret: true }, 401],
    [{ app_id: 'other' }, { noApp: true }, 503],
    [{ environment: 'SANDBOX', type: ' ' }, {}, 400],
  ]) {
    const result = await exercise({ event: { ...event, ...fields } }, true, options);
    assert.equal(result.code, code);
    assert.deepEqual(result.queries, []);
    assert.deepEqual(result.fetchedUsers, []);
  }
});
test('no target app configured prevents all persistence', async () => {
  const result = await exercise({ event }, true, { noApp: true });
  assert.equal(result.code, 503);
  assert.deepEqual(result.queries, []);
  assert.deepEqual(result.fetchedUsers, []);
});
test('missing and invalid credentials cannot reach audit', async () => {
  for (const headers of [{}, { authorization: 'Bearer wrong' }, { 'x-revenuecat-webhook-signature': 'wrong' }]) {
    const result = await exercise({ event }, true, { headers });
    assert.equal(result.code, 401);
    assert.deepEqual(result.queries, []);
    assert.deepEqual(result.fetchedUsers, []);
  }
});
test('invalid JSON fails before persistence', async () => {
  const result = await exercise(Buffer.from('{'));
  assert.equal(result.code, 400);
  assert.deepEqual(result.queries, []);
});
test('duplicates retry the failed refresh and keep one audit key and one profile', async () => {
  const body = Buffer.from(JSON.stringify({ event }, null, 2));
  const first = await exercise(body, false, { networkError: true });
  assert.equal(first.code, 500);
  const retry = await exercise(body, false, {
    headers: { 'x-revenuecat-webhook-signature': 'fixture-secret' },
    profile: 'profile', duplicate: true, response: list(active),
  });
  assert.equal(retry.code, 200);
  for (const result of [first, retry]) {
    assert.match(result.queries[0].sql, /on conflict \(event_id\) do nothing/i);
    assert.equal(result.queries[0].params[0], crypto.createHash('sha256').update(body).digest('hex'));
    assert.equal(result.queries[0].params[3], body.toString());
    assert.deepEqual(result.fetchedUsers, ['fixture-user']);
  }
  assert.equal(writes(first).length, 0);
  assert.equal(writes(retry).length, 1);
  assert.match(writes(retry)[0].sql, /on conflict \(user_id\)/i);
  assert.equal(writes(retry)[0].params[0], 'profile');
  assert.equal(writes(retry)[0].params[1], 'pro');
});
test('an out-of-scope notification needs no subscriber details', async () => {
  for (const fields of [{ app_id: 'other' }, { environment: 'SANDBOX' }, { store: 'PLAY_STORE' }]) {
    const result = await exercise({ event: { ...event, ...fields, app_user_id: null } });
    assert.equal(result.code, 200);
    assert.deepEqual(result.queries, []);
    assert.deepEqual(result.fetchedUsers, []);
  }
});
for (const type of ['CANCELLATION', 'BILLING_ISSUE', 'EXPIRATION', 'PRODUCT_CHANGE']) {
  test(type + ' uses current rights even when the event suggests a loss', async () => {
    const result = await exercise({ event: { ...event, type } }, true, {
      profile: 'mapped-profile', response: list(active),
    });
    assert.equal(result.code, 200);
    assert.equal(result.queries[0].params[2], type);
    assert.deepEqual(result.fetchedUsers, ['fixture-user']);
    assert.equal(writes(result).length, 1);
    assert.equal(writes(result)[0].params[0], 'mapped-profile');
    assert.equal(writes(result)[0].params[1], 'pro');
  });
}

for (const sync of [false, true]) {
  test((sync ? 'sync' : 'webhook') + ' stops when refresh ordering is unavailable', async () => {
    for (const failure of [{ orderError: true }, { emptyOrder: true }]) {
      const result = await exercise({ event }, true, { sync, ...failure });
      assert.equal(sync ? result.entitlement : result.code, sync ? 'existing' : 500);
      assert.deepEqual(result.fetchedUsers, []);
      assert.deepEqual(writes(result), []);
    }
  });
}

for (const olderSync of [true, false]) {
  for (const newerSync of [true, false]) {
    for (const newerPlan of ['pro', 'free']) {
      const paths = [olderSync, newerSync].map(sync => sync ? 'sync' : 'webhook').join(' then ');
      test(paths + ' keeps the newer ' + newerPlan + ' when the first request finishes last', async () => {
        let order = 9007199254740992n;
        let saved;
        const query = async (sql, params) => {
          if (sql.includes('pg_current_xact_id')) return { rows: [{ refresh_order: String(++order) }] };
          if (sql.includes('insert into user_subscriptions')) {
            const current = JSON.parse(params[8]).revenuecat_refresh_order;
            if (!saved || !/where .*revenuecat_refresh_order/is.test(sql) || BigInt(current) > BigInt(saved.order)) {
              saved = { profile: params[0], plan: params[1], order: current };
            }
          }
          return { rows: [{ user_id: 'profile' }] };
        };
        let started, release;
        const pending = new Promise(resolve => { started = resolve; });
        const pause = new Promise(resolve => { release = resolve; });
        const older = exercise({ event }, true, {
          query, sync: olderSync, response: newerPlan === 'pro' ? list() : list(active),
          beforeResponse() { started(); return pause; },
        });
        await pending;
        const newer = await exercise({ event }, true, {
          query, sync: newerSync, response: newerPlan === 'pro' ? list(active) : list(),
        });
        release();
        const first = await older;
        assert.deepEqual(newer.fetchedUsers, ['fixture-user']);
        assert.deepEqual(first.fetchedUsers, ['fixture-user']);
        assert.equal(saved.profile, 'profile');
        assert.equal(saved.plan, newerPlan);
        assert.equal(saved.order, '9007199254740994');
      });
    }
  }
}

test('an event retry can have different body bytes but the same event identity', async () => {
  const payload = { event: { ...event, event_timestamp_ms: 1234567890000 } };
  const first = await exercise(payload, true);
  const retry = await exercise(Buffer.from(JSON.stringify(payload, null, 2)));
  assert.notEqual(first.queries[0].params[0], retry.queries[0].params[0]);
  for (const result of [first, retry]) {
    assert.deepEqual(JSON.parse(result.queries[0].params[3]), payload);
  }
});

const past = new Date(Date.now() - 60000);
const future = new Date(Date.now() + 60000);
for (const [name, end, payload, plan, status] of [
  ['expired stored period', past, null, 'free', 'expired'],
  ['expired period with unreadable payload', past, '{', 'free', 'expired'],
  ['expired period with incomplete payload', past, { is_active: true }, 'free', 'expired'],
  ['expired millisecond deadline', null, { is_active: true, expires_at: past.getTime() }, 'free', 'expired'],
  ['expired ISO deadline', null, { is_active: true, expires_date: past.toISOString() }, 'free', 'expired'],
  ['active stored period', future, null, 'pro', 'active'],
  ['permanent entitlement', null, { is_active: true, expires_date: null }, 'pro', 'active'],
  ['active trial', future, { is_active: true, period_type: 'trial' }, 'pro', 'trialing'],
  ['grace period', future, { is_active: false, expires_date: future.toISOString() }, 'pro', 'grace_period'],
]) {
  test('sync outage reads ' + name + ' from storage', async () => {
    const storedRow = {
      entitlement_source: 'revenuecat', status: 'active', current_period_end: end, entitlement_payload: payload,
    };
    const result = await syncPlan({ storedRow, networkError: true });
    assert.equal(result.entitlement.plan, plan);
    assert.equal(result.entitlement.status, status);
    assert.deepEqual(writes(result), []);
  });
}
