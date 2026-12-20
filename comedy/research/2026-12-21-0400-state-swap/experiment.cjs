/* Frozen previous linear rankers, no fitting. Usage: node experiment.cjs data.json previous-receipt.json */
function evaluate(data,old){
const grams=s=>{let a=Array.from(s.replace(/[\s、。！？「」]/gu,""));return new Set(a.slice(0,-1).map((v,i)=>v+a[i+1]))};
const overlap=(a,b)=>{const x=grams(a),y=grams(b);return [...x].filter(v=>y.has(v)).length/Math.max(1,x.size)};
const feat=(r,s)=>[Array.from(s).length/25,Number(/[！!]/u.test(s)),Number(/(?:です|ます|ました|ください)[。！!]?$/u.test(s)),Number(/^では/u.test(s)),overlap(s,r.context.map(x=>x.text).join(" ")),overlap(s,r.context[r.context.length-1].text),overlap(s,r.domain+" "+r.goal)];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const models=Object.fromEntries(Object.entries(old.models).map(([k,v])=>[k,v.w]));models.mixed_context_only=models.mixed.map((v,i)=>i<4?0:v);
let rows=[];
for(const c of data.cases){for(let y=0;y<2;y++){let r={domain:c.domain,goal:c.goal,context:[{text:c.states[y]},{text:c.last}]};let a=feat(r,c.candidates[0]),b=feat(r,c.candidates[1]);let d=a.map((v,i)=>v-b[i]);let scores={};for(const [k,w] of Object.entries(models)){let z=dot(w,d);let signed=y===0?z:-z;let prob=1/(1+Math.exp(-signed));scores[k]={margin_A_minus_B:z,correct_margin:signed,p_target:prob};}rows.push({id:c.id,state:y,role:c.role,target:y===0?"A":"B",features_A:a,features_B:b,scores})}}
const summary={};for(const k of Object.keys(models)){let z=rows.map(v=>v.scores[k].correct_margin);let win=z.filter(v=>v>1e-10).length,tie=z.filter(v=>Math.abs(v)<=1e-10).length;let probs=rows.map(v=>v.scores[k].p_target);let paired=data.cases.map(c=>rows.filter(v=>v.id===c.id).map(v=>v.scores[k].correct_margin));summary[k]={n:z.length,win,tie,loss:z.length-win-tie,accuracy:(win+.5*tie)/z.length,strict_both:paired.filter(p=>p.every(v=>v>1e-10)).length,all_families:paired.length,nll:-probs.reduce((s,p)=>s+Math.log(p),0)/probs.length,brier:probs.reduce((s,p)=>s+(1-p)**2,0)/probs.length,role:Object.fromEntries(["boke","tsukkomi"].map(role=>{let a=rows.filter(v=>v.role===role).map(v=>v.scores[k].correct_margin);return [role,{win:a.filter(v=>v>1e-10).length,tie:a.filter(v=>Math.abs(v)<=1e-10).length,n:a.length}]}))}}
return {summary,rows,weights:models};
}
const fs=require('node:fs'); if(require.main===module) console.log(JSON.stringify(evaluate(JSON.parse(fs.readFileSync(process.argv[2],'utf8')),JSON.parse(fs.readFileSync(process.argv[3],'utf8'))),null,2));
module.exports={evaluate};
