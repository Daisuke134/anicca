# ManagerBench

**One eval for behavior models.** ManagerBench scores models that claim to
predict — and change — human behavior, on one common case shape:

```
situation → stimulus → *measured* response
```

Ground truth is measured behavior (opened, continued, paid, rated,
returned), never impressions. Every arm — our model, frontier LLMs,
classical baselines, and a plain population prior — runs under the same
harness, the same frozen data, and the same scoring code. If a number
cannot be reproduced from the files in this repository, we do not publish
it as a result.

- **One model**: [Manager](../../models/manager/) — Anicca's behavior
  foundation model (in training).
- **One eval**: ManagerBench (this directory).
- **One product**: Anicca, whose deliveries and measured responses are
  the training data the model learns from.

## Surfaces

| Surface | What it measures | Harness |
|---|---|---|
| Behavior prediction | Predict a person's measured response (survey answers, personality scores, game/economic behavior) | Frozen MaMe-Re protocol + [BehaviorBench](https://github.com/umich-foreseer/behaviorbench_eval) (UMich Foreseer, adopted as-is) |
| Behavior intervention | Predict the *effect* of an intervention (uplift), and score intervention decisions | MG-06 uplift protocol ([`models/manager/v0/`](../../models/manager/v0/)) + intervention-case contract (below) |
| Comedy | Generate and judge humor (Ōgiri) on a 0–10 scale | In-house arm under eval-coach / Rubric discipline |

## Run it

Everything below runs offline, with no API keys, against the frozen
receipts shipped in this repository.

```bash
# 1. Replay the frozen benchmark aggregation (260 family/task/condition rows)
python3 files/eval/managerbench/run.py --root . \
  --output /tmp/managerbench-replay.json

# 2. Verify the replay reproduces the frozen baseline byte-for-byte
#    (exits non-zero with REPRODUCTION_CONDITION_DIFFERENCE on any drift)
python3 files/eval/managerbench/run.py --root . \
  --check files/eval/managerbench/baseline-2026-11-15.json

# 3. Run the integrity test suite (150 tests)
python3 -m unittest discover -s files/eval/managerbench -t files/eval/managerbench

# 4. Validate intervention cases against the v1 contract
python3 files/eval/managerbench/check_intervention_cases.py <cases.json>
```

The MG-06 uplift evaluation (prior / random / T-learner / base model /
Manager v0, Qini AUC with bootstrap CIs, scoring dtype pinned to fp32)
lives in [`models/manager/v0/eval_uplift.py`](../../models/manager/v0/eval_uplift.py);
see the [v0 write-up](../../models/manager/v0/README.md) for its exact
reproduction commands.

External frames we also run, unchanged, under their own licenses:
[BehaviorBench](https://arxiv.org/abs/2606.24162) (code MIT, data
CC BY-NC-ND 4.0) and the Centaur Psych-101 / Psych-201 frames. We
reference those datasets; we do not redistribute them.

## Results

See [RESULTS.md](RESULTS.md). Headline, stated plainly: **our own model
does not win yet.** Manager v1 is an honest negative result, and Be.FM —
which we evaluate but do not ship — scores *below* a plain prior on the
frozen frame. We publish the losses with the wins because a benchmark
that only flatters its owner is not a benchmark.

## Known gaps (read this before citing our numbers)

1. **Real intervention cases: 0.** The Anicca app does not yet log, at
   each notification decision point, which words were chosen and with
   what probability (`delivery_id` + `assigned_probability`). Without
   that log, no real intervention case can enter ManagerBench and no
   uplift can be computed from product data. The contract
   ([`intervention-case-schema-v1.json`](../../files/eval/managerbench/intervention-case-schema-v1.json)),
   a reference converter and a validator are published
   ([`models/manager/v0/product/`](../../models/manager/v0/product/));
   the app-side implementation is tracked in
   [Daisuke134/anicca#9395](https://github.com/Daisuke134/anicca/issues/9395).
2. **The frozen v1 denominator is small** (18 non-tied cases; one case
   moves the score by 0.0556). A v2 expansion (50 contexts → ~200 cases)
   is planned and not yet measured. Treat v1 differences accordingly.
3. **Manager v0 shows no measurable uplift skill** (Qini CI crosses
   zero; see RESULTS.md). Manager v1 trails frontier models on
   intervention Brier and comedy. The current bottleneck is training
   data, not the harness.
4. **Be.FM weights are not redistributed** (rights unresolved), and
   Be.FM is not loaded in the product.

## Feedback

Issues and pull requests on this repository are the feedback channel.
Disagree with a number? The reproduction commands above are the fastest
way to prove us wrong, and we will update RESULTS.md when you do.

## License

Code and documentation in this directory and in `files/eval/`:
MIT (repository license). External benchmarks keep their own licenses
(BehaviorBench data: CC BY-NC-ND 4.0). Training-data terms for the
MG-06 frame are in
[`models/manager/v0/DATA_CARD.md`](../../models/manager/v0/DATA_CARD.md).


## P24.01 Twin-2K-500 digital twin reference (candidate, 2026-12-04)
[Held-person scorer](../../files/eval/managerbench/p24_01_twin2k_eval.py), [aggregate receipt](../../files/eval/managerbench/p24_01_twin2k_receipt.json), [official scorer replay](../../files/eval/managerbench/p24_01_official_receipt.json), [native smoke](../../files/eval/managerbench/p24_01_native_cpu.py), [native aggregate receipt](../../files/eval/managerbench/p24_01_native_receipt.json). Data Toubia et al., https://doi.org/10.1287/mksc.2025.0262, https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500 (CC BY 4.0, pinned f883165a3026fde855dfd448e0cd16443ab257b6); upstream scorer https://github.com/tianyipeng-lab/Digital-Twin-Simulation (Apache-2.0, f1eed510c9a4fb47aaa9bb46e178aaa2d9224623). No person-level data redistributed. Official 2058 people x17 tasks: author GPT-4.1-mini outputs .717, human retest .817, seeded random .591. Separate person-disjoint pricing evaluation 1646/412, 16480 cells: population NLL .688608, own economic-history prior .694725, donor .699563; lift -.888%. Separate support20/query20 adaptation (8240 cells): population .689691, own .653583, donor .720482, lift +5.235%. Not official held-question. Native CPU Manager v0 and local Qwen each 24 actual inputs, 8 labels/mode, 1/8 accuracy; Manager own NLL 1.639271 vs prior .790846. Price-blind tiny smoke, not latest Manager score or full benchmark; author hard outputs have richer input. Existing frozen scores unchanged, no promotion or real-world outcome claims.

Reproduction: use Python3.12, numpy2.5.5, pandas3.1.2, scikit-learn1.6.1, scipy1.18.1. Download pinned source files into isolated directory: question_catalog_and_human_response_csv/question_catalog.json as catalog.json; wave1_3_response.csv from same directory as history.csv; LLM_simulation_results/GPT4.1-mini-simulation-llm-vs-human/{responses_wave1_3_formatted.csv,responses_wave4_formatted.csv,responses_llm_imputed_formatted.csv}; LLM_simulation_results/llm_simulations_all_specifications/{Text Persona - GPT4.1-mini,Demographics Only - GPT4.1-mini,Text Persona - Gemini-Flash2.5}/csv_comparison/csv_formatted/responses_llm_imputed_formatted.csv as text.csv,demo.csv,gemini.csv respectively. Compare hashes to receipt, run p24_01_twin2k_eval.py from that directory. Official replay: clone pinned upstream, install matplotlib/pyyaml/openpyxl, call evaluation/mad_accuracy_evaluation.py compute_mad_summary with three author formatted CSVs and np.random.seed(1092). Native smoke requires local Manager v0 snapshot 757102ac1e0f9d2eff7f42bb45c249e4aedee744 in manager-v0 (hash in receipt), torch2.15.0 transformers5.26.0, local Ollama qwen2.5:0.5b ID a8b0c5157701. Run p24_01_native_cpu.py from the data directory. No external personal-data API. Mega-study 19 studies and 164 outcomes reviewed, not rerun. This is an exploratory scoped reference, not a replacement benchmark.


## P24.01 upstream environment integration (2026-12-05, candidate)
Use pinned third-party d0rj/Twin-2K-500_env cdcf9465217d2b80aea03bb67c44d941eec6344a rather than duplicating conversion/scoring. Upstream MIT code, CC BY 4.0 persona and original wave4 data, Apache-2.0 Mega data declarations. [Survey validation](../../files/eval/managerbench/p24_01_env/validation.json), [single question validation](../../files/eval/managerbench/p24_01_env/single_question_validation.json), [plain answer validation](../../files/eval/managerbench/p24_01_env/plain_answers_validation.json), [native smoke](../../files/eval/managerbench/p24_01_env/native_scope_receipt.json). Actual 69 upstream tests, 15874 parent rows and 343611 child questions verified; 1646/206/206 global person split; 200 idea-generation cases reference-only. 28 raw source hashes matched; regenerated 153 parquet files same row counts, different byte hashes. Reuse scripts/build_dataset.py, build_single_question.py, validate_dataset.py, validate_single_question.py and validate_plain_answers.py at pinned upstream revision. Run only model input prompt, isolate answer/scoring in evaluator, keep deterministic question reward distinct from original MAD/retest protocol. Old Manager v0 CPU 27 forwards on 9 eligible categorical questions, own/donor/none 2/9 each; NLL 2.522243/2.430431/2.413454 vs uniform 1.606673. Not latest, not full 88 or 19 studies, no promotion. Latest checkpoint/provenance required; no raw person data redistribution or external persona APIs. 


### P24.01 contamination audit (2026-12-05)
[Audit](../../files/eval/managerbench/p24_01_env/contamination/audit_receipt.json), [pre-aggregation gate](../../files/eval/managerbench/p24_01_env/contamination/gate.py), [gate receipt](../../files/eval/managerbench/p24_01_env/contamination/gate_receipt.json), [rebuild receipt](../../files/eval/managerbench/p24_01_env/contamination/rebuild_receipt.json). Actual replay of current training builder on first2/all7 pinned Twin source chunks, before SimBench filtering/cap: 187/192 and 192/192 candidate train groups contain held-test labels; train-only filtering before grouping removes all such contributions (0/192). Shared questions remain by design in person holdout; separate question-family evaluation needed. 153/153 logical ordered row hashes match prior upstream rebuild, byte hashes 0/153. Latest weights and exact contributor manifest unavailable; historical overlap unknown; no independent latest score or promotion. To reproduce, run audit.py from pinned env root with upstream_builder.py (source private ops team/bench/autoresearch/build_simbench_dist_data.py, blob d015213b826d76e453a41eb6fa4d92f0b83d9ea3) next to audit.py; gate.py from same env root with PYTHONPATH=. and pinned raw source data. No personal records or raw manifest published. Gate is candidate helper, not wired into training/runtime. Base pretraining contamination remains unknown.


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


### P24.01 Rich-context invariant prediction (2026-12-14, candidate)
[Protocol](../../files/eval/managerbench/p24_01_env/travel_invariant/protocol.md), [code](../../files/eval/managerbench/p24_01_env/travel_invariant/travel_invariant.py), [aggregate receipt](../../files/eval/managerbench/p24_01_env/travel_invariant/receipt.json), [CPU audit](../../files/eval/managerbench/p24_01_env/travel_invariant/audit.json). UCI Travel Review Ratings, DOI https://doi.org/10.24432/C5C31Q, CC BY 4.0, 5456 rows/3057 eligible, held-ID train/val/test [1834, 611, 612]; native [20, 12, 32], 1024 frozen Gemma2 Base/SFT v2 forwards. Full statistical quadratic NLL 0.235172; native chosen statistical 0.207872, Manager own 0.773925, donor 0.771342, no-history 0.776210, invariant head 0.230464, validation-selected gate 0.207872 (alpha=0.0). PARTIAL/no promotion. Single cross-sectional study; one target category, no time or category holdout, participant ID does not prove unique humans; strict complete-case selection and imbalanced outcome. Frozen old checkpoint, unknown complete training/pretraining provenance. No full official ManagerBench aggregation, intervention efficacy, public weight release or production change. Native subset small; bootstrap descriptive. Code and aggregate candidate only.


### P24.01 Wiki4HE double holdout (2026-12-14) candidate
[Protocol](../../files/eval/managerbench/p24_01_env/wiki4he_double_holdout/protocol.md), [code](../../files/eval/managerbench/p24_01_env/wiki4he_double_holdout/wiki4he.py), [receipt](../../files/eval/managerbench/p24_01_env/wiki4he_double_holdout/receipt.json), [audit](../../files/eval/managerbench/p24_01_env/wiki4he_double_holdout/audit.json). PARTIAL/no promotion; UCI Wiki4HE (Aibar et al. 2015; DOI https://doi.org/10.24432/C50031, CC BY 4.0), 913 rows / 910 eligible, respondent rows [545, 182, 183], distinct held query families with items [16, 2, 9], observed cases [8435, 350, 1618]. Train only 1,200 statistical updates; validation chose semantic, external-within-study held-row/item test NLL 0.766438, personal shrinkage 0.631284, population 0.748742; semantic own-donor -0.075583, crossed 95% [-0.12962266376146445, -0.022028580350601276]. Independent reloaded-weight audit 12/12 max 2.22e-16. Frozen Gemma2/SFT v2 512 forwards, native cases [8, 24]; Base 0.765274, Manager own 0.732041, donor 0.778172, none 0.691615, native selected stat 0.778257, gate 0.778257 (alpha 0.0). One cross-sectional study, row identities are not unique-person proof, no time/study holdout. Exact identical selected-answer vectors grouped before split; one duplicate group in test, row bootstrap does not cluster it separately. Nine held questions in two families; crossed bootstrap treats questions exchangeably, conditional descriptive intervals, not study-level inference. Native subset only 8 test rows and 3 questions; no multiplicity correction. Binary threshold, missingness selection. No new adapter training, latest checkpoint or full foundation training lineage, no cloud allocation. No official aggregate integration, release, live intervention, or causal benefit claim.


### P24.01 Twin pricing latent diagnostic (2026-12-14) — development only
[Protocol](../../files/eval/managerbench/p24_01_env/twin_pricing_latent/protocol.md), [code](../../files/eval/managerbench/p24_01_env/twin_pricing_latent/latent.py), [receipt](../../files/eval/managerbench/p24_01_env/twin_pricing_latent/receipt.json). PARTIAL/development only, no promotion: official Twin-2K pricing labels at ae844ad12168c18d604fad0f68e1de8041cc23bf; 2058 participants, official split 1646/206/206 exact split digest, disjoint 12 support/12 train/5 val/6 test questions; 19752/1030/1236 observed targets. Rank-2 penalized logistic support factor fit and shared cold-item prediction, 2400 training updates. Validation-selected latent NLL .665089 vs personal .673240 and memory .672216, crossed 95% latent-personal [-.021255,+.005087]; own-donor -.054611 [-.083553,-.026866]. Human retest agreement .846278 reference only; 12 scalar metric checks max 1.11e-16, normal/-O identical. No independent new cohort, no Manager inference, no new adapter, no deployment. Previously used pricing cohort and questions, so this is a development diagnostic, never new independent test evidence; earlier split variants may differ, historical training lineage and base pretraining unknown. Only the canonical current train participants contribute to this fit. Test labels exist in memory prior to training but never enter fitting/selection; not blinded. Query metadata is only log1p price and nonfood indicator, not semantic MIRT or full IRT cold-start. Human retest uses same item across waves, not a model input or an upper bound. Crossed bootstrap six items and one study, descriptive only; no multiplicity adjustment. Donor fixed cyclic assignment, not permutation inference. No native scorer or adapter run. No raw participant data or individual latents saved. Initial log(price) failed on legitimate zero price before fitting; corrected to log1p for every item and recorded. No spend or release.

- P24.01 ordinal course/item holdout candidate: `files/eval/managerbench/p24_01_env/turkiye_ordinal/` (development only, no native Manager score; exact-vector sensitivity reverses primary advantage).

- P24.01 trainer-consumed provenance candidate: [`trainer_provenance`](../../files/eval/managerbench/p24_01_env/trainer_provenance/README.md), real standalone CPU optimizer replay, development-only reused Twin pricing cohort; not native Manager training, independent evaluation, or official aggregate score.


## P24.01 native MLX token-level provenance (2026-12-14 JST)
PARTIAL / development only / no promotion. Actual native mlx-lm 0.32.2 loop, 16 microbatches, 8 optimizer updates, 15,360 trainable params; inclusive mask admitted 16 padding targets, exclusive candidate 64→48, callback count matches; 16/16 token replay, 5/5 tamper, reload gap0, independent scalar metric replay max2.598e-8. Held 8 people/2 questions of reused Twin study, NLL uniform .693147/base .710519/adapter .713259; adapter-base +.002739 CI[-.002090,.010689]; no new independent study/promotion. New isolated LoRA, not original Manager. Packing/distributed/resume/authenticated trainer/official eval integration pending. No spend or production. Evidence: https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/native_token_provenance

### Native packing isolation and checkpoint resume (2026-12-14 JST)
20 actual native microbatches/10 Adam updates across 3 arms, 15,360 trainable parameters. Full vs boundary-resume adapter bytes identical; max weights/probability difference 0/0; weights-only resume 0.00127234/0.00195998. Packing 4 training pairs, naive mean/max probability gap 0.319724/0.866731, block-causal mask 0.000053/0.000115. Separate native audit 48 forwards, 7/7 tamper rejects, scalar metric error 3.47e-08. Development NLL full/resume 0.710935, base 0.710519, uniform 0.693147 (best). No independent evaluation or promotion. Development only, no promotion. [Candidate](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/native_packing_resume)

### Token-weighted accumulation and explicit permutation consistency (2026-12-14 JST)
Native MLX unequal target counts [1, 3]; weighted relative L2 error 0.00084321 vs equal microbatch 0.434908, full-batch reference. Two rank2 research LoRA arms, 4 Adam updates each, 16 pair microbatches total, 32 target tokens per arm; explicit symmetric KL lambda1 vs CE lambda0. Reused 8 development cases, NLL base 0.710519, CE 0.713604, invariant 0.719037, uniform 0.693147, personal 0.791485; semantic permutation gap base 0.976960, CE 0.970799, invariant 0.960940; invariant-CE NLL delta 0.005433, paired person bootstrap95 [-0.002953352184944233, 0.019689032036227943]; gap delta -0.009859, CI [-0.02004929631948471, -0.0033365653827786444]. Separate audit 16 pair events, 48 native forwards, probability error 7.45e-08, score error 2.77e-08. No independent or latest Manager claim, no promotion. [Candidate](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/token_weighted_invariant)

### OULAD temporal submission prediction (2026-12-14 JST)
OULAD fixed train BBB/DDD/FFF 2013B, val EEE 2014B, test AAA/CCC 2014J; disjoint student hash and modules; 2197/117/365 unique people, one example each; target genuine third TMA submission after cutoff by deadline. No demographics/grades. Actual two CPU logistic fits 300 updates each, 24-person isolated MLX rank2 LoRA 12 updates, 576 forwards on 32 fixed external cases. Validation-selected stratified, full test NLL 0.514839; full own/donor logistic 0.544441/0.745180. Native NLL base/old Manager/new own 0.720923/0.598510/0.656301; selected stat 0.627556; new-vs-old {'ci': [-0.02850456951594872, 0.1388058936489399], 'delta': 0.05779115965521883}; new-vs-stat {'ci': [-0.19199637358292465, 0.2383695240309764], 'delta': 0.02874490565706525}. Separate audit 365 labels, 2190 stat predictions, 24 token-bound events and 64 native forwards; max native diff 0. Single new source vs recent studies; indexed search incomplete, historical and pretraining lineage unknown. No causal inference, no promotion. [Candidate](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/oulad_temporal)

### Cross-study prior-conditioned residual (2026-12-14 JST)
Source-only cross-study diagnostic: OULAD prior/residual/val 1482/715/117; math final-grade threshold target 395 rows, 4 history patterns. 80 native forwards across source/target, 600 CPU updates. Source validation selects prior NLL 0.603535 (residual 0.608650). Target prior 0.395238, residual 0.384333, intercept 0.383779, last-outcome 0.283364, base/old/direct 0.573415/0.557429/0.597749. Residual minus intercept {'ci': [-0.0014326340868647787, 0.002560155155769774], 'delta': 0.0005539341502650762}; own minus donor {'ci': [-0.4600542526941245, -0.340577304296785], 'delta': -0.40055989996005315}. No neural gain over intercept, source gate selects prior; no promotion. Independent 395 label reconstructions, 475 scalar checks max error 2.43e-16. Different educational constructs, anonymous target rows, only two schools, pretraining and historical lineage unknown, no target-local training, no new LoRA. [Candidate](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/cross_study_residual)

### IGT matched-construct temporal prediction (2026-12-14 JST)
Matched-construct IGT temporal diagnostic on 10 independent studies: 341/66/210 participant rows, 23870/4620/14700 one-step trials, 600 CPU updates; val selects residual. Test residual NLL 1.105265, personal Markov 1.106331, intercept 1.105681, persistence 1.388537; residual vs personal Markov [-0.001065819983972375, -0.003054298064073202, 0.0008135611565225583], own vs donor [-0.6459845180260827, -0.7229221454184672, -0.5722095169957149]. Study-specific effects differ. 117600 scalar predictions audited, max metric error 2.87e-13; native supplementary 192 forwards on 16 cases, base/old Manager own 1.450932/1.396749, personal Markov 1.038762. No new neural training, no promotion; historical contamination unknown. [Candidate](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/igt_matched)

### IGT reward-conditioned external study (2026-12-14 JST)
Reward-conditioned IGT, source 6/2 studies 341/66 persons, retired previous test outcomes not used for fit/selection; new independent 2026 Guadalajara study 59 persons/4130 rolling trials, 59/59 behavioral files repository SHA verified, zero exact 90-choice overlap with train/val. 81-point PVL Delta parameter grid, RW subset, empirical Bayes finite mixture fitted 30 EM updates; source validation selects 75% personal Markov +25% adaptive PVL. External NLL 1.177047 vs personal Markov 1.200895, paired participant CI [-0.023847893886554953, -0.03116988603237811, -0.01547069728476907]; adaptive PVL 1.238918 vs pooled 1.298492. Calibration ECE worsens. Pure scalar audit 53690 predictions/52 metrics, max 5.66e-14, normal/-O same; source-only prior reconstructed exactly. Native 128 forwards on 16 cases: base choice/reward 1.325114/1.556801, old Manager 1.333997/1.340507, hybrid 1.195710. No new neural training, no promotion, single external study; historical contamination unknown. [Candidate](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/igt_reward)

### IGT reward-matched residual ablation (2026-12-14 JST)
Development-only reward-matched control on the previously evaluated 2026 IGT cohort (59 people, 4130 rolling trials), source-only 341 train / 66 validation, old 210 excluded. 81 PVL candidates per arm, 60 total EM iterations, 900 full-batch SGD head updates. Reward hybrid vs constant-outcome hybrid NLL 1.177047 vs 1.200085, paired participant CI [-0.02303811123864769, -0.029480352224279346, -0.016985516365714597]. Source selects reward_linear (val 1.080380); dev NLL 1.168481 vs Markov 1.200895, CI [-0.03241331750821741, -0.04065713294611701, -0.024201459597206872]. MLP NLL 1.176383 loses linear, CI [0.007902073724673088, 0.0038083285081973372, 0.012580511514510334]; ECE linear 0.020729 vs raw hybrid 0.051774, Markov 0.018041. Scalar scoring 68 metrics max 2.89e-15; prefix and no-reward mutation errors zero. Python normal/-O weights, validation, receipt exact hash match. No new Manager inference or LoRA, no new independent data, no promotion. Zapata et al. public data repo license null/no LICENSE in root, not ingested. [Candidate](https://github.com/Daisuke134/anicca/tree/research/p24-01-twin2k-eval-20261204/files/eval/managerbench/p24_01_env/igt_reward_ablation)


### 2026-12-15: IGT → drifting bandit, development candidate
# IGT to drifting-bandit transfer — 2026-12-15
PARTIAL / NO PROMOTION. Recovered interrupted @chatgpt run using its already-active lease; source training and validation selection unchanged. Strategy: Simulate Before Reality, P24.01 / SS21 predictive generalization, primary NLL. No new spend or production changes.
Eckstein et al., Nature Human Behaviour, 2026-02-05, https://doi.org/10.1038/s41562-025-02324-0; data https://osf.io/sa62j/ (CC BY 4.0 per upstream README; file SHA in receipt), software https://github.com/google-deepmind/hybrid_rnns_reward_learning (Apache-2.0). No raw participant data or per-person predictions distributed. Earlier IGT source 341 train/66 validation; prior 210 and Mexican 59 test people not used for new fitting. Target differs in task/reward distribution; not same-construct replication. One target study only; historic model and pretraining overlap unknown. Download preceded source freeze; not strictly blind.
698/862 target participants have complete observed choice/reward first 90 trials in earliest qualifying block; 164 excluded; future completeness selection may bias. Rolling 70 predictions per participant, 48,860 trials. Source-trained frozen linear residual NLL 0.642770007 vs Markov 0.684253809; paired participant CI [-0.04148380225862128, -0.04354511419522191, -0.039366142372990916]. Reward linear ECE 0.021935885; no-reward linear NLL 0.665032608. Uniform accuracy depends on tie breaking.
New rank-2 Gemma2 adapter trained on 24 source participants, 48 single-label microbatches, 12 Adam updates; 16 source validation participants select neural residual by NLL 1.236831691 vs 1.236967577. 32 target participants at trial 51, 192 completed forwards (two cyclic label rotations x three models). Prior NLL 0.562540534; new neural residual 0.562821285, delta CI [0.00028075140947711886, -0.0034406150518388108, 0.004667245566517478]; old residual 0.559342610, not selected after test. No proven neural gain. New residual rotation TV 0.014751; two rotations only. No own/donor/no-history native ablation in this run.
Recovery: upstream README described normalized rewards, v2 file actually contains raw points 1..100. Initial parser found zero eligible participants; divide by 100 after aggregate schema audit. Next run failed independent probability sum check on float32 softmax. Require finite positive values and raw sum error <1e-6, then normalize float64 before both scorers. Maximum raw mass error 1.11e-07; scalar rescore 92 metrics, max difference 1.56e-12. Neither repair changes trained weights or source selection; post-exposure repair, not pristine blind evaluation. Same prediction arrays in both scorers, no independent predictor or second GPU reproduction. Aggregate schema audit independently counts 698 eligible. Actual original training log and failure logs preserved privately. Checkpoint SHA 4d6350fc3bbd1d1340340d5dd958ba7ad951c333682ec001f4a04e2f59351ec8; private storage only.
Dependencies: existing reward.py / ablation.py / IGT source and private frozen prior weights; the training and evaluation scripts are evidence candidates, not a standalone public package. Public reproducibility and formal ManagerBench integration remain open.
SU02/03: original NAS https://doi.org/10.1080/00223890903425960 and developer guidance https://non-attachment.com/nonattachment-scale.html distinguish validated trait score from unvalidated diary candidates; free research/clinical use is not a blanket commercial license. Choice/reward learning is not evidence of craving cessation; no interventions or participant mental-state inference.
Next: freeze this target as development, compare source-trained reward/choice memory networks with same-input Markov/linear controls on a fresh study; evaluate longer free-running trajectories separately, and preserve calibration.
Quiz: (1) Does 48,860 rolling predictions mean 48,860 independent people? No, 698 clusters. (2) Does a residual NLL delta whose CI spans zero justify promotion? No. (3) Does numerical normalization repair establish an independent rerun? No.

Evidence: files/eval/managerbench/p24_01_env/igt_bandit_transfer/receipt.json. No promotion.


# Matched-construct shared-GRU residual transfer, 2026-12-15
PARTIAL / NO PROMOTION, P24.01 / SS21. Simulate Before Reality. Eckstein OSF 8xz3w retired as development: 558 train, 140 validation, 90 complete trials, predict t20..89. Frozen IGT-derived prior, source-refitted linear, four 281-parameter shared-arm MLX GRUs (direct/residual x reward/constant), 60 total Adam steps, 300 linear steps. Source selection reward_residual NLL 0.636879353. Frozen checkpoints before external download.
Bahrami/Navajas OSF https://osf.io/f3t2a/ CC BY 4.0 per OSF license metadata; https://osf.io/ez8nw/ file matched distributor SHA256 ad5acb1d3206d5302e2233f9d7aa3cb2eb1d7eb59fdc2c9090710944daec1f0d. Li et al. Nature 2025 https://doi.org/10.1038/s41586-025-09142-4 and Eckstein et al. 2026 https://doi.org/10.1038/s41562-025-02324-0 motivate memory models; no tinyRNN code copied (repo license null); native MLX GRU. 144750 rows/965 individuals, 3 payoff schedules row-aligned, zero observed chosen-payoff mismatch. Unchosen payoffs only used for row-alignment audit, never prediction. Initial NaN parse failed before scoring; preregistered complete-prefix criterion applied. 172/965 eligible, 793 excluded (82.18%), substantial selection bias. 12040 predictions. NLL reward residual 0.907964848, refit linear 0.911356019, frozen linear 0.913088367, Markov 0.950047662, constant residual 0.934825984. Paired person bootstrap 2000 draws, residual-refit [-0.0033911704698215087, -0.00604450403307889, -0.000932829015690981]; conditional on single study, no schedule-level uncertainty. ECE worsens to 0.041543829. Not an LLM or independent promotion.
MLX index type failure corrected before training. Independent scalar rescore 40 metrics max error 2.4e-13. Future mutation, constant control, reload errors zero. Shared layer equivariance with permuted prior 1.96e-08, not whole model. Same prediction arrays, no independent predictor. No raw rows/IDs/weights publicly; private checkpoint readback. Existing ablation/reward/transfer and private frozen priors required, not standalone. No spend, deployment, real intervention, full LLM lineage proof or free-running simulation. SU02/03: Turkish NAS-7 https://doi.org/10.1186/s40359-025-03840-4 lacks test-retest and gender invariance; no Japanese/commercial/longitudinal validation. NEXT missing-aware valid-trial scoring followed by fresh independent study. Quiz: 12040 trials are not independent persons; low NLL does not guarantee calibration; layer equivariance is not prior equivariance.

