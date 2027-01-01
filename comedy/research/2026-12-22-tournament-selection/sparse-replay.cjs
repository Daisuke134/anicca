const fs=require('node:fs');
function run(rows,cal){
 const models=cal.map(c=>{const m=c.models.LogisticRegression,f=m.final_model;return {idx:m.feature_selection.selected_indices,w:f.weights,b:f.bias,sc:f.scaler}});
 const groups=new Map();let invalid=0,self=0,dups=0;
 for(const r of rows){const x=r.merged_decomposition;if(!Array.isArray(x)||x.length!==17||x.some(v=>!Number.isFinite(v)||v<0||v>1)){invalid++;continue}
 if(!groups.has(r.id))groups.set(r.id,{opts:new Map(),edges:[]});const g=groups.get(r.id);for(const o of [r.opt1,r.opt2])if(!g.opts.has(o))g.opts.set(o,g.opts.size);
 const a=g.opts.get(r.opt1),b=g.opts.get(r.opt2);if(a===b){self++;continue}g.edges.push([a,b,x]);}
 const sig=z=>1/(1+Math.exp(-z)),sgn=z=>z>1e-12?1:z< -1e-12?-1:0;
 const score=(m,x)=>m.b+m.idx.reduce((s,j,k)=>s+m.w[k]*(m.sc?(x[j]-m.sc.mean[k])/m.sc.scale[k]:x[j]),0);
 const stats=()=>({groups:0,raw_cycles:0,sym_cycles:0,observed_triangles:0,raw_tied_triangles:0,sym_tied_triangles:0,edge_direction_changed:0,raw_winner_ties_pos:0,raw_winner_ties_neg:0,sym_winner_ties_pos:0,sym_winner_ties_neg:0,top_changed_pos:0,top_changed_neg:0,top_no_overlap_pos:0,top_no_overlap_neg:0});
 const out=models.map(stats),all={groups:groups.size,invalid,self,duplicate_pairs:0,edges:0,possible_edges:0,triangles:0,possible_triangles:0,coverage_min:1,coverage_max:0,disconnected_groups:0,degree_min:Infinity,degree_max:0,candidates:0,groups_without_triangles:0};
 const tops=(arr,d)=>{let v=Math.max(...arr.map(x=>d*x));return arr.map((x,i)=>Math.abs(d*x-v)<=1e-12?i:-1).filter(x=>x>=0)};
 for(const g of groups.values()){
 const n=g.opts.size,seen=new Set(),degree=Array(n).fill(0),adj=Array.from({length:n},()=>new Set()),edges=[];
 for(const [a,b,x] of g.edges){const k=Math.min(a,b)*n+Math.max(a,b);if(seen.has(k)){all.duplicate_pairs++;continue}seen.add(k);edges.push([a,b,x]);degree[a]++;degree[b]++;adj[a].add(b);adj[b].add(a)}
 all.edges+=edges.length;all.candidates+=n;all.degree_min=Math.min(all.degree_min,...degree);all.degree_max=Math.max(all.degree_max,...degree);
 const ne=n*(n-1)/2;all.possible_edges+=ne;all.coverage_min=Math.min(all.coverage_min,edges.length/ne);all.coverage_max=Math.max(all.coverage_max,edges.length/ne);all.possible_triangles+=n*(n-1)*(n-2)/6;
 const visited=new Set([0]),queue=[0];for(let i=0;i<queue.length;i++)for(const j of adj[queue[i]])if(!visited.has(j)){visited.add(j);queue.push(j)}if(visited.size!==n)all.disconnected_groups++;
 const triangles=[];for(let a=0;a<n;a++)for(const b of adj[a])if(b>a)for(const c of adj[b])if(c>b&&adj[a].has(c))triangles.push([a,b,c]);
 all.triangles+=triangles.length;if(!triangles.length)all.groups_without_triangles++;
 models.forEach((m,mi)=>{const s=out[mi];s.groups++;s.observed_triangles+=triangles.length;
 const raw=Array.from({length:n},()=>Array(n).fill(0)),sym=Array.from({length:n},()=>Array(n).fill(0)),rs=Array(n).fill(0),ss=Array(n).fill(0);
 for(const [a,b,x] of edges){const z=score(m,x),zc=(z-score(m,x.map(v=>1-v)))/2;s.edge_direction_changed+=Number(sgn(z)!==sgn(zc));
 for(const [v,mat,tot] of [[z,raw,rs],[zc,sym,ss]]){mat[a][b]=sgn(v);mat[b][a]=-sgn(v);const p=sig(v);tot[a]+=p;tot[b]+=1-p}}
 for(let i=0;i<n;i++){rs[i]/=degree[i];ss[i]/=degree[i]}
 for(const dir of [1,-1]){const a=tops(rs,dir),b=tops(ss,dir),k=dir===1?"pos":"neg";s["raw_winner_ties_"+k]+=Number(a.length>1);s["sym_winner_ties_"+k]+=Number(b.length>1);s["top_changed_"+k]+=Number(a.join(",")!==b.join(","));s["top_no_overlap_"+k]+=Number(!a.some(x=>b.includes(x)))}
 for(const [a,b,c] of triangles)for(const [mat,k] of [[raw,"raw"],[sym,"sym"]]){const x=mat[a][b],y=mat[b][c],z=mat[c][a];s[k+"_cycles"]+=Number(x!==0&&x===y&&y===z);s[k+"_tied_triangles"]+=Number(!x||!y||!z)}
 });
 }
 return {...all,edge_coverage:all.edges/all.possible_edges,triangle_coverage:all.triangles/all.possible_triangles,models:out.map((s,i)=>({...s,name:["reddit","scale","harena"][i],raw_cycle_rate:s.raw_cycles/s.observed_triangles,sym_cycle_rate:s.sym_cycles/s.observed_triangles}))}
}
const a=process.argv.slice(2);if(a.length!==4)throw Error('Expected feature JSON, Reddit, ScaleAI, Humor Arena JSON');const [r,...c]=a.map(p=>JSON.parse(fs.readFileSync(p,'utf8')));console.log(JSON.stringify(run(r,c),null,2));
