// node audit.cjs data.json — diagnostic, not humor evaluation
const fs=require('node:fs');const d=JSON.parse(fs.readFileSync(process.argv[2]||'data.json','utf8'));
const count=(data,field)=>Object.fromEntries(["boke","tsukkomi"].map(role=>{const a=data.filter(r=>r.role===role).map(r=>r[field]);return [role,{n:a.length,prefix:a.filter(s=>s.startsWith("では")).length,bang:a.filter(s=>/[!！]/u.test(s)).length,avg_chars:a.reduce((s,x)=>s+Array.from(x).length,0)/a.length}]}));
const actual={original:count(d.rows,'original'),style_matched:count(d.rows,'style_matched')};
require('node:assert/strict').deepEqual(actual,d.metrics);console.log(JSON.stringify(actual,null,2));
