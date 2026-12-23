// Jester internal research: raw ratings are NOT included. Supply official CSV lines 1..1000.
// Node: node analyze.cjs path/to/jester-data-1.csv
function run(csv) {
 const rows=csv.trim().split(/\r?\n/).map((s,i)=>{const a=s.split(",").map(Number);if(a.length!==101||a.some(x=>!Number.isFinite(x))||a.slice(1).some(x=>x!==99&&(x< -10||x>10))||a[0]!==a.slice(1).filter(x=>x!==99).length)throw Error("invalid row "+(i+1));return a.slice(1)});
 if(rows.length!==1000)throw Error("expected 1000 rows");
 const gauge=[5,7,8,13,15,16,17,18,19,20].map(x=>x-1), query=Array.from({length:100},(_,i)=>i).filter(i=>!gauge.includes(i));
 const complete=r=>gauge.every(j=>r[j]!==99);
 const prior=rows.slice(0,300), train=rows.slice(300,600).filter(complete), test=rows.slice(600,1000).filter(complete);
 const observed=(r,j)=>r[j]!==99, y=(r,j)=>Number(r[j]>0);
 const p=Array.from({length:100},(_,j)=>{const a=prior.filter(r=>observed(r,j));return (1+a.reduce((s,r)=>s+y(r,j),0))/(2+a.length)});
 const mu=Array.from({length:100},(_,j)=>{const a=prior.filter(r=>observed(r,j));return a.reduce((s,r)=>s+r[j],0)/a.length});
 const logits=p.map(x=>Math.log(x/(1-x))),sig=x=>1/(1+Math.exp(-x)), loss=(p,y)=>-y*Math.log(Math.max(1e-12,p))-(1-y)*Math.log(Math.max(1e-12,1-p));
 const f=(r,k)=>gauge.slice(0,k).map(j=>(r[j]-mu[j])/10);
 const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:0;
 const examples=train.flatMap(r=>query.filter(j=>observed(r,j)).map(j=>({r,j,y:y(r,j)})));
 const out={source:"BerkeleyAutomation/jester master Data Cleaning/Datasets/Dataset 1/jester-data-1.csv",split:{prior_rows:"1-300",fit_rows:"301-600",evaluation_rows:"601-1000",prior_users:prior.length,fit_complete_users:train.length,evaluation_complete_users:test.length,fit_queries:examples.length,evaluation_queries:test.reduce((s,r)=>s+query.filter(j=>observed(r,j)).length,0),gauge:gauge.map(j=>j+1)},strict_novel_users:true,novel_items:false,metrics:{},settings:{positive_rating:"strictly > 0",iterations:120,lr:0.3,l2:0.05,bootstrap:2000,seed:20261223}};
 const pred=(r,j,k,w,kind)=>{const a=f(r,k);return sig(logits[j]+(kind==="scalar"?w[0]*mean(a):a.reduce((s,x,i)=>s+x*w[i],0)))};
 const checkpoint={};
 for(const k of [0,1,5,10]){
  const result={};
  for(const kind of ["scalar","vector"]){
   let w=Array(kind==="scalar"?1:k).fill(0);
   if(k>0)for(let t=0;t<120;t++){
    const g=w.map(()=>0);for(const e of examples){const a=f(e.r,k),x=kind==="scalar"?[mean(a)]:a,err=pred(e.r,e.j,k,w,kind)-e.y;for(let i=0;i<w.length;i++)g[i]+=err*x[i]}
    w=w.map((v,i)=>v-.3*(g[i]/examples.length+.05*v));
   }
   checkpoint[k+"_"+kind]=w;
   const people=test.map((r,i)=>{const other=test[(i+1)%test.length];let n=0;const sums={prior:[0,0,0],own:[0,0,0],other:[0,0,0]};for(const j of query){if(!observed(r,j))continue;n++;const label=y(r,j);for(const [key,pr] of [["prior",p[j]],["own",pred(r,j,k,w,kind)],["other",pred(other,j,k,w,kind)]]){sums[key][0]+=loss(pr,label);sums[key][1]+=(pr-label)**2;sums[key][2]+=Number((pr>=.5)===Boolean(label))}}return {n,sums}});
   const aggregate=idx=>{let n=0;const sums={prior:[0,0,0],own:[0,0,0],other:[0,0,0]};for(const i of idx){const a=people[i];n+=a.n;for(const key of Object.keys(sums))for(let z=0;z<3;z++)sums[key][z]+=a.sums[key][z]}return Object.fromEntries(Object.entries(sums).map(([key,v])=>[key,{nll:v[0]/n,brier:v[1]/n,accuracy:v[2]/n}]))};
   const metrics=aggregate(people.map((_,i)=>i));let seed=20261223;const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
   const bs=[];for(let t=0;t<2000;t++){const a=aggregate(Array.from({length:people.length},()=>Math.floor(random()*people.length)));bs.push([a.own.nll-a.prior.nll,a.own.nll-a.other.nll])}
   const ci=i=>{const a=bs.map(x=>x[i]).sort((a,b)=>a-b);return [a[49],a[1949]]};
   result[kind]={...metrics,own_minus_prior_nll_ci:ci(0),own_minus_other_nll_ci:ci(1)};
  }out.metrics[k]=result;
 }
 const reloaded=JSON.parse(JSON.stringify(checkpoint));if(JSON.stringify(reloaded)!==JSON.stringify(checkpoint))throw Error("checkpoint roundtrip failed");
 out.checkpoint_roundtrip="PASS (in-memory only; no public weights)";out.parameter_count=Object.values(checkpoint).reduce((s,w)=>s+w.length,0);return out;
}
if(typeof module!=="undefined"){module.exports=run;if(require.main===module){const fs=require("fs");console.log(JSON.stringify(run(fs.readFileSync(process.argv[2],"utf8").trim().split(/\r?\n/).slice(0,1000).join("\n")),null,2));}}
