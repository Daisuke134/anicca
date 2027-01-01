// Reproduce from upstream files obtained with the stated blob SHAs; do not redistribute candidate texts.
const fs=require('node:fs');
const names=["harena","reddit","scale"];
const ranges=[[1,4801],[24002,28801],[48002,52801]];
const models=names.map(name=>{const z=JSON.parse(fs.readFileSync('calibration_results_pairwise_'+name+'.json','utf8')).models.LogisticRegression;return {name,indices:z.feature_selection.selected_indices,weights:z.final_model.weights,bias:z.final_model.bias,mean:z.final_model.scaler?.mean??null,scale:z.final_model.scaler?.scale??null,sourceTestSize:z.final_model.test_size,sourceTestAccuracy:z.final_model.test_accuracy};});
const lines=fs.readFileSync('task-a-en.pairwise_features.json','utf8').split(/\r?\n/);
const rows=ranges.flatMap(([a,b])=>JSON.parse('['+lines.slice(a-1,b).join('\n').trim().replace(/^\[/,'').replace(/,\s*$/,'')+']')).map((r,i)=>({i,id:r.id,x:r.merged_decomposition}));
function analyze(models,rows){
  const sigmoid=z=>1/(1+Math.exp(-z));
  const logit=(m,x)=>m.bias+m.indices.reduce((s,j,k)=>s+m.weights[k]*(m.mean?(x[j]-m.mean[k])/m.scale[k]:x[j]),0);
  const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
  const outputs=rows.map(r=>{if(r.x.length!==17||r.x.some(x=>!Number.isFinite(x)||x<0||x>1))throw Error("bad features");return {i:r.i,id:r.id,p:models.map(m=>{const a=logit(m,r.x),b=logit(m,r.x.map(x=>1-x));return [sigmoid(a),sigmoid(b),sigmoid((a-b)/2)]})}});
  const stats=models.map((m,i)=>{const p=outputs.map(r=>r.p[i]);const errs=p.map(([a,b])=>Math.abs(a+b-1));const eff=logit(m,Array(17).fill(.5));return {name:m.name,sourceTestAccuracy:m.sourceTestAccuracy,sourceTestSize:m.sourceTestSize,neutralProbability:sigmoid(eff),meanSwapError:avg(errs),maxSwapError:Math.max(...errs),sameSide:p.filter(([a,b])=>(a>.5&&b>.5)||(a<.5&&b<.5)).length,neutralTie:p.filter(([a,b])=>a===.5||b===.5).length,originalVsCorrectedFlips:p.filter(([a,b,c])=>(a>.5)!==(c>.5)).length,correctedMeanSwapError:avg(p.map(([a,b,c])=>Math.abs(c+sigmoid(-Math.log(c/(1-c)))-1)))}});
  const agreements=[];for(let i=0;i<models.length;i++)for(let j=i+1;j<models.length;j++){agreements.push({a:models[i].name,b:models[j].name,original:outputs.filter(r=>(r.p[i][0]>.5)===(r.p[j][0]>.5)).length,corrected:outputs.filter(r=>(r.p[i][2]>.5)===(r.p[j][2]>.5)).length})}
  return {n:rows.length,groups:[...new Set(rows.map(r=>r.id))],forwardEvaluations:rows.length*models.length*2,stats,agreements,outputs:outputs.map(r=>({...r,p:r.p.map(p=>p.map(x=>Number(x.toFixed(8))))}))};
}
console.log(JSON.stringify(analyze(models,rows),null,2));
