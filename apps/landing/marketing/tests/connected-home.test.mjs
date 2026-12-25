import test from 'node:test';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
for(const locale of ['ja','en']){
 const h=read('pages/'+locale+'.html');
 const route=locale==='en'?'/managerbench':'/managerbench/ja';
 test(locale+' connected home, visible before the product gallery',()=>{
  const start=h.indexOf('id="surfaces"'),pathway=h.indexOf('id="pathway"'),end=h.indexOf('id="app"');
  assert.ok(h.indexOf('id="mission-title"')<start&&start>0&&start<pathway&&pathway<end);
  const s=h.slice(start,end);
  for(const t of ['Manager','ManagerBench','DUs8cyg9I7k','64',route]) assert.ok(s.includes(t),t);
  assert.doesNotMatch(s,/<details/);
  assert.ok(h.includes('href="#surfaces"'));
  assert.doesNotMatch(h,/This research is separate from the iPhone app|iPhoneアプリとは別の研究/);
 });
 test(locale+' legacy chart bookmarks resolve only to existing detail sections',()=>{
  const article=read('pages/managerbench'+(locale==='ja'?'-ja':'')+'.html');
  const script=[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].find(m=>m[1].includes('followBookmark'))?.[1];
  assert.ok(script);
  let changed;
  const visits=[];
  const location={hash:'#home-um',replace:url=>visits.push(url)};
  runInNewContext(script,{location,addEventListener:(event,fn)=>{if(event==='hashchange')changed=fn;}});
  assert.deepEqual(visits,[route+'#um']);
  for(const id of ['matched-pilot','choice-study','push-pull','countries','manager-check','wvs-title','wvs-pick',
    ...[...article.matchAll(/data-bench="([^"]+)"/g)].map(m=>'home-'+m[1])]){
   const target=id==='wvs-pick'?'countries':id.replace(/^home-/,'');
   assert.ok(article.includes('id="'+target+'"'),id);
   location.hash='#'+id;
   changed();
   assert.equal(visits.pop(),route+'#'+target);
  }
  for(const id of ['leaderboard','model','surfaces','home-unknown','constructor','']){
   location.hash='#'+id;
   changed();
  }
  assert.deepEqual(visits,[route+'#um']);
 });
 test(locale+' permanent, independently accessible article with all ranking rows',()=>{
  const item=JSON.parse(read('route-manifest.json')).files.find(x=>x.public_route===route);
  assert.ok(item);
  const article=read(item.source);
  assert.equal(createHash('sha256').update(article).digest('hex'),item.sha256);
  assert.ok(article.includes('rel="canonical" href="https://aniccaai.com'+route+'"'));
  assert.ok((article.match(/data-bench="/g)||[]).length>=22);
  for (const t of ['Qwen2.5','Manager v2','Ampersand','Persimmon','Boba','MIMESIS-9B','Psych-101','HeartSteps','ClingingBench','0.8608','0.8972','0.8634']) assert.ok(article.includes(t),t);
  assert.equal((article.match(/<h1/g)||[]).length,1);
 });
}
test('WVS responses and country alignment are reported separately in both languages',()=>{
  for (const path of ['pages/managerbench.html','pages/managerbench-ja.html']) {
    const article=read(path);
    const audit=article.split('id="wvs-run"')[1]?.split('id="timing"')[0]||'';
    for (const v of ['Manager v2','Qwen3 4B','144','104 / 144','99','101','M4','Q4_K_M','nlply/global-opinion-alignment']) assert.ok(audit.includes(v),v);
    assert.doesNotMatch(audit,/MCOUNT|BCOUNT|0\.8608|0\.8972/);
  }
});
for (const locale of ['ja','en']) test(locale+' ranks published fields before internal checks',()=>{
 const home=read('pages/'+locale+'.html');
 const article=read('pages/managerbench'+(locale==='ja'?'-ja':'')+'.html');
 assert.doesNotMatch(home,/aria-controls="home-|data-bench=|data-combo=|class="mb-tabs"|Who can predict what people do next|人の次の行動を、どのモデルが読めるか/);
 for(const [name,n,first] of [['um',28,'Be.FM-1.5-70B'],['individual',28,'Claude Opus 5'],['distribution',28,'Be.FM-1.5-4B'],['hbb',13,'Gemini 4 Argon'],['simbench',45,'Claude-3.7-Sonnet'],['socsci',15,'Qwen2.5-14B + SFT']]){
  const block=article.split('data-bench="'+name+'">')[1]?.split('</figure>')[0]||'';
  assert.equal(block.match(/data-place=/g)?.length,n,name);
  assert.ok(block.includes('data-place="1"><small>1</small><em>'+first+'<'),first);
  assert.ok(!block.includes('<em>Manager'));
 }
 assert.ok(article.includes('39.96')&&article.includes('41.64'));
 assert.ok(article.indexOf('id="um"')<article.indexOf('id="clinging"'));
 assert.ok(!article.includes('width:-'));
});
