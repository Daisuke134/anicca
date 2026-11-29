// markdown-home: the homepage handler must carry the Backed-by funding line on
// both representations (HTML served through the function, and Markdown for
// `Accept: text/markdown`). Wording source: team/PROOF-NUMBERS.md #14.
import test from 'node:test';
import assert from 'node:assert/strict';

import handler, { withBackingCard } from '../markdown-home.mjs';

const EN_BLOCK =
  '<div class="proof"><article class="card"><p class="tag">SELECTED · JETRO</p></article>' +
  '<article class="card"><p>Future AGI accepted Anicca into its program for startups.</p></article></div>';
const JA_BLOCK =
  '<div class="proof"><article class="card"><p class="tag">採択 · JETRO</p></article>' +
  '<article class="card"><p>Future AGIのスタートアップ向けプログラムへの参加が承認されました。</p></article></div>';

test('withBackingCard appends the funding card inside the Backed-by block', () => {
  const html = withBackingCard(EN_BLOCK, 'en');
  assert.ok(html.includes('~$1,000'));
  assert.ok(html.includes('no venture capital fund is involved'));
  const card = html.indexOf('FUNDED · ANGEL INVESTOR');
  assert.ok(card > html.indexOf('Future AGI accepted Anicca'));
  assert.ok(card < html.indexOf('</div>'), 'card stays inside the proof block');
  assert.equal(html.match(/FUNDED · ANGEL INVESTOR/g).length, 1);
});

test('withBackingCard is idempotent', () => {
  const once = withBackingCard(EN_BLOCK, 'en');
  assert.equal(withBackingCard(once, 'en'), once);
});

test('withBackingCard leaves HTML without the anchor untouched', () => {
  const other = '<div class="proof"></div>';
  assert.equal(withBackingCard(other, 'en'), other);
});

test('withBackingCard handles the JA block', () => {
  const html = withBackingCard(JA_BLOCK, 'ja');
  assert.ok(html.includes('外部投資家（エンジェル）による約$1,000の出資'));
  assert.ok(html.includes('VCファンドからの出資はなく'));
});

const callHandler = async (url, accept) => {
  const original = globalThis.fetch;
  globalThis.fetch = async () =>
    new Response(url.endsWith('/ja') ? JA_BLOCK : EN_BLOCK, { status: 200 });
  try {
    const res = await handler({ url, headers: { get: () => accept } });
    return { status: res.status, body: await res.text() };
  } finally {
    globalThis.fetch = original;
  }
};

test('HTML homepage response carries the funding card', async () => {
  const { status, body } = await callHandler('https://aniccaai.com/', 'text/html');
  assert.equal(status, 200);
  assert.ok(body.includes('~$1,000'));
  assert.ok(body.includes('Future AGI accepted Anicca into its program for startups.'));
});

test('JA HTML homepage response carries the funding card', async () => {
  const { body } = await callHandler('https://aniccaai.com/ja', 'text/html');
  assert.ok(body.includes('外部投資家（エンジェル）による約$1,000の出資'));
});

test('Markdown homepage lists the funding line', async () => {
  const { body } = await callHandler('https://aniccaai.com/', 'text/markdown');
  assert.ok(body.includes('about $1,000 from one outside angel investor'));
  assert.ok(!/\$500 of his own money/.test(body), 'retired wording must not return');
});

test('JA Markdown homepage lists the funding line', async () => {
  const { body } = await callHandler('https://aniccaai.com/ja', 'text/markdown');
  assert.ok(body.includes('外部投資家（エンジェル）による約$1,000の出資'));
});
