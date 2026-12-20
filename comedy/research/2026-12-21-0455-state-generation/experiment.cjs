// Original fictional development data; no model inference or human labels.
const data = [
  {
    "id": "D01",
    "scene": "AI自動字幕係",
    "entities": [
      "マイクA",
      "マイクB"
    ],
    "problem": "音声が入らない",
    "goal": "声を字幕にする",
    "correction": "そっちの音声が入ってないんです！",
    "boke": "では、{bad}の字幕に『音声なし』と出し続けます。",
    "human": "{bad}に『音声なし』という字幕を出せば解決です。",
    "tsukkomi": "{bad}の故障を字幕で実況してるだけだよ！"
  },
  {
    "id": "D02",
    "scene": "AI忘れ物管理",
    "entities": [
      "白い箱",
      "黒い箱"
    ],
    "problem": "持ち主不明",
    "goal": "持ち主へ返す",
    "correction": "持ち主が分からない方を返したいんです！",
    "boke": "では、{bad}を本日の新しい持ち主として登録します。",
    "human": "{bad}自身を持ち主として登録しました。",
    "tsukkomi": "{bad}が自分を迎えに来るわけないだろ！"
  },
  {
    "id": "D03",
    "scene": "AI自動翻訳の展示",
    "entities": [
      "端末ア",
      "端末イ"
    ],
    "problem": "翻訳が表示されない",
    "goal": "意味を伝える",
    "correction": "翻訳が出ない方を直してください！",
    "boke": "では、{bad}に『翻訳できません』を全言語で表示します。",
    "human": "{bad}に翻訳不能のお知らせを全言語で表示します。",
    "tsukkomi": "{bad}が一番翻訳してるの故障のお知らせじゃないか！"
  },
  {
    "id": "D04",
    "scene": "AI電子整理券",
    "entities": [
      "窓口一",
      "窓口二"
    ],
    "problem": "受付停止中",
    "goal": "客を受け付ける",
    "correction": "止まってる窓口も使いたいんです！",
    "boke": "では、{bad}の再開待ち専用の整理券を発行します。",
    "human": "{bad}の再開を待つための列を新設しました。",
    "tsukkomi": "{bad}を開けずに待ち行列だけ増やすな！"
  },
  {
    "id": "D05",
    "scene": "AIデジタル展示案内",
    "entities": [
      "東の展示室",
      "西の展示室"
    ],
    "problem": "地図から消えている",
    "goal": "展示室へ案内する",
    "correction": "地図にない方にも行きたいんです！",
    "boke": "では、{bad}に関する展示を『地図にない場所展』として地図外で開催します。",
    "human": "{bad}を紹介する展示を同じ地図外の部屋で開催します。",
    "tsukkomi": "{bad}への行き方が分からない人をそこに集めるな！"
  },
  {
    "id": "D06",
    "scene": "AI電子本棚",
    "entities": [
      "書棚甲",
      "書棚乙"
    ],
    "problem": "検索結果が出ない",
    "goal": "本を見つける",
    "correction": "検索できない方にある本を読みたいです！",
    "boke": "では、{bad}の全冊を『検索結果なし』という題名に統一します。",
    "human": "{bad}の本を全部『検索結果なし』に改題しました。",
    "tsukkomi": "{bad}の本がますます見つからなくなるよ！"
  },
  {
    "id": "D07",
    "scene": "AI採点ゲーム",
    "entities": [
      "青チーム",
      "黄チーム"
    ],
    "problem": "点数が記録されない",
    "goal": "得点を正しく記録する",
    "correction": "点数が出ないチームも採点して！",
    "boke": "では、{bad}に得点未記録の連続記録賞を授与します。",
    "human": "{bad}には得点が記録されなかった回数で優勝してもらいます。",
    "tsukkomi": "{bad}の得点だけ記録できないのに別の記録は取るな！"
  },
  {
    "id": "D08",
    "scene": "AI予約通知",
    "entities": [
      "通知X",
      "通知Y"
    ],
    "problem": "送信不能",
    "goal": "予約を知らせる",
    "correction": "送れてない通知を届けてください！",
    "boke": "では、{bad}で『送信できていません』というお知らせを送ります。",
    "human": "{bad}で送信失敗のお知らせを送ることにしました。",
    "tsukkomi": "{bad}が送れないっていう連絡も送れないだろ！"
  }
];
function run(data){
 const rows=[];const fmt=(s,bad)=>s.replaceAll("{bad}",bad);
 for(const d of data)for(const badIndex of [0,1])for(const role of ["boke","tsukkomi"]){
  const state=d.entities.map((entity,i)=>({entity,status:i===badIndex?d.problem:"正常"}));
  const actual=d.entities[badIndex];
  const input={scene:d.scene,goal:d.goal,role,state,last:role==="boke"?d.correction:fmt(d.human,actual)};
  for(const arm of ["slot0","state_bound"]){
   const target=arm==="slot0"?state[0].entity:state.find(e=>e.status===d.problem).entity;
   const line=fmt(d[role],target);
   rows.push({id:d.id,badIndex,role,arm,input,target,expected:actual,line,correct:target===actual&&line.includes(actual)});
  }
 }
 const summary={};
 for(const arm of ["slot0","state_bound"]){
  const a=rows.filter(r=>r.arm===arm);
  const pairs=data.flatMap(d=>["boke","tsukkomi"].map(role=>a.filter(r=>r.id===d.id&&r.role===role).every(r=>r.correct)));
  summary[arm]={n:a.length,correct:a.filter(r=>r.correct).length,both:pairs.filter(Boolean).length,pairs:pairs.length,unique_lines:new Set(a.map(r=>r.line)).size};
 }
 return {rows,summary};
}
console.log(JSON.stringify(run(data),null,2));
