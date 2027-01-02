// Integration test against a disposable PostgreSQL database.
// Run: npm ... see docs/superpowers/specs/2027-01-02-practice-events-server-sync.md
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs/promises';

const url = process.env.PRACTICE_TEST_DATABASE_URL;
if (!url) throw new Error('PRACTICE_TEST_DATABASE_URL is required');
const parsed = new URL(url);
if (!['127.0.0.1', 'localhost'].includes(parsed.hostname)) {
  throw new Error('Use a disposable local database');
}
process.env.DATABASE_URL = url;
process.env.PROXY_AUTH_JWT_SECRET = 'local-test-member-secret';
process.env.PROXY_GUEST_JWT_SECRET = 'local-test-guest-secret';

const { default: express } = await import('express');
const { prisma } = await import('../src/lib/prisma.js');
const { default: practice } = await import('../src/routes/mobile/practice.js');

const sql = await fs.readFile(new URL('../prisma/migrations/20270102_practice_events/migration.sql', import.meta.url), 'utf8');
for (const statement of sql.split(';').map(s => s.trim()).filter(Boolean)) {
  await prisma.$executeRawUnsafe(statement);
}

const app = express();
app.use(express.json());
app.use('/api/mobile/practice', practice);
const server = app.listen(0, '127.0.0.1');
await new Promise(resolve => server.once('listening', resolve));
const base = 'http://127.0.0.1:' + server.address().port + '/api/mobile/practice';

function signed(sub, overrides = {}) {
  const enc = v => Buffer.from(JSON.stringify(v)).toString('base64url');
  const body = enc({ alg: 'HS256', typ: 'JWT' }) + '.' + enc({
    sub, iss: 'anicca-proxy', aud: 'anicca-mobile', exp: Math.floor(Date.now() / 1000) + 600, ...overrides
  });
  return body + '.' + crypto.createHmac('sha256', process.env.PROXY_AUTH_JWT_SECRET).update(body).digest('base64url');
}

async function call(method, path, token, body) {
  const headers = { 'content-type': 'application/json' };
  if (token) headers.authorization = 'Bearer ' + token;
  const response = await fetch(base + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  return { status: response.status, body: await response.json() };
}

const member = 'test-' + crypto.randomUUID();
const other = 'test-' + crypto.randomUUID();
const token = signed(member);
const otherToken = signed(other);
const consent = crypto.randomUUID();
let guestId;

function event(overrides = {}) {
  return {
    event_id: crypto.randomUUID(), type: 'meditation', local_day: '2027-01-02',
    started_at: '2027-01-02T07:00:00Z', time_source: 'recorded',
    duration_s: 900, day_duration_s: 900, day_deeds: null, day_aware: null,
    precepts: { harm: null, take: null, body: null, lie: null, cloud: null },
    locale: 'ja_JP', app_version: '1.15.31', build: '1',
    distribution: 'testflight_or_sandbox', is_backfill: true, is_test: false,
    ...overrides
  };
}

try {
  assert.equal((await call('GET', '/', null)).status, 401);
  assert.equal((await call('GET', '/', signed(member, { exp: 1 }))).status, 401);
  assert.equal((await call('GET', '/', token + 'x')).status, 401);

  const first = event();
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 403);
  assert.equal((await call('POST', '/consent', token, {
    consent_id: consent, sync: true, training: false, policy_version: 'practice-sync-v1'
  })).status, 200);
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 200);
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 200);
  assert.equal(await prisma.practiceEvent.count({ where: { userId: member } }), 1);
  assert.equal((await prisma.practiceEvent.findFirst({ where: { userId: member } })).trainingConsent, false);

  const accepted = await call('POST', '/consent', token, {
    consent_id: consent, sync: true, training: true, policy_version: 'practice-sync-v1'
  });
  assert.equal(accepted.status, 200);

  const review = event({
    type: 'precepts', duration_s: null, day_duration_s: 1500, day_deeds: 2,
    precepts: { harm: true, take: true, body: false, lie: true, cloud: null },
    distribution: 'app_store', is_backfill: false, training_allowed: true
  });
  assert.equal((await call('POST', '/events', token, {
    consent_id: consent,
    events: [review, event({ is_test: true, training_allowed: true }), event({ training_allowed: false, type: 'awareness' })]
  })).status, 200);

  // Preserve the review as the latest daily snapshot.
  await prisma.$executeRawUnsafe('DELETE FROM practice_events WHERE user_id = $1 AND event_id NOT IN ($2::uuid, $3::uuid)', member, first.event_id, review.event_id);
  assert.equal((await call('POST', '/events', token, {
    consent_id: consent, events: [event({ is_test: true, training_allowed: true, type: 'awareness',
      day_duration_s: 1500, day_deeds: 2,
      precepts: { harm: true, take: true, body: false, lie: true, cloud: null } })]
  })).status, 200);

  const training = await prisma.$queryRawUnsafe('SELECT event_id FROM practice_training_events WHERE user_id = $1', member);
  assert.deepEqual(training.map(r => r.event_id), [review.event_id]);

  const summary = await call('GET', '/?day=2027-01-02', token);
  assert.equal(summary.status, 200);
  assert.equal(summary.body.row_count, 3);
  assert.equal(summary.body.day.day_duration_s, 1500);
  assert.equal(summary.body.lifetime.meditation_seconds, 1500);
  assert.equal(summary.body.lifetime.good_deeds, 2);
  assert.equal(summary.body.lifetime.awareness, null);

  assert.equal((await call('GET', '/', otherToken)).body.row_count, 0);
  assert.equal((await call('POST', '/events', token, {
    consent_id: consent, events: [event({ user_id: other })]
  })).status, 400);
  assert.equal((await call('POST', '/events', token, {
    consent_id: consent, events: [event({ local_day: '2027-02-30' })]
  })).status, 400);

  const guest = await call('POST', '/guest', null, { device_id: crypto.randomUUID() });
  assert.equal(guest.status, 200);
  guestId = JSON.parse(Buffer.from(guest.body.token.split('.')[1], 'base64url').toString()).sub;
  const guestConsent = crypto.randomUUID();
  assert.equal((await call('POST', '/consent', guest.body.token, {
    consent_id: guestConsent, sync: true, training: false, policy_version: 'practice-sync-v1'
  })).status, 200);
  assert.equal((await call('POST', '/events', guest.body.token, { consent_id: guestConsent, events: [first] })).status, 200);
  assert.equal((await call('GET', '/', guest.body.token)).body.row_count, 1);

  assert.equal((await call('POST', '/consent', token, {
    consent_id: consent, sync: true, training: false, policy_version: 'practice-sync-v1'
  })).status, 200);
  assert.equal((await prisma.$queryRawUnsafe('SELECT count(*)::int AS n FROM practice_training_events WHERE user_id = $1', member))[0].n, 0);

  const removed = await call('DELETE', '/', token, { consent_id: consent });
  assert.equal(removed.status, 200);
  assert.equal(removed.body.deleted, 3);
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 403);
  assert.equal((await call('POST', '/consent', token, {
    consent_id: consent, sync: true, training: false, policy_version: 'practice-sync-v1'
  })).status, 409);
  assert.equal((await call('GET', '/', guest.body.token)).body.row_count, 1);
  console.log('practice sync integration: passed');
} finally {
  const users = [member, other, guestId].filter(Boolean);
  await prisma.practiceEvent.deleteMany({ where: { userId: { in: users } } });
  await prisma.practiceSyncConsent.deleteMany({ where: { userId: { in: users } } });
  await prisma.practiceRevokedConsent.deleteMany({ where: { userId: { in: users } } });
  await prisma.$disconnect();
  await new Promise(resolve => server.close(resolve));
}
