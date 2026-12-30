import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// 2026-12-14: ClingingBench v2 r3, 512-token GBNF arm only.
// Local Q4_K_M base + two adapters, and four receipts in Actions 49223538674.
// 2026-12-26: the result rows live on the ManagerBench page (id="clinging"); the home
// page no longer carries the figure, so this checks the published ManagerBench block.
const expected = [
  ['MIMESIS-9B',56],['Qwen3-4B',55],['Manager v2',54],['OSim-8B',53],
  ['Halo v3',40],['UserLM-8B',35],['MIMESIS-4B',34],
];
for (const page of ['managerbench.html','managerbench-ja.html']) {
  test(page+' ranks comparable intervention decisions ahead of historical visits',()=>{
    const html=readFileSync(new URL('../pages/'+page,import.meta.url),'utf8');
    const start=html.indexOf('id="clinging"');
    assert.ok(start>0,'missing the ClingingBench v2 figure');
    const block=html.slice(start,html.indexOf('</figure>',start));
    assert.ok(block.length>0,'missing the ClingingBench v2 rows');
    assert.doesNotMatch(block,/Ampersand|Grok|GPT-|安全通过|安全性通過|13モデル|13 models/);
    const rows=[...block.matchAll(/<div class="mbrow" data-place="(\d+)"><small>\d+<\/small><em>([^<]+)<\/em>.*?<b>(\d+)\/60<\/b><\/div>/g)];
    assert.deepEqual(rows.map(r=>[r[2],Number(r[3])]),expected);
    assert.deepEqual(rows.map(r=>Number(r[1])),[1,2,3,4,5,6,7]);
    const lang=page.endsWith('-ja.html')?'ja':'en';
    const catalog=JSON.parse(html.match(/<script id="managerbench-data" type="application\/json">([^<]+)<\/script>/)[1]);
    const revision='https://github.com/Daisuke134/anicca/blob/324badcbb918019214cd5df5722d50c77ab99bc6/';
    for (const [id,lines] of [['clinging','L689-L704'],['gpu','L705-L715']]) {
      const source=revision+'apps/landing/marketing/pages/'+lang+'.html#'+lines;
      assert.equal(catalog.tasks.find(task=>task.id===id).source,source);
      const figure=html.split('<figure class="mbchart" id="'+id+'"')[1].split('</figure>')[0];
      assert.ok(figure.includes('href="'+source+'"'));
    }
    assert.ok(html.includes('benchmarks/managerbench/README.md#replay-frozen-results'));
  });
}
