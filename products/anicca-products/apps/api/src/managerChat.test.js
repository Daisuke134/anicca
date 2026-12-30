import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import request from 'supertest';
import { Agent } from 'undici';
import { createMinimalRelay } from './minimalRelay.js';
import { signJwtHs256 } from './utils/jwt.js';

const base = 'https://manager.example.test';
const body = { message: 'test', context: { intervention_channel: 'chat' } };
const service = vi.fn();

beforeEach(() => {
  vi.stubEnv('PROXY_GUEST_JWT_SECRET', 'fixture');
  vi.stubEnv('MANAGER_PRODUCT_URL', base);
  vi.stubEnv('MANAGER_SERVICE_TOKEN', 'service');
  vi.stubGlobal('fetch', service.mockReset());
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function post(path = '/api/manager/chat', exp = Date.now() / 1000 + 30) {
  const token = signJwtHs256({ sub: 'fixture', exp }, 'fixture');
  return request(createMinimalRelay()).post(path).set('Authorization', 'Bearer ' + token).send(body);
}

it('never repeats a POST after the connection closes without a response', async () => {
  service.mockRejectedValue(new Error('connection lost'));
  await post().expect(503, { error: 'Manager unavailable', retryable: false });
  expect(service).toHaveBeenCalledTimes(1);
});

it.each(['/manager/chat', '/api/manager/chat'])('bounds %s and preserves status, body and service authentication', async path => {
  const timeout = vi.spyOn(AbortSignal, 'timeout');
  const result = { degraded: true, reply: 'fallback' };
  service.mockResolvedValue(Response.json(result));
  await post(path).expect(200, result);
  expect(timeout).toHaveBeenCalledWith(11000);
  const [url, options] = service.mock.calls[0];
  expect(url.href).toBe(base + '/manager/chat');
  expect(options.dispatcher).toBeInstanceOf(Agent);
  expect(options).toMatchObject({
    method: 'POST', redirect: 'error', body: JSON.stringify(body),
    headers: { Authorization: 'Bearer service', 'X-Manager-Subject': 'fixture' },
  });
  await options.dispatcher.close();
});

it('preserves authentication, expiry and missing configuration failures', async () => {
  await request(createMinimalRelay()).post('/api/manager/chat').send(body).expect(401);
  await post('/manager/chat', 1).expect(401);
  vi.stubEnv('MANAGER_PRODUCT_URL', '');
  await post().expect(503, { error: 'Manager unavailable', retryable: false });
  expect(service).not.toHaveBeenCalled();
});

it('leaves other endpoints on the original dispatcher', async () => {
  service.mockResolvedValue(Response.json({ detail: 'invalid' }, { status: 422 }));
  await post('/api/manager/twin').expect(422, { detail: 'invalid' });
  expect(service.mock.calls[0][1].dispatcher).toBeUndefined();
});

const host = 'manager.example.test';
const ip = '192.0.2.10'; // documentation address, never dialed
const temporary = Object.assign(new Error('temporary'), { code: 'EAI_AGAIN' });
function resolve(lookup, options = { family: 4 }, name = host) {
  return new Promise((done, reject) => lookup(name, options, (err, address, family) =>
    err ? reject(err) : done([address, family])));
}

it('tries DNS first, replaces old answers and never extends expiry on fallback', async () => {
  const { managerLookup } = await import('./managerChat.js');
  let now = 0;
  const dns = vi.fn((_, options, cb) => cb(temporary))
    .mockImplementationOnce((_, options, cb) => cb(null, ip, 4))
    .mockImplementationOnce((_, options, cb) => cb(null, '192.0.2.11', 4));
  const lookup = managerLookup(host, dns, () => now);
  await expect(resolve(lookup)).resolves.toEqual([ip, 4]);
  await expect(resolve(lookup)).resolves.toEqual(['192.0.2.11', 4]);
  now = 59999;
  await expect(resolve(lookup)).resolves.toEqual(['192.0.2.11', 4]);
  now++;
  await expect(resolve(lookup)).rejects.toBe(temporary);
  expect(dns).toHaveBeenCalledTimes(4);
});

it('never shares records across host, family or callback shape and rejects permanent errors', async () => {
  const { managerLookup } = await import('./managerChat.js');
  const dns = vi.fn((_, options, cb) => cb(temporary));
  const lookup = managerLookup(host, dns);
  await expect(resolve(lookup)).rejects.toBe(temporary);
  dns.mockImplementationOnce((_, options, cb) => cb(null, ip, 4));
  await resolve(lookup);
  await expect(resolve(lookup, { family: 4 }, 'other.example.test')).rejects.toThrow();
  await expect(resolve(lookup, { family: 6 })).rejects.toBe(temporary);
  await expect(resolve(lookup, { family: 4, all: true })).rejects.toBe(temporary);
  const permanent = Object.assign(new Error('missing'), { code: 'ENOTFOUND' });
  dns.mockImplementationOnce((_, options, cb) => cb(permanent));
  await expect(resolve(lookup)).rejects.toBe(permanent);
  await expect(resolve(lookup)).rejects.toBe(temporary);
});

it('bounds DNS delay, supports all-address lookup and ignores a late callback', async () => {
  const { managerLookup } = await import('./managerChat.js');
  vi.useFakeTimers();
  const records = [{ address: ip, family: 4 }, { address: '2001:db8::1', family: 6 }];
  let late;
  const dns = vi.fn((_, options, cb) => { late = cb; })
    .mockImplementationOnce((_, options, cb) => cb(null, records));
  const lookup = managerLookup(host, dns);
  const options = { all: true, family: 0 };
  await resolve(lookup, options);
  const answer = resolve(lookup, options);
  await vi.advanceTimersByTimeAsync(800);
  await expect(answer).resolves.toEqual([records, undefined]);
  late(null, [records[0]]);
  dns.mockImplementationOnce((_, options, cb) => cb(temporary));
  await expect(resolve(lookup, options)).resolves.toEqual([records, undefined]);
});

it('does not install an HTTPS dispatcher for a local HTTP upstream', async () => {
  vi.stubEnv('MANAGER_PRODUCT_URL', 'http://localhost:8000');
  service.mockResolvedValue(Response.json({ detail: 'invalid' }, { status: 422 }));
  await post().expect(422, { detail: 'invalid' });
  expect(service.mock.calls[0][1].dispatcher).toBeUndefined();
});

it('fails closed on a cold DNS timeout or invalid endpoint', async () => {
  vi.stubEnv('MANAGER_PRODUCT_URL', 'mailto:invalid');
  await post().expect(503, { error: 'Manager unavailable', retryable: false });
  expect(service).not.toHaveBeenCalled();
  vi.useFakeTimers();
  const { managerLookup } = await import('./managerChat.js');
  const pending = expect(resolve(managerLookup(host, () => {}))).rejects.toMatchObject({ code: 'ETIMEDOUT' });
  await vi.advanceTimersByTimeAsync(800);
  await pending;
});

it('does not replay a chat after a non-JSON gateway response', async () => {
  service.mockResolvedValue(new Response('bad gateway', { status: 502 }));
  await post().expect(503, { error: 'Manager unavailable', retryable: false });
  expect(service).toHaveBeenCalledTimes(1);
});

it.each([['EAI_AGAIN', true], ['ECONNRESET', false], ['ETIMEDOUT', false]])(
  'advertises a safe retry only for an unambiguous resolver failure (%s)',
  async (code, retryable) => {
    service.mockRejectedValue(new TypeError('fetch failed', { cause: { code } }));
    await post().expect(503, { error: 'Manager unavailable', retryable });
    expect(service).toHaveBeenCalledTimes(1);
  },
);

it('does not invite a retry if response headers have arrived', async () => {
  service.mockResolvedValue({ json: async () => { throw new Error('read failed', { cause: { code: 'EAI_AGAIN' } }); } });
  await post().expect(503, { error: 'Manager unavailable', retryable: false });
});

const claims = {
  sub: '1b95788d-c4f2-4650-9b85-cc099087919f', iss: 'anicca-proxy', aud: 'anicca-mobile',
  exp: Math.floor(Date.now() / 1000) + 900,
};

function member(path, overrides = {}) {
  const token = signJwtHs256({ ...claims, ...overrides }, 'member-fixture');
  return request(createMinimalRelay()).post(path).set('Authorization', 'Bearer ' + token).send(body);
}

it.each(['/api/manager/chat', '/manager/chat'])('accepts an API member on %s only with the chat key', async path => {
  vi.stubEnv('PROXY_AUTH_JWT_SECRET', '');
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', '');
  await member(path).expect(401);
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  service.mockImplementation(async () => Response.json({ reply: 'ok' }));
  await member(path).expect(200, { reply: 'ok' });
  expect(service).toHaveBeenCalledTimes(1);
  expect(service.mock.calls[0][1].headers).toMatchObject({
    'X-Manager-Subject': claims.sub, Authorization: 'Bearer service',
  });
  await post(path).expect(200);
  expect(service.mock.calls[1][1].headers['X-Manager-Subject']).toBe('fixture');
});

it('keeps other routes and invalid member claims out of chat authorization', async () => {
  vi.stubEnv('PROXY_AUTH_JWT_SECRET', '');
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  for (const overrides of [
    { iss: 'other' }, { aud: 'other' }, { exp: 1 }, { exp: undefined },
    { sub: undefined }, { sub: 'guest:fixture' }, { sub: ' ' }, { sub: [claims.sub] },
  ]) await member('/api/manager/chat', overrides).expect(401);
  for (const path of ['location', 'twin', 'decide']) await member('/api/manager/' + path).expect(401);
  expect(service).not.toHaveBeenCalled();
});

it('fails closed on overlapping chat and guest keys', async () => {
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  vi.stubEnv('PROXY_GUEST_JWT_SECRET', 'member-fixture');
  await member('/api/manager/chat').expect(503);
  expect(service).not.toHaveBeenCalled();
});

it('returns a verified member identity only for a matching API key', async () => {
  const { verifyApiMember } = await import('./managerChat.js');
  const req = { headers: { authorization: 'Bearer ' + signJwtHs256(claims, 'member-fixture') } };
  expect(await verifyApiMember(req, 'member-fixture')).toEqual({
    sub: claims.sub, raw: claims, tokenType: 'member',
  });
  expect(await verifyApiMember(req, '')).toBeNull();
  expect(await verifyApiMember(req, 'different-fixture')).toBeNull();
});

it('records only fixed chat response categories after verification on either alias', async () => {
  const log = vi.spyOn(console, 'info').mockImplementation(() => {});
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  service.mockResolvedValueOnce(Response.json({ reply: 'private response' }))
    .mockResolvedValueOnce(Response.json({ degraded: true }))
    .mockRejectedValueOnce(new Error('private failure'));
  await member('/manager/chat').expect(200);
  await post().expect(200);
  await member('/api/manager/chat').expect(503);
  await post('/manager/chat', 1).expect(401);
  await request(createMinimalRelay()).get('/health').expect(200);
  expect(log.mock.calls).toEqual([
    ['{"event":"manager_chat","auth":"member","result":"http_200"}'],
    ['{"event":"manager_chat","auth":"guest","result":"http_200"}'],
    ['{"event":"manager_chat","auth":"member","result":"non_200"}'],
    ['{"event":"manager_chat","auth":"unverified","result":"non_200"}'],
  ]);
});

it('never counts an interrupted response as HTTP 200', async () => {
  const log = vi.spyOn(console, 'info').mockImplementation(() => {});
  const { createManagerChat } = await import('./managerChat.js');
  const { EventEmitter } = await import('node:events');
  const token = signJwtHs256({ sub: 'fixture', exp: Date.now() / 1000 + 30 }, 'fixture');
  const req = { method: 'POST', path: '/chat', headers: { authorization: 'Bearer ' + token }, body };
  const res = Object.assign(new EventEmitter(), { statusCode: 200, writableFinished: false,
    status() { return this; }, json() { this.emit('close'); } });
  service.mockResolvedValueOnce(Response.json({ reply: 'private response' }));
  await createManagerChat()(req, res);
  res.emit('close');
  expect(log.mock.calls).toEqual([['{"event":"manager_chat","auth":"guest","result":"aborted"}']]);
});

it.each(['/api/manager', '/manager'])('never replays a record after a lost response at %s', async prefix => {
  vi.stubEnv('ANICCA_RECORD_MEMBER_JWT_SECRET', 'member-fixture');
  const auth = 'Bearer ' + signJwtHs256(claims, 'member-fixture');
  service.mockRejectedValue(new Error('connection lost'));
  await request(createMinimalRelay()).post(prefix + '/decision-records')
    .set('Authorization', auth).set('X-Anicca-Record-Scope', 'account-v2')
    .send({ record_id: 'a'.repeat(64), record: {
      schema_version: 'v2', event: 'consent_revoked', case_id: 'account-withdrawal', observed_at: 1765300400,
    } }).expect(503, { error: 'Manager unavailable' });
  expect(service).toHaveBeenCalledTimes(1);
});

it.each(['/api/manager', '/manager'])('allows only owner-scoped revocation with the withdrawal-only reference at %s', async prefix => {
  vi.stubEnv('ANICCA_RECORD_MEMBER_JWT_SECRET', '');
  vi.stubEnv('ANICCA_WITHDRAWAL_MEMBER_JWT_SECRET', 'withdraw-fixture');
  const path = prefix + '/decision-records';
  const marker = 'X-Anicca-Record-Scope';
  const scope = 'account-v2';
  const submit = (record, overrides = {}) => request(createMinimalRelay()).post(path)
    .set('Authorization', 'Bearer ' + signJwtHs256({ ...claims, ...overrides }, 'withdraw-fixture'))
    .send({ record_id: 'a'.repeat(64), record });
  const withdrawal = {
    schema_version: 'v2', event: 'consent_revoked', case_id: 'account-withdrawal', observed_at: 1765300400,
  };
  const perCase = { ...withdrawal, case_id: 'chat-abc', delivery_id: 'chat-abc' };
  await submit(withdrawal).expect(401);
  await submit(withdrawal).set(marker, [scope, scope]).expect(401);
  await submit(withdrawal, { exp: 1 }).set(marker, scope).expect(401);
  for (const other of [
    { schema_version: 'v2', surface: 'chat' }, { ...perCase, event: 'shown' },
    { ...perCase, delivery_id: 'other' }, { ...withdrawal, surface: 'chat' },
    { ...withdrawal, schema_version: 'voice-report-v1' },
  ]) await submit(other).set(marker, scope).expect(401);
  expect(service).not.toHaveBeenCalled();
  service.mockImplementation(async () => Response.json({ accepted: true }));
  await submit(withdrawal).set(marker, scope).expect(200);
  await submit(perCase).set(marker, scope).expect(200);
  expect(service).toHaveBeenCalledTimes(2);
  expect(service.mock.calls[0][1].headers['X-Manager-Subject']).toBe(claims.sub);
  vi.stubEnv('ANICCA_RECORD_MEMBER_JWT_SECRET', 'other-fixture');
  await submit(withdrawal).set(marker, scope).expect(401);
});

it.each(['/api/manager', '/manager'])('scopes member records and withdrawals at %s', async prefix => {
  vi.stubEnv('PROXY_AUTH_JWT_SECRET', '');
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  vi.stubEnv('ANICCA_RECORD_MEMBER_JWT_SECRET', '');
  const path = prefix + '/decision-records';
  const marker = 'X-Anicca-Record-Scope';
  const scope = 'account-v2';
  await member(path).set(marker, scope).expect(401);
  vi.stubEnv('ANICCA_RECORD_MEMBER_JWT_SECRET', 'member-fixture');
  await member(path, { aud: 'other' }).set(marker, scope).expect(401);
  await member(path, { exp: 1 }).set(marker, scope).expect(401);
  await request(createMinimalRelay()).post(path).set(marker, scope).send(body).expect(401);
  await member(prefix + '/location').expect(401);
  await member(prefix + '/twin').expect(401);
  const auth = 'Bearer ' + signJwtHs256(claims, 'member-fixture');
  await request(createMinimalRelay()).get(path + '/summary').set('Authorization', auth).expect(401);
  service.mockImplementation(async () => Response.json({ accepted: true }));
  const withdrawal = { record_id: '5'.repeat(64), record: {
    schema_version: 'v2', event: 'consent_revoked', case_id: 'case-fixture',
    delivery_id: 'case-fixture', observed_at: 1765300400,
  } };
  const submit = (token, data) => request(createMinimalRelay()).post(path).set('Authorization', token).send(data);
  const decision = { record_id: '4'.repeat(64), record: { schema_version: 'v2', surface: 'chat' } };
  await submit(auth, decision).expect(401);
  await submit(auth, withdrawal).expect(401);
  await submit(auth, withdrawal).set(marker, 'device-v1').expect(401);
  await submit(auth, withdrawal).set(marker, [scope, scope]).expect(401);
  for (const schema_version of [undefined, 'v1', 'unknown']) {
    const legacy = { ...decision, record: { schema_version, surface: 'chat' } };
    await submit(auth, legacy).expect(401);
    await submit(auth, legacy).set(marker, scope).expect(401);
  }
  expect(service).not.toHaveBeenCalled();
  await submit(auth, withdrawal).set(marker, scope).expect(200);
  await submit(auth, decision).set(marker, scope).expect(200);
  const [url, options] = service.mock.calls[0];
  expect(url.pathname).toBe('/manager/decision-records');
  expect(options.headers).toMatchObject({ 'X-Manager-Subject': claims.sub, Authorization: 'Bearer service' });
  expect(JSON.parse(options.body)).toEqual(withdrawal);
  expect(service.mock.calls[1][1].headers['X-Manager-Subject']).toBe(claims.sub);
  const guest = 'Bearer ' + signJwtHs256({ sub: 'guest:device', exp: claims.exp }, 'fixture');
  await submit(guest, withdrawal).expect(200);
  expect(service.mock.calls[2][1].headers['X-Manager-Subject']).toBe('guest:device');
  expect(JSON.parse(service.mock.calls[2][1].body)).toEqual(withdrawal);
  service.mockResolvedValueOnce(Response.json({ detail: 'invalid decision record' }, { status: 422 }));
  await submit(guest, body).set(marker, scope).expect(422, { detail: 'invalid decision record' });
  expect(service.mock.calls[3][1].headers['X-Manager-Subject']).toBe('guest:device');
  const report = { ...decision, record: { schema_version: 'voice-report-v1' } };
  await submit(auth, report).set(marker, scope).expect(200);
  await submit(guest, { ...decision, record: { schema_version: 'v1' } }).expect(200);
  expect(service.mock.calls[4][1].headers['X-Manager-Subject']).toBe(claims.sub);
  expect(service.mock.calls[5][1].headers['X-Manager-Subject']).toBe('guest:device');
  vi.stubEnv('ANICCA_RECORD_MEMBER_JWT_SECRET', 'fixture');
  await member(path).set(marker, scope).expect(503);
  expect(service).toHaveBeenCalledTimes(6);
});

it.each(['/api/manager/elder-plan', '/manager/elder-plan'])('plays a plan with the same guest or scoped member identity on %s', async path => {
  const id = '41535a86-b528-4dff-8189-90477ac8a2a7';
  const url = path + '/' + id + '/voice';
  const get = token => request(createMinimalRelay()).get(url).set('Authorization', 'Bearer ' + token);
  const account = signJwtHs256(claims, 'member-fixture');
  const guest = signJwtHs256({ sub: 'fixture', exp: Date.now() / 1000 + 30 }, 'fixture');
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  vi.stubEnv('PROXY_AUTH_JWT_SECRET', '');
  service.mockImplementation(async () => new Response(null, { status: 202 }));
  await get(guest).expect(202);
  await request(createMinimalRelay()).head(url).set('Authorization', 'Bearer ' + guest).expect(404);
  await get(account).expect(202);
  expect(service.mock.calls.map(([target, options]) => [target.pathname, options.headers['X-Manager-Subject']])).toEqual([
    ['/manager/elder-plan/' + id + '/voice', 'fixture'], ['/manager/elder-plan/' + id + '/voice', claims.sub]]);
  await get(signJwtHs256({ ...claims, iss: 'other' }, 'member-fixture')).expect(401);
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', '');
  vi.stubEnv('PROXY_AUTH_JWT_SECRET', 'member-fixture');
  await get(account).expect(401);
  expect(service).toHaveBeenCalledTimes(2);
});

it.each(['/api/manager/elder-plan', '/manager/elder-plan'])('forwards guests and verified members on %s', async path => {
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  const plan = { teaching: 'raft' };
  service.mockImplementation(async () => Response.json(plan));
  await post(path).expect(200, plan);
  await member(path).expect(200, plan);
  expect(service.mock.calls.map(([url, options]) => [url.href, options.headers['X-Manager-Subject']])).toEqual([
    [base + '/manager/elder-plan', 'fixture'], [base + '/manager/elder-plan', claims.sub]]);
  await member(path, { iss: 'other' }).expect(401);
  await request(createMinimalRelay()).get(path).expect(404);
  expect(service).toHaveBeenCalledTimes(2);
});

const daily = {
  delivery_id: '41535a86-b528-4dff-8189-90477ac8a2a7',
  context: { source: 'daily_home', language: 'ja', time_band: 'morning', desired_state: 'unknown' },
};

function decision(path, payload = daily, overrides = {}, key = 'member-fixture') {
  const token = signJwtHs256({ ...claims, ...overrides }, key);
  return request(createMinimalRelay()).post(path).set('Authorization', 'Bearer ' + token).send(payload);
}

it.each(['/api/manager/decisions', '/manager/decisions'])('forwards the verified daily home subject on %s', async path => {
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  service.mockImplementation(async () => Response.json({ send: false }));
  await decision(path).expect(200, { send: false });
  await decision(path, daily, { sub: 'guest:device' }, 'fixture').expect(200);
  expect(service).toHaveBeenCalledTimes(2);
  for (const [i, subject] of [claims.sub, 'guest:device'].entries()) {
    const [url, options] = service.mock.calls[i];
    expect(url.href).toBe(base + '/manager/decisions');
    expect(options).toMatchObject({
      method: 'POST', body: JSON.stringify(daily),
      headers: { Authorization: 'Bearer service', 'X-Manager-Subject': subject },
    });
  }
});

it('accepts supported daily home values and keeps the legacy guest decision path', async () => {
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  service.mockImplementation(async () => Response.json({ send: false }));
  const path = '/api/manager/decisions';
  for (const [i, language] of ['ja', 'en', 'es', 'fr', 'de', 'pt-BR'].entries()) {
    const time_band = ['morning', 'day', 'evening', 'night'][i % 4];
    const desired_state = ['calm', 'confidence', 'focus', 'self_love', 'letting_go', 'unknown'][i];
    await decision(path, { ...daily, context: { source: 'daily_home', language, time_band, desired_state } }).expect(200);
  }
  const legacy = { ...daily, context: { ...daily.context, source: 'notification' } };
  await decision(path, legacy, { sub: 'guest:device' }, 'fixture').expect(200);
  expect(service.mock.calls.at(-1)[1].body).toBe(JSON.stringify(legacy));
});

it('limits member decisions to exact daily home requests', async () => {
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  const path = '/api/manager/decisions';
  for (const other of [path + '?extra=1', '/manager/decisions?x', '/API/manager/decisions']) {
    await decision(other).expect(403);
  }
  for (const other of ['decide', 'observations', 'outcomes', 'decision-records', 'twin']) {
    await decision('/api/manager/' + other).expect(401);
  }
  await decision(path + '/').expect(404);
  await request(createMinimalRelay()).get(path).expect(404);
  for (const invalid of [
    { ...daily, delivery_id: daily.delivery_id.replace('4dff', '1dff') },
    { ...daily, delivery_id: 'invalid' }, { ...daily, subject: 'other' }, { context: daily.context },
    ...[{ synthetic_user: {} }, { source: 'notification' }, { time_band: 'noon' },
      { language: 'pt' }, { desired_state: 'other' }].map(extra => ({ ...daily, context: { ...daily.context, ...extra } })),
  ]) await decision(path, invalid).expect(403);
  expect(service).not.toHaveBeenCalled();
});

it('never substitutes guest access for invalid member decisions', async () => {
  const path = '/api/manager/decisions';
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', '');
  await decision(path).expect(401);
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'member-fixture');
  await request(createMinimalRelay()).post(path).send(daily).expect(401);
  for (const bad of [{ exp: 1 }, { sub: 'guest:device' }, { iss: 'other' }, { aud: 'other' }]) {
    await decision(path, daily, bad).expect(401);
  }
  vi.stubEnv('ANICCA_CHAT_MEMBER_JWT_SECRET', 'fixture');
  await decision(path).expect(503);
  expect(service).not.toHaveBeenCalled();
});
