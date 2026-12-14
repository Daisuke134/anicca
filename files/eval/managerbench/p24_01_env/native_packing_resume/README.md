# Native packing isolation and checkpoint resume, 2026-12-14
Status: PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. P24.01 / #1092.

20 actual native microbatches/10 Adam updates across 3 arms, 15,360 trainable parameters. Full vs boundary-resume adapter bytes identical; max weights/probability difference 0/0; weights-only resume 0.00127234/0.00195998. Packing 4 training pairs, naive mean/max probability gap 0.319724/0.866731, block-causal mask 0.000053/0.000115. Separate native audit 48 forwards, 7/7 tamper rejects, scalar metric error 3.47e-08. Development NLL full/resume 0.710935, base 0.710519, uniform 0.693147 (best). No independent evaluation or promotion.

## Reproduce
Use prior native.py from public commit 9a75c51c590c72a83ef2fca50e63069ef3db2a74, copying it into this directory as prior_native.py (SHA256 6e087c250aaba7f00b41abe842cac0eeffe717df9f98be2be60d64864225b681). Use the cached authorized Twin-2K-500 data pinned to ae844ad12168c18d604fad0f68e1de8041cc23bf and cached Gemma 2 model verified by SHA in receipt. Run python resume.py then python -O audit.py in mlx 0.32.4/mlx-lm 0.32.2. No new downloads or spend. The generated local receipt.json includes per-pair diagnostic probabilities; only aggregate_receipt.json is published as receipt.json. The audit uses generated private logs and weights locally. Read protocol before execution. No private row logs, PID or weights committed.
## Interpretation
Actual native T.train with fixed schedule, Adam, LoRA rank2, dropout 0, accumulation 2. Full 8 microbatches; first half 4; restored 4; weights-only control 4. The actual installed trainer saves adapter weights; the isolated wrapper also saves Adam state and resumes at a clean update boundary. Mid-accumulation resume is rejected, not supported. All microbatches here have 3 valid target tokens; equal microbatch weighting is not a test of variable token-count accumulation. Block-causal layer-level forward is a candidate inference diagnostic, not native packed training or throughput proof. No separate position reset (relative RoPE); check only this Gemma2 and four pairs. Independent audit shares tokenizer/runtime, no gradient replay. Historical base contamination unknown. Previously used cohort/question set; no new independent claims. No release, no production changes.
## Sources
- Toubia et al. Twin-2K-500, CC BY 4.0: https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500
- MLX trainer and resume: https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/trainer.py and https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/lora.py
- Packed boundary explanation: https://huggingface.co/docs/transformers/main/padding_free
- Gemma license: https://huggingface.co/mlx-community/gemma-2-2b-it
## Quiz
Why does adapter-only resume differ? Adam moments and step are lost. Why is a loss mask insufficient for packing? Attention can still access earlier samples. Does a byte-identical resumed checkpoint prove better human prediction? No.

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
