# 行動モデルの回答順序を校正する：旅行評価による独立研究候補

*Anicca Research · Manager · 2026年12月14日*

4つの観光カテゴリの平均評価から、庭園の平均評価が4以上かを予測した。対象はUCI Travel Review Ratings（Renjith, 2018、CC BY 4.0）。対象カテゴリの値は入力せず、評価者IDを学習前に分離した。時系列のない横断データである。
UCI Travel Review Ratings, DOI https://doi.org/10.24432/C5C31Q, CC BY 4.0, 5456 rows/3057 eligible, held-ID train/val/test [1834, 611, 612]; native [20, 12, 32], 1024 frozen Gemma2 Base/SFT v2 forwards. Full statistical quadratic NLL 0.235172; native chosen statistical 0.207872, Manager own 0.773925, donor 0.771342, no-history 0.776210, invariant head 0.230464, validation-selected gate 0.207872 (alpha=0.0). PARTIAL/no promotion.

|Model|NLL|Brier|ECE|
|---|---:|---:|---:|
|base|0.805424|0.305757|0.499122|
|gate|0.207872|0.054475|0.030537|
|invariant|0.230464|0.057844|0.038859|
|linear|0.217614|0.056224|0.061213|
|manager_donor|0.771342|0.288989|0.479826|
|manager_none|0.776210|0.291416|0.482517|
|manager_own|0.773925|0.290268|0.481287|
|population|0.237756|0.059164|0.023876|
|quadratic|0.207872|0.054475|0.030537|
|residual|0.230454|0.057842|0.038853|
|support_prior|0.270311|0.082585|0.106917|
|uniform|0.693147|0.250000|0.437500|

## 学習方法
統計priorのlogitに凍結Managerの履歴あり・なしのlogit差を残差として加えた。4条件の回答ラベルと提示位置を意味に対応させ、NLL＋条件間確率分散＋L2で2パラメータのヘッドを学習した。lambda=0と1を同条件比較。Testを見て重みを変更しない。順序への感度を減らすことと予測の正確さは別の課題である。

## 制約
Single cross-sectional study; one target category, no time or category holdout, participant ID does not prove unique humans; strict complete-case selection and imbalanced outcome. Frozen old checkpoint, unknown complete training/pretraining provenance. No full official ManagerBench aggregation, intervention efficacy, public weight release or production change. Native subset small; bootstrap descriptive. Code and aggregate candidate only.
