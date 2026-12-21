'use strict';
function analyze(rows,dev,candidates){
const norm=s=>s.normalize('NFKC').replace(/[\p{P}\p{Z}\s]/gu,'');
const flags=rows.filter(x=>/^(?:では){2}/u.test(norm(x.response)));
const ids=[...new Set(flags.map(x=>x.id.replace(/-off$/,'')))].sort();
if(JSON.stringify(ids)!==JSON.stringify(Object.keys(candidates).sort()))throw Error('Coverage mismatch');
const packets=[],key=[],details=[];
for(const [i,id] of ids.entries()){
const task=dev.find(x=>x.id===id);const base=rows.filter(x=>x.arm==='base'&&x.id===id);if(!task||base.length!==1)throw Error(id);
const b=base[0];const related=flags.filter(x=>x.id.replace(/-off$/,'')===id);
const candidate=candidates[id];const a=i%2===0;
packets.push({id,role:task.role,messages:task.messages,A:a?candidate:b.response,B:a?b.response:candidate});
key.push({id,candidate_position:a?'A':'B'});
details.push({id,role:task.role,flagged_rows:related.length,base_input_sha:b.input_sha,base_chars:[...b.response].length,candidate_chars:[...candidate].length,candidate_equals_target:candidate===task.target,candidate_equals_base:candidate===b.response});
}
return {metrics:{source_rows:rows.length,flagged_rows:flags.length,unique_scenarios:ids.length,boke:details.filter(x=>x.role==='boke').length,tsukkomi:details.filter(x=>x.role==='tsukkomi').length,base_chars:details.reduce((s,x)=>s+x.base_chars,0),candidate_chars:details.reduce((s,x)=>s+x.candidate_chars,0),candidate_exact_target:details.filter(x=>x.candidate_equals_target).length,candidate_exact_base:details.filter(x=>x.candidate_equals_base).length,A:key.filter(x=>x.candidate_position==='A').length,B:key.filter(x=>x.candidate_position==='B').length},details,packets,key};
}
if(require.main===module){const fs=require('node:fs');const out=analyze(fs.readFileSync(process.argv[2],'utf8').trim().split('\n').map(JSON.parse),JSON.parse(fs.readFileSync(process.argv[3],'utf8')).dev,JSON.parse(fs.readFileSync(process.argv[4],'utf8')).candidates);fs.writeFileSync('local-review.json',JSON.stringify(out.packets,null,2));fs.writeFileSync('local-review-key.json',JSON.stringify(out.key,null,2));console.log(JSON.stringify({metrics:out.metrics,details:out.details},null,2))}
module.exports={analyze};
