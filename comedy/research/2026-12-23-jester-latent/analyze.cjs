/* Research only; no raw data or weights redistributed. Goldberg et al. (2001), Eigentaste. */
const run=function run(csv){
 const rows=csv.trim().split(/\r?\n/).map((s,i)=>{const a=s.split(",").map(Number);if(a.length!==101||a.some(x=>!Number.isFinite(x))||a.slice(1).some(x=>x!==99&&(x< -10||x>10))||a[0]!==a.slice(1).filter(x=>x!==99).length)throw Error("bad row "+i);return a.slice(1)});
 if(rows.length!==1000)throw Error("expected 1000 rows");
 const gauge=[5,7,8,13,15,16,17,18,19,20].map(j=>j-1),complete=r=>gauge.every(j=>r[j]!==99),prior=rows.slice(0,300),train=rows.slice(300,600),dev=rows.slice(600,700).filter(complete),test=rows.slice(700).filter(complete);
 const ids=Array.from({length:100},(_,i)=>i), cold=[1,10,22,33,44,55,66,77,88,99].map(j=>j-1), known=ids.filter(j=>!cold.includes(j)), query=known.filter(j=>!gauge.includes(j)),mean=a=>a.reduce((s,v)=>s+v,0)/a.length,dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),sig=x=>1/(1+Math.exp(-x));
 const global=mean(prior.flatMap(r=>known.filter(j=>r[j]!==99).map(j=>r[j]))),mu=ids.map(j=>cold.includes(j)?global:mean(prior.filter(r=>r[j]!==99).map(r=>r[j])));
 let seed=20261223;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const dim=4, ridge=2;
 function fit(xs,ys,reg,d){let A=Array.from({length:d},(_,i)=>Array.from({length:d+1},(_,j)=>i===j?reg:0));for(let k=0;k<xs.length;k++)for(let i=0;i<d;i++){for(let j=0;j<d;j++)A[i][j]+=xs[k][i]*xs[k][j];A[i][d]+=xs[k][i]*ys[k]}
 for(let i=0;i<d;i++){let p=i;for(let j=i+1;j<d;j++)if(Math.abs(A[j][i])>Math.abs(A[p][i]))p=j;[A[p],A[i]]=[A[i],A[p]];let v=A[i][i];if(Math.abs(v)<1e-12)throw Error("singular");for(let j=i;j<=d;j++)A[i][j]/=v;for(let k=0;k<d;k++)if(k!==i){v=A[k][i];for(let j=i;j<=d;j++)A[k][j]-=v*A[i][j]}}return A.map(r=>r[d])}
 let V=ids.map(j=>cold.includes(j)?Array(dim).fill(0):Array.from({length:dim},()=>.1*(rnd()-.5))),U=[],trace=[];
 const obs=train.map(r=>known.filter(j=>r[j]!==99)), byItem=ids.map(j=>train.map((r,u)=>r[j]!==99?u:-1).filter(u=>u>=0));
 for(let t=0;t<20;t++){U=train.map((r,u)=>fit(obs[u].map(j=>V[j]),obs[u].map(j=>(r[j]-mu[j])/5),ridge,dim));for(const j of known){const us=byItem[j];V[j]=fit(us.map(u=>U[u]),us.map(u=>(train[u][j]-mu[j])/5),ridge,dim)}let se=0,n=0;for(let u=0;u<train.length;u++)for(const j of obs[u]){se+=((train[u][j]-mu[j])/5-dot(U[u],V[j]))**2;n++}trace.push(Math.sqrt(se/n)*5)}
 // Serialize only the numeric parameters in memory; independent scoring function uses parsed object.
 const ck={mu,V,gauge,known,cold,query,dim,ridge,global},serialized=JSON.stringify(ck),restored=JSON.parse(serialized);
 const modes=["prior","bias","als","other_als"];
 function scores(model,r,other,k,mode){const h=gauge.slice(0,k), donor=mode==="other_als"?other:r, vals=h.map(j=>(donor[j]-model.mu[j])/5),z=fit(h.map(j=>model.V[j]),vals,model.ridge,model.dim),bias=vals.reduce((s,v)=>s+v,0)/(k+model.ridge);return ids.map(j=>model.mu[j]+5*(mode==="prior"?0:mode==="bias"?bias:dot(z,model.V[j])))}
 const metrics={}; for(const k of [0,1,5,10]){let per={};for(const mode of modes){
 const calrows=dev.flatMap((r,u)=>{const s=scores(restored,r,dev[(u+1)%dev.length],k,mode);return query.filter(j=>r[j]!==99).map(j=>[s[j]/5,Number(r[j]>0)])});let a=0,b=1;for(let t=0;t<150;t++){let g=0,h=0;for(const [v,y] of calrows){const d=sig(a+b*v)-y;g+=d;h+=d*v}a-=.2*g/calrows.length;b=Math.max(.001,b-.2*h/calrows.length)}
 const pp=[];let n=0,mae=0,nll=0,br=0, coldN=0,coldMAE=0;
 for(let u=0;u<test.length;u++){const r=test[u],s=scores(restored,r,test[(u+1)%test.length],k,mode),js=query.filter(j=>r[j]!==99);for(const j of js){let p=sig(a+b*s[j]/5),y=Number(r[j]>0);n++;mae+=Math.abs(s[j]-r[j]);nll-=y*Math.log(p)+(1-y)*Math.log(1-p);br+=(p-y)**2}for(const j of cold.filter(j=>r[j]!==99)){coldN++;coldMAE+=Math.abs(s[j]-r[j])}const ordered=js.slice().sort((a,b)=>s[b]-s[a]||a-b);if(!ordered.length)continue;let top=ordered[0],idcg=js.slice().sort((a,b)=>r[b]-r[a]).slice(0,10).reduce((s,j,i)=>s+(r[j]+10)/Math.log2(i+2),0),dcg=ordered.slice(0,10).reduce((s,j,i)=>s+(r[j]+10)/Math.log2(i+2),0);pp.push({top:r[top],id:top,regret:Math.max(...js.map(j=>r[j]))-r[top],ndcg:idcg?dcg/idcg:null})}
 per[mode]={n,mae:mae/n,nll:nll/n,brier:br/n,top:mean(pp.map(p=>p.top)),regret:mean(pp.map(p=>p.regret)),ndcg:mean(pp.filter(p=>p.ndcg!==null).map(p=>p.ndcg)),cold_n:coldN,cold_mae:coldMAE/coldN,pp};
 }const ds=per.als.pp.map((p,i)=>p.top-per.prior.pp[i].top),boot=[];for(let t=0;t<2000;t++)boot.push(mean(ds.map(()=>ds[Math.floor(rnd()*ds.length)])));boot.sort((a,b)=>a-b);const changed=per.als.pp.filter((p,i)=>p.id!==per.prior.pp[i].id).length;for(const m of modes)delete per[m].pp;metrics[k]={...per,als_vs_prior_top_ci:[boot[49],boot[1949]],changed};}
 return {split:{prior:prior.length,train:train.length,dev:dev.length,test:test.length,train_ratings:obs.reduce((s,v)=>s+v.length,0),known:known.length,query:query.length,cold:cold.length},cold_ids:cold.map(j=>j+1),trace,metrics,checkpoint:{bytes:serialized.length,parsed_used_for_scoring:true,persisted:false},seed:20261223,dim,ridge,iterations:20};
};
module.exports=run;
if(require.main===module){const fs=require('fs');console.log(JSON.stringify(run(fs.readFileSync(process.argv[2],'utf8').trim().split(/\r?\n/).slice(3000,4000).join('\n')),null,2))}
