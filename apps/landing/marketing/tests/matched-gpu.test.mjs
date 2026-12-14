import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

for(const lang of ['en','ja']){
 const html=readFileSync(new URL('../pages/'+lang+'.html',import.meta.url),'utf8');
 test(lang+' keeps the matched GPU run separate from the CPU comparison',()=>{
  const here=html.indexOf('id="gpu-v4"');
  assert.ok(here>html.indexOf('id="clinging-v2-results"')&&here<html.indexOf('id="archive"'));
  const run=html.slice(here,html.indexOf('id="archive"'));
  for(const term of ['NVIDIA L4','2026-12-15','Qwen3-4B','Manager v4','256','JSON','405.52','735.09','r3'])assert.ok(run.includes(term),term);
  assert.match(run,lang==='ja'?/苦しさ.*測っていません/:/did not measure relief/);
  assert.doesNotMatch(run,/GGUF|512|MIMESIS|switched to|safer|昇格済み/);
  const breakdown=[...run.matchAll(/<tr><th scope="row">[^<]+<\/th><td>(\d+)\/10<\/td><td>(\d+)\/10<\/td><\/tr>/g)];
  assert.deepEqual(breakdown.map(x=>x.slice(1).map(Number)),[[9,9],[10,10],[9,9],[8,8],[10,9],[9,9]]);
  for(let i=1;i<=2;i++)assert.ok(run.includes(breakdown.reduce((s,x)=>s+Number(x[i]),0)+'/60'));
 });
}
