import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { prismaMock as db } from '../../test/setup.js';
import { ApnsError } from '../../services/apns/apnsClient.js';
import { getEntitlementState } from '../../services/subscriptionStore.js';
import { isSlotDue, effectiveDeliveryDayLocal, ymdFromDateOnly, selectFreeDailySlots, runProblemNudgeApnsSender } from '../problemNudgeApnsSenderJob.js';

vi.mock('../../services/apns/apnsClient.js', () => ({ default: {}, ApnsError: class extends Error {} }));
vi.mock('../../services/subscriptionStore.js', () => ({ getEntitlementState: vi.fn(async () => ({ plan: 'free' })) }));
vi.mock('../../modules/affirmations/affirmationsLoader.js', () => ({ appName: () => 'test' }));
vi.mock('../../modules/problem_nudges/catalogLoader.js', () => ({ normalizeCatalogLang: () => 'en' }));
vi.mock('../../agents/dayCycling.js', () => ({ getVariantIndex: vi.fn() }));

describe('problemNudgeApnsSenderJob helpers', () => {
  it('isSlotDue matches only the scheduled minute', () => {
    const nowUtc = new Date('2026-02-13T07:35:00.000Z');
    expect(isSlotDue({ nowUtc, timezone: 'UTC', scheduledTime: '07:35' })).toBe(true);
    expect(isSlotDue({ nowUtc, timezone: 'UTC', scheduledTime: '07:30' })).toBe(false);
    expect(isSlotDue({ nowUtc, timezone: 'UTC', scheduledTime: '07:00' })).toBe(false);
    expect(isSlotDue({ nowUtc, timezone: 'UTC', scheduledTime: '07:36' })).toBe(false);
  });

  it('isSlotDue never backfills yesterday after midnight', () => {
    const nowUtc = new Date('2026-02-13T00:05:00.000Z');
    expect(isSlotDue({ nowUtc, timezone: 'UTC', scheduledTime: '23:45' })).toBe(false);
  });

  it('effectiveDeliveryDayLocal uses previous local date for staying_up_late 00:00/01:00', () => {
    const nowUtc = new Date('2026-02-13T08:05:00.000Z'); // 00:05 in America/Los_Angeles (PST)
    const tz = 'America/Los_Angeles';
    const a = effectiveDeliveryDayLocal({ nowUtc, timezone: tz, problemType: 'staying_up_late', scheduledTime: '00:00' });
    const b = effectiveDeliveryDayLocal({ nowUtc, timezone: tz, problemType: 'staying_up_late', scheduledTime: '22:00' });
    expect(a).not.toBe(b);
  });

  it('ymdFromDateOnly does not shift date-only values for non-UTC timezones', () => {
    // Regression test: previously we ran DATE through toLocalDateString(Date, timezone),
    // which shifted (e.g. America/Los_Angeles) and broke dayIndex.
    expect(ymdFromDateOnly(new Date('2026-02-13T00:00:00.000Z'))).toBe('2026-02-13');
  });

  it('selectFreeDailySlots picks 3 stable slots closest to 09:00/14:00/20:00', () => {
    const out = selectFreeDailySlots(['obsessive', 'rumination', 'staying_up_late']);
    expect(out).toHaveLength(3);
    expect(out).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ problemType: 'obsessive', scheduledTime: '09:00' }),
        expect.objectContaining({ problemType: 'rumination', scheduledTime: '14:00' }),
        expect.objectContaining({ problemType: 'staying_up_late', scheduledTime: '20:00' }),
      ])
    );
  });
});

const start = new Date('2026-01-01T09:00:00Z');
let profile, settings, tokens, parent, sends, decide, observe, sendAlert;
let profileSequence = 0;
const run = () => runProblemNudgeApnsSender(start, { apnsClient: { sendAlert } });

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] }).setSystemTime(start);
  vi.stubEnv('PUSH_ENV', 'dev').stubEnv('APNS_ENDPOINT', 'development')
    .stubEnv('MANAGER_PRODUCT_URL', 'https://manager.invalid').stubEnv('MANAGER_SENDER_TOKEN', 'fake');
  profile = { metadata: { consent_scope: ['push'] } };
  settings = { notificationsEnabled: true, timezone: 'UTC', language: 'en' };
  const profileId = 'test-' + ++profileSequence;
  tokens = ['a', 'b'].map(id => ({ id, profileId, token: id, deviceId: id, env: 'dev', disabledAt: null, updatedAt: new Date(+start - 2000) }));
  parent = null;
  sends = new Map();
  db.pushToken.findMany.mockImplementation(async () => tokens.map(t => ({ ...t })));
  db.pushToken.findFirst.mockImplementation(async ({ where }) =>
    tokens.find(t => Object.entries(where).every(([k, v]) => k === 'updatedAt' ? t[k] >= v.gte && t[k] < v.lt : t[k] === v)));
  db.profile.findUnique.mockImplementation(async () => profile);
  db.userSetting.findUnique.mockImplementation(async () => settings);
  db.$transaction.mockImplementation(fn => fn(db));
  db.nudgeOutcome.findMany.mockResolvedValue([]);
  db.nudgeDelivery.count.mockResolvedValue(0);
  db.nudgeDelivery.findFirst.mockImplementation(async () => parent);
  db.nudgeDelivery.create.mockImplementation(async ({ data }) => (parent = { ...data }));
  db.nudgeDelivery.updateMany.mockImplementation(async ({ where, data }) => {
    if (parent.status !== where.status) return { count: 0 };
    Object.assign(parent, data);
    return { count: 1 };
  });
  db.nudgeDelivery.update.mockImplementation(async ({ data }) => Object.assign(parent, data));
  db.nudgeDeliverySend.findUnique.mockImplementation(async ({ where }) =>
    sends.get(where.deliveryId_pushTokenId.pushTokenId));
  db.nudgeDeliverySend.create.mockImplementation(async ({ data }) => {
    const row = { ...data, id: data.pushTokenId };
    sends.set(row.id, row);
    return row;
  });
  db.nudgeDeliverySend.updateMany.mockImplementation(async ({ where, data }) => {
    const row = sends.get(where.id);
    if (row.status !== (where.status || 'queued')) return { count: 0 };
    Object.assign(row, data);
    return { count: 1 };
  });
  db.nudgeDeliverySend.update.mockImplementation(async ({ where, data }) => Object.assign(sends.get(where.id), data));
  sendAlert = vi.fn(async () => ({ apnsId: 'test' }));
  observe = vi.fn(async () => ({ ok: true }));
  decide = vi.fn(async delivery_id => ({ ok: true, json: async () => ({ decisions: [{
    delivery_id, backend: 'manager-v1', policy_version: 'manager-generated-v1',
    assigned_probability: 1, send: true, chosen: { text: 'test' },
  }] }) }));
  vi.stubGlobal('fetch', async (url, args) => url.endsWith('/push-decisions')
    ? decide(JSON.parse(args.body).decisions[0].delivery_id) : observe());
});

afterEach(() => { vi.unstubAllGlobals(); vi.unstubAllEnvs(); vi.useRealTimers(); vi.restoreAllMocks(); });

it('makes one decision, sends once per eligible token and reports acceptance once', async () => {
  await run();
  await run();
  expect(decide).toHaveBeenCalledTimes(1);
  expect(sendAlert.mock.calls.map(([args]) => args.deviceToken)).toEqual(['a', 'b']);
  expect(observe).toHaveBeenCalledTimes(1);
  expect([...sends.values()].map(r => r.status)).toEqual(['sent', 'sent']);
});

it.each(['timeout', '401', 'suppressed'])('does not ask again on a second device after %s', async kind => {
  const original = decide.getMockImplementation();
  decide.mockImplementation(async id => {
    if (kind === 'timeout') throw Error('timeout');
    if (kind === '401') return { ok: false, status: 401 };
    const result = await (await original(id)).json();
    result.decisions[0].send = false;
    return { ok: true, json: async () => result };
  });
  await run();
  await run();
  expect(decide).toHaveBeenCalledTimes(1);
  expect(sendAlert).not.toHaveBeenCalled();
  expect(parent).toBeNull();
});

it.each(['expired', 'deleted', 'withdrawn', 'disabled', 'token', 'rotated', 'timezone'])('stops after %s during the decision', async kind => {
  const original = decide.getMockImplementation();
  decide.mockImplementation(async id => {
    if (kind === 'expired') vi.setSystemTime(+start + 60000);
    if (kind === 'deleted') profile = null;
    if (kind === 'withdrawn') profile.metadata.consent_scope = [];
    if (kind === 'disabled') settings.notificationsEnabled = false;
    if (kind === 'token') tokens.forEach(t => { t.disabledAt = start; });
    if (kind === 'rotated') tokens.forEach(t => { t.token += 'new'; });
    if (kind === 'timezone') settings.timezone = 'Asia/Tokyo';
    return original(id);
  });
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(observe).not.toHaveBeenCalled();
  expect(parent).toBeNull();
});

it.each([undefined, ['push']])('rejects a temporary scope expansion at inference from %j', async initial => {
  profile.metadata = initial ? { consent_scope: initial } : {};
  const expanded = initial ? ['push', 'other'] : ['push'];
  db.profile.findUnique.mockResolvedValueOnce(profile).mockResolvedValueOnce(profile)
    .mockResolvedValueOnce({ metadata: { consent_scope: expanded } });
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(decide).not.toHaveBeenCalled();
});

it.each(['new settings', 'disabled'])('invalidates all devices after transient %s before claim', async kind => {
  const initial = kind === 'new settings' ? null : settings;
  settings = initial;
  db.userSetting.findUnique.mockResolvedValueOnce(initial).mockResolvedValueOnce(initial)
    .mockResolvedValueOnce({ notificationsEnabled: kind === 'new settings', timezone: 'UTC', language: 'en' });
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(parent).toBeNull();
});

it('keeps the original recording scope without adding push', async () => {
  profile.metadata.consent_scope = ['intervention_log'];
  await run();
  expect(sendAlert).toHaveBeenCalledTimes(2);
  expect(parent.consentScope).toEqual(['intervention_log']);
});

it('rejects malformed consent instead of treating it as legacy', async () => {
  profile.metadata.consent_scope = null;
  await run();
  expect(decide).not.toHaveBeenCalled();
  expect(sendAlert).not.toHaveBeenCalled();
});

it('preserves unchanged legacy registration without adding scopes', async () => {
  profile.metadata = {};
  settings = null;
  await run();
  expect(sendAlert).toHaveBeenCalledTimes(2);
  expect(parent.consentScope).toEqual([]);
});

it('revalidates after the atomic claim and leaves no unattempted send in flight', async () => {
  const claim = db.nudgeDelivery.updateMany.getMockImplementation();
  db.nudgeDelivery.updateMany.mockImplementation(async args => {
    const result = await claim(args);
    vi.setSystemTime(+start + 60000);
    return result;
  });
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(parent.status).not.toBe('sending');
  expect([...sends.values()].some(row => row.status === 'sending')).toBe(false);
});

it('keeps the free cap', async () => {
  db.nudgeDelivery.count.mockResolvedValue(3);
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(parent).toBeNull();
});

it('a competing replica cannot take a device from the winning parent claim', async () => {
  db.nudgeDelivery.updateMany.mockResolvedValue({ count: 0 });
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(db.nudgeDeliverySend.updateMany).not.toHaveBeenCalled();
});

it('does not reuse a disabled token while the other device remains eligible', async () => {
  const original = decide.getMockImplementation();
  decide.mockImplementation(async id => {
    tokens[0].disabledAt = start;
    return original(id);
  });
  await run();
  expect(decide).toHaveBeenCalledTimes(1);
  expect(sendAlert.mock.calls.map(([args]) => args.deviceToken)).toEqual(['b']);
});

it('uses at most 15 seconds, shortened to time remaining in the same minute', async () => {
  const timeout = vi.spyOn(AbortSignal, 'timeout');
  vi.setSystemTime(+start + 59000);
  await run();
  expect(timeout.mock.calls[0]).toEqual([1000]);
});

it('keeps the transport ceiling and suppresses attempts after the minute passes', async () => {
  const timeout = vi.spyOn(AbortSignal, 'timeout');
  await run();
  expect(timeout.mock.calls[0]).toEqual([15000]);
  vi.setSystemTime(+start + 60000);
  await run();
  expect(decide).toHaveBeenCalledTimes(1);
  expect(sendAlert).toHaveBeenCalledTimes(2);
});

it('never queries Manager for a deleted profile, even with a stale token', async () => {
  profile = null;
  await run();
  expect(decide).not.toHaveBeenCalled();
  expect(sendAlert).not.toHaveBeenCalled();
});

it('starts the receipt before the second device and waits for it only at the end', async () => {
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  const order = [];
  sendAlert.mockImplementation(async ({ deviceToken }) => {
    order.push(deviceToken);
    if (deviceToken === 'b') release();
    return {};
  });
  observe.mockImplementation(async () => {
    order.push('report');
    await pending;
    order.push('done');
    return { ok: true };
  });
  await run();
  expect(order).toEqual(['a', 'report', 'b', 'done']);
});

it('rejects a late response even if the transport has not surfaced its abort yet', async () => {
  const original = decide.getMockImplementation();
  decide.mockImplementation(id => { vi.setSystemTime(+start + 15001); return original(id); });
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(decide).toHaveBeenCalledTimes(1);
});

it.each(['replacement', 'same'])('does not disable a %s token registration after an old rejection', async kind => {
  tokens = tokens.slice(0, 1);
  const update = async ({ where, data }) => {
    const row = tokens.find(t => Object.entries(where).every(([k, v]) => k === 'updatedAt' ? t[k] >= v.gte && t[k] < v.lt : t[k] === v));
    if (row) Object.assign(row, data);
    return { count: row ? 1 : 0 };
  };
  db.pushToken.update.mockImplementation(update);
  db.pushToken.updateMany.mockImplementation(update);
  sendAlert.mockImplementation(async () => {
    if (kind === 'replacement') tokens[0].token = 'replacement';
    tokens[0].updatedAt = start;
    throw Object.assign(new ApnsError(), { status: 410, reason: 'Unregistered' });
  });
  await run();
  expect(sendAlert).toHaveBeenCalledTimes(1);
  expect(tokens[0].disabledAt).toBeNull();
  expect(observe).not.toHaveBeenCalled();
});

it('stops on configuration errors without repeating an uncertain send', async () => {
  sendAlert.mockRejectedValueOnce(Object.assign(new ApnsError(), { status: 403, reason: 'BadTopic' }));
  await run();
  await run();
  expect(sendAlert).toHaveBeenCalledTimes(1);
  expect(sends.get('a').status).toBe('failed');
  expect(observe).not.toHaveBeenCalled();
});

it('falls back to free limits when the entitlement lookup fails', async () => {
  getEntitlementState.mockRejectedValueOnce(Error('unavailable'));
  await run();
  expect(db.nudgeDelivery.count).toHaveBeenCalled();
  expect(db.nudgeDelivery.create).toHaveBeenCalledTimes(1);
  expect(sendAlert).toHaveBeenCalledTimes(2);
});

it('uses one daily occurrence for both devices, never backfills, and starts a fresh local day', async () => {
  let created = 0;
  for (const time of ['00:05', '09:00', '14:00', '20:00', '21:30', '23:45']) {
    const current = new Date('2026-01-01T' + time + ':00Z');
    vi.setSystemTime(current);
    parent = null;
    sends.clear();
    db.nudgeDelivery.count.mockResolvedValue(created);
    await runProblemNudgeApnsSender(current, { apnsClient: { sendAlert } });
    if (parent) {
      expect(parent.scheduledTime).toBe(time);
      expect(parent.deliveryDayLocal.toISOString().slice(0, 10)).toBe('2026-01-01');
      created++;
    }
  }
  expect(created).toBe(3);
  expect(sendAlert).toHaveBeenCalledTimes(6);
  const tomorrow = new Date('2026-01-02T09:00:00Z');
  vi.setSystemTime(tomorrow);
  db.nudgeDelivery.count.mockResolvedValue(0);
  await runProblemNudgeApnsSender(tomorrow, { apnsClient: { sendAlert } });
  expect(parent.deliveryDayLocal.toISOString().slice(0, 10)).toBe('2026-01-02');
});

it('preserves paid slots without using the free allowance', async () => {
  getEntitlementState.mockResolvedValueOnce({ plan: 'pro' });
  const current = new Date('2026-01-01T12:30:00Z');
  vi.setSystemTime(current);
  await runProblemNudgeApnsSender(current, { apnsClient: { sendAlert } });
  expect(db.nudgeDelivery.count).not.toHaveBeenCalled();
  expect(sendAlert).toHaveBeenCalledTimes(2);
});

it.each(['scope', 'language', 'zone', 'body', 'decision'])('checks the persisted %s before reusing a concurrent assignment', async kind => {
  const create = db.nudgeDelivery.create.getMockImplementation();
  db.nudgeDelivery.create.mockImplementation(async args => {
    const row = await create(args);
    if (kind === 'scope') parent.consentScope = ['push', 'revoked'];
    if (kind === 'zone') parent.timezone = 'Asia/Tokyo';
    if (kind === 'language') parent.lang = 'ja';
    if (kind === 'body') parent.messageBody = 'different';
    if (kind === 'decision') parent.messageDetail = JSON.stringify({ ...JSON.parse(parent.messageDetail), send: false });
    return row;
  });
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(observe).not.toHaveBeenCalled();
});

it('refuses a queued snapshot after a partial withdrawal on the first device', async () => {
  profile.metadata.consent_scope = ['push', 'withdrawn'];
  const claim = db.nudgeDelivery.updateMany.getMockImplementation();
  db.nudgeDelivery.updateMany.mockImplementation(async args => {
    const result = await claim(args);
    profile.metadata.consent_scope = ['push'];
    return result;
  });
  await run();
  await run();
  expect(sendAlert).not.toHaveBeenCalled();
  expect(observe).not.toHaveBeenCalled();
});

it.each(['parent', 'child'])('does not convert acceptance to a failure on a %s write error', async side => {
  tokens = tokens.slice(0, 1);
  (side === 'parent' ? db.nudgeDelivery : db.nudgeDeliverySend).update.mockRejectedValueOnce(Error('storage'));
  const out = await run();
  await run();
  expect(out).toMatchObject({ sent: 1, failed: 0 });
  expect(sendAlert).toHaveBeenCalledTimes(1);
  expect(observe).toHaveBeenCalledTimes(1);
  expect(sends.get('a').status).toBe(side === 'parent' ? 'sent' : 'sending');
  expect(db.pushToken.updateMany).not.toHaveBeenCalled();
});

it('bounds in-flight reports and collects them without retrying failures', async () => {
  tokens = ['a', 'b', 'c', 'd'].map(id => ({ ...tokens[0], id, token: id, profileId: 'owner-' + id }));
  db.nudgeDelivery.findFirst.mockImplementation(async ({ where }) =>
    parent?.profileId === where.profileId ? parent : null);
  let active = 0, peak = 0;
  observe.mockImplementation(async () => {
    peak = Math.max(peak, ++active);
    await new Promise(resolve => setImmediate(resolve));
    active--;
    throw Error('observation unavailable');
  });
  const out = await run();
  expect(out).toMatchObject({ sent: 4, failed: 0 });
  expect(peak).toBe(2);
  expect(active).toBe(0);
  expect(observe).toHaveBeenCalledTimes(4);
  expect(sendAlert).toHaveBeenCalledTimes(4);
});

it.each(['APNS_ACCEPTANCE_UNKNOWN', 'ECONNRESET'])('fences an ambiguous transport outcome (%s)', async code => {
  tokens = tokens.slice(0, 1);
  sendAlert.mockRejectedValueOnce(Object.assign(Error('disconnected'), { code }));
  const out = await run();
  await run();
  expect(out).toMatchObject({ sent: 0, failed: 0 });
  expect(parent.status).toBe('sending');
  expect(sends.get('a').status).toBe('sending');
  expect(sendAlert).toHaveBeenCalledTimes(1);
  expect(db.pushToken.updateMany).not.toHaveBeenCalled();
  expect(observe).not.toHaveBeenCalled();
});
