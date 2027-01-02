import express from 'express';
import crypto from 'crypto';
import { z } from 'zod';
import { prisma } from '../../lib/prisma.js';

const router = express.Router();
const uuid = z.string().uuid();
const consentId = uuid.toLowerCase();
const maxRevision = 2147483647;
const revision = z.number().int().min(0).max(maxRevision).optional();

function verify(token, secret) {
  if (!secret || typeof token !== 'string') return null;
  const parts = token.split('.');
  if (parts.length !== 3) return null;
  try {
    const expected = crypto.createHmac('sha256', secret).update(parts[0] + '.' + parts[1]).digest();
    const actual = Buffer.from(parts[2], 'base64url');
    if (actual.length !== expected.length || !crypto.timingSafeEqual(actual, expected)) return null;
    const header = JSON.parse(Buffer.from(parts[0], 'base64url').toString());
    const payload = JSON.parse(Buffer.from(parts[1], 'base64url').toString());
    if (header.alg !== 'HS256' || typeof payload.exp !== 'number' || payload.exp <= Date.now() / 1000) return null;
    return payload;
  } catch {
    return null;
  }
}

function authenticate(req, res, next) {
  const header = req.get('authorization') || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : '';
  const member = verify(token, process.env.PROXY_AUTH_JWT_SECRET);
  if (member && member.iss === 'anicca-proxy' && member.aud === 'anicca-mobile' &&
      typeof member.sub === 'string' && member.sub.length > 0 && member.sub.length <= 128 &&
      !member.sub.startsWith('guest:')) {
    req.practiceUser = member.sub;
    return next();
  }
  const guest = verify(token, process.env.PROXY_GUEST_JWT_SECRET);
  if (guest && guest.aud === 'anicca-practice-guest' && typeof guest.sub === 'string' &&
      /^guest:[a-f0-9]{32}$/.test(guest.sub)) {
    req.practiceUser = guest.sub;
    return next();
  }
  return res.status(401).json({ error: 'unauthorized' });
}

class PracticeError extends Error {
  constructor(status, code) { super(code); this.status = status; this.code = code; }
}

function handle(fn) {
  return async (req, res) => {
    try {
      await fn(req, res);
    } catch (error) {
      if (error instanceof PracticeError) return res.status(error.status).json({ error: error.code });
      console.error('Practice sync failed:', error?.code || error?.name || 'unknown');
      return res.status(503).json({ error: 'practice_sync_unavailable' });
    }
  };
}

function parse(schema, value) {
  const result = schema.safeParse(value);
  if (!result.success) throw new PracticeError(400, 'invalid_practice_payload');
  return result.data;
}

async function locked(userId, fn) {
  return prisma.$transaction(async (tx) => {
    await tx.$executeRawUnsafe('SELECT pg_advisory_xact_lock(hashtextextended($1, 0))', 'practice:' + userId);
    return fn(tx);
  }, { timeout: 20000 });
}

function validDay(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const d = new Date(value + 'T00:00:00Z');
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === value;
}

const count = z.number().int().min(0).max(86400).nullable();
const flag = z.boolean().nullable();
const eventSchema = z.object({
  event_id: uuid,
  type: z.enum(['meditation', 'precepts', 'good_deed', 'awareness', 'nightly_review', 'day_cleared']),
  local_day: z.string().refine(validDay),
  started_at: z.string().datetime({ offset: true }),
  time_source: z.enum(['recorded', 'local_day']),
  duration_s: count,
  day_duration_s: count,
  day_deeds: count,
  day_aware: count,
  precepts: z.object({ harm: flag, take: flag, body: flag, lie: flag, cloud: flag }).strict(),
  locale: z.string().min(1).max(64),
  app_version: z.string().min(1).max(32),
  build: z.string().min(1).max(32),
  distribution: z.enum(['testflight_or_sandbox', 'app_store', 'simulator', 'unknown']),
  is_backfill: z.boolean(),
  is_test: z.boolean().default(false),
  training_allowed: z.boolean().default(false)
}).strict();

router.use((req, res, next) => {
  res.set('Cache-Control', 'no-store');
  next();
});

// Practice-only guest authentication. Guest IDs are random installation IDs.
router.post('/guest', handle(async (req, res) => {
  const input = parse(z.object({ device_id: z.string().min(8).max(128) }).strict(), req.body);
  const secret = process.env.PROXY_GUEST_JWT_SECRET;
  if (!secret) throw new PracticeError(503, 'guest_auth_not_configured');
  const sub = 'guest:' + crypto.createHash('sha256').update(input.device_id).digest('hex').slice(0, 32);
  const now = Math.floor(Date.now() / 1000);
  const enc = (v) => Buffer.from(JSON.stringify(v)).toString('base64url');
  const body = enc({ alg: 'HS256', typ: 'JWT' }) + '.' +
    enc({ sub, aud: 'anicca-practice-guest', iat: now, exp: now + 86400 });
  const sig = crypto.createHmac('sha256', secret).update(body).digest('base64url');
  res.json({ token: body + '.' + sig });
}));

router.use(authenticate);

router.post('/consent', handle(async (req, res) => {
  const input = parse(z.object({
    consent_id: consentId,
    sync: z.literal(true),
    training: z.boolean().default(false),
    training_revision: revision,
    policy_version: z.literal('practice-sync-v1')
  }).strict(), req.body);
  const userId = req.practiceUser;
  const result = await locked(userId, async (tx) => {
    const current = await tx.practiceSyncConsent.findUnique({ where: { userId } });
    if (current && current.consentId === input.consent_id && !current.syncEnabled) {
      throw new PracticeError(409, 'consent_revoked');
    }
    const revoked = await tx.practiceRevokedConsent.findUnique({
      where: { userId_consentId: { userId, consentId: input.consent_id } }
    });
    if (revoked) throw new PracticeError(409, 'consent_revoked');
    const same = current?.consentId === input.consent_id;
    const previous = same ? current.trainingRevision : 0;
    const enabled = same && current.trainingEnabled;
    const requested = input.training_revision;
    if (requested !== undefined && (requested < previous ||
        (requested === previous && input.training && !enabled))) {
      return { error: 'stale_training_consent', training_revision: previous };
    }
    // Legacy clients may withdraw, but cannot authorize a new training epoch.
    const training = input.training && (requested !== undefined || enabled);
    let next = requested ?? previous;
    if (!training && enabled && next === previous) next = Math.min(maxRevision, previous + 1);
    if (same && training === enabled && next === previous) {
      return { sync: true, training, training_revision: next };
    }
    // Account deletion disables the current ID without recording its tombstone.
    if (current && !same) {
      await tx.practiceRevokedConsent.createMany({
        data: [{ userId, consentId: current.consentId }], skipDuplicates: true
      });
    }
    const data = {
      consentId: input.consent_id,
      syncEnabled: true,
      trainingEnabled: training,
      trainingRevision: next,
      policyVersion: input.policy_version,
      updatedAt: new Date()
    };
    await tx.practiceSyncConsent.upsert({ where: { userId }, create: { userId, ...data }, update: data });
    // An intervening OFF may never have reached the server.
    if (!training || !same || next > previous) {
      await tx.practiceEvent.updateMany({ where: { userId, trainingConsent: true }, data: { trainingConsent: false } });
    }
    return { sync: true, training, training_revision: next };
  });
  res.status(result.error ? 409 : 200).json(result);
}));

router.post('/events', handle(async (req, res) => {
  const input = parse(z.object({
    consent_id: consentId,
    training_revision: revision,
    events: z.array(eventSchema).min(1).max(100)
  }).strict(), req.body);
  const userId = req.practiceUser;
  await locked(userId, async (tx) => {
    const consent = await tx.practiceSyncConsent.findUnique({ where: { userId } });
    if (!consent || !consent.syncEnabled || consent.consentId !== input.consent_id) {
      throw new PracticeError(403, 'practice_consent_required');
    }
    const mayTrain = consent.trainingEnabled && consent.trainingRevision > 0 &&
      input.training_revision === consent.trainingRevision;
    const data = input.events.map((e) => ({
      eventId: e.event_id,
      userId,
      type: e.type,
      localDay: e.local_day,
      startedAt: new Date(e.started_at),
      timeSource: e.time_source,
      durationS: e.duration_s,
      dayDurationS: e.day_duration_s,
      dayDeeds: e.day_deeds,
      dayAware: e.day_aware,
      preceptHarm: e.precepts.harm,
      preceptTake: e.precepts.take,
      preceptBody: e.precepts.body,
      preceptLie: e.precepts.lie,
      preceptCloud: e.precepts.cloud,
      locale: e.locale,
      appVersion: e.app_version,
      build: e.build,
      distribution: e.distribution,
      isBackfill: e.is_backfill,
      isTest: e.is_test,
      trainingConsent: mayTrain && !e.is_test && e.training_allowed
    }));
    // Insert sequentially to preserve the order of daily snapshots.
    for (const row of data) {
      await tx.practiceEvent.createMany({ data: [row], skipDuplicates: true });
    }
  });
  res.json({ accepted: input.events.map((e) => e.event_id) });
}));

router.get('/', handle(async (req, res) => {
  const userId = req.practiceUser;
  const day = req.query.day;
  if (day !== undefined && (typeof day !== 'string' || !validDay(day))) {
    throw new PracticeError(400, 'invalid_day');
  }
  const rows = await prisma.$queryRawUnsafe(
    'SELECT DISTINCT ON (local_day) local_day, day_duration_s, day_deeds, day_aware, ' +
    'precept_harm, precept_take, precept_body, precept_lie, precept_cloud ' +
    'FROM practice_events WHERE user_id = $1 ORDER BY local_day, seq DESC', userId);
  const total = await prisma.practiceEvent.count({ where: { userId } });
  const sum = (key) => {
    const values = rows.map((r) => r[key]).filter((v) => v !== null);
    return values.length ? values.reduce((a, b) => a + b, 0) : null;
  };
  res.json({
    row_count: total,
    day: day ? (rows.find((r) => r.local_day === day) || null) : null,
    days_recorded: rows.length,
    lifetime: {
      meditation_seconds: sum('day_duration_s'),
      good_deeds: sum('day_deeds'),
      awareness: sum('day_aware'),
      precept_review_days: rows.filter((r) =>
        [r.precept_harm, r.precept_take, r.precept_body, r.precept_lie, r.precept_cloud].some((v) => v !== null)).length
    }
  });
}));

router.delete('/', handle(async (req, res) => {
  const input = parse(z.object({ consent_id: consentId }).strict(), req.body);
  const userId = req.practiceUser;
  const deleted = await locked(userId, async (tx) => {
    const current = await tx.practiceSyncConsent.findUnique({ where: { userId } });
    await tx.practiceRevokedConsent.createMany({
      data: [{ userId, consentId: input.consent_id }], skipDuplicates: true
    });
    if (current && current.consentId !== input.consent_id) return 0;
    const removed = await tx.practiceEvent.deleteMany({ where: { userId } });
    const data = {
      consentId: input.consent_id, syncEnabled: false, trainingEnabled: false,
      policyVersion: 'practice-sync-v1', updatedAt: new Date()
    };
    await tx.practiceSyncConsent.upsert({ where: { userId }, create: { userId, ...data }, update: data });
    return removed.count;
  });
  res.json({ deleted });
}));

export default router;
