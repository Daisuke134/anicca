// Node.js standard library only. Replays fixed authored stimuli, not model generation.
const fs=require("node:fs");
const cases=JSON.parse(fs.readFileSync(__dirname+"/cases.json","utf8"));
function replay(cases){
 const names=["direct","consequence","nori"]; const perms=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
 const lens=cases.map(c=>c.slice(3).map(x=>[...x].length));
 const mean=names.map((n,j)=>lens.reduce((s,l)=>s+l[j],0)/cases.length);
 const panels=perms.map((_,p)=>cases.map((c,i)=>{const order=perms[(p+i)%6];return {id:`p${p+1}-${c[0]}`,prefix:c.slice(1,3),options:order.map(j=>c[3+j])}}));
 const keys=perms.map((_,p)=>cases.map((c,i)=>({id:`p${p+1}-${c[0]}`,order:perms[(p+i)%6].map(j=>names[j])})));
 const counts=Object.fromEntries(names.map(n=>[n,[0,0,0]]));for(const k of keys.flat())k.order.forEach((n,i)=>counts[n][i]++);
 const diff=lens.map(l=>Math.max(...l)-Math.min(...l));
 return {stats:{cases:cases.length,authored_outputs:cases.length*3,means:Object.fromEntries(names.map((n,j)=>[n,mean[j]])),lengths:lens,max_within_case_range:Math.max(...diff),within_2_chars:diff.filter(x=>x<=2).length,within_3_chars:diff.filter(x=>x<=3).length,previous_direct_consequence_gap:8.875,current_direct_consequence_gap:Math.abs(mean[0]-mean[1]),panels:panels.length,panel_slots:panels.flat().length,position_counts:counts,independent_model_calls:0,human_ratings:0,independent_judge_ratings:0,audience_measurements:0},panels,keys}
}
const result=replay(cases);
console.log(JSON.stringify(result.stats,null,2));
if(process.argv.includes("--write")){fs.writeFileSync(__dirname+"/blind-panels.json",JSON.stringify(result.panels,null,2)+"\n");fs.writeFileSync(__dirname+"/panel-key.json",JSON.stringify(result.keys,null,2)+"\n");}
