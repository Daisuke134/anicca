'use strict';
function analyze(rows){
const norm=s=>s.normalize("NFKC").replace(/[\p{P}\p{Z}\s]/gu,""),bad=x=>!norm(x.response)||/^(?:では){2}/u.test(norm(x.response));
const groups=new Map();for(const x of rows){const k=[x.id,x.split,x.input_sha].join("|");if(!groups.has(k))groups.set(k,{});const g=groups.get(k);if(g[x.arm])throw Error("duplicate");g[x.arm]=x;}
const policies=["base","balanced","role","balanced_then_base","balanced_then_role","role_then_base"],details=[];
for(const g of groups.values()){
for(const a of ["base","balanced","boke_only","tsukkomi_only"])if(!g[a]||g[a].role!==g.base.role||!Number.isFinite(g[a].seconds)||g[a].seconds<0||!Number.isFinite(g[a].nll))throw Error("unmatched");
const x=g.base;if(!["boke","tsukkomi"].includes(x.role)||x.split==="dev_general")continue;
const ra=x.role==="boke"?"boke_only":"tsukkomi_only",result={};
for(const p of policies){const [first,next]=p.split("_then_"),a=g[first==="role"?ra:first],b=next&&bad(a)?g[next==="role"?ra:next]:null,selected=b||a;result[p]={arm:selected.arm,retry:!!b,flag:bad(selected),seconds:a.seconds+(b?b.seconds:0),nll:selected.nll};}
details.push({id:x.id,split:x.split,role:x.role,input_sha:x.input_sha,result});}
const summarize=ds=>Object.fromEntries(policies.map(p=>{const v=ds.map(d=>d.result[p]),n=v.length,mean=k=>v.reduce((s,x)=>s+x[k],0)/n,sorted=v.map(x=>x.seconds).sort((a,b)=>a-b),q=f=>sorted[Math.ceil(n*f)-1];return[p,{n,retries:v.filter(x=>x.retry).length,remaining_flags:v.filter(x=>x.flag).length,mean_seconds:mean("seconds"),p50_seconds:q(.5),p95_seconds:q(.95),mean_reference_nll:mean("nll"),within_0_5_seconds:v.filter(x=>x.seconds<=.5).length,within_1_seconds:v.filter(x=>x.seconds<=1).length,within_1_5_seconds:v.filter(x=>x.seconds<=1.5).length,within_1_seconds_unflagged:v.filter(x=>x.seconds<=1&&!x.flag).length}]}));
const on=details.filter(d=>!d.split.endsWith("_off")),off=details.filter(d=>d.split.endsWith("_off"));return{rows:rows.length,matched_groups:groups.size,comedy_on:summarize(on),fresh_on:summarize(on.filter(d=>d.split.startsWith("fresh"))),fresh_off:summarize(off),details};
}
if(require.main===module){const fs=require('node:fs');console.log(JSON.stringify(analyze(fs.readFileSync(process.argv[2],'utf8').trim().split('\n').map(JSON.parse)),null,2));}
module.exports={analyze};
