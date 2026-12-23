/* Research only. Input: first 1600 rows of pinned Jester CSV, not bundled. */
function run(raw){
 const gauge=[5,7,8,13,15,16,17,18,19,20],query=[21,22,23,24,25,26,27,28,29,30],ks=[0,1,5,10],lambda=10,temp=4,seed=20261222;
 let state=seed;const rand=()=>{state=(Math.imul(1664525,state)+1013904223)>>>0;return state/4294967296};
 const rows=raw.replace(/^\uFEFF/,"").trim().split(/\r?\n/).map(s=>s.split(",").map(Number));if(rows.length!==1600)throw Error("expected 1600");
 const seen=new Set(),counts={malformed:0,duplicate:0,incomplete_gauge:0,too_few_query:0};
 const train=[],test=[];for(let i=0;i<rows.length;i++){const r=rows[i];if(r.length!==101||r.some((v,j)=>!Number.isFinite(v)||(j>0&&v!==99&&(v< -10||v>10)))||r.slice(1).filter(x=>x!==99).length!==r[0]){counts.malformed++;continue}let key=r.join(",");if(seen.has(key)){counts.duplicate++;continue}seen.add(key);if(gauge.some(j=>r[j]===99)){counts.incomplete_gauge++;continue}if(query.filter(j=>r[j]!==99).length<2){counts.too_few_query++;continue}(i<1200?train:test).push(r)}
 if(train.length<100||test.length<50)throw Error("too few eligible");
 const mean=(a)=>a.reduce((s,x)=>s+x,0)/a.length;
 const gm=gauge.map(j=>mean(train.map(r=>r[j])));
 const qm=query.map(j=>mean(train.filter(r=>r[j]!==99).map(r=>r[j])));
 const weights=query.map((j,qi)=>{const A=Array.from({length:10},()=>Array(11).fill(0));for(let a=0;a<10;a++)A[a][a]=lambda;for(const r of train){if(r[j]===99)continue;const x=gauge.map((g,k)=>(r[g]-gm[k])/10);for(let a=0;a<10;a++){for(let b=0;b<10;b++)A[a][b]+=x[a]*x[b];A[a][10]+=x[a]*(r[j]-qm[qi])}}for(let a=0;a<10;a++){let p=a;for(let b=a+1;b<10;b++)if(Math.abs(A[b][a])>Math.abs(A[p][a]))p=b;[A[a],A[p]]=[A[p],A[a]];const v=A[a][a];for(let b=a;b<11;b++)A[a][b]/=v;for(let c=0;c<10;c++)if(c!==a){const f=A[c][a];for(let b=a;b<11;b++)A[c][b]-=f*A[a][b]}}return A.map(r=>r[10])});
 const checkpoint=JSON.parse(JSON.stringify({gauge,query,gm,qm,weights,lambda,temp,seed}));const predict=(r,k)=>checkpoint.qm.map((m,j)=>Math.max(-10,Math.min(10,m+checkpoint.weights[j].reduce((s,w,i)=>s+(i<k?w*(r[gauge[i]]-checkpoint.gm[i])/10:0),0))));
 const idx=test.map((_,i)=>i);for(let i=idx.length-1;i>0;i--){let j=Math.floor(rand()*(i+1));[idx[i],idx[j]]=[idx[j],idx[i]]}const donor=[];idx.forEach((i,j)=>donor[i]=idx[(j+1)%idx.length]);
 const prior={};for(let a=0;a<10;a++)for(let b=a+1;b<10;b++){let n=0,w=0;for(const r of train){if(r[query[a]]===99||r[query[b]]===99||r[query[a]]===r[query[b]])continue;n++;w+=Number(r[query[a]]>r[query[b]])}prior[a+","+b]=(w+1)/(n+2)}
 const sig=z=>1/(1+Math.exp(-z));let ties=0,pairs=0,queries=0;
 const by={};for(const key of ["global_empirical",...ks.flatMap(k=>["self_"+k,"other_"+k])])by[key]=[];
 for(let i=0;i<test.length;i++){const r=test[i],p={};for(const k of ks){p["self_"+k]=predict(r,k);p["other_"+k]=predict(test[donor[i]],k)}const rec={};for(const key of Object.keys(by))rec[key]={n:0,nll:0,brier:0,acc:0,rmse:0,nq:0};
 for(let a=0;a<10;a++){if(r[query[a]]===99)continue;queries++;for(const key of Object.keys(p)){rec[key].rmse+=(p[key][a]-r[query[a]])**2;rec[key].nq++}for(let b=a+1;b<10;b++){if(r[query[b]]===99)continue;if(r[query[a]]===r[query[b]]){ties++;continue}pairs++;const y=Number(r[query[a]]>r[query[b]]);for(const key of Object.keys(by)){let pr=key==="global_empirical"?prior[a+","+b]:sig((p[key][a]-p[key][b])/temp);pr=Math.max(1e-9,Math.min(1-1e-9,pr));let m=rec[key];m.n++;m.nll-=y*Math.log(pr)+(1-y)*Math.log(1-pr);m.brier+=(pr-y)**2;m.acc+=pr===.5?.5:Number((pr>.5)===Boolean(y))}}}for(const key of Object.keys(by))by[key].push(rec[key])}
 const agg=arr=>{let s={n:0,nll:0,brier:0,acc:0,rmse:0,nq:0};for(const m of arr)for(const k of Object.keys(s))s[k]+=m[k];return {n:s.n,nll:s.nll/s.n,brier:s.brier/s.n,accuracy:s.acc/s.n,rmse:s.nq?Math.sqrt(s.rmse/s.nq):null}};
 const metrics=Object.fromEntries(Object.entries(by).map(([k,v])=>[k,agg(v)]));let ci={};
 for(const k of [1,5,10])for(const baseline of ["self_0","other_"+k,"global_empirical"]){let d=[];for(let b=0;b<1000;b++){let n=0,delta=0;for(let i=0;i<test.length;i++){let j=Math.floor(rand()*test.length);n+=by[baseline][j].n;delta+=by[baseline][j].nll-by["self_"+k][j].nll}d.push(delta/n)}d.sort((a,b)=>a-b);ci[k+"_vs_"+baseline]=[d[25],d[975]]}
 return {counts,train:train.length,test:test.length,pairs,ties,queries,metrics,ci,checkpoint,donor_fixed_points:donor.filter((d,i)=>d===i).length,source_rows:rows.length};
}
const fs=require('node:fs');const result=run(fs.readFileSync(process.argv[2],'utf8'));const {checkpoint,...summary}=result;fs.writeFileSync(process.argv[3],JSON.stringify(checkpoint));console.log(JSON.stringify(summary,null,2));
