'use strict';
const fs=require('node:fs'), crypto=require('node:crypto'), assert=require('node:assert/strict');
const d=JSON.parse(fs.readFileSync(process.argv[2]||'cases.json','utf8'));
const sha=x=>crypto.createHash('sha256').update(JSON.stringify(x)).digest('hex');
const len=x=>[...x].length;
function run(d){
const rows=[], panels=[[],[]];
for(const [i,c] of d.cases.entries()){
 assert.equal(c.cues.length,3); assert.equal(c.repeat.length,3); assert.equal(c.causal.length,3);
 const episodes={};
 for(const k of ['repeat','causal']){
 const turns=c.prefix.map(x=>[...x]); c.cues.forEach((q,j)=>turns.push(['human',q],['ai',c[k][j]])); turns.push(['human',c.end],['human','ありがとうございました']);
 episodes[k]=turns;
 rows.push({id:c.id,condition:k,turns,continuation_chars:c[k].reduce((a,x)=>a+len(x),0)});
 }
 for(let p=0;p<2;p++){
 const order=(i+p)%2===0?['repeat','causal']:['causal','repeat'];
 panels[p].push({id:c.id,scene:c.scene,A:episodes[order[0]],B:episodes[order[1]]});
 }
}
const sums=Object.fromEntries(['repeat','causal'].map(k=>[k,rows.filter(r=>r.condition===k).reduce((a,r)=>a+r.continuation_chars,0)]));
const metrics={scenes:d.cases.length,episodes:rows.length,new_ai_lines:rows.length*3,common_prefix_turns:d.cases.length*4,shared_cues:d.cases.length*3,panels:panels.length,comparison_slots:panels.flat().length,continuation_chars:sums,mean_chars:Object.fromEntries(Object.entries(sums).map(([k,v])=>[k,v/(d.cases.length*3)])),per_scene:d.cases.map(c=>({id:c.id,repeat:c.repeat.reduce((a,x)=>a+len(x),0),causal:c.causal.reduce((a,x)=>a+len(x),0)})),human_ratings:0,independent_judge_ratings:0,independent_model_calls:0,training:false,holdout:false,publish:false,input_sha256:sha(d),episode_sha256:sha(rows),panel_sha256:sha(panels)};
return {metrics,rows,panels};
}
if(require.main===module){const a=run(d),b=run(d);assert.deepEqual(a,b);console.log(JSON.stringify(a,null,2));}
module.exports={run};
