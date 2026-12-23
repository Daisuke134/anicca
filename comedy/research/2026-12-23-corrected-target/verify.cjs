// Recompute descriptive counts; NOT an independent inference or humor scorer.
const fs = require('node:fs');
const path = require('node:path');
const r = JSON.parse(fs.readFileSync(path.join(__dirname,'receipt.json'),'utf8'));
const c = r.cases;
const out = {pairs:c.length,correction_pairs:c.filter(x=>Number(x.id.slice(2))<=6).length,control_pairs:c.filter(x=>Number(x.id.slice(2))>6).length,responses:c.length*2,nonempty:c.flatMap(x=>[x.old,x.candidate]).filter(Boolean).length,old_chars:c.reduce((s,x)=>s+Array.from(x.old).length,0),candidate_chars:c.reduce((s,x)=>s+Array.from(x.candidate).length,0),identical:c.filter(x=>x.old===x.candidate).length};
require('node:assert/strict').deepEqual(out,r.descriptive);
console.log(JSON.stringify(out));
