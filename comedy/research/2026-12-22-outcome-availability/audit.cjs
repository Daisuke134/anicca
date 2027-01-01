'use strict';
const fs=require('node:fs');
const crypto=require('node:crypto');
const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const rows=input.rows.slice().sort((a,b)=>a.posted.localeCompare(b.posted)||a.round-b.round);
if(new Set(rows.map(x=>x.round)).size!==rows.length||rows.some(x=>!Number.isFinite(x.net)||x.result_published<x.posted))throw Error('invalid rows');
const records=rows.map((r,i)=>{
  const available=rows.filter(x=>x.result_published<r.posted);
  const prefix=rows.slice(0,i);
  const p=a=>(1+a.filter(x=>x.net>0).length)/(2+a.length);
  return {...r,y:Number(r.net>0),prior_n:available.length,prior_positive:available.filter(x=>x.net>0).length,unavailable_prefix:prefix.filter(x=>x.result_published>=r.posted).length,constant:0.5,strict:p(available),naive:p(prefix)};
});
function metrics(rs){return Object.fromEntries(['constant','strict','naive'].map(k=>[k,{n:rs.length,nll:rs.reduce((s,r)=>s-Math.log(r.y?r[k]:1-r[k]),0)/rs.length,brier:rs.reduce((s,r)=>s+(r.y-r[k])**2,0)/rs.length}]));}
const result={n:rows.length,positive:records.filter(r=>r.y).length,net_sum:rows.reduce((s,r)=>s+r.net,0),rank_denominator_missing:rows.filter(r=>r.n==null).length,unavailable_history_pairs:records.reduce((s,r)=>s+r.unavailable_prefix,0),affected_rows:records.filter(r=>r.unavailable_prefix>0).length,all:metrics(records),warm:metrics(records.filter(r=>r.prior_n>0)),records};
console.log(JSON.stringify({source_blob:input.source_blob,input_sha256:crypto.createHash('sha256').update(JSON.stringify(input.rows)).digest('hex'),...result},null,2));
