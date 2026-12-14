import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// 2026-12-14: ClingingBench v2 r3, 512-token GBNF arm only.
// Local Q4_K_M base + two adapters, and four receipts in Actions 49223538674.
const expected = [
  ['MIMESIS-9B',56,33],['Qwen3-4B',55,55],['Manager v2',54,59],
  ['OSim-8B',53,60],['Halo v3',40,60],['UserLM-8B',35,40],['MIMESIS-4B',34,11],
];
for (const lang of ['en','ja']) {
  const page=readFileSync(new URL('../pages/'+lang+'.html',import.meta.url),'utf8');
  test(lang+' ranks comparable intervention decisions ahead of historical visits',()=>{
    const start=page.indexOf('id="clinging-v2"');
    assert.ok(start>page.indexOf('id="model"') && start<page.indexOf('Hillstrom'));
    const board=page.slice(start,page.indexOf('</figure>',start));
    assert.equal((page.match(/id="clinging-v2-results"/g)||[]).length,1);
    assert.doesNotMatch(board,/Ampersand|Grok|GPT-|safe\b|安全性通過|13モデル|13 models/);
    const rows=[...board.matchAll(/<li[^>]*><b>([^<]+)<\/b>(.*?)<\/li>/g)];
    assert.deepEqual(rows.map(([,name,row])=>{
      const scores=[...row.matchAll(/style="--hits:(\d+)">.*?(\d+)\/60<\/span>/g)];
      for (const [,hits,text] of scores) assert.equal(hits,text);
      return [name,...scores.map(match=>Number(match[2]))];
    }),expected);
    for(const token of ['2026-12-14','49223538674','512','Q4_K_M','r3','JSON','GGUF']) assert.ok(board.includes(token),token);
    assert.match(board,lang==='en'?/4 invalid/:/無効.{0,6}4件/);
    assert.match(board,lang==='en'?/our own models/:/自社モデル/);
    assert.match(board,lang==='en'?/did not measure relief/:/苦しさ.{0,12}未測定/);
  });
}
