# 6人のうち、次に誰がいくら出すか

[科学誌に掲載された実験](https://doi.org/10.1038/s41598-022-11518-9) の人間だけの12組で、5回分の履歴を見て6回目を予測した。参加者は0、2、4のいずれかを出す。全員が毎回2ずつ出すと10回で目標120に達する。この均等負担を単純な比較基準にした。

| 方法 | 一人当たりの平均絶対誤差 ↓ | 正答 / 72 | 6人の合計の平均絶対誤差 ↓ | 6人全員の正答 / 12 |
|---|---:|---:|---:|---:|
| 全員が2を出す | 0.722 | 46 | 3.67 | 1 |
| 前回の繰り返し | 0.972 | 43 | 4.50 | 2 |
| Qwen3 4B Instruct 2507 | 0.972 | 45 | 4.50 | 2 |
| Manager v2 | 1.167 | 39 | 5.67 | 1 |

**今回は均等負担の予測が最も正確だった。** 個人の平均絶対誤差で、Managerから均等負担を引いた差は +0.444（95%区間 +0.194〜+0.806）。Qwenとの差は +0.194（−0.083〜+0.556）。同じ組同士の差を12組単位で2,000回復元抽出。72人を独立標本とみなしていない。公開済みの小さな1実験で、事前学習との重複は不明。各国の社会、介入の因果効果、実際の苦しさへの一般化はできない。L3の独立500件から除外した。

### 自動判定の落とし穴

本当の行動と予測した行動を左右に並べ、直前の行動からの遷移頻度が高い方を機械に選ばせた。頻度の集計には他の11組の1〜5回目しか使っていない。左右を反転して平均すると、予測側を人間として選んだ割合は均等負担95.8%、前回反復91.7%、QwenとManager各79.2%。均等負担は11組で選ばれ、1組は同点。単調な答えほど高得点を取れる。人間の評価や公式のPersimmonの数値とは比較せず、モデル採用にも使わない。

### 再現

[CC0データ](https://zenodo.org/records/6561426) のうち humans_control_dataset.csv だけを使う。公開データの個票・識別子は同梱していない。[Qwen出力](base.json)・[Manager出力](manager.json)・[集計](report.json)。出力は各モデルによる12組分の予測。外部モデルへの送信なし。リポジトリのルートでPython 3.11以上で照合できる。

```sh
R=models/manager/eval/evidence/collective_risk
curl -fsSL 'https://zenodo.org/records/6561426/files/humans_control_dataset.csv?download=1' -o /tmp/cr-control.csv
python3 -m models.manager.eval.collective_risk_report /tmp/cr-control.csv "$R" > /tmp/observed.json
diff -u "$R/report.json" /tmp/observed.json
```

再推論する場合は llama-cpp-python 0.3.38 と、JSONに記載したSHA-256と一致する重みが必要。各12回、CPU、英語、6つの数字に制約、温度0。実行環境により出力に差が出る可能性がある。

```sh
python3 -m models.manager.eval.collective_risk /tmp/cr-control.csv base.gguf
python3 -m models.manager.eval.collective_risk /tmp/cr-control.csv base.gguf --adapter manager-v2.gguf
```

## どの判断が同時に外れたか

[同じ入力単位での失敗集計](failures.json)。Manager v2 が6人全員を当てたのは12組中1組。両モデルが外したのは10組で、Managerだけが外したのは1組だった。席ごとに見ると両方が外したのは24席、Managerだけが外したのは9席、Qwenだけが外したのは3席。合計金額が一致して個別行動は外れた組がManagerで1組、Qwenで2組あった。

観測済みの12入力を再採点したもの。失敗検出には「6人全員の選択が当たったか」を1組1件で渡す。席別の33誤答やアプリ障害を重ねて数えない。追試のために出力を固定し、新規推論・L3の追加件数は0とした。

```sh
dir=models/manager/eval/evidence/collective_risk
python3 -B -m models.manager.eval.collective_risk_failures /tmp/cr-control.csv "$dir" | cmp - "$dir/failures.json"
```
