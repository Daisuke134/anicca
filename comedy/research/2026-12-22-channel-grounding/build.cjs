// Rebuild development packet from receipt.json. No model calls or human ratings.
const fs=require('node:fs');
const path=require('node:path');
function build(cases){
 const assert=(v,msg)=>{if(!v)throw Error(msg)};
 const sources=["conditional","reported","photo"];
 const contexts=["unknown","reported","photo"];
 const review=[],key=[];
 for(let i=0;i<cases.length;i++){
  const c=cases[i];assert(c.candidates.length===3&&c.candidates.every(x=>x.endsWith(c.payoff)),c.id+" payoff mismatch");
  for(let j=0;j<3;j++){
   const ctx=contexts[j],id=c.id+"-"+ctx;
   const human=ctx==="unknown"?c.unknown:ctx==="reported"?c.reported:c.visual;
   const order=[0,1,2].map(k=>(k+i+j)%3);
   review.push({id,scene:c.scene,role:c.role,goal:c.goal,belief:c.belief,opening:c.opening,human,channel:ctx==="photo"?"fictional authorized image-description fixture plus audio":"audio only",fixture:ctx==="photo"?c.fixture:null,options:order.map((k,p)=>({id:["A","B","C"][p],text:c.candidates[k]})),human_funniness:null});
   key.push({id,context:ctx,options:order.map((k,p)=>({id:["A","B","C"][p],source:sources[k],attribution:sources[k]==="conditional"?"conditional_no_observation_claim":sources[k]===ctx?"source_supported_by_fixture":"source_unsupported_by_fixture"}))});
  }
 }
 const counts={conditional_no_observation_claim:0,source_supported_by_fixture:0,source_unsupported_by_fixture:0};
 const position={conditional:[0,0,0],reported:[0,0,0],photo:[0,0,0]};
 for(const r of key)for(let i=0;i<3;i++){counts[r.options[i].attribution]++;position[r.options[i].source][i]++}
 const unique=new Set(cases.flatMap(c=>c.candidates)).size;
 assert(unique===18,"unique candidate mismatch");assert(review.length===18&&key.length===18,"row count mismatch");
 assert(Object.values(position).every(x=>x.every(n=>n===6)),"position imbalance");
 const chars=Object.fromEntries(sources.map((s,k)=>[s,cases.reduce((n,c)=>n+[...c.candidates[k]].length,0)]));
 const metrics={families:cases.length,roles:{boke:cases.filter(x=>x.role==="boke").length,tsukkomi:cases.filter(x=>x.role==="tsukkomi").length},contexts:review.length,unique_authored_lines:unique,presentations:review.length*3,counts,position,chars_by_source:chars,exact_shared_payoff_families:cases.filter(c=>c.candidates.every(x=>x.endsWith(c.payoff))).length,independent_human_votes:0,independent_judge_votes:0,native_inference:0,training_steps:0};
 return {metrics,review,key};
}
const data=JSON.parse(fs.readFileSync(path.join(__dirname,'receipt.json'),'utf8'));
const rebuilt=build(data.cases);
for(const k of ['metrics','review','key']) if(JSON.stringify(rebuilt[k])!==JSON.stringify(data[k])) throw Error('mismatch '+k);
console.log(JSON.stringify(rebuilt.metrics,null,2));
