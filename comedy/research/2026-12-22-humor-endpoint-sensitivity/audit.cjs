const fs=require('node:fs');
const path=require('node:path');
const compute=(input)=>{
 const rows=input.rows, labels={net_positive:r=>r.net>0,good_gt_bad:r=>r.good>r.bad,above_mean_deviation:r=>r.deviation>50,strict_top_half:r=>r.n===null?null:2*r.rank<=r.n};
 const sum=(a)=>a.reduce((x,y)=>x+y,0);
 const score=rs=>({n:rs.length,nll:rs.length?sum(rs.map(r=>r.nll))/rs.length:null,brier:rs.length?sum(rs.map(r=>r.brier))/rs.length:null});
 const out={source_blob:input.source_blob,n:rows.length,totals:Object.fromEntries(["good","bad","net"].map(k=>[k,sum(rows.map(r=>r[k]))])),formula_mismatches:rows.filter(r=>r.net!==r.good-2*r.bad).map(r=>({round:r.round,recorded:r.net,formula:r.good-2*r.bad})),targets:{},disagreements:{},weights:{},common_cohort:{}};
 function evalTarget(rows,fun){const observed=rows.filter(r=>fun(r)!==null),records=observed.map(r=>{const hist=observed.filter(h=>h.result_published<r.posted),p=(1+sum(hist.map(h=>Number(fun(h)))))/(2+hist.length),y=Number(fun(r));return {round:r.round,y,support:hist.length,p,nll:-Math.log(y?p:1-p),brier:(p-y)**2}});return {positive:sum(observed.map(r=>Number(fun(r)))),all:score(records),warm:score(records.filter(r=>r.support>0)),records}}
 for(const [k,fun] of Object.entries(labels)){out.targets[k]=evalTarget(rows,fun);out.common_cohort[k]=evalTarget(rows.filter(r=>r.n!==null),fun)}
 const ks=Object.keys(labels);for(let i=0;i<ks.length;i++)for(let j=i+1;j<ks.length;j++){const a=ks[i],b=ks[j],rr=rows.filter(r=>labels[a](r)!==null&&labels[b](r)!==null);out.disagreements[a+"__"+b]={n:rr.length,rounds:rr.filter(r=>labels[a](r)!==labels[b](r)).map(r=>r.round)}}
 for(const w of [0,1,2,3,4])out.weights[w]={sum:sum(rows.map(r=>r.good-w*r.bad)),positive:sum(rows.map(r=>Number(r.good-w*r.bad>0)))};
 return out;
};
const input=JSON.parse(fs.readFileSync(process.argv[2]||path.join(__dirname,'input.json'),'utf8'));
console.log(JSON.stringify(compute(input),null,2));
