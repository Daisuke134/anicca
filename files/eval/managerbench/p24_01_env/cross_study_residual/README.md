# Cross-study prior-conditioned residual diagnostic
2026-12-14 JST — P24.01 PARTIAL / NO PROMOTION.

Source-only cross-study diagnostic: OULAD prior/residual/val 1482/715/117; math final-grade threshold target 395 rows, 4 history patterns. 80 native forwards across source/target, 600 CPU updates. Source validation selects prior NLL 0.603535 (residual 0.608650). Target prior 0.395238, residual 0.384333, intercept 0.383779, last-outcome 0.283364, base/old/direct 0.573415/0.557429/0.597749. Residual minus intercept {'ci': [-0.0014326340868647787, 0.002560155155769774], 'delta': 0.0005539341502650762}; own minus donor {'ci': [-0.4600542526941245, -0.340577304296785], 'delta': -0.40055989996005315}. No neural gain over intercept, source gate selects prior; no promotion. Independent 395 label reconstructions, 475 scalar checks max error 2.43e-16. Different educational constructs, anonymous target rows, only two schools, pretraining and historical lineage unknown, no target-local training, no new LoRA.

## Sources
Cortez, P. (2008), Student Performance, UCI, https://doi.org/10.24432/C5TG7T CC BY 4.0. Official ZIP https://archive.ics.uci.edu/static/public/320/student+performance.zip. Only mathematics file, no demographic attributes or school identifiers in predictors. G1/G2 >=10 mapped to binary history, G3>=10 target. Prior OULAD experiment: https://github.com/Daisuke134/anicca/tree/59530e93b26f901f7b08103df43cfb0f5bc80b85/files/eval/managerbench/p24_01_env/oulad_temporal ; UCI https://doi.org/10.24432/C5KK69 CC BY 4.0. Source code local git blob independently matches pinned public code b54479b48337325f0dee16b64be9023939b31b91; existing source, base and adapters hashed. Stacking background: Breiman 1992 report https://statistics.berkeley.edu/tech-reports/367; our fixed logistic offset is not a direct reproduction.

## Model and results
logit(p) = logit(p_prior) + b + w*(logit(p_old_prior_prompt)-logit(p_prior)).
Intercept-only is a matched control. Actual residual coefficients [0.12563544578629765, -0.04294308315057981]; source validation picks unmodified prior. Frozen target-independent weights SHA256 28207f9f20fa940215213fbdcb851288f20260eca66638aabb8817875e0dafb7. Target math file SHA256 e47f9ee225e1ee6e69b7564e6dac7123e80b8486677fe111f351964cef5dec80.

### Source validation
| Model | NLL | Brier | Accuracy | ECE |
|---|---:|---:|---:|---:|
| base | 0.786114 | 0.246969 | 0.7094 | 0.191160 |
| direct_lora | 0.675300 | 0.227507 | 0.7094 | 0.151621 |
| intercept | 0.608106 | 0.208080 | 0.7009 | 0.066254 |
| last_outcome | 0.743870 | 0.242479 | 0.7094 | 0.190598 |
| old_manager | 0.633823 | 0.219802 | 0.7094 | 0.106582 |
| population | 0.670227 | 0.238626 | 0.6068 | 0.006370 |
| prior | 0.603535 | 0.206470 | 0.7009 | 0.049308 |
| prior_prompt_old | 0.677187 | 0.241805 | 0.6068 | 0.102114 |
| residual | 0.608650 | 0.208245 | 0.7009 | 0.067536 |
| uniform | 0.693147 | 0.250000 | 0.6068 | 0.106838 |

### Target diagnostic
| Model | NLL | Brier | Accuracy | ECE |
|---|---:|---:|---:|---:|
| base | 0.573415 | 0.201575 | 0.7114 | 0.229227 |
| direct_lora | 0.597749 | 0.212283 | 0.7114 | 0.243632 |
| direct_lora_donor | 0.858295 | 0.275323 | 0.6456 | 0.224406 |
| direct_lora_none | 0.655277 | 0.231171 | 0.6709 | 0.101846 |
| intercept | 0.383779 | 0.107706 | 0.8785 | 0.187490 |
| last_outcome | 0.283364 | 0.074810 | 0.9190 | 0.066582 |
| old_manager | 0.557429 | 0.201514 | 0.6709 | 0.235410 |
| old_manager_donor | 0.849354 | 0.270708 | 0.6709 | 0.213515 |
| old_manager_none | 0.640955 | 0.224240 | 0.6709 | 0.058667 |
| population | 0.640713 | 0.224125 | 0.6709 | 0.057679 |
| prior | 0.395238 | 0.111975 | 0.8785 | 0.192221 |
| prior_donor | 0.785398 | 0.290223 | 0.5139 | 0.220565 |
| prior_none | 0.640713 | 0.224125 | 0.6709 | 0.057679 |
| prior_prompt_old | 0.584856 | 0.208550 | 0.6709 | 0.280387 |
| prior_prompt_old_donor | 0.732834 | 0.250715 | 0.6709 | 0.162910 |
| prior_prompt_old_none | 0.776224 | 0.262954 | 0.6709 | 0.205320 |
| residual | 0.384333 | 0.107932 | 0.8785 | 0.184766 |
| residual_donor | 0.784892 | 0.289736 | 0.5139 | 0.226625 |
| residual_none | 0.637617 | 0.222666 | 0.6709 | 0.043224 |
| uniform | 0.693147 | 0.250000 | 0.6709 | 0.170886 |

Paired row bootstrap (4000): {"direct_lora-old_manager": {"ci": [0.025764018829135094, 0.05397661481323107], "delta": 0.04031983884784327}, "old_manager-base": {"ci": [-0.053956137665371925, 0.015014370356429755], "delta": -0.01598648552732173}, "prior-prior": {"ci": [0.0, 0.0], "delta": 0.0}, "residual-intercept": {"ci": [-0.0014326340868647787, 0.002560155155769774], "delta": 0.0005539341502650762}, "residual-prior": {"ci": [-0.012465636849424332, -0.0092013027443531], "delta": -0.010905216754579}, "residual-residual_donor": {"ci": [-0.4600542526941245, -0.340577304296785], "delta": -0.40055989996005315}, "residual-residual_none": {"ci": [-0.2925308725873075, -0.21475173423075367], "delta": -0.2532840855714662}}. Conditional on this target cohort; not school/study-cluster inference. No target retuning. No causal claim.

Protocol clarification (post-run, not a change to split): the nominal 80/20 inner split was misdescribed; because the outer train is hash mod 10 in 0..5 and the inner uses the same hash mod 5, the realized split is 1482/715 (67.46%/32.54%), not 80/20. Person sets disjoint; no refit. Old/direct checkpoints may have prior source exposure. Target has no stable person IDs; cross-source study holdout, not proof of person-level decontamination. The four history patterns reuse exact prompts, so 80 forwards are not 395 independent native runs.

## Reproduction
Prepare sibling oulad-temporal-20261214 from pinned prior experiment and its two source CSVs, receipt and locally permitted direct adapter, base and old adapter at recorded paths. Run experiment.py then audit.py with the existing MLX environment. Do not publish private_eval.json, raw source data, model weights or personal identifiers. CPU audit reopens math CSV and checks every target score and residual arithmetic; no independent native replay. All weights/inputs checked against receipt hashes, no new LoRA or release.

SU02/03: Ram et al. 2017 https://doi.org/10.1080/15427609.2017.1340052 discusses design/analysis threats to ecological validity in EMA, including person-specific ecology. Recent reporting review https://pubmed.ncbi.nlm.nih.gov/41370712/ (43 and 14 articles across two search periods) recommends standardized multilevel reporting. Predefine within-person vs between-person reliability and context sampling, missingness, responsiveness and rights; no grade-based inference of suffering, no scale items, no intervention.

## Figure
```mermaid
flowchart LR
  A[OULAD train only] --> B[Prior fit]
  A --> C[Residual fit on disjoint subset]
  B --> C
  D[Source validation] --> E[Freeze model choice]
  C --> E
  E --> F[New target grade diagnostic]
```

## Quiz
1. Does residual beating prior establish neural gain? No: compare intercept-only.
2. Why keep target labels closed during selection? To avoid target tuning.
3. Does a grade threshold measure craving or wellbeing? No.

# 研究間転移：Prior-conditioned Residual Manager
2026-12-14 JST / P24.01 PARTIAL / 昇格なし。

OULADの学習データを人物単位でPrior用1482・残差用715に分離、検証117。別のUCI Student Performance数学395行（CC BY 4.0、https://doi.org/10.24432/C5TG7T）で、前2学期の評点10以上の履歴から最終評点10以上を予測。提出と評点は異なる構成概念であり、転移診断に限定。4履歴パターンと履歴なし、A/B反転の実推論80回。600 CPU更新、既存重み凍結。ターゲットラベルを学習・選択に使わない。

| Model | NLL | Brier | Accuracy | ECE |
|---|---:|---:|---:|---:|
| uniform | 0.693147 | 0.250000 | 0.6709 | 0.170886 |
| population | 0.640713 | 0.224125 | 0.6709 | 0.057679 |
| prior | 0.395238 | 0.111975 | 0.8785 | 0.192221 |
| last_outcome | 0.283364 | 0.074810 | 0.9190 | 0.066582 |
| base | 0.573415 | 0.201575 | 0.7114 | 0.229227 |
| old_manager | 0.557429 | 0.201514 | 0.6709 | 0.235410 |
| direct_lora | 0.597749 | 0.212283 | 0.7114 | 0.243632 |
| prior_prompt_old | 0.584856 | 0.208550 | 0.6709 | 0.280387 |
| intercept | 0.383779 | 0.107706 | 0.8785 | 0.187490 |
| residual | 0.384333 | 0.107932 | 0.8785 | 0.184766 |
| residual_donor | 0.784892 | 0.289736 | 0.5139 | 0.226625 |
| residual_none | 0.637617 | 0.222666 | 0.6709 | 0.043224 |

残差モデルはPriorよりNLLを改善したが、切片のみの対照を超えず、検証ではPriorが選ばれた。最終履歴だけの固定ルールがターゲット最良。新規LoRA学習なし。独立スカラー監査 475件、最大誤差 2.43e-16。匿名行を厳密な人物と断定しない。基底・歴史的訓練来歴不明。プロトコルの80/20記述は同じハッシュの剰余を使ったため実測67.46/32.54だった。分離は成立、再調整なし。個別データ・重み公開なし。

## SU02/03
EMAの生態学的妥当性には文脈・人物特異性が重要（https://doi.org/10.1080/15427609.2017.1340052）。報告標準レビュー https://pubmed.ncbi.nlm.nih.gov/41370712/ 。非執着の人物内変化・信頼性・欠測・反応性・利用権を別に検証する。評点から渇愛を推定しない。
## クイズ
残差がPriorを改善したらニューラル増分価値が確立した？ 答: 切片対照を上回る必要がある。
ソース検証で選択したモデルをターゲット結果で差し替える？ 答: 独立評価では不可。
