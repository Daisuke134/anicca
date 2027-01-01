"use strict";
// node audit.cjs path/to/public-outputs.jsonl
const fs=require('node:fs');
function analyze(raw){
 const rows=raw.trim().split("\n").map(JSON.parse);
 const arms=["base","boke_only","tsukkomi_only","balanced"];
 const on=rows.filter(r=>["fresh_boke","fresh_tsukkomi"].includes(r.split));
 const off=rows.filter(r=>["fresh_boke_off","fresh_tsukkomi_off"].includes(r.split));
 if(on.length!==32||off.length!==32)throw Error("expected 32 paired inputs");
 const pairs=on.map(a=>{const match=off.filter(b=>b.id===a.id+"-off"&&b.arm===a.arm);if(match.length!==1)throw Error("bad pairing");const b=match[0];if(a.target!==b.target||a.role!==b.role||a.input_sha===b.input_sha)throw Error("bad target/role/hash");
 return {id:a.id,arm:a.arm,role:a.role,on:a.response,off:b.response,nll_on:a.nll,nll_off:b.nll,delta:a.nll-b.nll,changed:a.response!==b.response,repeat_on:/^ではでは/.test(a.response),repeat_off:/^ではでは/.test(b.response),hash_on:a.input_sha,hash_off:b.input_sha};});
 const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
 const summary=p=>({n:p.length,mean_nll_on:mean(p.map(x=>x.nll_on)),mean_nll_off:mean(p.map(x=>x.nll_off)),mean_delta:mean(p.map(x=>x.delta)),nll_better:p.filter(x=>x.delta<0).length,changed:p.filter(x=>x.changed).length,nll_better_and_changed:p.filter(x=>x.delta<0&&x.changed).length,repeat_on:p.filter(x=>x.repeat_on).length,repeat_off:p.filter(x=>x.repeat_off).length,repeat_added:p.filter(x=>x.repeat_on&&!x.repeat_off).length,repeat_removed:p.filter(x=>!x.repeat_on&&x.repeat_off).length});
 const ids=[...new Set(pairs.map(x=>x.id))].sort();if(ids.length!==8||ids.some(id=>pairs.filter(p=>p.id===id).length!==4))throw Error("bad clusters");
 const d=ids.map(id=>mean(pairs.filter(p=>p.id===id).map(p=>p.delta)));
 const obs=mean(d);let extreme=0;for(let mask=0;mask<256;mask++){let v=mean(d.map((x,i)=>x*((mask>>i)&1?1:-1)));if(Math.abs(v)>=Math.abs(obs)-1e-12)extreme++;}
 const byArm=Object.fromEntries(arms.map(a=>[a,summary(pairs.filter(p=>p.arm===a))]));
 return {source_n:rows.length,paired_rows:64,clusters:8,overall:summary(pairs),byArm,cluster_delta:Object.fromEntries(ids.map((id,i)=>[id,d[i]])),signflip_sensitivity:{extreme,total:256,two_sided:extreme/256,assumption:"exploratory symmetry of cluster contrasts; not randomized or independent holdout"},pairs};
}
const raw=fs.readFileSync(process.argv[2],'utf8');
const crypto=require('node:crypto');
const sha=crypto.createHash('sha1').update(Buffer.concat([Buffer.from('blob '+Buffer.byteLength(raw)+'\0'),Buffer.from(raw)])).digest('hex');
if(sha!=='f576bb5708693c5f63b9b4e0cee5ec4cae174878')throw Error('source SHA mismatch: '+sha);
console.log(JSON.stringify(analyze(raw),null,2));
