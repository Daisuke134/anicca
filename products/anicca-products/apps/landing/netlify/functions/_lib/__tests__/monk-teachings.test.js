const test = require('node:test');
const assert = require('node:assert/strict');

const SUJATO = /Bhikkhu Sujato|suttacentral\.net|Intention is the leader/i;
const SOURCE = 'https://www.gutenberg.org/ebooks/2017';

test('monk teachings data is Müller public domain, never Sujato', async () => {
  const data = (await import('../monk-teachings/teachings-data.mjs')).default;
  assert.equal(data.count, 423);
  assert.equal(data.teachings.length, 423);
  assert.doesNotMatch(JSON.stringify(data), SUJATO);
  for (const t of data.teachings) {
    assert.equal(t.translator, 'F. Max Müller');
    assert.equal(t.source_url, SOURCE);
    assert.match(t.license, /^Public domain /);
  }
});

test('monk teachings MCP responses never return Sujato', async () => {
  const { handle } = await import('../monk-teachings/server.mjs');
  const call = async (body) => (await handle(new Request('https://aniccaai.com/.netlify/functions/monk-teachings-mcp', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
  }))).json();
  const tools = await call({ jsonrpc: '2.0', id: 1, method: 'tools/list' });
  assert.equal(tools.result.tools.length, 3);
  assert.doesNotMatch(JSON.stringify(tools), SUJATO);
  const search = await call({ jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'search_teachings', arguments: { query: 'happiness', limit: 25 } } });
  assert.ok(search.result.structuredContent.total > 0);
  assert.doesNotMatch(JSON.stringify(search), SUJATO);
  assert.equal(search.result.structuredContent.results[0].source_url, SOURCE);
  const one = await call({ jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'get_teaching', arguments: { id: 'dhp1' } } });
  assert.match(one.result.structuredContent.text, /All that we are is the result of what we have thought/);
  assert.doesNotMatch(JSON.stringify(one), SUJATO);
  const daily = await call({ jsonrpc: '2.0', id: 4, method: 'tools/call', params: { name: 'daily_dhamma', arguments: { date: '2026-12-29' } } });
  assert.doesNotMatch(JSON.stringify(daily), SUJATO);
});
