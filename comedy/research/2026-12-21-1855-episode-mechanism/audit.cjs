const fs = require("node:fs");
const path = require("node:path");
function audit(d,b){
 const check=(ok,msg)=>{if(!ok)throw Error(msg)};
 const n=s=>Array.from(s).length;
 const ai=e=>e.filter(t=>t.speaker==="ai").map(t=>t.text);
 const human=e=>e.filter(t=>t.speaker==="human").map(t=>t.text);
 const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
 const totals={repeat:0,transition:0},positions={A:0,B:0},all=new Set();
 for(const s of d.scenes){
  const a=s.episodes.repeat,c=s.episodes.transition;
  check(equal(human(a),human(c)),s.id+" cue mismatch");
  check(ai(a).length===4&&ai(c).length===4,s.id+" AI turns");
  check(ai(a)[0]===ai(c)[0],s.id+" opening mismatch");
  check(a.at(-1).speaker==="human"&&c.at(-1).speaker==="human",s.id+" end");
  for(const [k,e] of [["repeat",a],["transition",c]])for(const l of ai(e)){totals[k]+=n(l);all.add(l)}
  const item=b.items.find(v=>v.id===s.id),p=d.position_key[s.id];
  positions[p]++;
  check(equal(item[p],c)&&equal(item[p==="A"?"B":"A"],a),s.id+" blind packet mismatch");
 }
 check(totals.repeat===d.metrics.repeat.characters&&totals.transition===d.metrics.transition.characters,"totals");
 check(positions.A===2&&positions.B===2,"position balance");
 return {pairs:d.scenes.length,ai_turns_each:d.scenes.length*4,totals,positions,distinct_ai_lines:all.size};
}
if(require.main===module){const read=p=>JSON.parse(fs.readFileSync(path.join(__dirname,p),"utf8"));console.log(JSON.stringify(audit(read("data.json"),read("blind-review.json"))))}
module.exports=audit;
