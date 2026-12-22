// Winters & Van der Stockt (2025), Table 1 p521, numeric-only manual transcription. A=GPT-4, H=human.
// https://clinjournal.org/clinj/article/view/214 ; https://huggingface.co/datasets/thomaswint/zzd-impro
const raw = `42 B A 3.88 18
25 C H 3.55 3
26 B H 3.35 1
1 B H 3.25 3
4 B A 3.22 1
11 A A 3.12 0
15 A A 3.05 0
27 A A 3.02 2
22 B A 3.00 1
12 B H 2.98 0
38 A H 2.95 1
7 A H 2.92 0
39 B H 2.92 2
19 C H 2.90 0
24 A A 2.90 0
31 A H 2.90 0
53 A H 2.88 2
32 B A 2.85 0
28 C A 2.85 0
18 C H 2.82 0
9 B A 2.82 0
23 C A 2.80 0
30 A H 2.75 0
17 B A 2.70 0
10 C A 2.70 0
34 C H 2.70 0
29 B A 2.68 0
21 A H 2.65 0
16 C A 2.62 0
13 B H 2.62 1
44 B A 2.62 0
20 B H 2.58 0
50 B H 2.55 0
43 B H 2.55 1
37 C H 2.55 0
5 A H 2.48 1
36 C A 2.40 0
33 A A 2.38 0
49 C H 2.35 0
45 A H 2.35 0
8 C H 2.33 0
14 A H 2.33 0
46 A A 2.30 0
2 A A 2.15 0
51 A A 2.12 0
48 C A 2.10 0
40 C A 2.08 0
47 C H 1.95 0
52 C A 1.95 0
41 A A 1.92 0
35 B H 1.92 0
6 C H 1.90 0
54 B A 1.90 1
3 C A 1.88 0`;
function run(){
const rows=raw.split("\n").map(l=>{const [id,p,s,v,b]=l.split(" ");return {id:+id,p,s,v:+v,b:+b,r:Math.floor((+id-1)/6),g:Math.floor((+id-1)/18)}});
if(rows.length!==54||new Set(rows.map(x=>x.id)).size!==54)throw Error("ids");
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
const pairs=[];
for(let r=0;r<9;r++)for(const p of "ABC"){const q=rows.filter(x=>x.r===r&&x.p===p);if(q.length!==2||new Set(q.map(x=>x.s)).size!==2)throw Error("pair");const ai=q.find(x=>x.s==="A").v,human=q.find(x=>x.s==="H").v;pairs.push({r,p,g:Math.floor(r/3),ai,human,d:ai-human})}
const folds=[];
for(const t of pairs){const train=pairs.filter(x=>x.r!==t.r);for(const k of ["always_ai","always_human","global","performer","game"]){const group=train.filter(x=>k==="performer"?x.p===t.p:k==="game"?x.g===t.g:true);const pick=k==="always_ai"||(k!=="always_human"&&mean(group.map(x=>x.d))>0)?"ai":"human";folds.push({r:t.r,p:t.p,k,pick,score:t[pick],regret:Math.max(t.ai,t.human)-t[pick]})}}
const metrics={};for(const k of ["always_ai","always_human","global","performer","game"]){const q=folds.filter(x=>x.k===k);metrics[k]={mean:mean(q.map(x=>x.score)),regret:mean(q.map(x=>x.regret)),ai_picks:q.filter(x=>x.pick==="ai").length}}
const d=Array.from({length:9},(_,r)=>mean(pairs.filter(x=>x.r===r).map(x=>x.d)));const obs=Math.abs(mean(d));let n=0;for(let mask=0;mask<512;mask++)if(Math.abs(mean(d.map((x,i)=>x*((mask>>i)&1?1:-1))))>=obs-1e-12)n++;
return {n_jokes:54,n_pairs:27,n_rounds:9,source_mean:Object.fromEntries(["A","H"].map(s=>[s,mean(rows.filter(x=>x.s===s).map(x=>x.v))])),best_votes:Object.fromEntries(["A","H"].map(s=>[s,rows.filter(x=>x.s===s).reduce((a,x)=>a+x.b,0)])),performer_delta:Object.fromEntries([... "ABC"].map(p=>[p,mean(pairs.filter(x=>x.p===p).map(x=>x.d))])),game_delta:Object.fromEntries([0,1,2].map(g=>[g,mean(pairs.filter(x=>x.g===g).map(x=>x.d))])),mean_delta:mean(d),round_signflip_p:n/512,policy:metrics,folds};
}
const result=run(); 
if(typeof console!=="undefined") console.log(JSON.stringify(result,null,2));
