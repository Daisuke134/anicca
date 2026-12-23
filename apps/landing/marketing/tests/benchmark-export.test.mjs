import {test} from 'node:test';
import assert from 'node:assert/strict';
import {cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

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

for (const lang of ['ja', 'en']) test(lang+' paid comparison opens a localized inquiry and links to paid services', () => {
  const ja = lang === 'ja';
  const page = ja ? 'managerbench-ja.html' : 'managerbench.html';
  const html = readFileSync(new URL('../pages/'+page, import.meta.url), 'utf8');
  const tools = html.match(/<div class="bench-tools">([\s\S]*?)<\/div>/)?.[1];
  assert.ok(tools?.includes('<a href="#compare">'+(ja ? '有償比較の見積もり' : 'Get a comparison quote')+'</a>'));
  const section = html.match(/<section id="compare">([\s\S]*?)<\/section>/)?.[1];
  assert.ok(section);
  assert.ok(section.includes('<a href="/inquiry?offer=comparison">'+(ja ? 'フォームで有償比較の見積もりを依頼する' : 'Request a comparison quote online')+'</a>'));
  const href = section.match(/href="(mailto:[^"]+)"/)?.[1];
  const mail = new URL(href.replaceAll('&amp;', '&'));
  assert.equal(mail.pathname, 'anicca-agent@inkboxmail.com');
  assert.ok(section.includes('</a> · '+mail.pathname));
  assert.equal(mail.searchParams.get('subject'), ja ? 'ManagerBench 有償比較の相談' : 'ManagerBench paid comparison');
  assert.ok(section.includes('<bdi>'+mail.searchParams.get('subject')+'</bdi>'));
  const lines = mail.searchParams.get('body').split('\n');
  assert.deepEqual(lines.slice(0, 4), ja
    ? ['比べたい判断：', '対象とする集団：', '今の比較基準：', '希望時期：']
    : ['Decision to compare:', 'Population served:', 'Current baseline method:', 'Timeline:']);
  assert.match(lines.at(-1), ja ? /個人情報や機密データ/ : /personal or confidential data/);
  assert.ok(section.includes('<a href="/enterprise#simulation-diagnostic">'+(ja ? '有料サービス一覧' : 'View paid services')+'</a>'));
});

test('article-only rebuild needs no homepage and reproduces both pages and the manifest', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'managerbench-'));
  t.after(() => rmSync(dir, {recursive:true, force:true}));
  for (const item of ['scripts/render-bench.py', 'content/bench', 'route-manifest.json']) {
    cpSync(new URL('../'+item, import.meta.url), join(dir,item), {recursive:true});
  }
  mkdirSync(join(dir,'pages'));
  execFileSync('python3', ['scripts/render-bench.py','--articles-only'], {cwd:dir});
  for (const item of ['pages/managerbench.html','pages/managerbench-ja.html','route-manifest.json']) {
    assert.ok(readFileSync(join(dir,item)).equals(readFileSync(new URL('../'+item, import.meta.url))), item);
  }
});
