import test from 'node:test';
import assert from 'node:assert/strict';
import { handle } from '../src/server.mjs';
import data from '../data/teachings.json' with { type: 'json' };
const call = async (body) => (await handle(new Request('https://x/mcp', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }))).json();
test('initialize + tools/list', async () => {
  assert.equal((await call({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18' } })).result.serverInfo.name, 'anicca-monk-db');
  const names = (await call({ jsonrpc: '2.0', id: 2, method: 'tools/list' })).result.tools.map((t) => t.name);
  assert.deepEqual(names, ['search_teachings', 'get_teaching', 'daily_dhamma']);
});
test('search finds anger verses with source', async () => {
  const r = (await call({ jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'search_teachings', arguments: { query: 'anger', limit: 3 } } })).result.structuredContent;
  assert.ok(r.total > 0); assert.match(r.results[0].source_url, /^https:\/\/www\.gutenberg\.org\/ebooks\/2017$/);
});
test('get_teaching dhp1 and not found', async () => {
  const ok = (await call({ jsonrpc: '2.0', id: 4, method: 'tools/call', params: { name: 'get_teaching', arguments: { id: 'dhp1' } } })).result;
  assert.match(ok.structuredContent.text, /All that we are is the result of what we have thought/);
  const nf = (await call({ jsonrpc: '2.0', id: 5, method: 'tools/call', params: { name: 'get_teaching', arguments: { id: 'zzz' } } })).result;
  assert.equal(nf.isError, true);
});
test('daily_dhamma is deterministic', async () => {
  const a = (await call({ jsonrpc: '2.0', id: 6, method: 'tools/call', params: { name: 'daily_dhamma', arguments: { date: '2026-10-24' } } })).result.structuredContent;
  const b = (await call({ jsonrpc: '2.0', id: 7, method: 'tools/call', params: { name: 'daily_dhamma', arguments: { date: '2026-10-24' } } })).result.structuredContent;
  assert.equal(a.teaching.id, b.teaching.id);
});
test('GET /mcp is 405, notification is 202', async () => {
  assert.equal((await handle(new Request('https://x/mcp'))).status, 405);
  assert.equal((await handle(new Request('https://x/mcp', { method: 'POST', body: '{"jsonrpc":"2.0","method":"notifications/initialized"}' }))).status, 202);
});

test('corpus is the public-domain Müller translation, never Sujato', () => {
  assert.equal(data.count, 423);
  assert.equal(data.teachings.length, 423);
  const raw = JSON.stringify(data);
  assert.doesNotMatch(raw, /Bhikkhu Sujato|suttacentral\.net|Intention is the leader/i);
  for (const t of data.teachings) {
    assert.equal(t.translator, 'F. Max Müller');
    assert.equal(t.source_url, 'https://www.gutenberg.org/ebooks/2017');
    assert.match(t.license, /^Public domain /);
  }
});
