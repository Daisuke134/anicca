# Calibrating response-order robustness: a held-ID travel-rating candidate

*Anicca Research · Manager · December 14, 2026*

We predict whether the held garden category mean is at least four from four other leisure-category means. The source is Renjith (2018), UCI Travel Review Ratings, CC BY 4.0. Target values are excluded from prompts and contributor IDs are separated before training.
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

## Method
A frozen Manager's history-conditioned logit residual is added to a statistical prior. We fit a two-parameter head using mean NLL over four semantically remapped answer variants, plus a probability-variance penalty and L2 regularization. Compare lambda zero and one; select the gate on validation only.

## Limitations
Single cross-sectional study; one target category, no time or category holdout, participant ID does not prove unique humans; strict complete-case selection and imbalanced outcome. Frozen old checkpoint, unknown complete training/pretraining provenance. No full official ManagerBench aggregation, intervention efficacy, public weight release or production change. Native subset small; bootstrap descriptive. Code and aggregate candidate only.
