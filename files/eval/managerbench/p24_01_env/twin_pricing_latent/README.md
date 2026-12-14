# Twin-2K pricing latent-trait diagnostic — 2026-12-14
PARTIAL/development only, no promotion: official Twin-2K pricing labels at ae844ad12168c18d604fad0f68e1de8041cc23bf; 2058 participants, official split 1646/206/206 exact split digest, disjoint 12 support/12 train/5 val/6 test questions; 19752/1030/1236 observed targets. Rank-2 penalized logistic support factor fit and shared cold-item prediction, 2400 training updates. Validation-selected latent NLL .665089 vs personal .673240 and memory .672216, crossed 95% latent-personal [-.021255,+.005087]; own-donor -.054611 [-.083553,-.026866]. Human retest agreement .846278 reference only; 12 scalar metric checks max 1.11e-16, normal/-O identical. No independent new cohort, no Manager inference, no new adapter, no deployment.

## Data and implementation
Toubia et al., Twin-2K-500, CC BY 4.0, https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/tree/ae844ad12168c18d604fad0f68e1de8041cc23bf ; https://doi.org/10.1287/mksc.2025.0262. Reuse existing d0rj canonical split contract https://huggingface.co/datasets/d0rj/Twin-2K-500_env/blob/main/docs/dataset.md and prior gate receipt. Pinned HF LFS OIDs match both label CSVs, catalog Git blob verified. Restrict to 35 pricing items; no demographic/sensitive profile or individual prediction export. Fit rank-2 logistic support model on historical train participants, infer held latent from support, estimate shared query model from train wave4 outcomes and item metadata. Bergner et al. https://doi.org/10.1007/s11336-021-09788-9 motivates latent traits, not a claimed reproduction.

## Validation
|Model|NLL|Brier|Accuracy|ECE10|
|---|---:|---:|---:|---:|
|uniform|0.693147|0.250000|0.438835|0.061165|
|population|0.685675|0.246273|0.561165|0.003804|
|personal|0.670418|0.238263|0.611650|0.065351|
|item|0.685835|0.246352|0.561165|0.003389|
|memory|0.669906|0.238495|0.600000|0.039921|
|latent|0.663317|0.235408|0.611650|0.042066|

## Scoped held-person/held-question development test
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
Human wave1-3 vs wave4 agreement 0.846278, evaluated separately; different information budget from models.
## 日本語講義
ロジスティック潜在因子では既知回答から人物の2次元潜在表現を推定し、未知項目の価格・カテゴリ属性と組み合わせる。本人の記憶を平均だけに圧縮したモデルと比較することで潜在情報の増分を測る。今回Validationで選んだ潜在モデルはNLLでPersonal Priorより良い点推定だが区間は0をまたぐ。再テスト一致率は人間の回答安定性の参照値であり、予測上限ではない。
## SU02/03
Juneau et al. 2020, EQUA-S https://doi.org/10.7717/peerj.9405 (N=265; two-factor equanimity). Distinguish equanimity, nonattachment and clinical outcomes; item reuse rights, Japanese measurement invariance and longitudinal responsiveness remain unverified. No scale items reproduced.
## Quiz
1. Why cannot a standard item-specific IRT model predict unseen items directly? Item parameters are unestimated; shared metadata or a prior is necessary.
2. Can human retest agreement be treated as a guaranteed accuracy ceiling? No; different information and measurement error.
3. Does a reused cohort constitute independent evidence? No.
## Reproduce
Use Python with NumPy 2.5.5. Obtain the three pinned files from question_catalog_and_human_response_csv/ into ~/halo-training/research-cache/twin-ae844ad; run latent.py normally and with -O. Only aggregate receipt and shared weights are written. No raw person identifiers exported.
## Limitations
Previously used pricing cohort and questions, so this is a development diagnostic, never new independent test evidence; earlier split variants may differ, historical training lineage and base pretraining unknown. Only the canonical current train participants contribute to this fit. Test labels exist in memory prior to training but never enter fitting/selection; not blinded. Query metadata is only log1p price and nonfood indicator, not semantic MIRT or full IRT cold-start. Human retest uses same item across waves, not a model input or an upper bound. Crossed bootstrap six items and one study, descriptive only; no multiplicity adjustment. Donor fixed cyclic assignment, not permutation inference. No native scorer or adapter run. No raw participant data or individual latents saved. Initial log(price) failed on legitimate zero price before fitting; corrected to log1p for every item and recorded. No spend or release.
