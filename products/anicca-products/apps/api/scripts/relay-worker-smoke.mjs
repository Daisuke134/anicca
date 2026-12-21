import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createMinimalRelay } from '../src/minimalRelay.js';
import { signJwtHs256 } from '../src/utils/jwt.js';

assert.ok(!(await readdir('.')).some(name => /^\.(dev\.vars|env)(?:\.|$)/.test(name) &&
  !/\.(example|sample|template)$/.test(name)), 'Run in a clean checkout without local credential files');
const host = '127.0.0.1';
const listen = server => new Promise(resolve => server.listen(0, host, () => resolve(server.address().port)));
const close = server => new Promise(resolve => server.close(() => resolve()));
const calls = [];
let dropMethod;
let dropCount = 0;
const upstream = createServer(async (req, res) => {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  calls.push({ method: req.method, path: req.url, headers: req.headers, body: Buffer.concat(chunks).toString() });
  if (dropCount && req.method === dropMethod) {
    dropCount--;
    req.socket.destroy();
    return;
  }
  const body = chunks.length ? JSON.parse(Buffer.concat(chunks)) : null;
  if (body?.redirect) {
    res.writeHead(302, { Location: '/must-not-call' }).end();
    return;
  }
  res.writeHead(body?.status || 200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ method: req.method, path: req.url, body }));
});
const state = await mkdtemp(join(tmpdir(), 'relay-worker-'));
const portReservation = createServer();
const workerPort = await listen(portReservation);
await close(portReservation);
const env = { PROXY_GUEST_JWT_SECRET: 'local-fixture-guest', PROXY_AUTH_JWT_SECRET: 'local-fixture-member',
  MANAGER_PRODUCT_URL: `http://${host}:${await listen(upstream)}`, MANAGER_SERVICE_TOKEN: 'local-fixture-upstream' };
Object.assign(process.env, env);
const nodeRelay = createServer(createMinimalRelay());
const nodePort = await listen(nodeRelay);
const worker = spawn('npx', ['--yes', 'wrangler@4.176.0', 'dev', '--local', '--ip', host,
  '--port', String(workerPort), '--persist-to', state, '--config', 'wrangler.relay.jsonc',
  ...Object.entries(env).flatMap(([key, value]) => ['--var', `${key}:${value}`])], {
  stdio: ['ignore', 'pipe', 'pipe'], detached: true,
  env: { PATH: process.env.PATH, HOME: process.env.HOME, CI: 'true',
    WRANGLER_BUILD_PLATFORM: 'node', WRANGLER_SEND_METRICS: 'false', DO_NOT_TRACK: '1', CLOUDFLARE_LOAD_DEV_VARS_FROM_DOT_ENV: 'false' },
});
let output = '';
worker.stdout.on('data', chunk => { output += chunk; });
worker.stderr.on('data', chunk => { output += chunk; });
const bases = [nodePort, workerPort].map(port => `http://${host}:${port}`);
const read = async (base, path, { method = 'GET', token, body } = {}) => {
  const response = await fetch(base + path, { method, signal: AbortSignal.timeout(5_000),
    headers: { ...(token ? { authorization: `Bearer ${token}` } : {}),
      ...(body === undefined ? {} : { 'content-type': 'application/json' }) },
    body: body === undefined ? undefined : JSON.stringify(body) });
  return { status: response.status, body: await response.text() };
};
try {
  for (let i = 0; i < 120; i++) {
    if (worker.exitCode !== null) throw Error('Local Worker exited early');
    if ((await read(bases[1], '/health').catch(() => null))?.status === 200) break;
    if (i === 119) throw Error('Local Worker did not become ready');
    await new Promise(resolve => setTimeout(resolve, 500));
  }
  let cases = 0;
  async function parity(path, opt, status) {
    const reference = await read(bases[0], path, opt);
    const actual = await read(bases[1], path, opt);
    assert.equal(actual.status, status, path);
    if (status !== 413) assert.deepEqual(actual, reference, path);
    else assert.equal(reference.status, status, path);
    cases++;
    return actual;
  }
  await parity('/health', {}, 200);
  await parity('/not-a-relay-route', {}, 404);
  await parity('/api/manager/ui-copy', {}, 404);
  await parity('/api/auth/refresh', { method: 'POST', body: {} }, 404);
  await parity('/api/manager/health', {}, 401);
  await parity('/api/manager/health', { token: 'malformed-fixture' }, 401);
  await parity('/api/auth/guest', { method: 'POST', body: { device_id: 'short' } }, 400);
  let workerGuest;
  for (const prefix of ['', '/api']) {
    const body = { deviceId: 'synthetic-device-001' };
    const options = { method: 'POST', body };
    const nodeGuest = await read(bases[0], `${prefix}/auth/guest`, options);
    const guest = await read(bases[1], `${prefix}/auth/guest`, options);
    assert.equal(guest.status, 200);
    assert.equal(nodeGuest.status, 200);
    workerGuest = JSON.parse(guest.body);
    const nodeGuestToken = JSON.parse(nodeGuest.body);
    assert.ok(Math.abs(workerGuest.expires_at - nodeGuestToken.expires_at) <= 2);
    const messages = await parity(`${prefix}/manager/chat`, { method: 'POST', token: workerGuest.token,
      body: { message: 'local fixture only' } }, 200);
    assert.equal(JSON.parse(messages.body).path, '/manager/chat');
    assert.equal((await read(bases[1], `${prefix}/manager/health`, { token: nodeGuestToken.token })).status, 200);
    cases += 2;
  }
  const now = Math.floor(Date.now() / 1000);
  const member = signJwtHs256({ sub: 'fixture-member', exp: now + 300 }, env.PROXY_AUTH_JWT_SECRET);
  const expired = signJwtHs256({ sub: 'fixture-member', exp: now - 60 }, env.PROXY_AUTH_JWT_SECRET);
  await parity('/api/manager/twin', { token: member }, 200);
  await parity('/api/manager/twin', { method: 'POST', token: member, body: {} }, 200);
  await parity('/api/manager/twin', { token: expired }, 401);
  const from = calls.length;
  await parity('/api/manager/decide?ignore=1', { method: 'POST', token: member, body: { status: 422 } }, 422);
  for (const entry of calls.slice(from)) {
    assert.equal(entry.path, '/manager/decisions');
    assert.equal(entry.headers.authorization, `Bearer ${env.MANAGER_SERVICE_TOKEN}`);
    assert.equal(entry.headers['x-manager-subject'], 'fixture-member');
  }
  await parity('/api/manager/outcomes', { method: 'POST', token: member, body: {} }, 200);
  assert.equal(calls.at(-1).path, '/manager/observations');
  await parity('/api/manager/evidence', { method: 'DELETE', token: member }, 200);
  await parity('/api/manager/decision-records', { method: 'POST', token: member, body: {} }, 200);
  await parity('/api/manager/chat', { method: 'POST', token: member, body: { text: 'x'.repeat(65537) } }, 413);
  const beforeRedirect = calls.length;
  assert.equal((await read(bases[1], '/api/manager/chat', { method: 'POST', token: member,
    body: { redirect: true } })).status, 503);
  assert.equal(calls.length - beforeRedirect, 1);
  assert.equal(calls.at(-1).path, '/manager/chat');
  cases++;
  for (const [method, path] of [['POST', 'chat'], ['DELETE', 'evidence']]) {
    dropMethod = method;
    dropCount = 1;
    const before = calls.length;
    assert.equal((await read(bases[1], `/api/manager/${path}`, { method, token: member,
      ...(method === 'POST' ? { body: {} } : {}) })).status, 503);
    assert.equal(calls.length - before, 1, `${method} must not replay`);
    cases++;
  }
  dropMethod = 'GET';
  dropCount = 1;
  const before = calls.length;
  assert.equal((await read(bases[1], '/api/manager/health', { token: member })).status, 200);
  assert.equal(calls.length - before, 2);
  console.log(`${cases + 1} local contract cases passed (Node reference and workerd, synthetic upstream).`);
} catch (err) {
  console.error(output);
  throw err;
} finally {
  if (worker.exitCode === null) process.kill(-worker.pid, 'SIGTERM');
  await Promise.all([close(upstream), close(nodeRelay)]);
  await rm(state, { recursive: true, force: true });
}
