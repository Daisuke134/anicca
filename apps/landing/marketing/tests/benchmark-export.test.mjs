import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

for (const lang of ['ja','en']) test(lang+' task export preserves the full source and ranks',()=>{
  const html=readFileSync(new URL('../pages/managerbench'+(lang==='ja'?'-ja':'')+'.html', import.meta.url),'utf8');
  const data=JSON.parse(html.match(/<script id="managerbench-data" type="application\/json">([^<]+)<\/script>/)?.[1] || 'null');
  assert.equal(data?.language,lang);
  const figures=[...html.matchAll(/<figure class="mbchart" id="([^"]+)" data-bench="[^"]+">([\s\S]+?)<\/figure>/g)];
  assert.equal(figures.length,44);
  assert.deepEqual(data.tasks.map(t=>t.id),figures.map(m=>m[1]));
  for (const [i,t] of data.tasks.entries()) {
    assert.ok(t.category && t.sample && t.source && t.metric && t.unit && t.question);
    assert.equal(typeof t.higher_is_better,'boolean');
    assert.deepEqual(t.results.map(r=>r.rank),Array.from(figures[i][2].matchAll(/data-place="(\d+)"/g),m=>Number(m[1])));
    assert.ok(t.results.every(r=>r.name && Number.isFinite(r.value)));
  }
  assert.equal(data.tasks.flatMap(t=>t.results).length,418);
  assert.match(html,/id="find-download"/);
  assert.match(html,/benchmarks\/managerbench\/README.md#evaluate-your-own-local-model-on-tactbench/);
});
