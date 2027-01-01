// Read frozen source JSONL path from argv[2]. No network or model invocation.
const fs=require("node:fs");
function analyze(rows){
 const m=new Map();for(const r of rows){if(!m.has(r.id))m.set(r.id,{});const g=m.get(r.id);if(g[r.arm])throw Error("duplicate");g[r.arm]=r;}
 const groups=[...m.values()].map(g=>{let b=g.base;for(const arm of ["base","balanced","boke_only","tsukkomi_only"]){let r=g[arm];if(!r||r.input_sha!==b.input_sha||r.target!==b.target||r.role!==b.role||r.split!==b.split||!Number.isFinite(r.nll))throw Error("mismatch "+b.id);}return {id:b.id,role:b.role,split:b.split,g};});
 const one=(gs,mode)=>{const data=gs.map(({id,role,g})=>{const right=g[role+"_only"],wrong=mode==="swap"?g[(role==="boke"?"tsukkomi":"boke")+"_only"]:g[mode];return {id,role,right:right.nll,replacement:wrong.nll,unified:g.balanced.nll,penalty:wrong.nll-right.nll,right_response:right.response,replacement_response:wrong.response};});
 const n=data.length, start=data.reduce((s,x)=>s+x.right-x.unified,0), sorted=[...data].sort((a,b)=>b.penalty-a.penalty);
 const curve=[];for(let k=0;k<=n;k++){let max=(start+sorted.slice(0,k).reduce((s,x)=>s+x.penalty,0))/n,min=(start+sorted.slice(n-k).reduce((s,x)=>s+x.penalty,0))/n;let total=0,beats=0,ties=0,repeatCounts=0;const repeat=s=>/^ではでは/.test(s.trim());
 if(n<=8||k<=4||k===n){const rec=(i,left,sum,selected)=>{if(!left){total++;const v=start+sum;if(v<-1e-10)beats++;else if(Math.abs(v)<=1e-10)ties++;repeatCounts+=data.filter((x,j)=>repeat(selected.includes(j)?x.replacement_response:x.right_response)).length;return;}for(let j=i;j<=n-left;j++)rec(j+1,left-1,sum+data[j].penalty,[...selected,j]);};rec(0,k,0,[]);}
 curve.push({k,min,max,total:total||null,beats:total?beats:null,ties:total?ties:null,win_fraction:total?beats/total:null,mean_repeated_prefix_rate:total?repeatCounts/(n*total):null});}
 return {n,delta_correct:start/n,curve,first_worst_loss:curve.find(x=>x.max>1e-10)?.k??null,most_costly:sorted.slice(0,3),rows:data};};
 const all=groups.filter(x=>x.role!=="general"&&!x.id.endsWith("-off"));const on=all.filter(x=>x.id.startsWith("FRESH"));const off=groups.filter(x=>x.id.endsWith("-off"));
 return {rows:rows.length,groups:groups.length,results:Object.fromEntries([["all24",all],["fresh_on",on],["fresh_off",off]].map(([key,gs])=>[key,Object.fromEntries(["swap","balanced","base"].map(mode=>[mode,one(gs,mode)]))]))};
}
const rows=fs.readFileSync(process.argv[2],"utf8").trim().split("\n").map(JSON.parse);
console.log(JSON.stringify(analyze(rows),null,2));
