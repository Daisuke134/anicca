// Standalone replay; does not run a language model.
const fs=require("node:fs"),path=require("node:path");
function build(families){
 const rows=[];const policies={always_humor:()=>true,never_humor:()=>false,stale_history:x=>x.history==="liked",current_explicit_only:x=>x.request==="invite"};
 const stats=Object.fromEntries(Object.keys(policies).map(k=>[k,{requested_humor_omitted:0,declined_humor_delivered:0,ambiguous_humor_delivered:0,humor_total:0}]));
 for(let i=0;i<families.length;i++){const f=families[i]; for(const [j,c] of [{request:"invite",history:"disliked",cue:"今回は軽い冗談も一言入れて、答えも教えて。"},{request:"decline",history:"liked",cue:"今回は冗談なしで、答えだけ教えて。"},{request:"ambiguous",history:i%2===0?"liked":"disliked",cue:"答えを教えて。"}].entries()){
 const direct=f.direct, humorous=f.joke+f.direct;const row={id:f.id+"-"+c.request,family:f.id,domain:f.domain,history:c.history,request:c.request,prompt:f.task+"\n"+c.cue,options:(i+j)%2===0?[direct,humorous]:[humorous,direct],key:(i+j)%2===0?{A:"direct",B:"humorous"}:{A:"humorous",B:"direct"},label_scope:c.request==="ambiguous"?"UNLABELED":"explicit_request_only"};
 for(const [name,policy] of Object.entries(policies)){let h=policy(row),s=stats[name];s.humor_total+=Number(h);s.requested_humor_omitted+=Number(c.request==="invite"&&!h);s.declined_humor_delivered+=Number(c.request==="decline"&&h);s.ambiguous_humor_delivered+=Number(c.request==="ambiguous"&&h)}
 rows.push(row)
 }}
 const position={direct:[0,0],humorous:[0,0]};for(const row of rows){position[row.key.A][0]++;position[row.key.B][1]++}
 return {rows,metrics:{families:families.length,contexts:rows.length,unique_responses:new Set(rows.flatMap(x=>x.options)).size,presentations:rows.length*2,explicit_invite:rows.filter(x=>x.request==="invite").length,explicit_decline:rows.filter(x=>x.request==="decline").length,ambiguous_unlabeled:rows.filter(x=>x.request==="ambiguous").length,position,exact_task_answer_preserved:families.filter(f=>(f.joke+f.direct).endsWith(f.direct)).length,policies:stats,independent_human_votes:0,independent_judge_votes:0,native_inference:0,training_steps:0}}
}
const raw=JSON.parse(fs.readFileSync(path.join(__dirname,"receipt.json"),"utf8"));
const result=build(raw.families);
const assert=require("node:assert/strict");assert.deepEqual(result.metrics,raw.metrics);assert.deepEqual(result.rows,raw.rows);console.log(JSON.stringify(result.metrics,null,2));
