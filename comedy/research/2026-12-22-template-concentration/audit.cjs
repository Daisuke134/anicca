// Node.js standard library; pinned JSONL required.
function analyze(rows){
 const arms=["base","boke_only","tsukkomi_only","balanced"];
 if(rows.length!==144||new Set(rows.map(r=>r.arm+"|"+r.id)).size!==144)throw Error("unexpected rows");
 const norm=s=>s.normalize("NFKC").replace(/[\p{P}\p{Z}\s]/gu,"");
 const groups={primary:rows.filter(r=>!r.id.endsWith("-off")),fresh_on:rows.filter(r=>r.id.startsWith("FRESH-")&&!r.id.endsWith("-off")),fresh_off:rows.filter(r=>r.id.endsWith("-off"))};
 function summary(a){
  const strs=a.map(r=>norm(r.response)), chars=strs.map(s=>[...s]);let pairs=0,exact=0;const prefixes={2:0,4:0,8:0};let sameRolePairs=0,sameRoleExact=0;
  for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++){
   if(a[i].id.replace(/-off$/,"")===a[j].id.replace(/-off$/,""))continue;
   pairs++;if(strs[i]===strs[j])exact++;
   if(a[i].role===a[j].role){sameRolePairs++;if(strs[i]===strs[j])sameRoleExact++}
   for(const k of [2,4,8])if(chars[i].slice(0,k).join("")===chars[j].slice(0,k).join(""))prefixes[k]++;
  }
  const counts=new Map();for(const s of strs)counts.set(s,(counts.get(s)||0)+1);
  return {n:a.length,meanNll:a.reduce((s,r)=>s+r.nll,0)/a.length,unique:counts.size,pairs,exact,prefixes,sameRolePairs,sameRoleExact,repeatPrefix:strs.filter(s=>s.startsWith("ではでは")).length,duplicates:[...counts].filter(x=>x[1]>1).sort((a,b)=>b[1]-a[1]),meanChars:chars.reduce((s,x)=>s+x.length,0)/a.length}
 }
 return Object.fromEntries(Object.entries(groups).map(([g,a])=>{
  for(const arm of arms){const v=a.filter(r=>r.arm===arm);if(v.length!==(g==="primary"?28:8))throw Error("arm count");for(const row of v){const b=a.find(r=>r.arm==="base"&&r.id===row.id);if(!b||b.input_sha!==row.input_sha||b.role!==row.role||b.target!==row.target)throw Error("mismatch")}}
  return [g,Object.fromEntries(arms.map(arm=>[arm,summary(a.filter(r=>r.arm===arm))]))]
 }))
}
const fs=require("node:fs");const rows=fs.readFileSync(process.argv[2],"utf8").trim().split("\n").map(JSON.parse);console.log(JSON.stringify(analyze(rows),null,2));
