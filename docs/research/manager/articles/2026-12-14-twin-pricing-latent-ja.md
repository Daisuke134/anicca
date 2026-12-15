# 未知の商品質問と潜在選好の予測
既存Twin-2K-500の再利用による開発診断。独立評価・モデル昇格ではない。本人の回答履歴12項目から2次元潜在因子を推定し、未知の商品価格・カテゴリを条件に回答を予測した。Validation選択の潜在モデルはPersonal PriorよりNLL点推定が改善したが区間は0をまたぐ。

|Model|NLL|Brier|Accuracy|ECE10|
|---|---:|---:|---:|---:|
|uniform|0.693147|0.250000|0.451456|0.048544|
|population|0.688584|0.247721|0.548544|0.008818|
|personal|0.673240|0.239249|0.600324|0.050063|
|item|0.688341|0.247601|0.548544|0.008635|
|memory|0.672216|0.239664|0.583333|0.034454|
|latent|0.665089|0.236337|0.594660|0.018038|
- latent_minus_memory: -0.007127, crossed 95% [-0.017211609432315096, 0.003168524102894401]
- selected_minus_personal: -0.008151, crossed 95% [-0.02125453855086661, 0.005086860608186324]
- latent_own_minus_donor: -0.054611, crossed 95% [-0.08355322185914385, -0.02686599417588375]
- personal_own_minus_donor: -0.094231, crossed 95% [-0.14551565824514295, -0.04512941908572842]

Previously used pricing cohort and questions, so this is a development diagnostic, never new independent test evidence; earlier split variants may differ, historical training lineage and base pretraining unknown. Only the canonical current train participants contribute to this fit. Test labels exist in memory prior to training but never enter fitting/selection; not blinded. Query metadata is only log1p price and nonfood indicator, not semantic MIRT or full IRT cold-start. Human retest uses same item across waves, not a model input or an upper bound. Crossed bootstrap six items and one study, descriptive only; no multiplicity adjustment. Donor fixed cyclic assignment, not permutation inference. No native scorer or adapter run. No raw participant data or individual latents saved. Initial log(price) failed on legitimate zero price before fitting; corrected to log1p for every item and recorded. No spend or release.

[Source and attribution](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500) · [Reproduction](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/twin_pricing_latent/)
