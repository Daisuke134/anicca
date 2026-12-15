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
