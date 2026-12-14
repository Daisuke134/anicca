# Twin-2K-500 ｜ 同じ2,058人・同じ20項目で公開予測を比較

**本人回答との一致率の差は 0.52 ポイントで、95%区間は 0 を含みます。** 2モデルの過去の公開予測を、購入意向に関する同一の20項目で再集計しました。対象は標準の Text Persona 条件です。

| 指標 | GPT4.1-mini | Gemini-Flash2.5 |
|---|---:|---:|
| 本人回答との一致率 | 67.48% | 67.99% |
| 購入意向ありの割合の平均絶対誤差（小さいほど良い） | 11.61 ポイント | 14.16 ポイント |
| 予測分散 ÷ 人回答分散の項目平均（1が目安） | 0.8886 | 0.9819 |
| 分散比が参考範囲 0.85〜1.15 に入った項目 | 17 / 20 | 20 / 20 |

購入意向ありの割合は GPT4.1-mini のほうが人回答に近く、分散比は Gemini-Flash2.5 のほうが 1 に近い結果です。各人の20項目の一致率差（Gemini − GPT）を平均すると +0.515 ポイント、人を独立単位とした近似95%区間は −0.205〜+1.235 ポイントでした。各モデルの41,160件は同じ人の反復回答です。

## 比較できる範囲

配布元が同じ Text Persona 条件として公開した2モデルに限定しました。参照用の Wave 1–3 表と Wave 4 人回答表は2モデル間でそれぞれバイト一致しました。公式列対応表で購入意向の列を照合し、両モデルの全識別子と設問説明を確認しました。カタログとの人回答の不一致は0件でした。温度、推論予算、プロンプト全文の一致は未確認です。

既存の20項目を使う開発用の再集計です。新規推論は0回です。実際の購入、介入の適否、Manager の成績は未測定で、L3 の基本5項目への加算は0件です。

## 再現と出典

[項目別集計と各入力のSHA-256](aggregate.json) ・ [コード](../../twin_text_persona.py) ・ [ネットワーク不要のテスト](../../tests/test_twin_text_persona.py)

配布元の固定版のみを取得し、既存の score_twin_2k_500 を使用します。研究の利用条件、列の対応表、両条件の参照データ、人数、設問、予測のいずれかが変わった場合は停止します。1種類の公開条件だけを読み、学習や外部推論を行いません。リポジトリのルートで実行してください。

```sh
python3 -B -m unittest models.manager.eval.tests.test_twin_text_persona
python3 -B -m models.manager.eval.twin_text_persona | cmp - models/manager/eval/evidence/twin_text_persona/aggregate.json
```

Olivier Toubia, George Z. Gui, Tianyi Peng, Daniel J. Merlau, Ang Li, Haozhe Chen (2025). [Twin-2K-500](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/tree/f883165a3026fde855dfd448e0cd16443ab257b6) ・ [配布元の第4節およびライセンス表示](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/blob/f883165a3026fde855dfd448e0cd16443ab257b6/README.md) ・ [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。変更は列の対応付け、二値化、項目別集計、個人別対応差の集計です。
