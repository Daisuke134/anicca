'use strict';
const fs=require('node:fs');
function analyze(rows){
 const groups=new Map();for(const row of rows){const k=row.id;if(!groups.has(k))groups.set(k,{});const g=groups.get(k);if(g[row.arm])throw Error("duplicate");g[row.arm]=row;}
 const arms=["base","boke_only","tsukkomi_only","balanced"];const cases=[...groups.values()].map(g=>{for(const a of arms){if(!g[a]||g[a].input_sha!==g.base.input_sha||g[a].target!==g.base.target||g[a].role!==g.base.role||!Number.isFinite(g[a].nll))throw Error("unmatched");}const r=g.base.role,correct=r==="boke"?"boke_only":r==="tsukkomi"?"tsukkomi_only":"base",wrong=r==="boke"?"tsukkomi_only":r==="tsukkomi"?"boke_only":"balanced";return {id:g.base.id,split:g.base.split,role:r,correct,wrong,loss:Object.fromEntries(arms.map(a=>[a,g[a].nll])),response:Object.fromEntries(arms.map(a=>[a,g[a].response]))};});
 const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
 function stats(c){let n=c.length,good=mean(c.map(x=>x.loss[x.correct])),bad=mean(c.map(x=>x.loss[x.wrong])),unified=mean(c.map(x=>x.loss.balanced)),base=mean(c.map(x=>x.loss.base));const threshold=(unified-good)/(bad-good);return {n,good,bad,unified,base,wrong_role_penalty:bad-good,break_even_wrong_probability:threshold,curve:[0,.05,.1,.15,.2,.25,.5,1].map(q=>({q,nll:good+q*(bad-good),delta_vs_unified:good+q*(bad-good)-unified})),fallback_to_base:[0,.1,.2,.5,1].map(q=>({q,nll:good+q*(base-good)}))};}
 const on=cases.filter(x=>x.role!=="general"&&!x.split.endsWith("_off")),fresh=on.filter(x=>x.split.startsWith("fresh")),off=cases.filter(x=>x.split.endsWith("_off"));
 let state=1358;function rand(){state=(Math.imul(1664525,state)+1013904223)>>>0;return state/4294967296;}
 function boot(c){const strata=["boke","tsukkomi"].map(r=>c.filter(x=>x.role===r));const ds=[],ts=[];for(let i=0;i<5000;i++){const sample=strata.flatMap(s=>s.map(()=>s[Math.floor(rand()*s.length)]));let a=stats(sample);ds.push(a.good-a.unified);if(a.bad>a.good)ts.push(a.break_even_wrong_probability);}const quant=a=>{a.sort((x,y)=>x-y);return [a[Math.floor(.025*(a.length-1))],a[Math.floor(.975*(a.length-1))]]};return {draws:5000,seed:1358,delta_ci:quant(ds),threshold_ci:quant(ts),threshold_draws:ts.length};}
 const general=cases.filter(x=>x.role==="general").map(x=>({id:x.id,nll:x.loss,response:x.response}));
 return {source_rows:rows.length,matched_groups:cases.length,comedy_on:stats(on),boke_on:stats(on.filter(x=>x.role==="boke")),tsukkomi_on:stats(on.filter(x=>x.role==="tsukkomi")),fresh_on:stats(fresh),fresh_off:stats(off),bootstrap_on:boot(on),bootstrap_fresh:boot(fresh),general,cases};
}
const rows=fs.readFileSync(process.argv[2],'utf8').trim().split('\n').map(JSON.parse);console.log(JSON.stringify(analyze(rows),null,2));
