# Temporal submission prediction on an identity-bearing external source
2026-12-14 JST. P24.01 PARTIAL / NO PROMOTION.

OULAD fixed train BBB/DDD/FFF 2013B, val EEE 2014B, test AAA/CCC 2014J; disjoint student hash and modules; 2197/117/365 unique people, one example each; target genuine third TMA submission after cutoff by deadline. No demographics/grades. Actual two CPU logistic fits 300 updates each, 24-person isolated MLX rank2 LoRA 12 updates, 576 forwards on 32 fixed external cases. Validation-selected stratified, full test NLL 0.514839; full own/donor logistic 0.544441/0.745180. Native NLL base/old Manager/new own 0.720923/0.598510/0.656301; selected stat 0.627556; new-vs-old {'ci': [-0.02850456951594872, 0.1388058936489399], 'delta': 0.05779115965521883}; new-vs-stat {'ci': [-0.19199637358292465, 0.2383695240309764], 'delta': 0.02874490565706525}. Separate audit 365 labels, 2190 stat predictions, 24 token-bound events and 64 native forwards; max native diff 0. Single new source vs recent studies; indexed search incomplete, historical and pretraining lineage unknown. No causal inference, no promotion.

## Data and protocol
Kuzilek, J., Hlosta, M., Zdrahal, Z. (2015). Open University Learning Analytics dataset. UCI. https://doi.org/10.24432/C5KK69 (CC BY 4.0). Original article (2017) https://doi.org/10.1038/sdata.2017.171. Source URL https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip ; ZIP SHA256 f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4. Extract only assessments.csv and studentAssessment.csv. No scores, demographics, personal IDs in prompt, or public row-level data. Split people, modules, terms before model fitting. First two TMAs are known history as of second deadline; predict submission of third TMA after cutoff and by its deadline, conditional on at least one genuine observed previous submission and target not yet submitted. Missing future genuine submission is negative, not failure/intent. Banked transfer is not genuine submission. GGG omitted because zero weight.
Training and validation read before fixed model; test labels extracted only after weights frozen. Known source is new to this lane as far as indexed search shows: Online Retail rejected due previous HumanLLM experiment, OULAD search only unrelated compressed patch match; no complete historical corpus audit. A study-level training holdout is not claimed for the new adapter (same source train). Term holdout is course presentation, not exact calendar day. No cross-study confidence claim.
The stratified prior pools same two past submission states, with smoothing strength20. The logistic model uses additionally exact past timing, not given to LLM; selected stratified and native own conditions share categorical histories, while LLM sees scheduled gap and weight. Native p uses binary conditional A/B token probabilities, semantic mapping then mean over the two label orders. Donor is next distinct person within same module, no labels used in donor selection.

## Full held cohort
| Model | NLL | Brier | ECE | Accuracy |
|---|---:|---:|---:|---:|
| logistic_donor | 0.745180 | 0.273471 | 0.150708 | 50.68% |
| logistic_none | 0.700557 | 0.253610 | 0.057031 | 52.88% |
| logistic_own | 0.544441 | 0.179223 | 0.132051 | 77.53% |
| personal | 0.607708 | 0.210064 | 0.176564 | 63.56% |
| population | 0.709371 | 0.257799 | 0.092879 | 52.88% |
| stratified | 0.514839 | 0.166475 | 0.065009 | 78.90% |
| stratified_donor | 0.800261 | 0.295993 | 0.219572 | 51.51% |
| uniform | 0.693147 | 0.250000 | 0.028767 | 52.88% |

## Fixed native subset
| Model | NLL | Brier | ECE | Accuracy |
|---|---:|---:|---:|---:|
| base_donor | 1.083447 | 0.309500 | 0.279798 | 65.62% |
| base_none | 0.727073 | 0.262049 | 0.116067 | 59.38% |
| base_own | 0.720923 | 0.222602 | 0.134958 | 59.38% |
| logistic_donor | 0.777214 | 0.288084 | 0.164484 | 50.00% |
| logistic_none | 0.742396 | 0.274319 | 0.178361 | 40.62% |
| logistic_own | 0.628567 | 0.218924 | 0.126993 | 68.75% |
| new_donor | 0.681776 | 0.242353 | 0.109192 | 65.62% |
| new_none | 0.713151 | 0.257512 | 0.123943 | 59.38% |
| new_own | 0.656301 | 0.233401 | 0.140808 | 59.38% |
| old_manager_donor | 0.700380 | 0.251493 | 0.126204 | 50.00% |
| old_manager_none | 0.683683 | 0.245004 | 0.037323 | 59.38% |
| old_manager_own | 0.598510 | 0.206057 | 0.079724 | 68.75% |
| personal | 0.719578 | 0.261156 | 0.221722 | 53.12% |
| population | 0.770206 | 0.287606 | 0.215396 | 40.62% |
| stratified | 0.627556 | 0.216794 | 0.128461 | 68.75% |
| stratified_donor | 0.858545 | 0.321560 | 0.278668 | 50.00% |
| uniform | 0.693147 | 0.250000 | 0.093750 | 40.62% |

| Contrast | NLL difference | 95% participant bootstrap |
|---|---:|---|
| logistic_own-logistic_donor_full | -0.200739 | [-0.2465337729432357, -0.15489384317228125] |
| new_own-base_own | -0.064621 | [-0.34685548065486077, 0.16213026289699678] |
| new_own-new_donor | -0.025475 | [-0.10524389239510794, 0.061129964535985515] |
| new_own-new_none | -0.056849 | [-0.11532563579797556, 0.0029073988636524823] |
| new_own-old_manager_own | 0.057791 | [-0.02850456951594872, 0.1388058936489399] |
| new_own-stratified | 0.028745 | [-0.19199637358292465, 0.2383695240309764] |
| old_manager_own-old_manager_donor | -0.101870 | [-0.26026942275502285, 0.056716458041230454] |

Permutation gaps: {"base_donor": 0.5389309738529846, "base_none": 0.5771985054016113, "base_own": 0.5389309738529846, "new_donor": 0.43144104317980236, "new_none": 0.5230068077798933, "new_own": 0.43144104317980236, "old_manager_donor": 0.467912039719522, "old_manager_none": 0.5721268355846405, "old_manager_own": 0.467912039719522}. Bootstrap resamples participants, not modules or studies; only two held modules and one source. No multiple-comparison correction.
New LoRA is isolated and not latest Manager. Fixed training 12 updates, 24 people, 48 prompts; source and token-chain replay verified; adapter SHA256 e9110876cc5506cbfe8b00b0a2acd0ffca256d76b96c443076110df5e0c8b95b; historical adapter SHA256 034bda67be209435b40d9b96b417dfd5bbd492b968352db5336c02822d123ba5. Model from existing local Gemma2 snapshot, Gemma terms, no weight redistribution. Base pretraining unknown. No optimizer replay, no packed/distributed training.

## Reproduce
Read protocol.md. Existing MLX environment mlx 0.32.4, mlx-lm 0.32.2, numpy 2.5.5; prepare source zip/two CSVs and existing local base/older adapter as paths in experiment.py. Run experiment.py then audit.py in isolated directory. Raw data, private logs, row-level probabilities, and weights are intentionally not published. All reported scores are aggregate.

## Conceptual figure
```mermaid
flowchart LR
  A[First two assignments by cutoff] --> B[Train-only prior or paired LLM]
  C[Known third assignment deadline and weight] --> B
  B --> D[Probability of genuine on-time submission]
  E[Later observed submission] --> F[Independent score]
  D --> F
```

## SU02/03 parallel measurement research
A systematic review of EMA validity (https://pubmed.ncbi.nlm.nih.gov/35719870/) reviewed 32 studies comparing mobile EMA with more objective behavioral or environmental measures; agreement varied widely and no universal determinants of high agreement were established. For voluntary nonattachment EMA, predefine behavioral anchors and within-person change, separately assess subjective report and observable event agreement, contextual validity, missingness, measurement invariance and responsiveness. Do not infer craving, clinging, equanimity or wellbeing from academic submissions; do not conflate behavior prediction and a causal intervention. Rights for Japanese commercial scales remain unresolved; no items reproduced, data collection or intervention.

## Quiz
1. Why exclude an already submitted target at cutoff? It is already observed and not a future event.
2. Does disjoint person and course imply independent studies? No.
3. Is accuracy or observed submission evidence of suffering cessation? No; needs separate validated outcomes and causal evidence.

# 未知の学生・授業・学期への行動予測（OULAD）
2026-12-14 JST / P24.01 PARTIAL / 昇格なし。

2013Bの3科目で学習、2014Bの1科目で検証、2014Jの2科目で評価。人物ハッシュ、科目、学期を分離し、各人物1例。2197 / 117 / 365人。第2課題の締切時点で過去2課題の提出状態を取得し、まだ提出されていない第3課題の締切までの真正な提出を予測する。未記録、遅延、移行成績は区別しきれず、能力・意図・心理状態を推定しない。採点時刻不明のため得点を入力しない。既知の課題締切間隔・配点と本人履歴を利用。

## 実測
検証で固定した統計ベースライン stratified、全Test NLL 0.514839。全Test logistic 本人 0.544441、別人 0.745180。
固定32件のNLLは Base 0.720923、旧Manager 0.598510、新LoRA 0.656301、統計 0.627556。新LoRAと統計の差 {'ci': [-0.19199637358292465, 0.2383695240309764], 'delta': 0.02874490565706525}。全表・信頼区間はREADME英語節と集計受領証参照。実LoRA 24人・12更新・48提示、ネイティブ576回、独立監査 64回。保存済み重みの最大確率差 0。独立CSV再構築とスカラー再採点。
人物と科目の分離は同一データセット内、真の研究間Holdoutではない。歴史的Manager来歴および基底モデル汚染は不明。統計logisticの一部情報はLLMと異なる。公表は集計のみ、学習ログ・生データ・モデル重みは公開しない。追加支出、本番変更、介入なし。

## 技術講義
予測するのは P(期限内提出 | 第2課題締切までの履歴, 第3課題の既知メタデータ)。同じ履歴パターンの学習集団の成功数をs、件数をn、集団成功率をp0として、層別縮小推定は (s+20p0)/(n+20)。LLMはA/B反転を意味順序に復元し平均する。予測と因果効果は別物。
## SU02/03
EMAの妥当性レビュー https://pubmed.ncbi.nlm.nih.gov/35719870/ は32研究で客観測定との一致が大きく変動することを報告。非執着の状態・特性・人物内変化と、観測できる行動指標の対応を個別に評価する必要がある。課題提出から渇愛や非執着を推定しない。尺度利用権・心理測定実験は未達。
## クイズ
1. すでに提出済みの課題を未来予測から除く理由は？ 答: 予測時点で結果が既知。
2. 同一データセット内で人物・科目・学期を分ければ研究間汎化も証明できる？ 答: できない。
3. 期限内提出が増えれば苦しみの滅尽の因果効果も証明される？ 答: されない。
