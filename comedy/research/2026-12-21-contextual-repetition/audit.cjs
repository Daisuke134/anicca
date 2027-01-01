// Node.js: node audit.cjs data.json prior-data.json
const fs = require('node:fs');
const assert = require('node:assert/strict');
function summarize(pairs,old){
const groups=new Map();
for(const x of pairs){const k=x.family_id;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(x)}
const same=Array.from(groups.values()).filter(g=>g.length===2&&g[0].chosen===g[1].rejected&&g[0].rejected===g[1].chosen).length;
const cp=s=>Array.from(s).length;
const oldRep=old.pairs.filter(x=>x.axis==="pathological_prefix_repetition");
return {families:groups.size,pairs:pairs.length,distinct_responses:new Set(pairs.flatMap(x=>[x.chosen,x.rejected])).size,exact_preference_reversals:same,chosen_A:pairs.filter(x=>x.key==="A").length,chosen_B:pairs.filter(x=>x.key==="B").length,chosen_total_codepoints:pairs.reduce((s,x)=>s+cp(x.chosen),0),rejected_total_codepoints:pairs.reduce((s,x)=>s+cp(x.rejected),0),prior_repetition_pairs:oldRep.length,prior_same_prefix:oldRep.filter(x=>x.chosen.startsWith("では、")&&x.rejected.startsWith("ではではでは、")).length,always_short_correct:pairs.filter(x=>cp(x.chosen)<cp(x.rejected)).length,always_long_correct:pairs.filter(x=>cp(x.chosen)>cp(x.rejected)).length,context_blind_max_correct:same};
}
const d=JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const old=JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const m=summarize(d.pairs,old);
assert.deepEqual(m,d.metrics);
assert.equal(m.exact_preference_reversals,8);
assert.equal(m.chosen_total_codepoints,m.rejected_total_codepoints);
console.log(JSON.stringify(m,null,2));
