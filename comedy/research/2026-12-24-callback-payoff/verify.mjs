// Recompute descriptive output statistics and blind panel from saved original dev texts.
import fs from "node:fs";
import assert from "node:assert/strict";
const q=JSON.parse(fs.readFileSync(new URL("./receipt.json",import.meta.url),"utf8"));
const m=Object.fromEntries(["direct_consequence","transformed_callback_candidate"].map(k=>{const z=q.rows.filter(x=>x.policy===k),active=z.filter(x=>!x.id.endsWith("-neg"));return [k,{n:z.length,active_n:active.length,total_codepoints:active.reduce((a,x)=>a+[...x.output].length,0),mean_codepoints:active.reduce((a,x)=>a+[...x.output].length,0)/active.length,nonempty_active:active.filter(x=>x.output).length}]}));
assert.deepEqual(m,q.metrics);
const p=q.scenes.filter(d=>!d.id.endsWith("-neg")).map((d,i)=>({id:"CB24-"+String(i+1).padStart(2,"0"),prefix:d.prefix,options:i%2?[{id:"X",text:d.b},{id:"Y",text:d.a}]:[{id:"X",text:d.a},{id:"Y",text:d.b}],ratings:null}));
assert.deepEqual(p,JSON.parse(fs.readFileSync(new URL("./blind-dev.json",import.meta.url),"utf8")));
console.log(JSON.stringify(m,null,2));
