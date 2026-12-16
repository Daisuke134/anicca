# R-07 · Trickle の開示時点テスト

[集計結果](aggregate.json) は、既知の事実をいつ伝えるかで採点結果がどう変わるかを調べたものです。元の対話は機械が構成し、クラウドワーカーが言い換えた SGD の注釈付きデータです。比較対象は事実の全集合を先に与えた模擬スケジュールです。モデル推論、実利用者の自発的開示、執着軽減、Persimmon 公式評価の成績を表しません。学習やモデル昇格の根拠には使いません。

## 対象と手順

Google の Schema-Guided Dialogue Dataset の dev と test から、各先頭ファイルだけを使用しました。USER 発話ごとに INFORM のサービス、スロット、大小文字と前後空白を正規化した値の組を照合し、初出だけを数えます。識別子は対話内だけで採番し、集計後に破棄します。開示がないターンも保持し、全ターンで開示のない対話は除外数を報告します。

| 分割 | 対象 / 全対話 | 除外 | 事実 | 2回目以降に初めて開示 |
|---|---:|---:|---:|---:|
| dev | 128 / 128 | 0 | 607 | 527 |
| test | 124 / 128 | 4 | 391 | 265 |

同じ事実を同じ回に伝えた割合を適合率 P とします。現行の再現率 R は、各ターンまでに参照側が伝えた事実のうち、模擬側もそこまでに伝えた数を全ターンで合計し、参照側累積数の合計で割ります。F1 は P と R の調和平均です。旧 H08 は再現率にも同じ回の一致を使いました。全条件で各事実を一度ずつ伝えるため、この診断では旧 F1 は P と一致します。

| test の開示スケジュール | P | 現行 R | 旧 F1 | 現行 F1 |
|---|---:|---:|---:|---:|
| 最初にすべて | 32.23% | 100% | 32.23% | 48.74% |
| 最後にすべて | 0% | 20.55% | 0% | 0% |
| 各回の開示数を保ち事実を入替（5通りの範囲） | 48.08–52.69% | 88.33–89.91% | 48.08–52.69% | 62.27–66.37% |
| 正解と同じ順序（上限確認） | 100% | 100% | 100% | 100% |

最初にすべて伝えると再現率は満点でも、391件中265件は参照より早すぎます。旧版と現行版の点差は同じ出力の採点差です。シャッフルは分割ごとに乱数の種 8101–8105 をリセットします。範囲は5試行の最小値と最大値です。

## 再現方法

リポジトリのルートから実行します。ネットワークは公開元からのライセンスと2ファイルの取得に使い、固定した SHA-256 を検証します。回帰テストはオフラインで実行できます。

```sh
python -m models.manager.eval.trickle_sgd > /tmp/trickle-sgd.json
cmp /tmp/trickle-sgd.json models/manager/eval/evidence/trickle_sgd/aggregate.json
python -m pytest -q models/manager/eval/tests/test_trickle_sgd.py models/manager/eval/tests/test_behavioral_extensions.py
```

[採点仕様](../../../../../docs/superpowers/specs/2026-12-14-r07-behavioral-extensions.md)・[データ変換](../../trickle_sgd.py)・[共通採点](../../behavioral_extensions.py)。旧 H08（2026-11-27）の条件を再現し、両分割の計16条件で適合率、累積再現率、旧 F1 を照合しました。

## 出典・利用条件

Google Research, [Schema-Guided Dialogue Dataset](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78). Abhinav Rastogi, Xiaoxue Zang, Srinivas Sunkara, Raghav Gupta, Pranav Khaitan, [Towards Scalable Multi-Domain Conversational Agents: The Schema-Guided Dialogue Dataset](https://doi.org/10.1609/aaai.v34i05.6394), AAAI 2020. [元ライセンス](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/blob/e852981ae34990f4358979625854259302feaa78/LICENSE.txt)。元データおよび本資料中の変換・集計データは [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) です。変更内容は初出の抽出、時点の入替と集計です。原文、個人識別子、個別の値は配布しません。
