# Reward-conditioned dynamic behavioral prediction: external IGT study
2026-12-14 JST · P24.01 / SS21 PARTIAL · no promotion.

Reward-conditioned IGT, source 6/2 studies 341/66 persons, retired previous test outcomes not used for fit/selection; new independent 2026 Guadalajara study 59 persons/4130 rolling trials, 59/59 behavioral files repository SHA verified, zero exact 90-choice overlap with train/val. 81-point PVL Delta parameter grid, RW subset, empirical Bayes finite mixture fitted 30 EM updates; source validation selects 75% personal Markov +25% adaptive PVL. External NLL 1.177047 vs personal Markov 1.200895, paired participant CI [-0.023847893886554953, -0.03116988603237811, -0.01547069728476907]; adaptive PVL 1.238918 vs pooled 1.298492. Calibration ECE worsens. Pure scalar audit 53690 predictions/52 metrics, max 5.66e-14, normal/-O same; source-only prior reconstructed exactly. Native 128 forwards on 16 cases: base choice/reward 1.325114/1.556801, old Manager 1.333997/1.340507, hybrid 1.195710. No new neural training, no promotion, single external study; historical contamination unknown.

## Sources and rights
Steingroever et al. (2015), https://doi.org/10.5334/jopd.ak and https://osf.io/8t7rm/ (CC BY-SA 4.0; https://osf.io/download/5pfey/). Chavez-Sanchez, Torres-Ramos, Roman-Godinez and Salido-Ruiz (2026), https://doi.org/10.17632/2pw2m39yct.2 (CC BY 4.0; article https://doi.org/10.1038/s41597-026-06662-0). Research-only use. Only IGT.csv choice and signed outcome columns downloaded; 59 files, 287981 bytes, repository hashes checked. No row-level data, person identifiers, EEG/clinical data, or trained weights published publicly. No claim that training on CC BY-SA data creates unrestricted commercial model rights. The two studies share the task, not necessarily identical protocols or payoff schedules. Exact prefix duplicate check is not proof of identity or pretraining independence.
Model equations adapted independently from published PVL Delta literature https://doi.org/10.1080/03640210802352992 and https://doi.org/10.3389/fpsyg.2013.00898, checked against upstream GPL3 hBayesDM Stan file https://github.com/CCS-Lab/hBayesDM/blob/134a4d57aaa0fef030cc5d4bd0fbd7cf7105ec69/commons/stan_files/igt_pvl_delta.stan; no native Stan/HMC executed, finite-grid empirical Bayes rather than full continuous hierarchical fit. Net credits divided by 100, inverse temperature directly parameterized. No attribution of latent RL parameters to psychological diagnoses.

## Validation (source only)
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|adaptive_pvl|1.203984|0.651992|0.4513|0.017714|
|ev|1.513658|0.796618|0.3015|0.128243|
|hybrid_0|1.111357|0.586325|0.5472|0.016778|
|hybrid_0.25|1.088090|0.579435|0.5481|0.045316|
|hybrid_0.5|1.098182|0.588082|0.5433|0.071763|
|hybrid_0.75|1.133455|0.612268|0.5095|0.051917|
|hybrid_1|1.203984|0.651992|0.4513|0.017714|
|persistence|1.327103|0.718442|0.5013|0.198701|
|personal_markov|1.111357|0.586325|0.5472|0.016778|
|population|1.360667|0.738555|0.2639|0.053647|
|pvl|1.293557|0.701084|0.4188|0.049096|
|rw|1.358296|0.730508|0.3810|0.052183|
|uniform|1.386294|0.750000|0.1513|0.098701|

## Frozen external result
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|adaptive_pvl|1.238918|0.674167|0.4240|0.019683|
|ev|1.533757|0.808935|0.2712|0.141495|
|hybrid_0|1.200895|0.641922|0.4879|0.018041|
|hybrid_0.25|1.177047|0.632721|0.4959|0.051774|
|hybrid_0.5|1.177227|0.635028|0.4976|0.069809|
|hybrid_0.75|1.196176|0.648843|0.4632|0.039632|
|hybrid_1|1.238918|0.674167|0.4240|0.019683|
|persistence|1.519038|0.836804|0.4027|0.297337|
|personal_markov|1.200895|0.641922|0.4879|0.018041|
|population|1.347802|0.731191|0.3479|0.030442|
|pvl|1.298492|0.704004|0.3998|0.015393|
|rw|1.363517|0.734502|0.3504|0.034697|
|uniform|1.386294|0.750000|0.1525|0.097458|
Conditional paired participant bootstrap (2000): {"adaptive_pvl-pvl": [-0.059573602380261194, -0.08036642070691591, -0.042216961126622043], "adaptive_pvl-rw": [-0.12459894788097006, -0.15712964784202987, -0.09604619766658275], "hybrid_0.25-personal_markov": [-0.023847893886554953, -0.03116988603237811, -0.01547069728476907], "hybrid_0.25-uniform": [-0.20924763439140784, -0.26019240487485773, -0.1606127034923579]}. No research-level inference from a single external study. Source-selected mixture improves NLL and Brier vs Markov but top-label ECE worsens; compare non-reward residual on a separately held study in future. All weights frozen before behavioral download. Prior Wood/Steingroever2011 outcome rows not used for fit or selection. Native prompt comparison supplements, not confirmatory performance. One-step actual prefix is not autonomous trajectory simulation.

## Native 16 cases
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|adaptive_pvl|1.282007|0.705005|0.3125|0.178901|
|base_choice_only|1.325114|0.719996|0.3750|0.078316|
|base_reward|1.556801|0.846632|0.0625|0.330388|
|hybrid_0.25|1.195710|0.646852|0.5000|0.111959|
|old_manager_choice_only|1.333997|0.724984|0.3125|0.013264|
|old_manager_reward|1.340507|0.727958|0.3750|0.077398|
|personal_markov|1.204026|0.647865|0.5000|0.062605|
|uniform|1.386294|0.750000|0.0625|0.187500|
Two option rotations mapped to deck order. 128 real MLX forwards, 61.35s, peak 5.72GB. Full-history statistical model vs last-20 reward/choice representation plus full choice counts in LLM; different information representation. No independent native re-inference; no new neural weights.

## Reproduction
Create a directory named igt-reward-20261214 and sibling igt-matched-20261214; place 2015 ZIP as sibling/source.zip and verify f1d2329fd881628d89d8d4bf1ead649f3590470fe8a5338f1e2b38a38f1ccebf. With NumPy 2.5.5, run source_prior.py if historical private weights are unavailable (creates source-only prior/Markov file; historical bundle hash will differ, probabilities identical). Run reward.py before accessing external responses. Retrieve folder metadata from https://data.mendeley.com/public-api/datasets/2pw2m39yct/folders/2 as folders.json, run fetch_external.py, evaluate.py, audit.py and python -O audit.py. Native.py additionally requires authorized local Gemma2 and old Manager weights. Exact executed trained mixture stored privately; SHA256 ad1ae22d78580b254d1468712c1ce1e08dd7d1c77f35db23de569d1d74633f04. External manifest stored privately; SHA256 8f9c161d074144fdd9eae792e92fd1c7af86ea6a3983d5cbac13b68cb08ad302. Public metadata endpoints initially returned 400/404; corrected to folder_id=root and folders/2 by inspecting public website bundle, not bypassing authorization. Private receipt hashes bind inputs. Normal and optimized scalar audit identical; no native optimizer replay.
SU02/03: 2024-12-12 published longitudinal EMA study https://doi.org/10.1111/aphw.12634 (69 persons, 2446 responses) reported contemporaneous mediation but no significant lagged state mindfulness association with later nonattachment/affect as specified. Do not infer time-lag causal benefit from concurrent association. IGT reward is task credits, not craving, clinging or suffering; no clinical/EEG data used, no intervention. Japanese scale rights/invariance/response to change remain unverified.

## Diagram
```mermaid
flowchart LR
 A[Observed choice and net reward] --> B[PVL delta state]
 B --> C[Sequential Bayesian grid mixture]
 A --> D[Personal Markov]
 C --> E[25 percent PVL]
 D --> E
 E --> F[Frozen next-choice distribution]
```

## Quiz
1. Does validation-selected 25% PVL imply the model estimates true psychological traits? No.
2. Does lower NLL guarantee better calibration? No.
3. Does rolling forecasting establish open-loop simulation accuracy? No.

# 報酬条件付き動的行動予測：独立IGT研究
2026-12-14 JST · P24.01 / SS21 PARTIAL、昇格なし。
Reward-conditioned IGT, source 6/2 studies 341/66 persons, retired previous test outcomes not used for fit/selection; new independent 2026 Guadalajara study 59 persons/4130 rolling trials, 59/59 behavioral files repository SHA verified, zero exact 90-choice overlap with train/val. 81-point PVL Delta parameter grid, RW subset, empirical Bayes finite mixture fitted 30 EM updates; source validation selects 75% personal Markov +25% adaptive PVL. External NLL 1.177047 vs personal Markov 1.200895, paired participant CI [-0.023847893886554953, -0.03116988603237811, -0.01547069728476907]; adaptive PVL 1.238918 vs pooled 1.298492. Calibration ECE worsens. Pure scalar audit 53690 predictions/52 metrics, max 5.66e-14, normal/-O same; source-only prior reconstructed exactly. Native 128 forwards on 16 cases: base choice/reward 1.325114/1.556801, old Manager 1.333997/1.340507, hybrid 1.195710. No new neural training, no promotion, single external study; historical contamination unknown.

2015年の6学習研究341人・2検証研究66人を再利用。2026年の独立研究（https://doi.org/10.17632/2pw2m39yct.2、CC BY 4.0）59人・4,130試行。過去の選択と報酬を使い次の選択を予測。データ取得前に学習・混合係数を固定。81候補・30回EM。過去Testの結果を再調整に使わず、研究を跨ぐ完全同一人物の有無や基底モデル汚染は未証明。
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|adaptive_pvl|1.238918|0.674167|0.4240|0.019683|
|ev|1.533757|0.808935|0.2712|0.141495|
|hybrid_0|1.200895|0.641922|0.4879|0.018041|
|hybrid_0.25|1.177047|0.632721|0.4959|0.051774|
|hybrid_0.5|1.177227|0.635028|0.4976|0.069809|
|hybrid_0.75|1.196176|0.648843|0.4632|0.039632|
|hybrid_1|1.238918|0.674167|0.4240|0.019683|
|persistence|1.519038|0.836804|0.4027|0.297337|
|personal_markov|1.200895|0.641922|0.4879|0.018041|
|population|1.347802|0.731191|0.3479|0.030442|
|pvl|1.298492|0.704004|0.3998|0.015393|
|rw|1.363517|0.734502|0.3504|0.034697|
|uniform|1.386294|0.750000|0.1525|0.097458|
NLL差 [-0.023847893886554953, -0.03116988603237811, -0.01547069728476907]（人物再標本化2000回、単一研究内）。NLL改善とECE悪化を区別。純粋Python独立監査 53690予測、52指標、最大誤差 5.66e-14、-Oも一致。新規ニューラル学習なし。
## ネイティブ補助評価
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|adaptive_pvl|1.282007|0.705005|0.3125|0.178901|
|base_choice_only|1.325114|0.719996|0.3750|0.078316|
|base_reward|1.556801|0.846632|0.0625|0.330388|
|hybrid_0.25|1.195710|0.646852|0.5000|0.111959|
|old_manager_choice_only|1.333997|0.724984|0.3125|0.013264|
|old_manager_reward|1.340507|0.727958|0.3750|0.077398|
|personal_markov|1.204026|0.647865|0.5000|0.062605|
|uniform|1.386294|0.750000|0.0625|0.187500|
16ケース、128回推論。旧Managerへの報酬入力はNLL改善なし。選択順序に対する感度と精度は別。
## 理論
PVLでは u(r)=r^alpha (r>=0), -lambda*abs(r)^alpha (r<0)、選択デッキQを Q+A*(u-Q) で更新する。有限候補の人口混合をEMで学習し、各人物の観測選択の尤度で逐次更新。個人Markovとの混合係数は検証研究で固定。完全な階層ベイズHMCではない。
## SU02/03
2024年12月12日公開の縦断EMA研究（https://doi.org/10.1111/aphw.12634）では69人・2446回答。時間差を持つ関連は有意でなかった一方、同時点の媒介が報告された。相関を因果効果としない。IGTは渇愛や苦しみを測定しない。
## クイズ
1. NLL改善は校正改善を保証するか？ しない。
2. 逐次一歩予測は自由走行シミュレーションの検証か？ 違う。
3. 旧Managerの報酬入力は今回NLLを改善したか？ 改善しなかった。
