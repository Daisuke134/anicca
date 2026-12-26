function build(source, authored) {
 const byId=new Map(source.coreRows.map(r=>[r.id,r]));
 const pairs=[],controls=[];
 for (const [id,chosen,wrong,alternative] of authored) {
  const r=byId.get(id);if(!r)throw Error(id);
  const common={source_id:id,role:r.role,domain:r.domain,split:"train_candidate_only",messages:r.messages};
  pairs.push({...common,id:id+"-ROLE",axis:"explicit_role_fidelity",chosen,rejected:wrong,label_source:"author_rule_contrast_not_human"});
  pairs.push({...common,id:id+"-REPEAT",axis:"pathological_prefix_repetition",chosen:"では、"+chosen,rejected:"ではではでは、"+chosen,label_source:"synthetic_exact_edit_not_human"});
  controls.push({...common,id:id+"-ALT",a:chosen,b:alternative,preference:null,reason:"valid alternative; no humor preference assigned"});
 }
 const stats={pairs:pairs.length,controls:controls.length,by_role:{},by_axis:{},exact_prefix_edit:0,same_end_punctuation:0};
 for(const p of pairs){stats.by_role[p.role]=(stats.by_role[p.role]||0)+1;stats.by_axis[p.axis]=(stats.by_axis[p.axis]||0)+1;if(p.chosen.at(-1)===p.rejected.at(-1))stats.same_end_punctuation++;if(p.axis==="pathological_prefix_repetition"&&p.rejected.replace(/^ではではでは、/,"では、")===p.chosen)stats.exact_prefix_edit++;}
 if(pairs.length!==24||controls.length!==12||stats.by_role.boke!==12||stats.by_role.tsukkomi!==12||stats.exact_prefix_edit!==12||stats.same_end_punctuation!==24||new Set(pairs.map(p=>p.id)).size!==24)throw Error("structural check");
 return {pairs,controls,stats};
}
const fs=require('node:fs'); const source=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const data=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));const result=build(source,data.authored);for(const k of ['pairs','controls','stats'])if(JSON.stringify(result[k])!==JSON.stringify(data[k]))throw Error(k);console.log(JSON.stringify(result.stats));
