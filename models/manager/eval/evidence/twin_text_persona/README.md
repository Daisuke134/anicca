# Twin-2K-500 ｜ 同じ2,058人の購入意向を公開40問で比較

既存の価格パネルの再現には QID9_1〜20 を使用しました。全40問のうち先頭20問の結果を見た後に後半も確認し、方向が変わったため、全40問を主表示にしました。分割は感度分析であり、独立した追試ではありません。

公式対応表、参加者、列と番号入りの設問テンプレートを照合します。生成時のプロンプト全文、各人に提示された商品・価格、推論予算がモデル間で完全一致したかは未確認です。両条件で参照用 Wave 1–3 と Wave 4 人回答のハッシュがそれぞれ一致しました。利用者の購入意向を再集計したもので、購買、介入効果、Managerの性能は未測定です。L3の実測件数への加算は0件です。

## 同じ人に対応させた差

|標準 Text Persona の公開予測|本人との一致|人を入れ替えた期待値|購入意向ありの割合の平均絶対誤差|分散比の平均|
|---|---:|---:|---:|---:|
|GPT4.1-mini|66.87%|52.40%|14.03ポイント|0.846|
|Gemini-Flash2.5|66.94%|48.79%|16.15ポイント|0.970|

本人ごとの一致率の差（Gemini − GPT）は、全40問で +0.074 ポイント（近似95%区間 −0.600〜+0.748）、先頭20問で +0.515、後半20問で −0.367。3区間ともゼロを含みます。固定した公開予測と列を条件とし、2,058人の対応差の平均に標準誤差の1.96倍を加減しました。82,320回答を独立に扱っていません。入れ替え基準は各人の回答ベクトルをまとめて無作為に並べ替えたときの全順列の期待値で、偶然の本人一致を含みます。割合の誤差は設問別の二値回答の Wasserstein 距離を等重みで平均しました。

## 再現と出典

[項目別集計と各入力のSHA-256](aggregate.json) ・ [コード](../../twin_text_persona.py) ・ [ネットワーク不要のテスト](../../tests/test_twin_text_persona.py)

配布元の固定版のみを取得し、既存の score_twin_2k_500 を使用します。研究の利用条件、列の対応表、両条件の参照データ、人数、設問、予測のいずれかが変わった場合は停止します。1種類の公開条件だけを読み、学習や外部推論を行いません。リポジトリのルートで実行してください。

```sh
python3 -B -m unittest models.manager.eval.tests.test_twin_text_persona
python3 -B -m models.manager.eval.twin_text_persona | cmp - models/manager/eval/evidence/twin_text_persona/aggregate.json
```

Olivier Toubia, George Z. Gui, Tianyi Peng, Daniel J. Merlau, Ang Li, Haozhe Chen (2025). [Twin-2K-500](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/tree/f883165a3026fde855dfd448e0cd16443ab257b6) ・ [配布元の第4節およびライセンス表示](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/blob/f883165a3026fde855dfd448e0cd16443ab257b6/README.md) ・ [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。変更は列の対応付け、二値化、項目別集計、個人別対応差の集計です。
