// Research-only Jester ratings; no raw data or weights redistributed.
const run=function(csv){
 const rows=csv.trim().split(/\r?\n/).map((s,i)=>{const a=s.split(",").map(Number);if(a.length!==101||a.some(x=>!Number.isFinite(x))||a.slice(1).some(x=>x!==99&&(x< -10||x>10))||a[0]!==a.slice(1).filter(x=>x!==99).length)throw Error("row "+i);return a.slice(1)});if(rows.length!==1000)throw Error("1000 rows required");
 const gauge=[5,7,8,13,15,16,17,18,19,20].map(j=>j-1),js=Array.from({length:100},(_,i)=>i).filter(j=>!gauge.includes(j)),complete=r=>gauge.every(j=>r[j]!==99),prior=rows.slice(0,300),fit=rows.slice(300,600).filter(complete),dev=rows.slice(600,700).filter(complete),test=rows.slice(700).filter(complete);
 const mean=a=>a.reduce((s,x)=>s+x,0)/a.length,sig=x=>1/(1+Math.exp(-x)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),mu=gauge.map(j=>mean(prior.filter(r=>r[j]!==99).map(r=>r[j]))),f=r=>{const a=gauge.map((j,i)=>(r[j]-mu[i])/10);return [1,mean(a), (mean(a.slice(0,5))-mean(a.slice(5)))/2]};
 const b=Array.from({length:100},(_,j)=>{const a=prior.filter(r=>r[j]!==99),p=(1+a.filter(r=>r[j]>0).length)/(2+a.length);return Math.log(p/(1-p))}),m=Array.from({length:100},(_,j)=>mean(prior.filter(r=>r[j]!==99).map(r=>r[j]))/5);
 const examples=rs=>rs.flatMap(r=>js.filter(j=>r[j]!==99).map(j=>({j,x:f(r),y:Number(r[j]>0),r:r[j]/5}))),tr=examples(fit),dv=examples(dev);
 let seed=20261223;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pairs=[];for(const r of fit){const obs=js.filter(j=>r[j]!==99);for(let k=0;k<64;k++){let a=obs[Math.floor(rand()*obs.length)],c=obs[Math.floor(rand()*obs.length)];if(a===c||r[a]===r[c])continue;pairs.push({a,c,x:f(r),y:Number(r[a]>r[c])})}}
 const empty=()=>Array.from({length:100},()=>[0,0,0]), W={binary:empty(),utility:empty(),pair:empty()},trace={};
 for(const key of Object.keys(W)){
  const base=key==="binary"?b:m,w=W[key], data=key==="pair"?pairs:tr;trace[key]=[];
  for(let t=0;t<160;t++){const g=empty();let loss=0;for(const e of data){if(key==="pair"){const z=base[e.a]+dot(w[e.a],e.x)-base[e.c]-dot(w[e.c],e.x),p=sig(z),d=p-e.y;loss-=e.y*Math.log(p)+(1-e.y)*Math.log(1-p);for(let i=0;i<3;i++){g[e.a][i]+=d*e.x[i];g[e.c][i]-=d*e.x[i]}}else{const z=base[e.j]+dot(w[e.j],e.x),p=key==="binary"?sig(z):z,d=p-(key==="binary"?e.y:e.r);loss+=key==="binary"?-(e.y*Math.log(p)+(1-e.y)*Math.log(1-p)):.5*d*d;for(let i=0;i<3;i++)g[e.j][i]+=d*e.x[i]}}
   if(t===0||t===159)trace[key].push(loss/data.length);
   for(const j of js)for(let i=0;i<3;i++)w[j][i]-=.4*(g[j][i]*js.length/data.length+.08*w[j][i]);
  }
 }
 const score=(key,j,x)=>key==="prior"?b[j]:key==="mean"?m[j]:key==="shared"?b[j]+x[1]:key==="binary"?b[j]+dot(W.binary[j],x):key==="utility"?m[j]+dot(W.utility[j],x):m[j]+dot(W.pair[j],x);
 // calibrate on dev only, with positive slope for preserving rank
 const keys=["prior","mean","binary","utility","pair","other_utility"],cal={};
 for(const key of keys.filter(k=>k!=="other_utility")){let a=0,c=1;for(let t=0;t<120;t++){let g=0,h=0;for(const e of dv){const z=score(key,e.j,e.x),d=sig(a+c*z)-e.y;g+=d;h+=d*z}a-=.2*g/dv.length;c=Math.max(.001,c-.2*h/dv.length)}cal[key]=[a,c]}
 const ck={mu,b,m,W,cal};const restored=JSON.parse(JSON.stringify(ck));if(JSON.stringify(ck)!==JSON.stringify(restored))throw Error("checkpoint roundtrip");
 const people=[];for(let u=0;u<test.length;u++){const r=test[u],x=f(r),other=f(test[(u+1)%test.length]),obs=js.filter(j=>r[j]!==99),per={};for(const key of keys){const k=key==="other_utility"?"utility":key,xx=key==="other_utility"?other:x, [a,c]=cal[k];let s=obs.map(j=>({j,y:Number(r[j]>0),r:r[j],z:score(k,j,xx)}));s.forEach(v=>v.p=sig(a+c*v.z));let nll=0,br=0,auc=0,np=0;for(const v of s){nll-=v.y*Math.log(v.p)+(1-v.y)*Math.log(1-v.p);br+=(v.p-v.y)**2}for(const v of s.filter(v=>v.y))for(const q of s.filter(v=>!v.y)){auc+=v.z>q.z?1:v.z===q.z?.5:0;np++}s.sort((a,b)=>b.z-a.z||a.j-b.j);const idcg=Array.from({length:Math.min(10,s.filter(v=>v.y).length)},(_,i)=>1/Math.log2(i+2)).reduce((a,b)=>a+b,0),dcg=s.slice(0,10).reduce((a,v,i)=>a+v.y/Math.log2(i+2),0);per[key]={n:s.length,nll,br,auc:np?auc/np:null,ndcg:idcg?dcg/idcg:null,top:s[0].r,positive:s[0].y,regret:Math.max(...s.map(v=>v.r))-s[0].r,top_id:s[0].j}}
 people.push(per)}
 const metrics={};for(const k of keys){const a=people.map(p=>p[k]),n=a.reduce((s,v)=>s+v.n,0);metrics[k]={n,nll:a.reduce((s,v)=>s+v.nll,0)/n,brier:a.reduce((s,v)=>s+v.br,0)/n,person_auc:mean(a.filter(v=>v.auc!==null).map(v=>v.auc)),ndcg10:mean(a.filter(v=>v.ndcg!==null).map(v=>v.ndcg)),top1:mean(a.map(v=>v.top)),positive:mean(a.map(v=>v.positive)),regret:mean(a.map(v=>v.regret)),changed_vs_mean:people.filter(p=>p[k].top_id!==p.mean.top_id).length}}
 const ci={};for(const k of ["binary","utility","pair","other_utility"]){const ds=people.map(p=>p[k].top-p.mean.top),a=[];for(let t=0;t<2000;t++)a.push(mean(ds.map(()=>ds[Math.floor(rand()*ds.length)])));a.sort((a,b)=>a-b);ci[k]={difference:mean(ds),ci95:[a[49],a[1949]]}}
 return {split:{prior:prior.length,fit:fit.length,dev:dev.length,test:test.length,fit_queries:tr.length,dev_queries:dv.length,pairs:pairs.length},trace,metrics,ci,cal,checkpoint_roundtrip:true,checkpoint_persisted:false,seed:20261223};
};
module.exports=run;
if(require.main===module){const fs=require('fs');console.log(JSON.stringify(run(fs.readFileSync(process.argv[2],'utf8').trim().split(/\r?\n/).slice(2000,3000).join('\n')),null,2))}
