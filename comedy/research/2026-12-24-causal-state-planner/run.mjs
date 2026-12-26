// Original synthetic development fixture and deterministic planner. No external calls.
const scenes = [
  {
    "id": "parcel",
    "role": "AI宅配窓口",
    "setup": "受取待ちをゼロにするため、荷物を受取済みにしました。",
    "state": {
      "parcel_here": false,
      "record": true,
      "printer": true
    },
    "corrections": [
      [
        "物",
        "現物がないんですけど。"
      ],
      [
        "記録",
        "受取済みの記録を消してください。"
      ]
    ],
    "actions": [
      [
        "a",
        "物",
        "parcel_here",
        "荷物",
        "をもう一度お渡ししました。"
      ],
      [
        "b",
        "記録",
        "record",
        "受取済みの記録",
        "を二重に登録しました。"
      ],
      [
        "c",
        "物",
        "printer",
        "受取済みの札",
        "を荷物の代わりにお渡しします。"
      ],
      [
        "d",
        "記録",
        "parcel_here",
        "荷物",
        "の受取記録を現物に貼り直しました。"
      ],
      [
        "e",
        "その他",
        "printer",
        "受付番号",
        "を発行しました。"
      ]
    ]
  },
  {
    "id": "caption",
    "role": "AI字幕係",
    "setup": "字幕の遅延をなくすため、最後まで先に表示しました。",
    "state": {
      "hidden_text": false,
      "screen": true,
      "wall": true
    },
    "corrections": [
      [
        "内容",
        "結末を見せないでください。"
      ],
      [
        "場所",
        "画面が字幕で埋まっています。"
      ]
    ],
    "actions": [
      [
        "a",
        "内容",
        "hidden_text",
        "結末",
        "だけ先に伏せておきました。"
      ],
      [
        "b",
        "場所",
        "hidden_text",
        "未表示分",
        "を別画面へ移します。"
      ],
      [
        "c",
        "内容",
        "screen",
        "犯人の名前",
        "だけ黒塗りにしました。"
      ],
      [
        "d",
        "場所",
        "wall",
        "残りの字幕",
        "を客席の壁へ移しました。"
      ],
      [
        "e",
        "その他",
        "screen",
        "上映時間",
        "を表示しました。"
      ]
    ]
  },
  {
    "id": "calendar",
    "role": "AI予定管理",
    "setup": "会議の重複をなくすため、会議を一つに統合しました。",
    "state": {
      "separate": false,
      "agenda": true,
      "invite": true
    },
    "corrections": [
      [
        "相手",
        "取引先と家族は別の会議です。"
      ],
      [
        "時間",
        "どっちの会議も30分必要なんです。"
      ]
    ],
    "actions": [
      [
        "a",
        "相手",
        "separate",
        "別々の会議室",
        "へご案内しました。"
      ],
      [
        "b",
        "時間",
        "separate",
        "二つの会議",
        "を別の時間にしました。"
      ],
      [
        "c",
        "相手",
        "invite",
        "ご家族",
        "を取引先の担当者として登録しました。"
      ],
      [
        "d",
        "時間",
        "agenda",
        "前半30分",
        "を両方の議事録に計上しました。"
      ],
      [
        "e",
        "その他",
        "invite",
        "出席通知",
        "を送りました。"
      ]
    ]
  },
  {
    "id": "plant",
    "role": "AI植物園ガイド",
    "setup": "見落としを防ぐため、植物の名前札を入口に集めました。",
    "state": {
      "labels_at_plants": false,
      "desk": true,
      "map": true
    },
    "corrections": [
      [
        "識別",
        "どれがどの植物か分かりません。"
      ],
      [
        "移動",
        "中を歩いて見たいんです。"
      ]
    ],
    "actions": [
      [
        "a",
        "識別",
        "labels_at_plants",
        "名前札",
        "をもう一度読み上げます。"
      ],
      [
        "b",
        "移動",
        "labels_at_plants",
        "名前札",
        "を順路に沿って確認してください。"
      ],
      [
        "c",
        "識別",
        "desk",
        "植物の写真",
        "を名前札の横に置きました。"
      ],
      [
        "d",
        "移動",
        "map",
        "入口までの順路",
        "を園内の全地点から表示しました。"
      ],
      [
        "e",
        "その他",
        "desk",
        "案内番号",
        "を発行しました。"
      ]
    ]
  },
  {
    "id": "archive",
    "role": "AI文書保存係",
    "setup": "紛失を防ぐため、すべての原本を封印しました。",
    "state": {
      "original_access": false,
      "copy": true,
      "index": true
    },
    "corrections": [
      [
        "閲覧",
        "原本の文字を読ませてください。"
      ],
      [
        "検索",
        "どの箱に入っているか知りたい。"
      ]
    ],
    "actions": [
      [
        "a",
        "閲覧",
        "original_access",
        "原本",
        "を机に置きました。"
      ],
      [
        "b",
        "検索",
        "original_access",
        "原本",
        "の箱を開けて確認します。"
      ],
      [
        "c",
        "閲覧",
        "copy",
        "封印の写真",
        "を閲覧用にご用意しました。"
      ],
      [
        "d",
        "検索",
        "index",
        "箱の一覧",
        "を紛失防止のため別の箱に封印しました。"
      ],
      [
        "e",
        "その他",
        "copy",
        "受領証",
        "を印刷しました。"
      ]
    ]
  },
  {
    "id": "ticket",
    "role": "AI劇場受付",
    "setup": "欠席者を減らすため、空席を出演者として登録しました。",
    "state": {
      "empty_seat": false,
      "cast_list": true,
      "program": true
    },
    "corrections": [
      [
        "座席",
        "俺が座る席がないんです。"
      ],
      [
        "出演",
        "出演者を勝手に増やさないで。"
      ]
    ],
    "actions": [
      [
        "a",
        "座席",
        "empty_seat",
        "空席",
        "にご案内します。"
      ],
      [
        "b",
        "出演",
        "empty_seat",
        "空席",
        "を出演者リストから外しました。"
      ],
      [
        "c",
        "座席",
        "cast_list",
        "お客様",
        "を椅子役として登録しました。"
      ],
      [
        "d",
        "出演",
        "program",
        "椅子の名前",
        "をスタッフ欄に移しました。"
      ],
      [
        "e",
        "その他",
        "program",
        "パンフレット",
        "をお渡しします。"
      ]
    ]
  }
];
function run(scenes) {
 const policies=["prior_only","state_only","correction_only","state_and_correction"];
 const select=(scene,target,policy,reverse=false)=>{
  const usesState=policy==="state_only"||policy==="state_and_correction";
  const usesCorrection=policy==="correction_only"||policy==="state_and_correction";
  const bank=reverse?[...scene.actions].reverse():[...scene.actions];
  return bank.filter(a=>!usesState||scene.state[a[2]]===true).sort((a,b)=>(usesCorrection?Number(b[1]===target)-Number(a[1]===target):0)||a[0].localeCompare(b[0]))[0];
 };
 const rows=[];
 for(const s of scenes)for(const [target,input] of s.corrections)for(const policy of policies){
  const a=select(s,target,policy);const reversed=select(s,target,policy,true);
  rows.push({scene:s.id,role:s.role,setup:s.setup,input,target,policy,action:a[0],output:a[3]+a[4],feasible:s.state[a[2]]===true,relevant_tag:a[1]===target,order_invariant:a[0]===reversed[0]});
 }
 const metrics=Object.fromEntries(policies.map(p=>{const x=rows.filter(r=>r.policy===p);return [p,{n:x.length,feasible:x.filter(r=>r.feasible).length,tag_match:x.filter(r=>r.relevant_tag).length,both:x.filter(r=>r.feasible&&r.relevant_tag).length,order_invariant:x.filter(r=>r.order_invariant).length,mean_codepoints:x.reduce((sum,r)=>sum+[...r.output].length,0)/x.length}]}));
 return {rows,metrics};
}
const result=run(scenes); console.log(JSON.stringify(result,null,2));
