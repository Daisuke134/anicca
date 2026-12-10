# Manager — a behavior foundation model (in training)

Manager is Anicca's model of human state transitions: given a person's
history and a candidate intervention (a notification, a message, a piece
of content), it predicts how that person's state and behavior change —
so the intervention that actually helps can be chosen, delivered,
measured, and learned from. The loop is: **predict → choose → deliver →
measure → learn**.

- **One model**: Manager.
- **One eval**: ManagerBench — cases in one common shape
  (situation → stimulus → *measured* response), scored by whether the
  model's ranking of interventions beats simple priors under the same
  harness. Ground truth is measured behavior (opened, continued, paid,
  rated, returned), never impressions.
- **One product**: Anicca, whose deliveries and measured responses are
  the training data this model learns from.

## Status

- **v0 (2026-11-14)** — the first post-training run that actually
  executes end to end: a small open-weight model post-trained on
  randomized intervention data (Hillstrom), scored with the MG-06
  uplift protocol against prior / random / classical baselines, and a
  product-side case format that lets Anicca deliveries flow into the
  same eval and training shape. See [`v0/`](v0/README.md).
- **v1 (2026-11-17)** — measured on ManagerBench's first same-conditions
  run. An honest negative result: intervention-prediction Brier 0.3827
  (prior 0.3869, best frontier model 0.3547) and comedy 1.92 / 10. The
  bottleneck is training data, not the harness. Full tables:
  [`benchmarks/managerbench/RESULTS.md`](../../benchmarks/managerbench/RESULTS.md).
- **ManagerBench (2026-11-25)** — the benchmark is now public in this
  repository: frozen harness, receipts, integrity tests and results,
  runnable offline. See [`benchmarks/managerbench/`](../../benchmarks/managerbench/).

## Feedback welcome

We publish code, data cards, weights and results specifically so that
people who know more than us can tell us what is wrong. Issues and pull
requests on this repository are the feedback channel; every result file
ships with the exact commands needed to reproduce its numbers.

## License

Code and documentation in this directory: MIT (repository license).
Model weights derived from `HuggingFaceTB/SmolLM2-135M-Instruct`
(Apache-2.0) are published under Apache-2.0. Training data terms are in
`v0/DATA_CARD.md`. Be.FM weights are **not** redistributed or loaded
commercially anywhere in this project (rights not yet clear).


## Digital twin evaluation reference (P24.01 candidate)
[ManagerBench Twin-2K-500 aggregate evidence](../../files/eval/managerbench/p24_01_twin2k_receipt.json) distinguishes held-person, held-question and same-domain support/query protocols. [Native smoke](../../files/eval/managerbench/p24_01_native_receipt.json): Manager v0 CPU 24 forwards, local Qwen 24 requests, 1/8 hard accuracy per mode; own NLL 1.6393 vs population .7908. Negative result retained, not latest Manager performance. Future model comparison requires same inputs, participant-disjoint evaluation, actual prices and full held questions, matched own/donor/no-history ablations, calibrated probabilities and external prospective evidence. No promotion, authorization or runtime change.


### P24.01 upstream evaluation environment (2026-12-05)
[ManagerBench environment validation](../../files/eval/managerbench/p24_01_env/single_question_validation.json) verifies 343,611 questions, 2,058 participants split globally, 69 upstream tests. [Native regression](../../files/eval/managerbench/p24_01_env/native_scope_receipt.json): old Manager v0 27 CPU forwards, all identity modes 2/9 accuracy; own NLL worse than donor/none and uniform. Latest model and contamination audit pending, not a release or promotion. Reuse pinned upstream evaluator; no raw persona export or production action.


### Contamination gate (P24.01 candidate)
[Actual audit receipt](../../files/eval/managerbench/p24_01_env/contamination/audit_receipt.json) and [gate](../../files/eval/managerbench/p24_01_env/contamination/gate.py): split people before any aggregation or training, retain actual contributor lineage, separate held-person vs held-question. Current builder replay before additional filters: 192/192 train candidate groups contain test contributions; train-only filter 0/192. Not proof of actual historical checkpoint contamination. Latest weight and training lineage unavailable; no new Manager score, training, promotion or production change.


### P24.01 Contamination-aware post-training candidate (2026-12-06)
[Protocol](../../files/eval/managerbench/p24_01_env/posttrain/protocol.md), [build receipt](../../files/eval/managerbench/p24_01_env/posttrain/build_receipt.json), [preflight](../../files/eval/managerbench/p24_01_env/posttrain/preflight_receipt.json), [native scores](../../files/eval/managerbench/p24_01_env/posttrain/fit_receipt.json). Actual 343611 scanned, individual train/val/test 115904/14438/14425; group targets 877/90/91, split before grouping, all 1058 pass existing trainer validator; verified training bridge uses MGR_DIST_TRAIN with 877 groups, no heldout contributors. Native frozen Manager v0 CPU 144 forwards, rank4 output adapter 2340 parameters, 40 steps, validation selects step6. Individual test NLL 2.571031→1.445218 (prior .995258); distribution CE 2.626052→1.851169 (prior 1.274874). Both lose to uniform and prior. No promotion, latest model or full SFT, no deployed change. Private training data, actual adapter bytes and lineage not published. Reproduce from pinned environment root using posttrain scripts and previous contamination/gate.py plus existing private upstream_builder.py (ops blob d015213b826d76e453a41eb6fa4d92f0b83d9ea3); current paths require adaptation. Person holdout only; base pretraining and question overlap unresolved. Preflight is a candidate, not enforced in deployed trainer.


### P24.01 Prior-conditioned Manager (2026-12-07, candidate)
[Protocol](../../files/eval/managerbench/p24_01_env/prior_conditioned/protocol.md), [selection](../../files/eval/managerbench/p24_01_env/prior_conditioned/selection_receipt.json), [native scores](../../files/eval/managerbench/p24_01_env/prior_conditioned/eval_receipt.json), [historical overlap](../../files/eval/managerbench/p24_01_env/prior_conditioned/historical_overlap_receipt.json), [strict subset](../../files/eval/managerbench/p24_01_env/prior_conditioned/strict_subset_receipt.json). Actual CPU Manager v0 and previous adapter 48+7 forwards. Mega train rows27872, six question families excluded, participant intersections0. Validation-only T4 both, alpha0/beta1 known, alpha.75/beta0 held. All24 NLL population1.432133, personal1.372218, adapter1.675917, mix1.365153; known mix=personal, held mix1.586155 vs uniform1.600287, uncertain. Previous aggregate exposure known test5/12, held0, strict known7 mix=personal1.169008 vs pop1.326338. No neural contribution on known, no promotion. Target namespace/text holdout only, unknown pretraining, old weights, no new neural training or external cohort. Reuse private verified posttrain data and local adapter; run prepare.py, audit.py, historical_audit.py, evaluate.py, strict_subset.py; no raw data or checkpoint published. Not production integration or full official benchmark.


### P24.01 Retrieval-conditioned Manager (2026-12-08, candidate)
[Protocol](../../files/eval/managerbench/p24_01_env/retrieval/protocol.md), [selection](../../files/eval/managerbench/p24_01_env/retrieval/selection_receipt.json), [audit](../../files/eval/managerbench/p24_01_env/retrieval/audit_receipt.json), [native scores](../../files/eval/managerbench/p24_01_env/retrieval/eval_receipt.json). Actual train-only lexical retrieval 114300 human answers/1646 people, 874 group distributions (717 Wave4,157 Mega); exact option-label alignment. Prior individual and aggregate history exclusions leave one validation and one test Mega family, four people each. Actual 8 CPU forwards v0+previous rank4 adapter. Validation k3 kernel temp1, model T8, alpha0. Test NLL uniform1.609438, global position prior1.648564, retrieval/mix1.694606, v0 2.528254, adapter1.534955, calibrated1.586702. Retrieval fails uniform; no promotion. Only one test family, no generalization or CI; possible semantic overlap and unknown pretraining. Historical audit limited to available records, no globally unused participant claim. No new training or latest weights, no full official score. Fresh prospective/study holdout required; no tuning further on these test cases. Reuse previous posttrain/prior local data and checkpoint, prepare.py/audit.py/evaluate.py. Code and aggregate receipts only, not production integration.


### P24.01 Independent behavioral generalization (2026-12-08, candidate)
[Protocol](../../files/eval/managerbench/p24_01_env/independent/protocol.md), [selection](../../files/eval/managerbench/p24_01_env/independent/selection_receipt.json), [audit](../../files/eval/managerbench/p24_01_env/independent/audit_receipt.json), [native scores](../../files/eval/managerbench/p24_01_env/independent/eval_receipt.json). Nasioulas et al. https://doi.org/10.1038/s41467-025-67729-x data version https://doi.org/10.5281/zenodo.17807047 CC BY4.0; 133200 raw trials, 540 IDs. First no-feedback trials split experiment1–2/3–4/5–7, 8/4/30 unique lottery tuples, 16/8/42 contexts, 175/171/194 IDs, 1400/684/2508 responses, zero within-source split intersections. 50 verified v0+adapter CPU forwards. Validation k5/tau2/T8/alpha.25. Test macro CE uniform.693147/population.673125/retrieval.683281/v0 1.149057/adapter.838405/calibrated.703631/mix.679644. Population best; no promotion. Conditional participant-cluster CI mix-uniform [-.028520,.000554], not new-study uncertainty. Audit reconstructed 4592 labels; scoped source-name checks only, unknown historical latest manifest and base pretraining. 30 lottery tuples are not 30 independent studies, only three held experiments from one paper. No raw data, new training, latest weights, full official score or deployment. Code/aggregate evidence candidate, not official aggregator integration. Source file and prior checkpoint hashes in selection and eval receipts. Attribution retained.


### P24.01 Theory-informed cross-paper evaluation (2026-12-08, candidate)
[Protocol](../../files/eval/managerbench/p24_01_env/theory/protocol.md), [selection](../../files/eval/managerbench/p24_01_env/theory/selection_receipt.json), [theory](../../files/eval/managerbench/p24_01_env/theory/theory_receipt.json), [native scores](../../files/eval/managerbench/p24_01_env/theory/eval_receipt.json), [audit](../../files/eval/managerbench/p24_01_env/theory/audit_receipt.json), [supplemental BEAST](../../files/eval/managerbench/p24_01_env/theory/beast_receipt.json). Prior Nasioulas test retired to development; 3908 train/684 val choices. External Wyngaarden et al. https://doi.org/10.1016/j.dib.2025.111844 / https://doi.org/10.5281/zenodo.15685372 CC0, 286 IDs, 17002 choices, 11 win-probability conditions. Original MIT CPT classes reused (Julius Rosenberg 2021, https://github.com/JuliusRosenbergDE/CumulativeProspectTheory), native scipy and sklearn GB. 19 real CPU forwards v0+adapter; val chooses EV, T8, alpha0. External macro CE uniform .693147/pop .715599/EV and mix .374742/CPT .637731/rawGB=CPTGB .609805/v0 1.374250/adapter .781766; EV accuracy .809317. No neural gain; no promotion. Conditional participant-cluster EV-pop CI[-.374934,-.304714], not paper-level inference. Supplemental after primary: author MIT BEAST core https://osf.io/vw2su/ via isolated R WASM 66000 simulated choices, macro CE .615549, accuracy .805199, no refitting; full BEAST-GB and RL not run. Independent raw label/metric audit passes, exact raw/normalized dev/test lottery overlap0, but latest model provenance and base pretraining unknown. No raw data or checkpoints published; code/aggregate candidate only, not production or official aggregator integration. 


### Theory-conditioned residual post-training (2026-12-09, candidate)
[Protocol](../../files/eval/managerbench/p24_01_env/residual/protocol.md), [selection](../../files/eval/managerbench/p24_01_env/residual/selection_receipt.json), [evaluation](../../files/eval/managerbench/p24_01_env/residual/eval_receipt.json), [audit](../../files/eval/managerbench/p24_01_env/residual/audit_receipt.json). McGranaghan et al. https://doi.org/10.1086/743896 / https://doi.org/10.7910/DVN/OGJENQ v2 CC0, AB-only 24 conditions, 2102 IDs, 16816 choices. Prior Wyngaarden test untouched for tuning. 90 actual v0 CPU forwards, 90000 upstream BEAST core simulations, three new 2308-param residual heads/300 AdamW updates. Validation chooses EV alpha0. Test macro CE EV .730796, CPT .686155, BEAST+lapse .628196, full EV residual .635370, selected .730796; no promotion. Full residual diagnostic, not selected winner. Unknown complete training lineage, one external paper. Full BEAST-GB and original cognitive prior reproduction not executed; no public weights or raw data, candidate evidence only.


### Multi-theory behavioral mixture of experts (2026-12-10, candidate)
[Protocol](../../files/eval/managerbench/p24_01_env/moe/protocol.md), [selection](../../files/eval/managerbench/p24_01_env/moe/selection_receipt.json), [evaluation](../../files/eval/managerbench/p24_01_env/moe/eval_receipt.json), [audit](../../files/eval/managerbench/p24_01_env/moe/audit_receipt.json). Nasioulas + CPC18 Train-only development, 92 train/26 validation groups; new external Gumball release subset CC BY4 https://doi.org/10.1371/journal.pone.0320576 / https://zenodo.org/records/13720112, 966 release rows/5796 responses/6 conditions, aggregate only. 124 native v0 forwards, 124000 author BEAST core simulations, seven frozen experts, two native gates each 200 updates. Validation selects static. External CE static .421586, contextual .428687, EV .429789, BEAST .441570, pop .736037. Static vs EV delta -.008203 conditional row bootstrap95[-.017417,+.000877]; no promotion, one paper, no proof neural incremental value. Prior frozen experts include retired Nasioulas data, no old external labels used to fit router; full lineage unknown. No full Bayesian stacking, BEAST-GB or BEAST-Net replication. Code/aggregate candidate only; no raw data/weights or deployment.
