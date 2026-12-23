// Node.js, no dependencies. Rebuild from source.json; original dev only.
const fs=require('node:fs');
function build(sources){
 const rows=[];
 function add(track,id,context,arms,variant=null){rows.push({track,id,context,arms,variant})}
 for(const r of sources["counterfactual-adlib"].data)add("adlib",r.id,[[ "人間",r.opening[0]],["AI",r.opening[1]]],[r.planned,r.adapted],[r.planned_cue,r.changed_cue]);
 for(const r of sources["reaction-affordance"].data)add("reaction",r.id,[["設定",r.scene],["人間",r.cue]],[r.verbal,r.affordance]);
 for(const r of sources["episode-mechanism-contrast"].data.families)add("episode",r.id,r.common,[r.repeat,r.pivot]);
 for(const r of sources["mechanism-set-contrast"].data.scenarios)add("set",r.id,r.prefix,[r.generic,r.mechanisms.map(x=>x[1])]);
 let seed=20261222;
 function shuffle(a){for(let i=a.length-1;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;let j=seed%(i+1);[a[i],a[j]]=[a[j],a[i]]}return a}
 const panels=[],key=[];
 for(let p=0;p<4;p++){
  let items=rows.map((r,i)=>{
   const contextIndex=r.variant?((p>>1)+(i%2))%2:null;
   const flip=(p+i)%2;
   const qid=`P${p+1}-${String(i+1).padStart(2,"0")}`;
   key.push({qid,panel:p+1,track:r.track,family:r.id,contextIndex,armA:flip,armB:1-flip});
   const secondary={adlib:"現在の発言に自然に対応している方",reaction:"相方の演技・ツッコミの余白がある方",episode:"掛け合いの展開と終わり方が自然な方",set:"笑いの仕組みが多様な候補集合"}[r.track];
   const primary=r.track==="set"?"最も面白い一言が含まれている集合":"全体として面白い方";
   const context=r.variant?[...r.context,["人間",r.variant[contextIndex]]]:r.context;
   let a=r.arms[flip],b=r.arms[1-flip];
   if(r.track==="set"){a=shuffle([...a]);b=shuffle([...b]);}
   return {qid,track:r.track,context,A:a,B:b,primary,secondary};
  });panels.push({panel:p+1,items:shuffle(items)});
 }
 const verify=(ok,msg)=>{if(!ok)throw Error(msg)};
 verify(rows.length===22,"22 families");verify(new Set(rows.map(x=>x.track+":"+x.id)).size===22,"unique families");
 for(const p of panels){verify(p.items.length===22,"panel size");verify(new Set(p.items.map(x=>x.qid)).size===22,"unique IDs");}
 for(const r of rows){const k=key.filter(x=>x.track===r.track&&x.family===r.id);verify(k.length===4,"4 exposures");verify(k.filter(x=>x.armA===0).length===2,"balanced orientation");if(r.variant)verify(new Set(k.map(x=>`${x.contextIndex}:${x.armA}`)).size===4,"2x2 counterbalance")}
 const metrics={families:rows.length,tracks:Object.fromEntries(["adlib","reaction","episode","set"].map(t=>[t,rows.filter(x=>x.track===t).length])),panels:panels.length,questions_per_panel:22,presentation_slots:key.length,planned_rating_fields:key.length*2,actual_human_ratings:0,actual_judge_ratings:0,independent_model_generations:0,trained_checkpoints:0,balanced_family_orientation:22,balanced_adlib_context_orientation:6,seed:20261222};
 return {panels,key,metrics};
}
const out=build(JSON.parse(fs.readFileSync(process.argv[2]||'source.json','utf8')));
for(const [k,v] of Object.entries(out))fs.writeFileSync(k+'.json',JSON.stringify(v,null,2)+'\n');
console.log(JSON.stringify(out.metrics));
