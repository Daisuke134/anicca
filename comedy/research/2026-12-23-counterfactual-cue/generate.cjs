// Deterministic authored-clause selector; not a learned model or independent LLM.
const fs=require('node:fs');
const path=require('node:path');
const scenes=JSON.parse(fs.readFileSync(path.join(__dirname,'scenes.json'),'utf8'));
function generate(scenes){
  const outputs=[],panels=[[],[]],key=[];let diff=[0,0],identical=0,matchOpen=0,matchGround=0;
  scenes.forEach((s,i)=>{
    const open=i%2;
    for(let cue=0;cue<2;cue++){
      const panel=cue===(Math.floor(i/2)%2)?0:1;
      const a=s.variants[open],b=s.variants[cue],same=a.line===b.line;
      const bLeft=same?((i+cue)%2===0):(diff[panel]++%2===0);
      const prefix=[["人間",s.human],["AI",s.normal],["AIの次の一手（人間の確認を経た後の設定）",s.failure],["人間",s.variants[cue].cue]];
      const id=`CC-${String(i+1).padStart(2,"0")}-${cue+1}`;
      const common={id,scene:s.id,role:s.role,prefix,split:"new_development_only",cue_index:cue};
      outputs.push({...common,condition:"open_loop",selected:open,text:a.line,mechanism:a.mechanism},{...common,condition:"cue_conditioned",selected:cue,text:b.line,mechanism:b.mechanism});
      panels[panel].push({id,role:s.role,prefix,A:bLeft?b.line:a.line,B:bLeft?a.line:b.line});
      key.push({id,panel:panel+1,A:bLeft?"cue_conditioned":"open_loop",B:bLeft?"open_loop":"cue_conditioned",identical:same});
      identical+=Number(same); matchOpen+=Number(open===cue);matchGround+=1;
    }
  });
  return {outputs,panels,key,metrics:{scenes:scenes.length,cue_cases:outputs.length/2,realized_texts:outputs.length,identical_pairs:identical,distinct_pairs:outputs.length/2-identical,open_loop_cue_index_matches:matchOpen,cue_conditioned_cue_index_matches:matchGround,per_panel_distinct_pairs:diff,per_panel_cases:panels.map(p=>p.length),human_ratings:0,independent_llm_judges:0,audience_measurements:0}};
}
const out=generate(scenes);process.stdout.write(JSON.stringify(out,null,2)+'\n');
