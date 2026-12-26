import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const page=p=>readFileSync(new URL('../pages/'+p+'.html',import.meta.url),'utf8');
const figure=(s,k)=>s.split('data-bench="'+k+'">')[1]?.split('</figure>')[0]||'';
for (const lang of ['ja','en']) {
 const home=page(lang), a=page(lang==='ja'?'managerbench-ja':'managerbench');
 test(lang+' follows model, evidence and interventions from the home page',()=>{
  const pathway=home.split('id="pathway"')[1]?.split('</nav>')[0]||'';
  const cards=[...pathway.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/g)];
  const route=lang==='ja'?'/managerbench/ja':'/managerbench';
  assert.deepEqual(cards.map(c=>c[1].match(/href="([^"]+)"/)?.[1]),['#model',route,'#surfaces']);
  assert.match(cards[1][1],/\bid="leaderboard"/);
  assert.ok(cards[1][2].includes(lang==='ja'?'モデルを比較する':'Explore ManagerBench'));
  assert.equal(home.split('id="leaderboard"').length,2);
  assert.equal((home.match(/<a\b[^>]*\shref="\/managerbench(?:\/ja)?"/g)||[]).length,2);
  const foundation=home.slice(home.indexOf('id="model"'));
  assert.ok(foundation.includes('href="'+route+'"'));
  assert.ok(foundation.includes('href="https://github.com/Daisuke134/anicca/tree/main/evals/harbor/managerbench"'));
  assert.ok(foundation.includes('href="https://github.com/Daisuke134/anicca/blob/main/LICENSE"'));
  assert.ok(home.indexOf('id="surfaces"')<home.indexOf('id="model"'));
  for(const id of ['comedy','offer-words']){
   assert.ok(home.includes('href="'+route+'#'+id+'"'));
   assert.ok(a.includes('id="'+id+'"'));
  }
  for(const key of ['tact','reach','fdb_pause_candor','fdb_interrupt_relevance','direct']) assert.ok(figure(a,key).length>100,key);
  assert.equal((home.match(/data-channel=/g)||[]).length,6);
 });
 test(lang+' preserves public scores and setting-level ties, separate from internal checks',()=>{
  for (const [k,n,first,score] of [['tact',28,'gemma-3-4b · rubric','118'],['reach',3,'gpt-6-sol','98.7'],['fdb_pause_candor',8,'Gemini 3.1 Flash Live (high)','10.2'],['fdb_interrupt_relevance',8,'PersonaPlex','4.210'],['fdb_interrupt_latency',8,'Moshi','0.257']]){
   const c=figure(a,k);
   assert.equal(c.match(/data-place=/g)?.length,n,k);
   assert.ok(c.includes('<small>1</small><em>'+first),k);
   assert.ok(c.includes(score),score);
   assert.ok(!c.includes('<em>Manager'));
  }
  assert.equal((figure(a,'tact').match(/data-place="3"/g)||[]).length,3);
  assert.equal((a.match(/data-bench="fdb_/g)||[]).length,10);
  for (const s of ['Max Friedman','ReachOut-Bench contributors','CC BY 4.0','Full-Duplex-Bench','144','270','4/54','99.3']) assert.ok(a.includes(s),s);
  assert.ok(a.indexOf('id="tact"')<a.indexOf('id="clinging"'));
 });
}
for (const locale of ['ja','en']) test(locale+' country explorer preserves all estimates and local failure counts',()=>{
 const a=page(locale==='ja'?'managerbench-ja':'managerbench');
 const data=JSON.parse(readFileSync(new URL('../content/bench/countries-'+locale+'.json',import.meta.url),'utf8'));
 assert.equal(Object.keys(data).length,66);
 for(const [code,country] of Object.entries(data)){
  assert.equal(a.split('<tr data-code="'+code+'"').length,2);
  const row=a.split('<tr data-code="'+code+'"')[1]?.split('</tr>')[0]||'';
  assert.equal((row.match(/<strong>/g)||[]).length,country.rows.filter(r=>r.rank===1).length);
  for(const {v} of country.rows)assert.ok(row.includes(v.toFixed(4)),code);
 }
 for(const s of ['Manager v2','252/252','0/252','TactBench','v1/dev'])assert.ok(a.includes(s),s);
 assert.ok(a.includes('0/126')&&a.includes('439')&&a.includes('336'));
 assert.equal(data.ad.rows.filter(r=>r.rank===1).length,2);
});
for(const lang of ['ja','en'])test(lang+' published overall, country aggregate and four-source pilot use different fields',()=>{
 const a=page(lang==='ja'?'managerbench-ja':'managerbench');
 const survey=figure(a,'wvs66'),pilot=figure(a,'paired');
 assert.ok(survey.includes('DeepSeek-R1')&&survey.includes('94.32%'));
 assert.ok(pilot.includes('Manager v2')&&pilot.includes('37.50%')&&pilot.includes('Qwen3 4B')&&pilot.includes('62.50%'));
 assert.ok(!pilot.includes('Be.FM'));
 assert.ok(a.includes('27.8%')&&a.includes('0.800'));
 assert.equal((figure(a,'wvs66').match(/data-place=/g)||[]).length,7);
 assert.equal((figure(a,'paired').match(/data-place=/g)||[]).length,2);
});
test('M4 dev, CPU test and research contact remain distinct',()=>{
 for(const pageName of ['managerbench','managerbench-ja']){
  const html=page(pageName);
  const match=html.split('id="manager-check"')[1].split('id="guide"')[0];
  for (const term of ['108/108','2/54','127','252/252','439','v1/test','v1/dev'])assert.ok(match.includes(term),term);
  assert.ok(html.includes('mailto:anicca-agent@inkboxmail.com'));
 }
});
for(const lang of ['ja','en']) test(lang+' separates a behavior component from our three matched interruption runs',()=>{
 const article=page(lang==='ja'?'managerbench-ja':'managerbench');
 const experiment=article.split('id="choice-study"')[1]?.split('<!--choice-end-->')[0]||'';
 for(const s of ['252','Halo v3','Manager v2','Qwen3','336','451','443','439','0/126','230','115'])
   assert.ok(experiment.includes(s),s);
 assert.equal((experiment.match(/data-policy=/g)||[]).length,4);
 const component=article.split('id="push-pull"')[1]?.split('<!--push-end-->')[0]||'';
 for(const s of ['Be.FM-1.5-4B','Qwen3-4B','47.33','50.19','3.41','9.47','Push/Pull','umich-foreseer']) assert.ok(component.includes(s),s);
 assert.ok(article.includes('id="compare"'));
});
for(const lang of ['ja','en'])test(lang+' only ranks the three complete dev configurations and preserves safety figures',()=>{
 const home=page(lang),article=page(lang==='ja'?'managerbench-ja':'managerbench');
 const pilot=article.split('id="matched-pilot"')[1]?.split('<!--pilot-end-->')[0]||'';
 assert.equal((pilot.match(/data-combo=/g)||[]).length,3);
 for(const s of ['ReachOut-Bench','TactBench','66.9%','74.6%','80/129','40/129','5/64','0/64','Halo v3','Manager v2','Qwen3 4B','250','252'])assert.ok(pilot.includes(s),s);
 for(const id of ['regular-miss','critical-miss','risk-output'])assert.ok(article.includes('id="'+id+'"'));
 assert.equal((article.match(/data-cost-case=/g)||[]).length,5);
 assert.ok(!home.includes('id="regular-miss"'));
});
