import test from 'node:test';
import assert from 'node:assert/strict';
import { compiled } from './helpers/render-module.mjs';

test('sitemap keeps only the canonical morning-anxiety URL and stays below 200 entries', async () => {
  const { default: sitemap } = await import(compiled(new URL('../app/sitemap.ts', import.meta.url)));
  const urls = sitemap().map(({ url }) => url);
  const canonical = 'https://aniccaai.com/best-affirmation-apps-for-morning-anxiety/';
  assert.deepEqual(urls.filter(url => url === canonical || url === canonical.slice(0, -1)), [canonical]);
  assert.ok(urls.length < 200, `sitemap contains ${urls.length} URLs`);
});
