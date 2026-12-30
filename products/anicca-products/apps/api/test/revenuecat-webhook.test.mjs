// Execute the unchanged route and handler. Only external I/O is substituted.
// Fixture shape: https://www.revenuecat.com/docs/integrations/webhooks/sample-events
import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs/promises';
const dir = new URL('../src/', import.meta.url);
async function syncPlan(options = {}) {
  const queries = [], fetchedUsers = [];
  const context = vm.createContext({ Buffer, console, fetch: async url => {
    fetchedUsers.push(decodeURIComponent(url.split('/').at(-2)));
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
    REVENUECAT_ENTITLEMENT_ID: 'pro', ...options.env,
  } };
  const config = new vm.SourceTextModule(await fs.readFile(new URL('config/environment.js', dir), 'utf8'), { context });
  const db = synthetic({ query: async (sql, params) => {
    queries.push({ sql, params }); return { rows: [] }; } });
  const api = new vm.SourceTextModule(await fs.readFile(new URL('services/revenuecat/api.js', dir), 'utf8'), { context });
  await api.link(specifier => {
    if (specifier.endsWith('/logger.js')) return logger;
    if (specifier.endsWith('/environment.js')) return config;
    throw new Error('Unmocked API dependency');
  });
  const store = synthetic({ fetchSubscriptionRow() {}, normalizePlanForResponse: x => x, getEntitlementState: async () => "existing", ENTITLEMENT_SOURCE: { REVENUECAT: 'revenuecat' } });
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
