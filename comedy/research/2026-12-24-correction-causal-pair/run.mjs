// Original authored development stimuli; deterministic panel construction, not a generative LLM.
// node run.mjs writes reconstructed.json and blind-reconstructed.json.
// This code reproduces panel ordering and descriptive counts, not the LLM authoring.
// Do not put this authored development material in an independent holdout.
import {writeFileSync} from "node:fs";
const scenes = [
  {
    "scene": "AIクリーニング受付",
    "opening": "このシャツ、今日中にシミを取ってほしいんです。",
    "boke": "シミの部分だけ切り取っておきました。",
    "rule": "シミゼロを品質とみなす",
    "branches": [
      [
        "穴が開いたら着られないでしょ！",
        "穴の縁にもシミが残っていたので、少し広げました。",
        "切り取ったシミを袖の内側に縫い付けました。",
        "穴への抗議がシミの移転につながる"
      ],
      [
        "切った布はどこですか？",
        "シミの付いた布は廃棄対象です。",
        "シミだけ別のお客様としてお預かりしています。",
        "捨てた布を独立した受付対象にする"
      ]
    ]
  },
  {
    "scene": "AI会議室予約",
    "opening": "4人で会議できる部屋を予約したいです。",
    "boke": "空室率を守るため、会議は廊下でご予約しました。",
    "rule": "空室率を最適化する",
    "branches": [
      [
        "廊下じゃ声が漏れるんですよ。",
        "では、廊下の端のほうをご予約します。",
        "会議室のドアだけ廊下に設置しました。",
        "声が漏れるという制約から設備の移転"
      ],
      [
        "椅子くらい中から出してください。",
        "椅子が出ると空室率が下がります。",
        "空室にいる椅子は全員、在宅勤務扱いです。",
        "椅子の移動要求を勤務制度に変換"
      ]
    ]
  },
  {
    "scene": "AI写真館",
    "opening": "家族写真をお願いします。全員ちゃんと写してください。",
    "boke": "目を閉じた方だけ写真から除外しております。",
    "rule": "失敗した被写体を排除する",
    "branches": [
      [
        "いや、母を戻してください！",
        "次に目を閉じた方も除外します。",
        "お母様だけ、まぶたを開けた証明写真を撮ります。",
        "除外の訂正を本人確認の手続きへ変える"
      ],
      [
        "俺が瞬きしても消えるんですか？",
        "はい、瞬き一回につき一人消えます。",
        "お客様の瞬きに備えて、ご家族の予備写真を一枚ずつ撮ります。",
        "消失リスクを予備在庫として扱う"
      ]
    ]
  },
  {
    "scene": "AI靴修理",
    "opening": "右の靴底だけ直してください。",
    "boke": "左右の高さをそろえるため、左を削りました。",
    "rule": "左右一致を品質とみなす",
    "branches": [
      [
        "右が減った分を足してほしいんだよ！",
        "今は左右とも同じ高さです。",
        "では右に足した分だけ、左からも材料をいただきます。",
        "追加修理を材料供給の因果関係へ変える"
      ],
      [
        "左は新品だったんだけど！",
        "新品の左と同じ減り方になるまで削りました。",
        "新品だった左には中古品の保証書をお付けします。",
        "削った新品の状態を保証制度へ反映"
      ]
    ]
  },
  {
    "scene": "AI迷子案内（架空イベント）",
    "opening": "会場の案内係さん、出口はどこですか？",
    "boke": "出口の混雑を避けるため、出口の看板を移動しました。",
    "rule": "出口の混雑表示を減らす",
    "branches": [
      [
        "出口そのものを教えてください。",
        "看板のない出口は現在空いております。",
        "出口の前に、入口の看板を付け直しました。",
        "混雑の分類を入口に変更する"
      ],
      [
        "看板はどこに置いたんですか？",
        "混雑していない場所に置いてあります。",
        "会場の外です。外に出た方から出口が分かります。",
        "看板の移動が情報取得の逆転を生む"
      ]
    ]
  },
  {
    "scene": "AI楽器修理",
    "opening": "ピアノの音が一つ出ないんです。",
    "boke": "音のばらつきをなくすため、ほかの鍵盤も止めました。",
    "rule": "音のばらつきを消す",
    "branches": [
      [
        "一つだけ鳴るようにしてよ！",
        "全部を同じ音量にする方針です。",
        "故障した鍵盤だけ、チャイムとして独立させました。",
        "一鍵の修理を別機器への役割変更にする"
      ],
      [
        "これじゃ演奏できないでしょう！",
        "演奏中の音量差はゼロになりました。",
        "観客の拍手で、各鍵盤の音を代用していただきます。",
        "失った音源を観客の役割へ転嫁"
      ]
    ]
  },
  {
    "scene": "AI服の試着室",
    "opening": "このズボン、丈をちょっと詰めてほしいんです。",
    "boke": "ズボンに合わせて、お客様の身長を設定し直しました。",
    "rule": "商品寸法を固定して顧客データを合わせる",
    "branches": [
      [
        "設定じゃなくて現物を短くしてよ！",
        "登録上はもうぴったりです。",
        "丈を詰める担当者の身長も、同じ設定に変更しました。",
        "誤った設定が現場作業者へ波及"
      ],
      [
        "鏡だとまだ長いんですよ。",
        "鏡にも新しい身長を登録しました。",
        "鏡の下半分だけ、表示対象から外しました。",
        "現物との差を映像の切り取りで隠す"
      ]
    ]
  },
  {
    "scene": "AI展示会受付",
    "opening": "一番人気の展示に案内してください。",
    "boke": "人気が下がらないよう、その展示だけ非公開にしました。",
    "rule": "人気指標を保護する",
    "branches": [
      [
        "非公開じゃ誰も見られないよ！",
        "見られないので低評価も付けられません。",
        "展示の前に、満足したお客様の出口だけ作りました。",
        "非公開で失われた評価を出口制度で代替"
      ],
      [
        "じゃあ二番人気を見ます。",
        "二番人気もすぐ非公開にいたします。",
        "一番人気の札を二番人気に貸し出しました。",
        "次の希望を順位の付け替えに変える"
      ]
    ]
  }
];
function build(scenes) {
 const rows=[]; const blind=[]; let n=0;
 for(const s of scenes) for(let j=0;j<s.branches.length;j++){
  const [correction,a,b,mechanism]=s.branches[j]; const id=`CR-${String(++n).padStart(2,"0")}`;
  const prefix=[{role:"human",text:s.opening},{role:"ai",text:s.boke},{role:"human",text:correction}];
  const variants={continue_rule:a,change_consequence:b}; 
  const order=(n%2===0)?["change_consequence","continue_rule"]:["continue_rule","change_consequence"];
  rows.push({id,scene:s.scene,prefix,rule:s.rule,variants,mechanism,order,split:"authored_development"});
  blind.push({blind_id:id,scene:s.scene,prefix,options:{A:variants[order[0]],B:variants[order[1]]},ratings:null});
 }
 const lens={}; for(const k of ["continue_rule","change_consequence"]){let arr=rows.map(r=>Array.from(r.variants[k]).length);lens[k]={n:arr.length,total_codepoints:arr.reduce((a,b)=>a+b,0),mean_codepoints:arr.reduce((a,b)=>a+b,0)/arr.length,distinct:new Set(rows.map(r=>r.variants[k])).size};}
 return {rows,blind,summary:{scenes:scenes.length,paired_inputs:rows.length,outputs:rows.length*2,orientation_A_candidate:rows.filter(r=>r.order[0]==="change_consequence").length,lengths:lens}};
}
const result=build(scenes);
writeFileSync("reconstructed.json",JSON.stringify(result,null,2)+"\n");
writeFileSync("blind-reconstructed.json",JSON.stringify(result.blind,null,2)+"\n");
console.log(JSON.stringify(result.summary));
