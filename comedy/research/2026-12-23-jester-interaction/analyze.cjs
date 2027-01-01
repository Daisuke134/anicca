// Internal research only. Input: official Jester CSV rows 1001..2000, numeric ratings only.
function run(csv){
 const gauge=[5,7,8,13,15,16,17,18,19,20].map(x=>x-1), items=Array.from({length:100},(_,i)=>i).filter(i=>!gauge.includes(i));
 const rows=csv.trim().split(/\r?\n/).map((s,i)=>{const a=s.split(",").map(Number);if(a.length!==101||a.some(x=>!Number.isFinite(x))||a.slice(1).some(x=>x!==99&&(x< -10||x>10))||a[0]!==a.slice(1).filter(x=>x!==99).length)throw Error("bad row "+i);return a.slice(1)});
 if(rows.length!==1000)throw Error("expected 1000 rows");
 const complete=r=>gauge.every(j=>r[j]!==99), prior=rows.slice(0,300), fit=rows.slice(300,600).filter(complete), test=rows.slice(600).filter(complete), sig=x=>1/(1+Math.exp(-x));
 const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
 const mu=gauge.map(j=>mean(prior.filter(r=>r[j]!==99).map(r=>r[j])));
 const p=Array.from({length:100},(_,j)=>{const a=prior.filter(r=>r[j]!==99);return (1+a.filter(r=>r[j]>0).length)/(2+a.length)});
 const b=p.map(x=>Math.log(x/(1-x)));
 // Same two predeclared history features for both models: average and contrast of gauge halves.
 const f=r=>{const a=gauge.map((j,i)=>(r[j]-mu[i])/10),u=mean(a.slice(0,5)),v=mean(a.slice(5));return [(u+v)/2,(u-v)/2]};
 const examples=fit.map(r=>({r,x:f(r)})), dot=(w,x)=>w[0]*x[0]+w[1]*x[1];
 const pairs=examples.flatMap(e=>items.filter(j=>e.r[j]!==99).map(j=>({j,x:e.x,y:Number(e.r[j]>0)})));
 let shared=[0,0], trace=[];
 for(let t=0;t<150;t++){let g=[0,0],nll=0;for(const e of pairs){const p=sig(b[e.j]+dot(shared,e.x)),d=p-e.y;g[0]+=d*e.x[0];g[1]+=d*e.x[1];nll-=e.y*Math.log(p)+(1-e.y)*Math.log(1-p)}if(t===0||t===149)trace.push({step:t,shared_nll:nll/pairs.length});shared=shared.map((v,i)=>v-.5*(g[i]/pairs.length+.05*v))}
 const residual=Array.from({length:100},()=>[0,0]);let itrace=[];
 for(let t=0;t<150;t++){const g=Array.from({length:100},()=>[0,0]),n=Array(100).fill(0);let nll=0;for(const e of pairs){const p=sig(b[e.j]+dot(shared,e.x)+dot(residual[e.j],e.x)),d=p-e.y;g[e.j][0]+=d*e.x[0];g[e.j][1]+=d*e.x[1];n[e.j]++;nll-=e.y*Math.log(p)+(1-e.y)*Math.log(1-p)}if(t===0||t===149)itrace.push({step:t,interaction_nll:nll/pairs.length});for(const j of items)if(n[j])for(let i=0;i<2;i++)residual[j][i]-=.5*(g[j][i]/n[j]+.05*residual[j][i])}
 const ck={b,mu,shared,residual};const restored=JSON.parse(JSON.stringify(ck));if(JSON.stringify(ck)!==JSON.stringify(restored))throw Error("checkpoint roundtrip");
 const keys=["prior","shared","interaction","other"], metrics={};const people=[];
 for(let i=0;i<test.length;i++){const r=test[i],x=f(r),xo=f(test[(i+1)%test.length]), js=items.filter(j=>r[j]!==99), per={};if(!js.length)continue;
  for(const key of keys){let scores=js.map(j=>({j,y:Number(r[j]>0),rating:r[j],p:sig(restored.b[j]+(key==="prior"?0:dot(restored.shared,key==="other"?xo:x)+(key==="shared"?0:dot(restored.residual[j],key==="other"?xo:x))))}));let nll=0,brier=0,acc=0,auc=0,np=0;for(const s of scores){nll-=s.y*Math.log(s.p)+(1-s.y)*Math.log(1-s.p);brier+=(s.p-s.y)**2;acc+=Number((s.p>=.5)===Boolean(s.y))}
   const pos=scores.filter(s=>s.y),neg=scores.filter(s=>!s.y);for(const a of pos)for(const c of neg){auc+=a.p>c.p?1:a.p===c.p?.5:0;np++}
   scores.sort((a,c)=>c.p-a.p||a.j-c.j);const dcg=scores.slice(0,10).reduce((s,a,i)=>s+a.y/Math.log2(i+2),0),idcg=Array.from({length:Math.min(10,pos.length)},(_,i)=>1/Math.log2(i+2)).reduce((s,a)=>s+a,0);
   per[key]={n:scores.length,nll,brier,acc,auc:np?auc/np:null,ndcg:idcg?dcg/idcg:null,top:scores[0].y,top_rating:scores[0].rating,top_id:scores[0].j,regret:Math.max(...scores.map(s=>s.rating))-scores[0].rating}
  }people.push(per)
 }
 function aggregate(key,idx){const a=idx.map(i=>people[i][key]),n=a.reduce((s,x)=>s+x.n,0);return {n,nll:a.reduce((s,x)=>s+x.nll,0)/n,brier:a.reduce((s,x)=>s+x.brier,0)/n,accuracy:a.reduce((s,x)=>s+x.acc,0)/n,person_auc:mean(a.filter(x=>x.auc!==null).map(x=>x.auc)),ndcg10:mean(a.filter(x=>x.ndcg!==null).map(x=>x.ndcg)),top1_positive:mean(a.map(x=>x.top)),top1_rating:mean(a.map(x=>x.top_rating)),rating_regret:mean(a.map(x=>x.regret))}}
 const idx=people.map((_,i)=>i);for(const key of keys)metrics[key]=aggregate(key,idx);
 let seed=20261223;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};const boot=[];
 for(let t=0;t<2000;t++){const ids=idx.map(()=>Math.floor(rand()*idx.length)),a=aggregate("interaction",ids),c=aggregate("shared",ids),o=aggregate("other",ids);boot.push([a.nll-c.nll,a.ndcg10-c.ndcg10,a.top1_rating-c.top1_rating,a.nll-o.nll])}
 const ci=Array.from({length:4},(_,i)=>{const a=boot.map(x=>x[i]).sort((a,b)=>a-b);return [a[49],a[1949]]});
 return {source:"BerkeleyAutomation/jester master CSV Dataset 1",split:{prior:"1001-1300",fit:"1301-1600",test:"1601-2000",prior_users:prior.length,fit_users:fit.length,test_users:people.length,fit_queries:pairs.length,query_items:items.length},settings:{support:gauge.map(j=>j+1),steps:150,lr:.5,l2:.05,bootstrap:2000,seed:20261223,positive:"rating > 0",other:"cyclic next test row",feature:"gauge half mean and contrast"},trace,itrace,metrics,ci_names:["interaction-shared NLL","interaction-shared NDCG10","interaction-shared top1 rating","interaction-other NLL"],ci,changed_top1:people.filter(r=>r.interaction.top_id!==r.shared.top_id).length,shared_changed_top1:people.filter(r=>r.shared.top_id!==r.prior.top_id).length,checkpoint:"JSON memory roundtrip only; no weights redistributed",new_people_rows:true,new_items:false,independent_holdout:false};
}
if(typeof module!=="undefined"){module.exports=run;if(require.main===module){const fs=require("fs");const csv=fs.readFileSync(process.argv[2],"utf8").trim().split(/\r?\n/).slice(1000,2000).join("\n");console.log(JSON.stringify(run(csv),null,2))}}
