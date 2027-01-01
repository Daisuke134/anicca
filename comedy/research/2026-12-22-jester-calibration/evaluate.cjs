/* Research only: input first 2400 lines of pinned source CSV; no data bundled. */
function experiment(raw){
 const gauge=[5,7,8,13,15,16,17,18,19,20], items=[21,22,23,24,25,26,27,28,29,30], temps=[1,2,3,4,6,8,12,16], strengths=[0,.25,.5,1], lambda=10;
 let seed=20261222; const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const groups={train:[],prior:[],dev:[],test:[]},seen=new Set(),excluded={invalid:0,duplicates:0,ineligible:0};
 const lines=raw.trim().split(/\r?\n/);if(lines.length!==2400)throw Error("expected 2400 lines");
 for(let i=0;i<lines.length;i++){const r=lines[i].replace(/^\uFEFF/,"").split(",").map(Number),key=r.join(",");if(r.length!==101||r.some((v,j)=>!Number.isFinite(v)||(j>0&&v!==99&&(v< -10||v>10)))||r.slice(1).filter(v=>v!==99).length!==r[0]){excluded.invalid++;continue}if(seen.has(key)){excluded.duplicates++;continue}seen.add(key);if(gauge.some(j=>r[j]===99)||items.filter(j=>r[j]!==99).length<2){excluded.ineligible++;continue}groups[i<1200?"train":i<1600?"prior":i<2000?"dev":"test"].push(r)}
 const {train,dev,test}=groups;const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const gm=gauge.map(j=>mean(train.map(r=>r[j]))),qm=items.map(j=>mean(train.filter(r=>r[j]!==99).map(r=>r[j])));
 const weights=items.map((j,k)=>{const A=Array.from({length:10},(_,a)=>Array.from({length:11},(_,b)=>a===b?lambda:0));for(const r of train){if(r[j]===99)continue;const x=gauge.map((g,i)=>(r[g]-gm[i])/10);for(let a=0;a<10;a++){for(let b=0;b<10;b++)A[a][b]+=x[a]*x[b];A[a][10]+=x[a]*(r[j]-qm[k])}}for(let a=0;a<10;a++){let p=a;for(let b=a+1;b<10;b++)if(Math.abs(A[b][a])>Math.abs(A[p][a]))p=b;[A[a],A[p]]=[A[p],A[a]];const v=A[a][a];for(let b=a;b<11;b++)A[a][b]/=v;for(let c=0;c<10;c++)if(c!==a){const f=A[c][a];for(let b=a;b<11;b++)A[c][b]-=f*A[a][b]}}return A.map(r=>r[10])});
 const checkpoint=JSON.parse(JSON.stringify({gauge,items,gm,qm,weights,lambda}));const pred=(r,s)=>checkpoint.qm.map((m,k)=>Math.max(-10,Math.min(10,m+s*checkpoint.weights[k].reduce((v,w,i)=>v+w*(r[gauge[i]]-checkpoint.gm[i])/10,0))));
 const prior={};for(let a=0;a<10;a++)for(let b=a+1;b<10;b++){let n=0,w=0;for(const r of train)if(r[items[a]]!==99&&r[items[b]]!==99&&r[items[a]]!==r[items[b]]){n++;w+=Number(r[items[a]]>r[items[b]])}prior[a+","+b]=(w+1)/(n+2)}
 const sig=x=>1/(1+Math.exp(-x));const calc=(rows,s,t,donor=0,emp=false)=>{let bins=Array.from({length:10},()=>[0,0,0]),per=[],n=0,nll=0,br=0,acc=0,sq=0,nr=0,ties=0;
 for(let i=0;i<rows.length;i++){const r=rows[i],v=pred(rows[(i+donor)%rows.length],s);let pn=0,pl=0;for(let a=0;a<10;a++){if(r[items[a]]===99)continue;sq+=(v[a]-r[items[a]])**2;nr++;for(let b=a+1;b<10;b++){if(r[items[b]]===99)continue;if(r[items[a]]===r[items[b]]){ties++;continue}const y=Number(r[items[a]]>r[items[b]]),p=emp?prior[a+","+b]:sig((v[a]-v[b])/t),l=-y*Math.log(p)-(1-y)*Math.log(1-p);n++;pn++;nll+=l;pl+=l;br+=(p-y)**2;acc+=p===.5?.5:Number((p>.5)===Boolean(y));const bin=Math.min(9,Math.floor(p*10));bins[bin][0]++;bins[bin][1]+=p;bins[bin][2]+=y}}per.push([pn,pl])}
 return {n,nll:nll/n,brier:br/n,accuracy:acc/n,ece:bins.reduce((z,[k,p,y])=>z+Math.abs(p-y),0)/n,rmse:emp?null:Math.sqrt(sq/nr),nr,ties,per}};
 const devGrid=[];for(const s of strengths)for(const t of temps){const m=calc(dev,s,t);devGrid.push({s,t,nll:m.nll})}const best=a=>a.reduce((x,y)=>x.nll<=y.nll?x:y);
 const g=best(devGrid.filter(x=>x.s===0)),p=best(devGrid.filter(x=>x.s>0));const offsets=[1,7,19,53,101];
 const configs={empirical:[0,4,0,true],global_fixed:[0,4],self_fixed:[1,4],global_cal:[0,g.t],personal_cal:[p.s,p.t]};for(const o of offsets)configs["other_"+o]=[p.s,p.t,o];
 const full=Object.fromEntries(Object.entries(configs).map(([k,v])=>[k,calc(test,...v)]));
 const ci={};for(const k of ["global_fixed","self_fixed","global_cal","empirical",...offsets.map(o=>"other_"+o)]){const ds=[];for(let b=0;b<1000;b++){let sum=0,n=0;for(let i=0;i<test.length;i++){let j=Math.floor(rand()*test.length);sum+=full[k].per[j][1]-full.personal_cal.per[j][1];n+=full[k].per[j][0]}ds.push(sum/n)}ds.sort((a,b)=>a-b);ci[k]=[ds[25],ds[975]]}
 return {groups:Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,v.length])),excluded,devGrid,selected:{global:g,personal:p},test:Object.fromEntries(Object.entries(full).map(([k,{per,...v}])=>[k,v])),ci,offsets,checkpoint};
}
const fs=require('node:fs');const {checkpoint,...result}=experiment(fs.readFileSync(process.argv[2],'utf8'));fs.writeFileSync(process.argv[3],JSON.stringify(checkpoint));console.log(JSON.stringify(result,null,2));
