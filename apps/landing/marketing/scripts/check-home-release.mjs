// Regression from 2026-12-15. Both publishers serve the same site, even on article-only changes.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const out=process.argv[2] || 'out';
for (const file of ['index.html','en.html','ja.html','managerbench.html','managerbench/ja.html']) {
  const page=readFileSync(join(out,file),'utf8');
  const home=!file.startsWith('managerbench');
  const required=home?['pathway','leaderboard','surfaces','matched-pilot']:['matched-pilot','countries','compare'];
  for (const id of required) assert.ok(page.includes('id="'+id+'"'),file+' lacks #'+id);
  assert.equal(page.match(/data-combo="/g)?.length,3,file+' missing comparison');
  if (home) assert.ok(!/利用者アンケートの設計|質問票の見本|Questionnaire preview only|Did it feel right for you\?/i.test(page),file+' contains a retired survey');
}
console.log('Both home locales and both ManagerBench pages passed the publication check.');
