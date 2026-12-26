'use strict';
function analyze(raw){
 const rows=raw.trim().split("\n").map(JSON.parse), arms=["base","boke_only","tsukkomi_only","balanced"], groups=new Map();
 for(const x of rows){if(!arms.includes(x.arm)||!Number.isFinite(x.nll))throw Error("invalid row");const k=x.split+":"+x.id;let g=groups.get(k)||{};if(g[x.arm])throw Error("duplicate");g[x.arm]=x;groups.set(k,g);}
 const cases=[...groups.values()];for(const g of cases){if(arms.some(a=>!g[a]||g[a].input_sha!==g.base.input_sha||g[a].role!==g.base.role||g[a].target!==g.base.target))throw Error("mismatch");}
 const select=(g,p)=>p==="routed"?g[g.base.role==="boke"?"boke_only":g.base.role==="tsukkomi"?"tsukkomi_only":"base"]:g[p];
 const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
 const repeat=s=>/^では[、。\s]*では/u.test(s);
 const policies=[...arms,"routed"];
 const metric=gs=>Object.fromEntries(policies.map(p=>{const rs=gs.map(g=>select(g,p));return [p,{n:rs.length,nll:mean(rs.map(x=>x.nll)),prefix_repeat:rs.filter(x=>repeat(x.response)).length,mean_chars:mean(rs.map(x=>Array.from(x.response).length)),mean_decode_seconds:mean(rs.map(x=>x.seconds))}]}));
 const on=cases.filter(g=>!g.base.split.endsWith("_off")), comedy=on.filter(g=>g.base.role!=="general"), fresh=comedy.filter(g=>g.base.split.startsWith("fresh_")), off=cases.filter(g=>g.base.split.endsWith("_off"));
 const partitions={comedy_on:comedy,boke_on:comedy.filter(g=>g.base.role==="boke"),tsukkomi_on:comedy.filter(g=>g.base.role==="tsukkomi"),fresh_on:fresh,fresh_off:off,general_on:on.filter(g=>g.base.role==="general")};
 const contrasts={};for(const [k,gs] of Object.entries(partitions)){contrasts[k]={};for(const other of ["base","balanced"]){let ds=gs.map(g=>select(g,"routed").nll-g[other].nll);contrasts[k][other]={mean_delta:mean(ds),wins:ds.filter(x=>x<0).length,ties:ds.filter(x=>x===0).length,losses:ds.filter(x=>x>0).length};}}
 const replay=cases.map(g=>({id:g.base.id,split:g.base.split,role:g.base.role,input_sha:g.base.input_sha,selected_arm:select(g,"routed").arm,nll:select(g,"routed").nll,response:select(g,"routed").response}));
 return {source_rows:rows.length,matched_cases:cases.length,main_cases:on.length,metrics:Object.fromEntries(Object.entries(partitions).map(([k,gs])=>[k,metric(gs)])),contrasts,replay,limits:"Post-hoc replay of existing development outputs; not new inference, independent holdout, semantic role fidelity, human preference, or runtime router latency. Prompt-off repeats same underlying stimuli. NLL is mean of per-example teacher-forced NLL; lower is not necessarily funnier."};
}
const fs=require('node:fs');
const raw=fs.readFileSync(process.argv[2],'utf8');
const sha=require('node:crypto').createHash('sha1').update('blob '+Buffer.byteLength(raw)+'\0').update(raw).digest('hex');
if(sha!=="f576bb5708693c5f63b9b4e0cee5ec4cae174878")throw Error('source blob mismatch: '+sha);
console.log(JSON.stringify(analyze(raw),null,2));
