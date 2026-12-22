const fs=require('node:fs');
function run(rows,cal){
const models=cal.map(c=>{const m=c.models.LogisticRegression,f=m.final_model;return {idx:m.feature_selection.selected_indices,w:f.weights,b:f.bias,sc:f.scaler}});
const groups=new Map();let invalid=0,duplicate=0,self=0;
for(const r of rows){const x=r.merged_decomposition;if(!Array.isArray(x)||x.length!==17||x.some(v=>!Number.isFinite(v)||v<0||v>1)){invalid++;continue}
if(!groups.has(r.id))groups.set(r.id,{opts:new Map(),edges:[]});const g=groups.get(r.id);
for(const o of [r.opt1,r.opt2])if(!g.opts.has(o))g.opts.set(o,g.opts.size);
const a=g.opts.get(r.opt1),b=g.opts.get(r.opt2);if(a===b){self++;continue}g.edges.push([a,b,x]);}
const sigmoid=x=>1/(1+Math.exp(-x));const score=(m,x)=>m.b+m.idx.reduce((s,j,k)=>s+m.w[k]*(m.sc?(x[j]-m.sc.mean[k])/m.sc.scale[k]:x[j]),0);
const stats=()=>({groups:0,changed_top_pos:0,changed_top_neg:0,raw_cycles:0,sym_cycles:0,triangles:0,raw_condorcet:0,sym_condorcet:0,raw_tie_top_pos:0,sym_tie_top_pos:0,raw_tie_top_neg:0,sym_tie_top_neg:0});
const out=models.map(stats);let complete=0,incomplete=0,valid_edges=0,complete_edges=0,minN=Infinity,maxN=0;
const sign=z=>z>1e-12?1:z< -1e-12?-1:0;
const tops=(s,dir)=>{const max=Math.max(...s.map(x=>dir*x));return s.map((v,i)=>Math.abs(dir*v-max)<=1e-12?i:-1).filter(i=>i>=0)};
for(const g of groups.values()){const n=g.opts.size;minN=Math.min(minN,n);maxN=Math.max(maxN,n);const unique=new Set();let d=0;for(const [a,b] of g.edges){const k=Math.min(a,b)*n+Math.max(a,b);if(unique.has(k))d++;unique.add(k)}duplicate+=d;valid_edges+=g.edges.length;
if(n<3||d||unique.size!==n*(n-1)/2){incomplete++;continue}complete++;complete_edges+=g.edges.length;
models.forEach((m,mi)=>{let s=out[mi];s.groups++;const raw=Array.from({length:n},()=>Array(n).fill(0)),sym=Array.from({length:n},()=>Array(n).fill(0));const rs=Array(n).fill(0),ss=Array(n).fill(0);
for(const [a,b,x] of g.edges){const z=score(m,x),zc=(z-score(m,x.map(v=>1-v)))/2;for(const [v,mat,tot] of [[z,raw,rs],[zc,sym,ss]]){mat[a][b]=sign(v);mat[b][a]=-sign(v);const p=sigmoid(v);tot[a]+=p;tot[b]+=1-p}}
for(const dir of [1,-1]){const a=tops(rs,dir),b=tops(ss,dir),k=dir===1?"pos":"neg";s["changed_top_"+k]+=Number(a.join(",")!==b.join(","));s["raw_tie_top_"+k]+=Number(a.length>1);s["sym_tie_top_"+k]+=Number(b.length>1)}
for(const [mat,k] of [[raw,"raw"],[sym,"sym"]]){s[k+"_condorcet"]+=Number(mat.some((r,i)=>r.every((v,j)=>i===j||v===1)));for(let a=0;a<n;a++)for(let b=a+1;b<n;b++)for(let c=b+1;c<n;c++){const x=mat[a][b],y=mat[b][c],z=mat[c][a];s[k+"_cycles"]+=Number(x!==0&&x===y&&y===z)}}s.triangles+=n*(n-1)*(n-2)/6;
});}
return {input_rows:rows.length,invalid,self,duplicate,groups:groups.size,complete,incomplete,minN,maxN,valid_edges,complete_edges,models:out.map((s,i)=>({...s,name:["reddit","scale","harena"][i],raw_cycle_rate:s.raw_cycles/s.triangles,sym_cycle_rate:s.sym_cycles/s.triangles}))}
}
const a=process.argv.slice(2);if(a.length!==4)throw Error('Expected feature JSON, Reddit, ScaleAI, Humor Arena JSON');const [r,...c]=a.map(p=>JSON.parse(fs.readFileSync(p,'utf8')));console.log(JSON.stringify(run(r,c),null,2));
