import { spawn } from 'node:child_process';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import request from 'supertest';
import { once } from 'node:events';
import { randomUUID } from 'node:crypto';
import { createMinimalRelay } from './minimalRelay.js';
import { signJwtHs256 } from './utils/jwt.js';

const origin = 'https://manager.example.test';
const member = randomUUID();
const upstream = vi.fn();

beforeEach(() => {
  vi.stubEnv('MANAGER_PRODUCT_URL', origin);
  vi.stubEnv('MANAGER_SERVICE_TOKEN', 'service');
  vi.stubEnv('MANAGER_LIVE_RELAY_TOKEN', 'live');
  vi.stubEnv('PROXY_AUTH_JWT_SECRET', '');
  vi.stubEnv('PROXY_GUEST_JWT_SECRET', 'guest');
  vi.stubEnv('ANICCA_VOICE_MEMBER_JWT_SECRET', 'member');
  vi.stubEnv('ANICCA_VOICE_MEMBER_SUBJECT', member);
  vi.stubEnv('MANAGER_LIVE_CONSENT', '1');
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '');
  vi.stubGlobal('fetch', upstream.mockReset().mockImplementation(async () => Response.json({ ok: true })));
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

function call(method, op, { prefix = '/api', secret = 'member', claims = {} } = {}) {
  const token = signJwtHs256({
    sub: member, iss: 'anicca-proxy', aud: 'anicca-mobile', exp: Math.floor(Date.now()/1000) + 60, ...claims,
  }, secret);
  return request(createMinimalRelay())[method](prefix + '/manager/voice/live/' + op)
    .set('Authorization', 'Bearer ' + token).set('X-Manager-Subject', 'untrusted');
}

it.each(['', '/api'])('reads consent with a verified subject at %s', async prefix => {
  await call('get', 'consent', { prefix }).expect(200, { ok: true, call_available: false })
    .expect('Cache-Control', 'private, no-store');
  const [url, options] = upstream.mock.calls[0];
  expect(String(url)).toBe(origin + '/manager/voice/live/consent');
  expect(options).toMatchObject({
    method: 'GET', redirect: 'error', headers: {
      Authorization: 'Bearer live', 'X-Manager-Subject': member,
    },
  });
  expect(options.body).toBeUndefined();
});

it.each([
  ['1', '1', '1', member, true],
  [undefined, '1', '1', member, false],
  ['0', '1', '1', member, false],
  ['true', '1', '1', member, false],
  ['1', '0', '1', member, false],
  ['1', '1', '0', member, false],
  ['1', '1', '1', randomUUID(), false],
  ['1', '1', '1', undefined, false],
])('reports consent GET availability from both start gates (case %#)', async (header, start, consent, subject, expected) => {
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', start);
  vi.stubEnv('MANAGER_LIVE_CONSENT', consent);
  vi.stubEnv('ANICCA_VOICE_MEMBER_SUBJECT', subject);
  const headers = header === undefined ? {} : { 'X-Anicca-Voice-Start-Enabled': header };
  const state = { granted: false, revision: 'current' };
  upstream.mockResolvedValueOnce(Response.json({ ...state, call_available: !expected }, { headers }));
  await call('get', 'consent').expect('Cache-Control', 'private, no-store')
    .expect(200, { ...state, call_available: expected });
  expect(upstream).toHaveBeenCalledTimes(1);
});

it('preserves consent errors and withdrawal responses without adding availability', async () => {
  const rejection = { error: 'denied' };
  const withdrawal = { granted: false };
  upstream.mockResolvedValueOnce(Response.json(rejection, { status: 403 }))
    .mockResolvedValueOnce(Response.json(withdrawal));
  await call('get', 'consent').expect(403, rejection);
  await call('put', 'consent').send(withdrawal).expect(200, withdrawal);
  await call('post', 'stop').send({}).expect(200);
  expect(upstream.mock.calls.map(([, opts]) => opts.headers.Authorization)).toEqual([
    'Bearer live', 'Bearer service', 'Bearer service',
  ]);
});

it('keeps guests and unverified users out and does not extend access to location', async () => {
  await request(createMinimalRelay()).get('/manager/voice/live/consent').expect(401);
  await call('get', 'consent', { secret: 'guest' }).expect(401);
  await call('get', 'consent', { claims: { exp: 1 } }).expect(401);
  await call('get', 'consent', { claims: { aud: 'other' } }).expect(401);
  const token = signJwtHs256({ sub: member, exp: Date.now() }, 'member');
  await request(createMinimalRelay()).get('/manager/location').set('Authorization', 'Bearer ' + token).expect(401);
  vi.stubEnv('ANICCA_VOICE_MEMBER_JWT_SECRET', 'guest');
  await call('get', 'consent', { secret: 'guest' }).expect(503);
  expect(upstream).not.toHaveBeenCalled();
});

it('rejects starts by default while preserving withdrawal and stop', async () => {
  await call('post', 'session').send({}).expect(503);
  vi.stubEnv('MANAGER_LIVE_CONSENT', '0');
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  await call('post', 'session').send({}).expect(503);
  await call('put', 'consent').send({ granted: true }).expect(503);
  await call('get', 'consent').expect(200);
  expect(upstream).toHaveBeenCalledTimes(1);
  upstream.mockClear();
  const withdrawal = { granted: false, version: 'live-audio-v1', expected_revision: 'old' };
  await call('put', 'consent').send(withdrawal).expect(200);
  await call('post', 'stop').send({ session_id: 'test' }).expect(200);
  expect(upstream.mock.calls.map(([url, opts]) => [String(url), opts.method, JSON.parse(opts.body)])).toEqual([
    [origin + '/manager/voice/live/consent', 'PUT', withdrawal],
    [origin + '/manager/voice/live/stop', 'POST', { session_id: 'test' }],
  ]);
});

it.each(['', '/api'])('limits grants and starts to one verified member at %s', async prefix => {
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  const other = { prefix, claims: { sub: randomUUID() } };
  await call('put', 'consent', { prefix }).send({ granted: 'true' }).expect(422);
  await call('put', 'consent', other).send({ granted: true }).expect(503);
  await call('post', 'session', other).send({}).expect(503);
  expect(upstream).not.toHaveBeenCalled();

  await call('get', 'consent', other).expect(200);
  await call('put', 'consent', other).send({ granted: false }).expect(200);
  await call('post', 'stop', other).send({}).expect(200);
  await call('put', 'consent', { prefix }).send({ granted: true }).expect(200);
  await call('post', 'session', { prefix }).send({}).expect(200);
  expect(upstream.mock.calls.map(([, opts]) => opts.headers.Authorization)).toEqual([
    'Bearer service', 'Bearer service', 'Bearer service', 'Bearer live', 'Bearer live',
  ]);
});

it.each([undefined, '', '   ', 'service', 'service '])('preserves reads and safety controls without a distinct live token (case %#)', async token => {
  vi.stubEnv('MANAGER_LIVE_RELAY_TOKEN', token);
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  await call('put', 'consent').send({ granted: true }).expect(503);
  await call('post', 'session').send({}).expect(503);
  expect(upstream).not.toHaveBeenCalled();
  upstream.mockResolvedValueOnce(Response.json({ revision: 'current' }, {
    headers: { 'X-Anicca-Voice-Start-Enabled': '1' },
  }));
  await call('get', 'consent').expect(200, { revision: 'current', call_available: false });
  await call('put', 'consent').send({ granted: false }).expect(200);
  await call('post', 'stop').send({}).expect(200);
  expect(upstream.mock.calls.map(([, opts]) => opts.headers.Authorization)).toEqual([
    'Bearer service', 'Bearer service', 'Bearer service',
  ]);
});

it.each([undefined, '', '   ', member + ' '])('requires an exact configured subject (case %#)', async value => {
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  vi.stubEnv('ANICCA_VOICE_MEMBER_SUBJECT', value);
  await call('put', 'consent').send({ granted: true }).expect(503);
  await call('post', 'session').send({}).expect(503);
  expect(upstream).not.toHaveBeenCalled();
});

it('passes on Manager admission decisions without retrying writes', async () => {
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  upstream.mockResolvedValueOnce(Response.json({ error: 'budget' }, { status: 429 }))
    .mockResolvedValueOnce(Response.json({ code: 'voice_stop_pending' }, { status: 409 }))
    .mockRejectedValueOnce(new Error('ambiguous'));
  await call('post', 'session').send({}).expect(429, { error: 'budget' });
  await call('post', 'session').send({}).expect(409, { code: 'voice_stop_pending' });
  await call('post', 'session').send({}).expect(503);
  expect(upstream).toHaveBeenCalledTimes(3);
});

it('applies the 70000-byte limit only to session setup', async () => {
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  const body = { offer_sdp: 'x'.repeat(70000 - JSON.stringify({ offer_sdp: '' }).length) };
  upstream.mockResolvedValueOnce(Response.json({ session_id: 'test' }, { status: 201 }));
  await call('post', 'session').send(body).expect(201, { session_id: 'test' });
  await call('post', 'session').send({ offer_sdp: body.offer_sdp + 'x' }).expect(413);
  await call('post', 'stop').send(body).expect(413);
  await call('post', 'consent').send({}).expect(404);
  expect(upstream).toHaveBeenCalledTimes(1);
});

it('allows provider creation and stop control to finish only on the session route', async () => {
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  const deadlines = vi.spyOn(AbortSignal, 'timeout');
  try {
    await call('post', 'session').send({}).expect(200);
    await call('get', 'consent').expect(200);
    await call('put', 'consent').send({ granted: false }).expect(200);
    await call('post', 'stop').send({}).expect(200);
    expect(deadlines.mock.calls.map(([ms]) => ms)).toEqual([15_000, 12_000, 12_000, 12_000]);
    expect(upstream).toHaveBeenCalledTimes(4);
  } finally {
    deadlines.mockRestore();
  }
});

it('cancels setup when the client leaves and never starts a replacement call', async () => {
  vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
  let pending;
  const aborted = new Promise(resolve => {
    upstream.mockImplementationOnce((_url, { signal }) => new Promise((_accept, reject) => {
      signal.addEventListener('abort', () => { resolve(); reject(signal.reason); }, { once: true });
      pending.abort();
    }));
  });
  pending = call('post', 'session').send({ offer_sdp: 'test' });
  pending.end(() => {});
  try {
    await aborted;
    expect(upstream).toHaveBeenCalledTimes(1);
  } finally {
    pending.app.close();
  }
});

it('does not discard a completed withdrawal request during asynchronous authentication', async () => {
  const { voiceRouter } = await import('./routes/manager.js');
  const { default: express } = await import('express');
  let pending;
  const app = express().use(voiceRouter(async req => {
    const closed = once(req.res, 'close');
    pending.abort();
    await closed;
    return { sub: member };
  }));
  pending = request(app).put('/consent').send({ granted: false });
  pending.end(() => {});
  try {
    await vi.waitFor(() => expect(upstream).toHaveBeenCalledTimes(1), { timeout: 500 });
  } finally {
    pending.app.close();
  }
});

it.each(['reading the answer', 'writing the reply'])(
  'requests one owner-bound stop when the caller leaves while %s',
  async phase => {
    vi.stubEnv('ANICCA_VOICE_START_ENABLED', '1');
    const { voiceRouter } = await import('./routes/manager.js');
    const { default: express } = await import('express');
    let downstream;
    const app = express().use(voiceRouter(async req => {
      downstream = req.res;
      if (phase === 'writing the reply') downstream.json = () => downstream.destroy();
      return { sub: member };
    }));
    const pending = request(app).post('/session').send({ session_id: 'untrusted' });
    upstream.mockImplementationOnce(async (_url, { signal }) => ({
      status: 201,
      async json() {
        if (phase === 'reading the answer') {
          const closed = once(downstream, 'close');
          pending.abort();
          await closed;
          signal.throwIfAborted();
        }
        return { session_id: 'created-id', answer_sdp: 'not forwarded to stop' };
      },
    }));
    pending.end(() => {});
    try {
      await vi.waitFor(() => expect(upstream).toHaveBeenCalledTimes(2), { timeout: 1000 });
      const [[, start], [url, stop]] = upstream.mock.calls;
      expect(String(url)).toBe(origin + '/manager/voice/live/stop');
      expect(stop).toMatchObject({
        method: 'POST', redirect: 'error',
        headers: { Authorization: 'Bearer service', 'X-Manager-Subject': member },
      });
      expect(JSON.parse(stop.body)).toEqual({ session_id: 'created-id' });
      expect(stop.signal).not.toBe(start.signal);
      expect(stop.signal.aborted).toBe(false);
    } finally {
      pending.app.close();
    }
  },
);

it.each([
  ['selected', 'dedicated', '1', '0', true, true, true, false],
  [' ', 'common', 'true', '1', false, false, false, true],
  ['', ' padded ', '', '', false, false, false, false],
])('logs only configuration flags on startup (%#)', async (
  subject, token, consent, start, memberConfigured, tokenSeparated, consentEnabled, startEnabled
) => {
  const child = spawn(process.execPath, ['src/minimalRelay.js'], {
    cwd: new URL('../', import.meta.url),
    timeout: 4000,
    env: {
      PORT: '0', ANICCA_VOICE_MEMBER_SUBJECT: subject,
      MANAGER_SERVICE_TOKEN: 'common', MANAGER_LIVE_RELAY_TOKEN: token,
      MANAGER_LIVE_CONSENT: consent, ANICCA_VOICE_START_ENABLED: start,
    },
  });
  let output = '';
  child.stdout.on('data', chunk => {
    output += chunk;
    if (output.includes('\n')) child.kill();
  });
  await once(child, 'close');
  expect(output).toBe(JSON.stringify({
    event: 'voice_relay_startup', memberConfigured, tokenSeparated, consentEnabled, startEnabled,
  }) + '\n');
});
