const fs=require('node:fs');
function run(input){
const clean=s=>Array.from(s.replace(/[、。！？「」・\s]/gu,""));
const gram=(s,n)=>{const a=clean(s);return new Set(a.map((_,i)=>a.slice(i,i+n).join("")).slice(0,Math.max(0,a.length-n+1)))};
const sim=(a,b,n)=>{const x=gram(a,n),y=gram(b,n);return [...x].filter(z=>y.has(z)).length/Math.sqrt(Math.max(1,x.size*y.size))};
const sigmoid=x=>1/(1+Math.exp(-x));
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const features=(cue,pre,a)=>[Math.min(clean(a).length/50,2),sim(pre,a,1),sim(pre,a,2),sim(cue,a,1),sim(cue,a,2)];
function rows(items){return items.flatMap(s=>[s.planned_cue,s.changed_cue].map((cue,y)=>{let a=features(cue,s.opening.join(""),s.planned),b=features(cue,s.opening.join(""),s.adapted);return {id:s.id,cue,y,x:b.map((v,i)=>v-a[i]),candidates:[s.planned,s.adapted]}}))}
const tr=rows(input.train),te=rows(input.test);
function fit(rows,indices,mask,flip=[]){let w=indices.map(()=>0);for(let e=0;e<1000;e++){let g=w.map(v=>0.025*v);for(let i=0;i<rows.length;i++){let r=rows[i],x=indices.map(j=>r.x[j]*mask),y=flip.includes(r.id)?1-r.y:r.y,err=sigmoid(dot(w,x))-y;g=g.map((v,j)=>v+err*x[j]/rows.length)}w=w.map((v,j)=>v-.8*g[j])}return {indices,w}}
const context=fit(tr,[0,1,2,3,4],1),nocue=fit(tr,[0,1,2],1), controls=[];
for(let i=0;i<6;i++){let ids=input.train.map(s=>s.id);controls.push(fit(tr,[0,1,2,3,4],1,[ids[i],ids[(i+2)%6],ids[(i+4)%6]]))}
function assess(predict){let predictions=te.map(r=>{const p=predict(r),picked=p===.5?null:Number(p>.5);return {id:r.id,y:r.y,p,picked,response:picked===null?null:r.candidates[picked],correct:picked===null?.5:Number(picked===r.y)}});return {n:predictions.length,accuracy:predictions.reduce((s,r)=>s+r.correct,0)/predictions.length,nll:predictions.reduce((s,r)=>s-Math.log(r.y?r.p:1-r.p),0)/predictions.length,brier:predictions.reduce((s,r)=>s+(r.p-r.y)**2,0)/predictions.length,both_correct:input.test.filter(s=>predictions.filter(r=>r.id===s.id).every(r=>r.correct===1)).length,ties:predictions.filter(r=>r.picked===null).length,predictions}}
const score=m=>assess(r=>sigmoid(dot(m.w,m.indices.map(j=>r.x[j]))));
return {train_rows:tr.length,test_rows:te.length,method:"Pairwise logistic regression, 5 features, full batch 1000 steps lr .8, L2 .025, deterministic; tie=0.5 credit",weights:{context,nocue,controls},results:{prior:assess(()=>.5),untrained_overlap:assess(r=>sigmoid(4*(r.x[3]+r.x[4]))),no_cue:score(nocue),context:score(context),shuffled:controls.map(score)}};
}
const input=JSON.parse(fs.readFileSync(process.argv[2]||'input.json','utf8'));console.log(JSON.stringify(run(input),null,2));
