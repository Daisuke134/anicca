# 人間と自動エージェントが同席するときの予測

[公開された共同負担の実験](https://doi.org/10.1038/s41598-022-11518-9) の混成16組。3人と規則に従う3体が、各回 0・2・4 のいずれかを負担する。5回の履歴を与え、6回目を予測した。元CSVは人間が先に並ぶため、組ごとに席順を決定的に入れ替えた。モデルには3人と3体がいることだけを伝え、誰が人間か、識別子、属性、将来の選択は渡していない。

[人間だけの12組](../collective_risk/README-JA.md) で均等負担が強かったため、今回の採点前に補正を一つだけ決めた。Managerの予測が同じ席の前回と一致するときは残し、違えば均等負担の2に戻す。重みは変更していない。

| 人間48席 | 1席の平均絶対誤差 ↓ | 正解数 ↑ | 3人合計の平均絶対誤差 ↓ | 分布の距離 ↓ |
|---|---:|---:|---:|---:|
| Qwen3 4B Instruct 2507 | 1.042 | 29 | 2.625 | 0.292 |
| Manager v2 | 1.333 | 23 | 2.500 | 0.667 |
| Manager v2＋補正 | 1.000 | 27 | 2.250 | 0.333 |
| 全員が2 | 1.083 | 22 | 2.250 | 1.083 |
| 前回と同じ | 1.042 | 26 | 2.375 | 0.292 |

主指標は人間の1席あたりの平均絶対誤差。補正後から補正前を引くと −0.333（95%区間 −0.708 〜 +0.042）。16組中6組で改善、8組で同じ、2組で悪化。組単位の差を2万回復元抽出した。正解数ではQwenが最多で、補正の優位は確定していない。分布の距離は役割別の48席から求めたWasserstein-1で、個人の特定は問わない。

プログラム48席ではQwenが誤差0.750、Managerが1.333、補正後0.833。補正の差は −0.500（95%区間 −0.833 〜 −0.125）。[全数値](report.json) を人間と分離した。規則の予測が改善しても人間にそのまま当てはめられない。

同じ公開研究の探索的な追試。学習データとの重複は不明で、過去の別課題でも同じ公開資料を参照した。人間だけの組との差に因果解釈を与えない。人口の代表性、介入の効果、苦しさの変化は測れない。L3追加は0件。製品のモデル選択は変更しない。

## 再現

[Zenodo 6561426](https://zenodo.org/records/6561426) の CC0 ファイル。リポジトリのルートで実行。元の個票は同梱しない。2つの出力を別々に保存し、双方をハッシュで固定してから採点した。別実装でも席の対応・役割の一貫性・10通りの集計・2つの区間を照合した。

```sh
set -eu
dir=models/manager/eval/evidence/mixed_risk
work=$(mktemp -d)
curl -fsSL 'https://zenodo.org/records/6561426/files/nudge_treatment_dataset.csv?download=1' -o "$work/study.csv"
(cd "$dir" && sha256sum -c predictions.sha256)
python3 -B -m models.manager.eval.mixed_risk_score "$work/study.csv" "$dir" > "$work/check.json"
cmp "$work/check.json" "$dir/report.json"
```

再推論は任意。llama-cpp-python 0.3.38、各JSONに記載したSHA-256の重み、CPU 2スレッド、温度0、英語、出力を6席の選択に制約。環境差はあり得る。新しい出力は別の作業ディレクトリに保存する。

```sh
python3 -B -m models.manager.eval.mixed_risk "$work/study.csv" > "$work/prefix.json"
python3 -B -m models.manager.eval.mixed_risk "$work/prefix.json" --weights base.gguf > "$work/base.json"
python3 -B -m models.manager.eval.mixed_risk "$work/prefix.json" --weights base.gguf --adapter manager-v2.gguf > "$work/manager.json"
(cd "$work" && sha256sum base.json manager.json > predictions.sha256)
python3 -B -m models.manager.eval.mixed_risk_score "$work/study.csv" "$work"
```
