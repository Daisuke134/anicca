import { EventEmitter } from 'node:events';
import http2 from 'http2';
import { afterEach, expect, it, vi } from 'vitest';
import ApnsClient, { ApnsError } from '../apnsClient.js';

vi.mock('http2', () => ({ default: { connect: vi.fn() } }));

afterEach(() => vi.useRealTimers());

async function start() {
  vi.useFakeTimers();
  const stream = Object.assign(new EventEmitter(), { setEncoding: vi.fn(), end: vi.fn() });
  const session = Object.assign(new EventEmitter(), {
    request: vi.fn(() => stream), destroy: vi.fn(),
  });
  http2.connect.mockReturnValue(session);
  const client = new ApnsClient({ topic: 'test' });
  vi.spyOn(client, '_getJwt').mockResolvedValue('fixture');
  const result = client.sendAlert({ deviceToken: 'fixture', payload: {} }).catch(e => e);
  await vi.advanceTimersByTimeAsync(0);
  expect(stream.end).toHaveBeenCalledTimes(1);
  return { session, stream, result };
}

it.each(['timeout', 'error', 'aborted', 'end', 'close', 'session error', 'session close'])(
  'keeps acceptance unknown without a status on %s',
  async event => {
    const { stream, session, result } = await start();
    if (event.startsWith('session ')) session.emit(event.slice(8), new Error('offline'));
    else if (event === 'timeout') await vi.advanceTimersByTimeAsync(10_000);
    else stream.emit(event);
    await vi.advanceTimersByTimeAsync(0);
    expect(vi.getTimerCount()).toBe(0);
    expect(session.destroy).toHaveBeenCalledTimes(1);
    stream.emit('response', { ':status': 200 });
    stream.emit('end');
    stream.emit('error', new Error('late'));
    const error = await result;
    expect(error).not.toBeInstanceOf(ApnsError);
    expect(error).toMatchObject({ code: 'APNS_ACCEPTANCE_UNKNOWN' });
    expect(session.request).toHaveBeenCalledTimes(1);
  },
);

it('retains acceptance when the connection closes after success headers', async () => {
  const { stream, result } = await start();
  stream.emit('response', { ':status': 200, 'apns-id': 'accepted' });
  stream.emit('close');
  stream.emit('error', new Error('late'));
  expect(await result).toEqual({ ok: true, apnsId: 'accepted' });
  expect(vi.getTimerCount()).toBe(0);
});

it.each([true, false])('uses only complete rejection bodies (complete=%s)', async complete => {
  const { stream, result } = await start();
  stream.emit('response', { ':status': 410, 'apns-id': 'rejected' });
  stream.emit('data', '{"reason":"Unregistered"}');
  if (complete) stream.emit('end');
  else await vi.advanceTimersByTimeAsync(10_000);
  stream.emit('close');
  stream.emit('end');
  const error = await result;
  expect(error).toBeInstanceOf(ApnsError);
  expect(error).toMatchObject({ status: 410, apnsId: 'rejected', reason: complete ? 'Unregistered' : null });
  expect(vi.getTimerCount()).toBe(0);
});
