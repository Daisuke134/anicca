# Wiki4HE double holdout — 2026-12-14
PARTIAL/no promotion; UCI Wiki4HE (Aibar et al. 2015; DOI https://doi.org/10.24432/C50031, CC BY 4.0), 913 rows / 910 eligible, respondent rows [545, 182, 183], distinct held query families with items [16, 2, 9], observed cases [8435, 350, 1618]. Train only 1,200 statistical updates; validation chose semantic, external-within-study held-row/item test NLL 0.766438, personal shrinkage 0.631284, population 0.748742; semantic own-donor -0.075583, crossed 95% [-0.12962266376146445, -0.022028580350601276]. Independent reloaded-weight audit 12/12 max 2.22e-16. Frozen Gemma2/SFT v2 512 forwards, native cases [8, 24]; Base 0.765274, Manager own 0.732041, donor 0.778172, none 0.691615, native selected stat 0.778257, gate 0.778257 (alpha 0.0).

## Design
Official dataset https://archive.ics.uci.edu/dataset/334/wiki4he; Aibar et al. 2015 (CC BY 4.0). Item texts paraphrased. Reuse prior travel-invariant recipe (four semantic prompt variants, conditional A/B probability, validation gate). Do not confuse this with full Twin-2K-500 official replay. Motivation: Bergner, Halpin & Vie (2021), multidimensional IRT/collaborative filtering, https://pubmed.ncbi.nlm.nih.gov/34698979/; our model is logistic shrinkage and lexical retrieval, not MIRT. Support 9 known questions, train 16, val 2, test 9, nonoverlapping item families. Test labels never fitted; grouping identical vectors is deduplication only. 2 duplicate groups grouped, one in test. No demographics or identifiers exported.

## Full held-row and held-question test
|Model|NLL|Brier|ECE|Accuracy|
|---|---:|---:|---:|---:|
|logistic|0.704591|0.252009|0.138329|0.582200|
|personal|0.631284|0.221631|0.019710|0.640915|
|population|0.748742|0.274324|0.164571|0.552534|
|retrieval|0.772070|0.283505|0.190394|0.552534|
|semantic|0.766438|0.274296|0.200356|0.567985|
|uniform|0.693147|0.250000|0.052534|0.447466|
- chosen_minus_donor: -0.075583, crossed 95% [-0.129623, -0.022029]
- chosen_minus_none: +0.009961, crossed 95% [-0.036293, +0.063066]
- chosen_minus_personal: +0.135154, crossed 95% [-0.021534, +0.275102]
- chosen_minus_population: +0.017696, crossed 95% [-0.037063, +0.082865]

## Descriptive failure diagnostic (post-hoc, no selection)
Incentives semantic NLL 0.910124, personal 0.649552; Experience semantic 0.654927, personal 0.617107. Personal own minus donor -0.140433, crossed 95% [-0.2019056245321414, -0.0847823011485789]. More semantic features did not help on the unseen item families. Personal prior is a descriptive best test arm; the validation choice remains semantic.
## Native comparison
|Model|NLL|Brier|ECE|Accuracy|
|---|---:|---:|---:|---:|
|base|0.765274|0.281723|0.223072|0.541667|
|gate|0.778257|0.273855|0.194109|0.583333|
|logistic|0.724010|0.258306|0.209097|0.583333|
|manager_donor|0.778172|0.291246|0.221339|0.375000|
|manager_none|0.691615|0.249237|0.102550|0.416667|
|manager_own|0.732041|0.268789|0.175064|0.416667|
|personal|0.678306|0.241795|0.134399|0.666667|
|population|0.720094|0.260950|0.133772|0.583333|
|retrieval|0.738191|0.268087|0.159474|0.583333|
|semantic|0.778257|0.273855|0.194109|0.583333|
|uniform|0.693147|0.250000|0.083333|0.416667|
- gate-minus-semantic: +0.000000, crossed 95% [+0.000000, +0.000000]
- manager_own-minus-base: -0.033232, crossed 95% [-0.213452, +0.129343]
- manager_own-minus-manager_donor: -0.046130, crossed 95% [-0.163072, +0.073633]
- manager_own-minus-manager_none: +0.040427, crossed 95% [-0.085775, +0.189893]
- manager_own-minus-semantic: -0.046215, crossed 95% [-0.723386, +0.524695]
- base: label 46.955pt, position 54.384pt
- manager_donor: label 27.859pt, position 43.625pt
- manager_none: label 12.668pt, position 68.370pt
- manager_own: label 30.640pt, position 45.718pt

## 日本語講義
本人の既知回答から高評価率を推定する縮小推定では、p=(s+4p0)/(n+4)。回答のない質問群を学習から完全に分けると、既存の質問に対する精度とは異なる汎化性能を測れる。今回のValidation選択モデルはTestでPersonal Priorを上回らず、選択をやり直してはならない。交差bootstrapは回答者と質問の両方を再標本化するが、独立研究間の不確実性ではない。順序平均化は頑健性診断でありモデル本体学習ではない。
## SU02/03
Whitehead et al. 2018 Nonattachment to Self Scale, https://doi.org/10.3389/fpsyg.2018.02544 : EFA n=445, CFA samples n=388 and 338, 7-item single-factor construct, reported test-retest/criterion/construct validity. Separate self-related fixation from general nonattachment. Article evidence is not permission to deploy scale commercially or proof of responsiveness/Japanese invariance/causal efficacy; no items reproduced.
## Quiz
1. Why separate query families and respondents? To distinguish item and row generalization.
2. Does a validation winner that loses on test justify retuning on test? No.
3. Why do crossed bootstrap and row bootstrap differ? Repeated responses share respondent and question.
4. Does lower NLL establish reduced craving? No; causal and consented long-term outcomes are separate.
## Limitations
One cross-sectional study, row identities are not unique-person proof, no time/study holdout. Exact identical selected-answer vectors grouped before split; one duplicate group in test, row bootstrap does not cluster it separately. Nine held questions in two families; crossed bootstrap treats questions exchangeably, conditional descriptive intervals, not study-level inference. Native subset only 8 test rows and 3 questions; no multiplicity correction. Binary threshold, missingness selection. No new adapter training, latest checkpoint or full foundation training lineage, no cloud allocation. No official aggregate integration, release, live intervention, or causal benefit claim.
## Reproduction
Download official ZIP to data.zip, run existing NumPy Python on wiki4he.py; audit.py independently reloads JSON weights and checks NLL/Brier. diagnostics.py runs post-hoc family analysis. Optional --native requires existing authorized local MLX model and exact adapter SHA; no model download or allocation. No raw IDs or rows published.
