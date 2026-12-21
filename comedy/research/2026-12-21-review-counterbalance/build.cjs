// Run from any directory: node comedy/research/2026-12-21-review-counterbalance/build.cjs
const fs=require('node:fs'),path=require('node:path');
const build=function(inputs){
  const [pa,cu,tc,em]=inputs;
  const require=(x,msg)=>{if(!x)throw Error(msg)};
  const family=new Set(pa.rows.map(r=>r.id));
  require(family.size===8&&cu.rows.length===8&&cu.rows.every(r=>family.has(r.id)),"shared families mismatch");
  const paMap=Object.fromEntries(pa.rows.map(r=>[r.id,r]));
  require(cu.rows.every(r=>JSON.stringify(r.history.slice(0,-1))===JSON.stringify(paMap[r.id].prefix)&&r.history.at(-1)==="AI："+paMap[r.id].b),"cue source mismatch");
  const panels=[
    pa.rows.map(r=>({id:r.id,family:r.id,context:r.prefix,baseline:r.a,candidate:r.b,track:"affordance"})),
    ...[0,1].map(i=>cu.rows.map(r=>({id:r.id+"-cue"+(i+1),family:r.id,context:[...r.history,"ダイス："+r.branches[i].cue],baseline:r.branches[1-i].response,candidate:r.branches[i].response,track:"cue"}))),
    tc.rows.map(r=>({id:r.id,family:r.id,context:r.history,baseline:r.literal,candidate:r.analogy,track:"analogy"})),
    em.scenes.map(r=>({id:r.id,family:r.id,context:[],baseline:r.episodes.repeat,candidate:r.episodes.transition,track:"episode"}))
  ];
  const packets={},keys={},stats=[];
  for(let j=0;j<panels.length;j++){
    const rows=panels[j], n=rows.length;
    require(n%2===0&&new Set(rows.map(r=>r.family)).size===n,"within-panel overlap");
    const order=rows.map((_,i)=>i);
    let state=20261221+j;
    for(let i=n-1;i>0;i--){state=(Math.imul(1664525,state)+1013904223)>>>0;const k=state%(i+1);[order[i],order[k]]=[order[k],order[i]]}
    for(let v=0;v<2;v++){
      const pid=`P${j+1}-${v+1}`;
      let a=0;
      packets[pid]={instructions:"架空のコメディ開発例です。各組の全体を読んで、まず面白さの選好 A/B/tie/skip を回答してください。次に各候補を1–5で明瞭性・関連性・新規性・知性・共感性・総合的な面白さ・相方の余白について採点。全編の場合は因果・ピークと終幕も別採点。わからない項目はnull。実演・観客反応を推測しない。他のパネル、正解キー、過去の研究記事を見ない。同意済み評価者のみ、各人1パネル。個人情報は収集しない。",items:[]};
      keys[pid]={};
      for(let t=0;t<n;t++){
        const r=rows[order[t]], candA=((t+v)%2===0), id=`${pid}-${t+1}`;
        a+=Number(candA);
        packets[pid].items.push({id,context:r.context,A:candA?r.candidate:r.baseline,B:candA?r.baseline:r.candidate,preference:null,ratings_A:null,ratings_B:null});
        keys[pid][id]={source_id:r.id,family:r.family,track:r.track,candidate:candA?"A":"B"};
      }
      require(a===n/2,"position imbalance");
      stats.push({panel:pid,items:n,candidate_A:a,candidate_B:n-a});
    }
    const k1=Object.values(keys[`P${j+1}-1`]),k2=Object.values(keys[`P${j+1}-2`]);
    require(k1.every((r,i)=>r.source_id===k2[i].source_id&&r.candidate!==k2[i].candidate),"mirror failure");
  }
  const all=panels.flat();
  require(all.length===36,"count mismatch");
  return {packets,keys,stats,unique_pairs:all.length,nominal_families:new Set(all.map(r=>r.family)).size,presentations:stats.reduce((s,r)=>s+r.items,0),exact_overlap_shared:family.size};
};
const dirs=["comedy/research/2026-12-21-1557-partner-affordance","comedy/research/2026-12-21-1657-cue-uptake","comedy/research/2026-12-21-1757-grounded-analogy","comedy/research/2026-12-21-1855-episode-mechanism"];
const root=path.resolve(__dirname,'../../..');
const data=dirs.map(p=>JSON.parse(fs.readFileSync(path.join(root,p,'data.json'),'utf8')));
const result=build(data);
for(const [file,value] of [['review-packets.json',result.packets],['investigator-key.json',result.keys]]){const expected=JSON.parse(fs.readFileSync(path.join(__dirname,file),'utf8'));if(JSON.stringify(expected)!==JSON.stringify(value))throw Error(file+' mismatch');}
console.log(JSON.stringify({stats:result.stats,unique_pairs:result.unique_pairs,nominal_families:result.nominal_families,presentations:result.presentations},null,2));
