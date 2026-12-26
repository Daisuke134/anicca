// Regression from 2026-12-15. Both publishers serve the same site, even on article-only changes.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const out=process.argv[2] || 'out';
for (const file of ['index.html','en.html','ja.html','managerbench.html','managerbench/ja.html']) {
  const page=readFileSync(join(out,file),'utf8');
  const home=!file.startsWith('managerbench');
  const required=home?['pathway','leaderboard','surfaces','model']:['matched-pilot','countries','compare'];
  for (const id of required) assert.ok(page.includes('id="'+id+'"'),file+' lacks #'+id);
  if (!home) {
    assert.equal(page.match(/data-combo="/g)?.length,3,file+' missing comparison');
    continue;
  }
  const route=file==='ja.html'?'/managerbench/ja':'/managerbench';
  const pathway=page.match(/<nav\b[^>]*\sid="pathway"[^>]*>([\s\S]*?)<\/nav>/)?.[1] || '';
  const cards=[...pathway.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/g)];
  assert.deepEqual(cards.map(c=>c[1].match(/\shref="([^"]+)"/)?.[1]),['#model',route,'#surfaces'],file+' wrong card links');
  assert.match(cards[1][1],/\sid="leaderboard"/,file+' missing comparison anchor');
  assert.ok(cards[1][2].includes('ManagerBench') && cards[1][2].includes(file==='ja.html'?'モデルを比較する':'Explore ManagerBench'), file+' missing comparison label');
  assert.doesNotMatch(page,/data-bench=|data-combo=|aria-controls="home-|id="matched-pilot"/,file+' still contains comparison details');
  // D09 applies even if the study guide is relabeled or linked with a fragment.
  const base = new URL(file, 'https://aniccaai.com/');
  for (const [, href] of page.matchAll(/<a\b[^>]*?\shref\s*=\s*["']([^"']+)["']/gi)) {
    const target = new URL(href, base);
    if (target.origin === base.origin) {
      assert.doesNotMatch(target.pathname, /^\/let-go\/?$/, file+' links to the rating guide');
    }
  }
  assert.doesNotMatch(page, /Rate difficulty letting go and distress|苦しさを各0[–-]4で回答|join an optional comparison|任意で比較に参加|比較を図で試す/i, file+' contains a study invitation or rating prompt');
  assert.doesNotMatch(page, /in the next chat build|次版の通常チャット/i, file+' contains a release preview');
  assert.ok(!/利用者アンケートの設計|質問票の見本|Questionnaire preview only|Did it feel right for you\?/i.test(page),file+' contains a retired survey');
}
console.log('Both home locales and both ManagerBench pages passed the publication check.');
