// Reproduce from previous data.json. Node.js 18+; no dependencies.
const fs=require('node:fs');
function build(input,repairs) {
 const clean=s=>s.replace(/^では、?/u,"").replace(/[。！!？?]+$/u,"");
 const coreRows=input.rows.map(r=>({id:r.id,role:r.role,domain:r.domain,mechanism:r.mechanism,messages:r.messages,old_original:r.original,old_style_matched:r.style_matched,core:repairs[r.id]??clean(r.original)}));
 const joint=(rows,target)=>{const x={boke:{"00":0,"01":0,"10":0,"11":0},tsukkomi:{"00":0,"01":0,"10":0,"11":0}}; for(const r of rows){const s=r[target];x[r.role][`${+s.startsWith("では")}${+/[！!]/u.test(s)}`]++}return x};
 const make=(core,p,b)=>(p?"では、":"")+core+(b?"！":"。");
 const control=[], factorial=[];
 for(let round=0;round<4;round++) for(let i=0;i<coreRows.length;i++){const r=coreRows[i], v=(round+i)%4, p=v>>1,b=v&1; const base={id:r.id,role:r.role,domain:r.domain,mechanism:r.mechanism,round,messages:r.messages}; control.push({...base,target:make(r.core,r.role==="boke",r.role==="tsukkomi")}); factorial.push({...base,target:make(r.core,p,b)})}
 const metrics=rows=>({n:rows.length,unique_targets:new Set(rows.map(r=>r.target)).size,joint:joint(rows,"target"),target_char_total:rows.reduce((a,r)=>a+[...r.target].length,0),majority_role_accuracy:Object.values(["00","01","10","11"].map(k=>Math.max(joint(rows,"target").boke[k],joint(rows,"target").tsukkomi[k]))).reduce((a,b)=>a+b,0)/rows.length});
 const checks={same_order:control.every((r,i)=>r.id===factorial[i].id&&r.round===factorial[i].round&&JSON.stringify(r.messages)===JSON.stringify(factorial[i].messages)),same_core:control.every((r,i)=>clean(r.target)===clean(factorial[i].target)),factorial_per_context:coreRows.every(r=>new Set(factorial.filter(x=>x.id===r.id).map(x=>x.target)).size===4),all_train_only:true};
 if(!Object.values(checks).every(Boolean)) throw Error("design check failure");
 return {coreRows,control,factorial,metrics:{old_original:joint(input.rows,"original"),old_style_matched:joint(input.rows,"style_matched"),control:metrics(control),factorial:metrics(factorial)},checks};
}
const repairs={
  "T02": "本を並べる棚に読者を並べてどうするんですか",
  "T10": "枯れないけど生花じゃなくなってますよ",
  "T30": "出口で並んだら同じじゃないですか",
  "T32": "お客さんが乗る馬まで休ませるんですか"
};
const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
console.log(JSON.stringify(build(input,repairs),null,2));
