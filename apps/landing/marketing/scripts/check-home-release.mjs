// Regression from 2026-12-15. Both publishers serve the same site, even on article-only changes.
// 2026-12-26: the published home is app-first (app / buddhism / reviews / faq). The older
// pathway/leaderboard/surfaces/model anchors no longer exist, so the guard now checks the current
// structure. It still runs on the published build and still rejects a rolled-back or stale home.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const out=process.argv[2] || 'out';
const homeSections=['app','buddhism','reviews','faq'];
for (const file of ['index.html','en.html','ja.html','managerbench.html','managerbench/ja.html']) {
  const page=readFileSync(join(out,file),'utf8');
  const home=!file.startsWith('managerbench');
  const required=home?homeSections:['matched-pilot','countries','compare'];
  for (const id of required) assert.ok(page.includes('id="'+id+'"'),file+' lacks #'+id);
  if (!home) {
    assert.equal(page.match(/data-combo="/g)?.length,3,file+' missing comparison');
    continue;
  }
  assert.ok(page.includes('href="/buddhism/"'),file+' missing the Buddhism section link');
  assert.ok(page.includes('href="/blog"'),file+' missing the articles link');
  assert.doesNotMatch(page,/data-bench=|data-combo=|aria-controls="home-|id="matched-pilot"|id="pathway"/,file+' still contains comparison details');
  assert.ok(!/利用者アンケートの設計|質問票の見本|Questionnaire preview only|Did it feel right for you\?/i.test(page),file+' contains a retired survey');
}
console.log('Both home locales and both ManagerBench pages passed the publication check.');
