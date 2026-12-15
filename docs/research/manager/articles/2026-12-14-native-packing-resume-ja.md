# 学習再開と系列境界の実証（2026-12-14）
P24.01 / PARTIAL / 開発診断 / 昇格なし。

- ネイティブMLX LoRA 15,360パラメータ、20 microbatches、計10 Adam更新。連続4更新と中断2+2更新のAdapterバイト列一致。重みだけを戻す対照では最大重み差 0.001272344、最大確率差 0.001959980。
- 4組の既存訓練例で、単純連結は平均 31.9724pt、ブロック因果マスクは平均 0.005321pt の確率差。推論のみであり、packed trainingは未検証。
- 独立再トークン化 8行、改変拒否 7/7、再ロード再推論 48回、採点差 3.47e-08。
- 開発8回答 NLL: Base 0.710519、連続・再開 0.710935、Uniform 0.693147（最良）。予測性能は改善せず。旧評価・基底汚染不明。

## 学習
Adam は重みだけでなく一次・二次モーメントと更新ステップを持つ。境界から再開するには固定バッチ順序・状態・ハッシュも必要。系列連結の際はloss maskに加えてサンプル間attentionの遮断が必要。今回は単一rank、dropoutなし、学習対象は各microbatch 3 tokens、固定学習率。途中の勾配、可変token重み、分散、packed trainingは未検証。

## 図
原データ → 固定順序・loss mask → 2 microbatches → Adam更新 → 重み＋Adam＋cursor保存 → 再ロード → 2更新 → SHA比較。
系列A | 系列B：通常の因果attentionではBがAを参照できる。ブロック因果マスクでは同一系列内の過去だけを参照。

## クイズ
1. 重みのみ再開で何を失うか（Adamモーメント・step）。
2. Loss maskだけで系列間の情報混入を防げるか（防げない）。
3. SHA一致は行動予測の改善を意味するか（意味しない）。

## SU02/03 parallel literature / rights note (not a measurement experiment)
Ciarrochi et al., Journal of Contextual Behavioral Science 39 (January 2026), doi:10.1016/j.jcbs.2025.100971, proposes nonattachment as flexible noticing of symbolic reward pull without automatic action, and reorientation to values/context. https://contextualscience.org/publications/experiential_attachment_nonattachment_theoryinformed_review_harmful_healthy_pursuits ; conceptual review, not a causal validation of Anicca. Author measure page https://non-attachment.com/nonattachment-scale.html states research/clinical use is free; seven-item form is six-point and no clinical cutoff. Candidate daily diary items described there are unvalidated. Do not copy items or claim Japanese commercial permission. For SU03 distinguish within-person momentary responses from trait score, test longitudinal invariance and responsiveness; no real human data, efficacy, diagnosis or liberation claim. 

Sources and reproducibility: see ManagerBench native_packing_resume README.
