function analyze(data){
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
const panels=[["a-en","a-es","a-zh"],["a-en","a-es","a-zh","b1","b2"]];
return panels.map(tasks=>{
const ids=data[tasks[0]].map(x=>x.system).filter(s=>tasks.every(t=>data[t].some(x=>x.system===s))).sort();
const raw=Object.fromEntries(tasks.map(t=>[t,Object.fromEntries(data[t].map(x=>[x.system,x.rating]))]));
const d=(t,s)=>raw[t][s]-raw[t].baseline;
const folds=tasks.map(t=>{
const train=tasks.filter(u=>u!==t);
const test=ids.filter(s=>s!=="baseline");
const pred=Object.fromEntries(ids.map(s=>[s,mean(train.map(u=>d(u,s)))]));
const pick=[...ids].sort((a,b)=>pred[b]-pred[a]||a.localeCompare(b))[0];
const oracle=Math.max(...ids.map(s=>d(t,s)));
const metrics={};for(const weight of [0,.5,1]){
const errors=test.map(s=>weight*pred[s]-d(t,s));
metrics[weight]={mae:mean(errors.map(Math.abs)),rmse:Math.sqrt(mean(errors.map(x=>x*x)))};
}
let correct=0,n=0;for(let i=0;i<ids.length;i++)for(let j=i+1;j<ids.length;j++){let a=ids[i],b=ids[j];let y=Math.sign(d(t,a)-d(t,b)),p=Math.sign(pred[a]-pred[b]);if(y!==0){correct+=p===0?.5:Number(y===p);n++}}
return {task:t,n:test.length,pick,pick_delta:d(t,pick),baseline_delta:0,oracle_delta:oracle,regret:oracle-d(t,pick),baseline_regret:oracle,metrics,concordant:correct,pairs:n};
});
return {tasks,n_systems:ids.length,folds,mean_pick_delta:mean(folds.map(f=>f.pick_delta)),mean_baseline_regret:mean(folds.map(f=>f.baseline_regret)),mean_transfer_regret:mean(folds.map(f=>f.regret)),mae:Object.fromEntries([0,.5,1].map(w=>[w,mean(folds.map(f=>f.metrics[w].mae))])),concordance:folds.reduce((s,f)=>s+f.concordant,0)/folds.reduce((s,f)=>s+f.pairs,0)};
});
}
if(typeof module!=="undefined"){module.exports=analyze;if(require.main===module){const fs=require("fs"),path=require("path");const root=process.argv[2];if(!root)throw Error("usage: node analyze.cjs /path/to/official/scores");const data=Object.fromEntries(["a-en","a-es","a-zh","b1","b2"].map(t=>[t,JSON.parse(fs.readFileSync(path.join(root,t+".json"),"utf8"))]));console.log(JSON.stringify(analyze(data),null,2));}}
