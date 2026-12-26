// Node.js 18+; node build.cjs data.json
const fs=require('node:fs');
function build(rows) {
 const review=[],key=[];const lines=[];
 for (const [i,r] of rows.entries()) {
   if(r.branches.length!==2)throw Error("two branches required");
   for(const [j,b] of r.branches.entries()){
     const id=`CU${String(i+1).padStart(2,"0")}-${j+1}`;
     const matchedFirst=(i+j)%2===0;
     const other=r.branches[1-j].response;
     const candidates=matchedFirst?[b.response,other]:[other,b.response];
     lines.push(b.response);
     review.push({id,scene:r.scene,premise:r.premise,history:[...r.history,"ダイス："+b.cue],A:candidates[0],B:candidates[1],relevance_preference:null,funniness_preference:null,partner_agency_preference:null,validity_A:null,validity_B:null});
     key.push({id,scenario:r.id,matched:matchedFirst?"A":"B"});
   }
 }
 const matched=rows.flatMap(r=>r.branches.map(b=>b.response));
 const swapped=rows.flatMap(r=>[r.branches[1].response,r.branches[0].response]);
 const length=a=>a.reduce((s,x)=>s+[...x].length,0);
 if(JSON.stringify([...matched].sort())!==JSON.stringify([...swapped].sort()))throw Error("candidate mismatch");
 if(new Set(lines).size!==lines.length)throw Error("duplicate");
 return {review,key,stats:{scenario_count:rows.length,reused_scenario_count:rows.length,new_scenario_count:0,new_authored_cues:rows.length*2,new_authored_AI_lines:lines.length,paired_review_items:review.length,unique_AI_lines:new Set(lines).size,matched_A:key.filter(x=>x.matched==="A").length,matched_B:key.filter(x=>x.matched==="B").length,matched_total_codepoints:length(matched),swapped_total_codepoints:length(swapped),matched_mean_codepoints:length(matched)/matched.length,swapped_mean_codepoints:length(swapped)/swapped.length,independent_model_calls:0,new_open_weight_inferences:0,training_steps:0,human_ratings:0,judge_ratings:0,audience_observations:0,additional_paid_compute_usd:0}};
}
const d=JSON.parse(fs.readFileSync(process.argv[2]||'data.json','utf8'));
const o=build(d.rows);
if(JSON.stringify(o.stats)!==JSON.stringify(d.stats))throw Error('stats mismatch');
console.log(JSON.stringify(o,null,2));
