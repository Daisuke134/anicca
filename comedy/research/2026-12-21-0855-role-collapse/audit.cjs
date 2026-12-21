// Recompute on pinned source files: node audit.cjs public-outputs.jsonl data.json
const fs=require('node:fs');
function audit(outputs,data){
 const rows=outputs.trim().split("\n").map(JSON.parse); const arms=["base","boke_only","tsukkomi_only","balanced"]; const ids=data.dev.filter(x=>/^fresh_(boke|tsukkomi)$/.test(x.split)).map(x=>x.id);
 const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
 const norm=s=>s.trim().replace(/[。！？!?、，,\s]/gu,"");
 const dewa=s=>/^では/.test(s.trim()); const double=s=>/^では[、。\s]*では/.test(s.trim());
 const out={n_public_rows:rows.length,ids,arms:{},paired:[],train:{},base_contrast:[],limitations:["retrospective development only","not human ratings","full Skill output withheld, not compared","prefix measures are narrow surface diagnostics, not semantic role adherence"]};
 if(rows.length!==144||ids.length!==8)throw Error("unexpected source count");
 for(const arm of arms){
  const groups={};const rr=rows.filter(x=>x.arm===arm); if(rr.length!==36)throw Error("arm count");
  for(const role of ["boke","tsukkomi"]){
   const pairs=ids.filter(id=>id.startsWith(role==="boke"?"FRESH-B":"FRESH-T")).map(id=>{
    const on=rr.filter(x=>x.id===id),off=rr.filter(x=>x.id===id+"-off");if(on.length!==1||off.length!==1||on[0].target!==off[0].target||on[0].input_sha===off[0].input_sha)throw Error("pair mismatch");
    const a=on[0],b=off[0];return {arm,role,id,on:a.response,off:b.response,on_nll:a.nll,off_nll:b.nll,delta_nll:a.nll-b.nll,exact_same:a.response===b.response,normalized_same:norm(a.response)===norm(b.response),on_prefix:dewa(a.response),off_prefix:dewa(b.response),on_double:double(a.response),off_double:double(b.response),on_input_sha:a.input_sha,off_input_sha:b.input_sha};
   });out.paired.push(...pairs);groups[role]={n:pairs.length,exact_same:pairs.filter(x=>x.exact_same).length,normalized_same:pairs.filter(x=>x.normalized_same).length,on_prefix:pairs.filter(x=>x.on_prefix).length,off_prefix:pairs.filter(x=>x.off_prefix).length,on_double:pairs.filter(x=>x.on_double).length,off_double:pairs.filter(x=>x.off_double).length,on_nll:mean(pairs.map(x=>x.on_nll)),off_nll:mean(pairs.map(x=>x.off_nll)),delta_nll:mean(pairs.map(x=>x.delta_nll)),nll_on_better:pairs.filter(x=>x.delta_nll<0).length};
  }out.arms[arm]=groups;
  if(arm!=="base"){const train=data.train.filter(x=>data.arms[arm].includes(x.id));out.train[arm]={n:train.length,roles:{}};for(const role of ["boke","tsukkomi"]){const t=train.filter(x=>x.role===role);out.train[arm].roles[role]={n:t.length,dewa_prefix:t.filter(x=>dewa(x.target)).length,exclamation:t.filter(x=>/[！!]/.test(x.target)).length};}
  for(const role of ["boke","tsukkomi"]){const aa=out.paired.filter(x=>x.arm===arm&&x.role===role);const bb=out.paired.filter(x=>x.arm==="base"&&x.role===role);const z=aa.map(x=>{const b=bb.find(y=>y.id===x.id);if(x.on_input_sha!==b.on_input_sha||x.off_input_sha!==b.off_input_sha)throw Error("cross-arm mismatch");return {id:x.id,nll_improved:x.on_nll<b.on_nll,new_double:x.on_double&&!b.on_double}});out.base_contrast.push({arm,role,n:z.length,nll_improved:z.filter(x=>x.nll_improved).length,new_double:z.filter(x=>x.new_double).length,both:z.filter(x=>x.nll_improved&&x.new_double).length});}
  }
 }return out;
}
console.log(JSON.stringify(audit(fs.readFileSync(process.argv[2],'utf8'),JSON.parse(fs.readFileSync(process.argv[3],'utf8'))),null,2));
