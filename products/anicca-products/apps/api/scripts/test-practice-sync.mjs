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

const scope = await fs.readFile(new URL('../prisma/migrations/20270102_practice_training_scope/migration.sql', import.meta.url), 'utf8');
await prisma.$executeRawUnsafe(scope);
// Simulate an enabled ID on a database created before revisions existed.
const legacy = 'test-' + crypto.randomUUID();
const legacyId = crypto.randomUUID();
await prisma.$executeRawUnsafe(
  "INSERT INTO practice_sync_consents(user_id, consent_id, sync_enabled, training_enabled, policy_version) VALUES ($1,$2::uuid,true,true,'practice-sync-v1')",
  legacy, legacyId);
const revision = await fs.readFile(new URL('../prisma/migrations/20270102_practice_training_version/migration.sql', import.meta.url), 'utf8');
await prisma.$executeRawUnsafe(revision);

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

  for (const rev of [undefined, 0]) {
    assert.equal((await call('POST', '/events', signed(legacy), {
      consent_id: legacyId, training_revision: rev, events: [event({ training_allowed: true })]
    })).status, 200);
  }
  assert.equal(await prisma.practiceEvent.count({ where: { userId: legacy } }), 2);
  assert.equal(await prisma.practiceEvent.count({ where: { userId: legacy, trainingConsent: true } }), 0);
  const grant = (training, training_revision, consent_id = consent) => call('POST', '/consent', token, {
    consent_id, sync: true, training, training_revision, policy_version: 'practice-sync-v1'
  });
  const stale = training_revision => ({
    status: 409, body: { error: 'stale_training_consent', training_revision }
  });
  const active = (training, training_revision) => ({
    status: 200, body: { sync: true, training, training_revision }
  });
  const first = event();
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 403);
  assert.equal((await call('POST', '/consent', token, {
    consent_id: consent, sync: true, training: false, policy_version: 'practice-sync-v1'
  })).status, 200);
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 200);
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 200);
  assert.equal(await prisma.practiceEvent.count({ where: { userId: member } }), 1);
  assert.equal((await prisma.practiceEvent.findFirst({ where: { userId: member } })).trainingConsent, false);

  // A delayed pre-revision ON request cannot undo a withdrawal.
  await grant(true);
  await grant(false);
  assert.equal((await grant(true)).body.training, false);
  assert.deepEqual(await grant(true, 0), stale(0));
  for (const bad of [-1, 0.5, '1', null, 2147483648]) {
    assert.equal((await grant(true, bad)).status, 400);
  }
  const accepted = await call('POST', '/consent', token, {
    consent_id: consent, sync: true, training: true, training_revision: 1, policy_version: 'practice-sync-v1'
  });
  assert.equal(accepted.status, 200);

  const review = event({
    type: 'precepts', duration_s: null, day_duration_s: 1500, day_deeds: 2,
    precepts: { harm: true, take: true, body: false, lie: true, cloud: null },
    distribution: 'app_store', is_backfill: false, training_allowed: true
  });
  assert.equal((await call('POST', '/events', token, {
    consent_id: consent, training_revision: 1,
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

  // Re-enabling training must not revive pre-withdrawal rows.
  assert.deepEqual(await grant(false), active(false, 2));
  assert.deepEqual(await grant(true), active(false, 2));
  assert.deepEqual(await grant(true, 1), stale(2));
  assert.deepEqual(await grant(true, 2), stale(2));
  assert.deepEqual(await grant(true, 3), active(true, 3));
  assert.deepEqual(await grant(true, 3), active(true, 3));
  assert.deepEqual(await grant(false, 2), stale(3));
  const eligible = () => prisma.$queryRawUnsafe(
    'SELECT event_id FROM practice_training_events WHERE user_id = $1 ORDER BY seq', member);
  assert.deepEqual(await eligible(), []);
  const peerConsent = crypto.randomUUID();
  assert.equal((await call('POST', '/consent', otherToken, {
    consent_id: peerConsent, sync: true, training: true, training_revision: 1, policy_version: 'practice-sync-v1'
  })).status, 200);
  const prior = event({ training_allowed: true });
  const otherDay = event({ local_day: '2027-01-01', training_allowed: true });
  const clear = event({ type: 'day_cleared', day_duration_s: null, duration_s: null,
    started_at: '2027-01-02T10:00:00Z', is_backfill: false, training_allowed: true });
  const later = event({ started_at: '2027-01-02T11:00:00Z', is_backfill: false, training_allowed: true });
  assert.equal((await call('POST', '/events', otherToken, {
    consent_id: peerConsent, training_revision: 1, events: [prior]
  })).status, 200);
  const send = (events, training_revision = 3) =>
    call('POST', '/events', token, { consent_id: consent, training_revision, events });
  for (const rev of [0, 1, 4, undefined]) {
    const old = event({ training_allowed: true });
    const saved = await call('POST', '/events', token, {
      consent_id: consent, training_revision: rev, events: [old]
    });
    assert.deepEqual(saved, { status: 200, body: { accepted: [old.event_id] } });
    await send([old]);
    assert.deepEqual(await eligible(), []);
  }
  assert.equal((await send([prior, otherDay, clear])).status, 200);
  assert.deepEqual(await eligible(), [{ event_id: otherDay.event_id }]);
  // Distinct IDs first received after the clear. None proves a fresh practice.
  const delayed = event({ started_at: '2027-01-02T09:00:00Z', is_backfill: false, training_allowed: true });
  assert.equal((await send([delayed])).status, 200);
  assert.deepEqual(await eligible(), [{ event_id: otherDay.event_id }]);
  assert.equal((await send([
    event({ ...delayed, event_id: crypto.randomUUID(), started_at: '2027-01-02T19:00:00+09:00' }),
    event({ started_at: later.started_at, training_allowed: true, is_backfill: true }),
    event({ started_at: later.started_at, training_allowed: true, is_backfill: false, time_source: 'local_day' })
  ])).status, 200);
  assert.deepEqual(await eligible(), [{ event_id: otherDay.event_id }]);
  assert.equal((await send([later, clear, prior])).status, 200);
  assert.deepEqual(await eligible(), [{ event_id: otherDay.event_id }, { event_id: later.event_id }]);

  assert.deepEqual(await prisma.$queryRawUnsafe(
    'SELECT event_id FROM practice_training_events WHERE user_id = $1', other), [{ event_id: prior.event_id }]);
  const undatedClear = event({ ...clear, event_id: crypto.randomUUID(), time_source: 'local_day' });
  assert.equal((await send([undatedClear, { ...later, event_id: crypto.randomUUID() }])).status, 200);
  assert.deepEqual(await eligible(), [{ event_id: otherDay.event_id }]);
  assert.deepEqual(await grant(true, 3), active(true, 3));
  assert.deepEqual(await eligible(), [{ event_id: otherDay.event_id }]);
  assert.deepEqual(await grant(true, 5), active(true, 5));
  assert.deepEqual(await eligible(), []);
  assert.deepEqual(await grant(false, 5), active(false, 6));
  assert.deepEqual(await grant(false, 5), stale(6));
  assert.deepEqual(await grant(true, 5), stale(6));
  const removed = await call('DELETE', '/', token, { consent_id: consent });
  assert.equal(removed.status, 200);
  assert.equal(removed.body.deleted, 17);
  assert.equal((await call('POST', '/events', token, { consent_id: consent, events: [first] })).status, 403);
  assert.equal((await call('POST', '/consent', token, {
    consent_id: consent, sync: true, training: false, policy_version: 'practice-sync-v1'
  })).status, 409);
  assert.equal((await call('GET', '/', guest.body.token)).body.row_count, 1);
  const fresh = crypto.randomUUID();
  assert.deepEqual(await grant(true, 0, fresh), stale(0));
  assert.deepEqual(await grant(undefined, 0, fresh), active(false, 0));
  assert.deepEqual(await grant(true, 1, fresh), active(true, 1));
  assert.deepEqual(await grant(true, 7), { status: 409, body: { error: 'consent_revoked' } });
  // PostgreSQL stores UUIDs canonically. A casing change must not create a new grant.
  assert.deepEqual(await grant(false, 2, fresh), active(false, 2));
  assert.deepEqual(await grant(true, 1, fresh.toUpperCase()), stale(2));
  assert.deepEqual(await grant(true, 3, fresh), active(true, 3));
  const kept = event({ training_allowed: true });
  assert.equal((await call('POST', '/events', token, {
    consent_id: fresh, training_revision: 3, events: [kept]
  })).status, 200);
  assert.deepEqual(await eligible(), [{ event_id: kept.event_id }]);
  assert.deepEqual(await grant(true, 1, crypto.randomUUID()), active(true, 1));
  assert.deepEqual(await eligible(), []);
  assert.equal((await call('GET', '/', token)).body.row_count, 1);
  assert.deepEqual(await grant(true, 4, fresh), { status: 409, body: { error: 'consent_revoked' } });
  // Mirror account.js inside its owner lock without touching auth or billing.
  const deletedId = crypto.randomUUID();
  assert.deepEqual(await grant(true, 1, deletedId), active(true, 1));
  const oldBatch = { consent_id: deletedId, training_revision: 1, events: [kept] };
  let concurrent;
  await prisma.$transaction(async tx => {
    await tx.$executeRawUnsafe('SELECT pg_advisory_xact_lock(hashtextextended($1, 0))', 'practice:' + member);
    await tx.practiceEvent.deleteMany({ where: { userId: member } });
    await tx.practiceSyncConsent.update({
      where: { userId: member }, data: { syncEnabled: false, trainingEnabled: false }
    });
    concurrent = call('POST', '/events', token, oldBatch);
  });
  assert.equal((await concurrent).status, 403);
  const revoked = { status: 409, body: { error: 'consent_revoked' } };
  assert.deepEqual(await grant(true, 1, deletedId), revoked);
  assert.equal((await call('DELETE', '/', token, { consent_id: crypto.randomUUID() })).body.deleted, 0);
  assert.deepEqual(await grant(true, 1, deletedId), revoked);
  assert.deepEqual(await grant(false, 0, crypto.randomUUID()), active(false, 0));
  assert.deepEqual(await grant(true, 1, deletedId), revoked);
  assert.equal((await call('POST', '/events', token, oldBatch)).status, 403);
  assert.deepEqual(await eligible(), []);
  console.log('practice sync integration: passed');
} finally {
  const users = [member, other, guestId, legacy].filter(Boolean);
  await prisma.practiceEvent.deleteMany({ where: { userId: { in: users } } });
  await prisma.practiceSyncConsent.deleteMany({ where: { userId: { in: users } } });
  await prisma.practiceRevokedConsent.deleteMany({ where: { userId: { in: users } } });
  await prisma.$disconnect();
  await new Promise(resolve => server.close(resolve));
}
