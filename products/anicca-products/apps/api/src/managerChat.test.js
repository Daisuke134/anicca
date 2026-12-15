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
