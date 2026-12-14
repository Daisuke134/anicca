# Reward-matched Bayesian residual: development ablation
2026-12-14 JST · P24.01 / SS21 PARTIAL · NO PROMOTION.

Development-only reward-matched control on the previously evaluated 2026 IGT cohort (59 people, 4130 rolling trials), source-only 341 train / 66 validation, old 210 excluded. 81 PVL candidates per arm, 60 total EM iterations, 900 full-batch SGD head updates. Reward hybrid vs constant-outcome hybrid NLL 1.177047 vs 1.200085, paired participant CI [-0.02303811123864769, -0.029480352224279346, -0.016985516365714597]. Source selects reward_linear (val 1.080380); dev NLL 1.168481 vs Markov 1.200895, CI [-0.03241331750821741, -0.04065713294611701, -0.024201459597206872]. MLP NLL 1.176383 loses linear, CI [0.007902073724673088, 0.0038083285081973372, 0.012580511514510334]; ECE linear 0.020729 vs raw hybrid 0.051774, Markov 0.018041. Scalar scoring 68 metrics max 2.89e-15; prefix and no-reward mutation errors zero. Python normal/-O weights, validation, receipt exact hash match. No new Manager inference or LoRA, no new independent data, no promotion. Zapata et al. public data repo license null/no LICENSE in root, not ingested.

## Provenance and limitations
Source Steingroever et al. (2015) https://doi.org/10.5334/jopd.ak CC BY-SA 4.0; external development data Chavez-Sanchez et al. (2026) https://doi.org/10.17632/2pw2m39yct.2 CC BY 4.0, https://doi.org/10.1038/s41597-026-06662-0. Research only, no raw rows, identity, EEG or clinical files. New candidate Zapata et al. https://doi.org/10.1027/1618-3169/a000636 points to https://github.com/JulietaZapata/IGTandMetacognition; GitHub API returned license:null and no root LICENSE. Open-data statement not a verified reuse license, so no data loaded. Other candidate hmmr IGT dataset package GPL but separate data rights unverified, not loaded. Historical base-model contamination unknown; this study's neural head has no pretrained base. Prior source test remains excluded from training. Previous external outcomes already seen, not confirmatory, no test-driven tuning during this execution. Same nominal grid/EM and constant +1 reward arm; constant arm collapses some grid dimensions and is not an optimized choice-only architecture.

## Results
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|constant_adaptive|1.305885|0.710093|0.376998|0.040936|
|constant_hybrid|1.200085|0.645668|0.483777|0.046799|
|constant_hybrid_temp_0.8|1.195969|0.641731|0.483777|0.018388|
|constant_hybrid_temp_1.25|1.214275|0.654692|0.483777|0.083712|
|constant_hybrid_temp_1.5|1.229678|0.664029|0.483777|0.109318|
|constant_intercept|1.199570|0.645528|0.482324|0.043911|
|constant_linear|1.193930|0.640112|0.488378|0.018034|
|constant_mlp|1.196881|0.643179|0.484988|0.035259|
|markov|1.200895|0.641922|0.487893|0.018041|
|reward_adaptive|1.238918|0.674167|0.423971|0.019683|
|reward_hybrid|1.177047|0.632721|0.495884|0.051774|
|reward_hybrid_temp_0.8|1.172185|0.628316|0.495884|0.017911|
|reward_hybrid_temp_1.25|1.192789|0.642629|0.495884|0.086884|
|reward_hybrid_temp_1.5|1.209874|0.652953|0.495884|0.113705|
|reward_intercept|1.177869|0.633228|0.497094|0.051041|
|reward_linear|1.168481|0.626545|0.496368|0.020729|
|reward_mlp|1.176383|0.631924|0.493220|0.041178|

Paired 2000 participant bootstrap (conditional on this development cohort, no adjustment for multiple contrasts): {"reward_hybrid minus constant_hybrid": [-0.02303811123864769, -0.029480352224279346, -0.016985516365714597], "reward_hybrid minus markov": [-0.023847893886554953, -0.03119751827283171, -0.015418695444761954], "reward_linear minus markov": [-0.03241331750821741, -0.04065713294611701, -0.024201459597206872], "reward_mlp minus constant_mlp": [-0.020497832881365502, -0.026244106991039254, -0.01500452526275099], "reward_mlp minus reward_hybrid": [-0.000663349896989372, -0.0020828576509122378, 0.0005760596619971422], "reward_mlp minus reward_intercept": [-0.0014860799982946368, -0.002948231261999254, -0.0001647541645903471], "reward_mlp minus reward_linear": [0.007902073724673088, 0.0038083285081973372, 0.012580511514510334]}. No claim of causal effect of a real-world reward intervention. One-step actual observed prefixes, not open-loop simulation.

## Implementation and reproduction
Read protocol.md and prior IGT reward code at public commit 755b3ec26ea989e1e5cb71421cafa5739914250b. In a new sibling directory of prior igt-reward-20261214 and igt-matched-20261214 directories, place ablation.py. The exact historical weights (private research asset) SHA256 ad1ae22d78580b254d1468712c1ce1e08dd7d1c77f35db23de569d1d74633f04 and source ZIP f1d2329fd881628d89d8d4bf1ead649f3590470fe8a5338f1e2b38a38f1ccebf are required by the fail-closed code. Public source and scores available, exact independent public replay not verified because old weights are private; authorized team can replay with cached inputs. Run with NumPy 2.5.5: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python ablation.py train, then python ablation.py eval. Repeat with -O. New weights hash 09789ff8cd785aeb207edbb934eeebd2d98e85de36b68f2a983f08612f298a5d. Training freezes weights before reading evaluation CSVs. Score audit independently computes scalar metrics, not entire predictor. Changing future reward does not change preceding predictions; constant-outcome arm invariant to reward changes. All heads use same fixed 150 full-batch updates; MLP 80 parameters (8x8+8+8), linear 8. Actual CPU training; MLX GPU smoke test only. No native Manager or production changes.

## Diagram
```mermaid
flowchart LR
 A[Observed choice prefix] --> B[Personal Markov]
 A --> C[Reward or constant outcome]
 C --> D[Bayesian PVL mixture]
 B --> E[Fixed 75/25 prior]
 D --> E
 E --> F[Intercept / shared linear / shared MLP]
 F --> G[Next-choice distribution]
```
## Quiz
1. Does a lower development NLL prove an independent win? No.
2. Is the constant-reward model an exact substitute for an optimized reward-free learner? No.
3. Did the MLP beat the linear correction? No.
4. Do task credits measure craving or suffering? No.

SU02/03: IGT rewards are not nonattachment or welfare measures. Longitudinal EMA study https://pubmed.ncbi.nlm.nih.gov/39668642/ reports lagged hypotheses unsupported both in state EMA and three-wave trait study; do not infer a causal intervention effect. Japanese rights, measurement invariance, longitudinal responsiveness still unverified.

# 報酬情報の増分価値とベイズ残差：開発用アブレーション
2026-12-14 JST · P24.01 / SS21 PARTIAL、昇格なし。

2015年学習341人・Validation66人で学習し、既に評価済みの2026年IGT 59人・4,130試行を開発診断に使用。報酬を全て+1に置き換えた対照との比較で、実報酬HybridのNLLは 1.177047、対照は 1.200085。差と95%区間 [-0.02303811123864769, -0.029480352224279346, -0.016985516365714597]。同じ81候補・30 EMだが、定数報酬では一部候補が重複するため最適化された報酬なしモデルとの比較ではない。

線形残差がSource Validationで選ばれ、開発NLL 1.168481、Brier 0.626545、ECE 0.020729。8隠れユニットのMLPを実学習したがNLL 1.176383 で線形より悪化。参加者単位2000回Bootstrap。68スカラー指標の独立再採点最大誤差 2.89e-15、未来報酬改変・報酬なし条件の差0。通常/-Oの重み・受領証・ValidationのSHA一致。900回CPUヘッド更新、60回EM。Manager本体の新規推論・LoRAなし。

新規独立研究候補 https://doi.org/10.1027/1618-3169/a000636 は著者公開リポジトリの明示的ライセンスが未確認（API license:null、ルートLICENSEなし）につきデータ未取得。今回の結果を確認的外部評価とは扱わない。生データ・重みの公開なし。SU02/03：課題の報酬は渇愛・非執着の測定ではない。縦断EMA https://pubmed.ncbi.nlm.nih.gov/39668642/ は時間差の関連を支持しない。日本語尺度の利用条件と測定不変性は未解決。

## クイズ
1. 報酬なし対照を設ける理由：モデル容量や適応機構の効果と報酬情報の価値を区別するため。
2. MLPが線形より高性能か：今回は否。
3. 既評価の開発結果から昇格できるか：できない。
