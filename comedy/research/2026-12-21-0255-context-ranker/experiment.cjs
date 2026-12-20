/* Deterministic exploratory linear pairwise ranker, not Comedy Model. Node.js CLI. */
function experiment(data,hard){
const train=data.rows.filter(r=>r.split==="train_candidate"),dev=data.rows.filter(r=>r.split==="dev_candidate");
if(train.length!==16||dev.length!==8||train.some(x=>dev.some(y=>x.scenario_id===y.scenario_id)))throw Error("split");
const txt=(r,id)=>r.candidates.find(c=>c.id===id).text;
const grams=s=>{let a=Array.from(s.replace(/[\s、。！？「」]/gu,""));return new Set(a.slice(0,-1).map((v,i)=>v+a[i+1]))};
const overlap=(a,b)=>{const x=grams(a),y=grams(b);return [...x].filter(v=>y.has(v)).length/Math.max(1,x.size)};
const names=["length/25","exclamation","polite ending","dewa","response-context bigram coverage","response-last-turn coverage","response-domain-goal coverage"];
const feat=(r,s)=>[Array.from(s).length/25,Number(/[！!]/u.test(s)),Number(/(?:です|ます|ました|ください)[。！!]?$/u.test(s)),Number(/^では/u.test(s)),overlap(s,r.context.map(x=>x.text).join(" ")),overlap(s,r.context[r.context.length-1].text),overlap(s,r.domain+" "+r.goal)];
const diff=(r,a,b)=>feat(r,a).map((v,i)=>v-feat(r,b)[i]);
const pair=(r,a,b,kind,source)=>({id:r.id,role:r.role,kind,positive:a,negative:b,negative_source:source,d:diff(r,a,b)});
const easy=rs=>rs.flatMap(r=>["guided1","guided2"].map(id=>pair(r,txt(r,id),txt(r,"weak"),"easy",r.id)));
const cyc=rs=>rs.map(r=>{const same=rs.filter(x=>x.role===r.role);const o=same[(same.indexOf(r)+1)%same.length];return pair(r,txt(r,"guided2"),txt(o,"guided2"),"cross",o.id)});
const allCross=rs=>rs.flatMap(r=>rs.filter(o=>o.role===r.role&&o.id!==r.id).flatMap(o=>["guided1","guided2"].map(id=>pair(r,txt(r,id),txt(o,id),"cross",o.id))));
const training={easy_only:easy(train),mixed:[...easy(train).filter((p,i)=>i%2===0),...cyc(train)]};
const tests=[...easy(dev),...allCross(dev),...dev.map(r=>pair(r,txt(r,"guided1"),hard[r.id],"near_miss","new_author"))];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const sigmoid=x=>1/(1+Math.exp(-x));
function fit(rows){let w=Array(7).fill(0),loss=[];for(let epoch=0;epoch<300;epoch++){let grad=Array(7).fill(0),l=0;for(const p of rows){let z=dot(w,p.d),q=sigmoid(z);l+=Math.log1p(Math.exp(-z));p.d.forEach((v,i)=>grad[i]+=(q-1)*v)} if(epoch===0||epoch===299)loss.push(l/rows.length+0.005*dot(w,w));w=w.map((v,i)=>v-0.2*(grad[i]/rows.length+0.01*v))}return {w,loss}}
const models={length:{w:[1,0,0,0,0,0,0]},easy_only:fit(training.easy_only),mixed:fit(training.mixed)};
const details=tests.map(p=>({...p,scores:Object.fromEntries(Object.entries(models).map(([k,v])=>[k,dot(v.w,p.d)]))}));
let summary={};for(const k of Object.keys(models)){summary[k]={};for(const kind of ["easy","cross","near_miss"]){const z=details.filter(p=>p.kind===kind).map(p=>p.scores[k]);let win=z.filter(v=>v>1e-10).length,tie=z.filter(v=>Math.abs(v)<=1e-10).length;summary[k][kind]={n:z.length,win,tie,loss:z.length-win-tie,accuracy:(win+.5*tie)/z.length}}}
return {features:names,settings:{epochs:300,lr:.2,l2:.01,initial_weights:"zero",training_pairs:32,seed:null,deterministic:true},models,summary,training,details,hard};
}
const hard = {
  "D01-B": "では、傘の番号は全て同じ番号のままにします。",
  "D01-T": "全員の名前が違うから番号も違うんだろ！",
  "D02-B": "では、既にお借りいただいた鏡で本人確認します。",
  "D02-T": "まだ鏡を返してないだろ！",
  "D03-B": "では、鉛筆の周りをもう一周してください。",
  "D03-T": "無料で貸してるんだからいいだろ！",
  "D04-B": "では、余白が寂しいので隣にも額を置きます。",
  "D04-T": "額縁が小さすぎて絵がはみ出してるよ！"
};
if(require.main===module){const fs=require('node:fs');const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));console.log(JSON.stringify(experiment(data,hard),null,2));}
module.exports={experiment,hard};
