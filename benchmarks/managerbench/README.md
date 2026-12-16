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



# Missing-aware dynamic behavioral model, 2026-12-15
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Reuse the retired Bahrami/Navajas CC BY4 OSF f3t2a cohort, frozen IGT prior and exact Eckstein 558/140 split. OpenCogData documents four-second nonresponse without reward. Inspired by GRU-D https://doi.org/10.1038/s41598-018-24271-9 and tinyRNN https://doi.org/10.1038/s41586-025-09142-4; native MLX shared GRU, explicit observation mask and gap length, clean and fixed 20% MCAR training alternated for four epochs, 20 Adam updates. New GRU vs frozen confounds architecture and retraining. Validation average NLL selected mask_gap_gru. 964/965 people and 65572/67550 scored observed trials, 172 complete people. Both missing 4934 and both present 139816 across 150 trials; no partial missing pairs. No missing labels invented; skip updates on nonresponse, retain clock, bridge last observed choices. NLL Markov 1.005919944, fixed linear 0.972359964, frozen GRU 0.966927416, mask GRU 0.965072952. Paired subject bootstrap 2000 draws, new minus frozen [-0.001854463822144716, -0.0021570986754666332, -0.0015564281527521834], new minus linear [-0.007287011868984686, -0.008557812865872741, -0.006116223974480833]. One development study; no schedule-level CI, no causal mask attribution. ECE remains worse than linear. Complete-prefix equivalence, prefix mutation, reload zero; all-missing finite; scalar rescore 16 metrics max error 1.44e-14, not independent predictor. Checkpoint SHA 521e11836769f180dd4b3d5742d9d43d3cb06145b7422a1ab640f268a5d9857c. No new LLM training, deployment, paid compute, or independent study. SU02/03: https://doi.org/10.1177/25152459261479197 discusses auxiliary variables and MAR plausibility; do not infer nonattachment or improvement from nonresponse. NEXT joint response/choice prediction and independent calibration. Quiz: missing is not arm zero; conditional scoring is not joint prediction.



# Joint response and choice prediction, 2026-12-15
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Retired Bahrami/Navajas OSF f3t2a CC BY4 cohort; 513 train and 128 validation from schedules 2/3; 324 held schedule-4 participants, 22680 scheduled trials, 21964 responses and 716 timeouts. Prior exposure invalidates confirmatory independence. Frozen missing-aware GRU and theory prior, source/checkpoint SHA verified. Model observable nonresponse separately from conditional choice: joint distribution (1-p,p*q_A,...,p*q_D). Train constant, beta-binomial, logistic (400 CPU updates), response GRU residual (401 params, 50 GPU Adam updates); validation picks GRU and choice T=1.2. Post-run same-temperature diagnostic: joint NLL constant 0.976445518, beta 0.949164148, logistic 0.942634053, GRU 0.938100448. GRU minus logistic [-0.004533604788348205, -0.009500281471491782, -0.0007564455066750748], conditional subject bootstrap 2000, no study/schedule uncertainty. GRU joint top-label ECE 0.051376836 -> 0.010650023; response ECE slightly worse than logistic. Rare class discrimination not established. Independent scalar 16 checks max error 4.9e-14, future mutation/reload 0, normal/-O identical excluding runtime. Checkpoint SHA256 afab49fe0d2e36a28cfd0d8821d3980d7cb657d252a27afb56b3bb273b3924bd. Not an LLM update or new external study, no release/intervention/new expenditure. Alternative Dryad d51c5b08d offers two of four arms and excludes some nonresponses. SU02/03 EMA missingness sensitivity https://doi.org/10.2196/55712 and https://doi.org/10.1177/25152459261479197; nonresponse is not evidence of nonattachment or causal effect. NEXT rights-cleared independent timeout cohort, frozen joint model, calibration, study-level evaluation. Quiz: response probability .9 and conditional A .5 imply joint A .45 and timeout .1.



# Frozen joint rare-event audit (2026-12-15)
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Independent matched cohort blocked: Dryad d51c5b08d differs in offered set and reward scale and requires login; Zenodo 4271604 restricted; MindRL public split omits origin and scheduled timeout outcomes; IDBD raw access/license unverified. No bypass. Reuse retired OSF f3t2a, frozen choice and response weights and T=1.2, same 513/128/324 split. Fit only additional train-only empirical-Bayes response Markov comparator (Laplace transition frequencies, personal shrinkage 20). Native MLX inference and CPU metrics, no new neural training. Held schedule 22,680 trials, 716 timeouts. AP constant 0.031570, beta 0.346383, logistic 0.392814, Markov 0.403978, GRU 0.424410; GRU AUROC 0.797616; top-decile risk captures 56.56% of timeouts. Expected 603.34 vs observed 716, underprediction. GRU response NLL 0.102507256 vs Markov 0.107511288, paired participant bootstrap contrast [-0.005004031692057593, -0.008258802853118825, -0.0023805965326342596]. GRU ECE 0.004970, logistic 0.004505. Next timeout after timeout 37.00%, after response 2.05%, descriptive association only. Independent grouped AP/AUC and scalar NLL, tie-order invariance, prefix mutation and previous joint replay pass; normal/-O match excluding runtime. AP contrast CI and independent study evaluation absent. No production changes, new expenditure or real-person interventions. SU02/03 NAS-7 form lacks explicit missingness/aggregation rules https://josephciarrochi.com/measures/nonattachment ; nonresponse is not a psychological outcome. NEXT: rights-cleared external scheduled-trial cohort and frozen rare-event audit. Quiz: constant score AP equals prevalence, not accuracy.



# Frozen open-loop behavioral trajectory audit (2026-12-15)
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Retired OSF f3t2a CC BY 4.0, schedule 4, 324 people, real prefix 20 trials only, then 70 free-running trials with fixed exogenous reward table; 16 common-random-number seeds and four models, 1451520 generated trials. Markov+response Markov, PVL hybrid+Beta, Linear+Logistic (response logistic also consumes frozen GRU entropy), joint GRU T1.2. No fitting. Observed mean timeouts 2.209877, normalized reward sum 33.385123.
| Model | Timeout/person | W1 timeout | W1 reward | Frequency TV | Transition TV | Run TV |
|---|---:|---:|---:|---:|---:|---:|
| gru | 1.567515 | 0.659336 | 2.244032 | 0.036141 | 0.060982 | 0.027480 |
| linear | 1.702160 | 0.746914 | 2.080002 | 0.013911 | 0.030246 | 0.053352 |
| markov | 2.796682 | 1.465278 | 5.112975 | 0.155649 | 0.176835 | 0.120012 |
| pvl | 3.779707 | 2.269290 | 4.773000 | 0.139421 | 0.186944 | 0.041695 |

GRU best timeout-count W1 and timeout-run TV; Linear best action frequency TV, joint transition TV and reward W1. GRU predicted timeout rates across 10/20/40 steps [0.026581790123456787, 0.023591820987654326, 0.020746527777777773] vs observed [0.026851851851851852, 0.030401234567901236, 0.03333333333333333]. Underprediction grows. Paired participant bootstrap for GRU-minus-Linear absolute error of MC mean timeout counts [0.04359567901234568, -0.11979166666666667, 0.2585117669753085]; conditional on retired single schedule and finite simulation draws. TV on pooled joint transition counts, run lengths clipped at horizon boundaries and grouped 5+. Native MLX teacher-forced replay on 16 people agrees with CPU incremental state to [3.321509500775477e-08, 5.6565462314139836e-08]; frozen checkpoints verified, generated reward consistency, deterministic replay and aggregate audit. No production, expenditure, human interventions, new independent study or Manager LLM update. References: https://doi.org/10.1038/s41586-025-09142-4 ; SU02/03 https://doi.org/10.1177/25152459261479197 on missing EMA prompts and auxiliary variables. Nonresponse does not identify latent suffering. NEXT: source-only trajectory-aware calibration and model selection, evaluated on fresh rights-cleared independent cohort. Quiz: best one-step NLL does not guarantee best rollout transition TV.



# Trajectory-aware calibration and selection: negative result (2026-12-15)
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Fit 18 fixed mixture/response-logit offset/time-slope candidates on 513 people from previously used schedules 2/3; the winner was the unchanged frozen GRU [1.0, 0.0, 0.0] with training objective 0.174583823. No calibration gain. Existing development validation: 128 people, 12 fresh common random seeds, 20 observed prefix + 70 free-running trials, schedule-specific fixed reward tables. Retired schedule 4 not used for fitting, selection or scoring (source loader checks file-wide integrity). 1292760 training simulations and 537600 validation simulated trials, including duplicate GRU/selected replay. Objective = transition TV + mean absolute error of seed-averaged timeout rate across three horizons + reward W1/70. Timeout W1 and run TV separately reported, not optimized.
| Model | Joint NLL | Transition TV | Frequency TV | Timeout W1 | Reward W1 | Run TV | Objective |
|---|---:|---:|---:|---:|---:|---:|---:|
| gru | 1.093103 | 0.143220 | 0.103627 | 0.643229 | 3.231302 | 0.057668 | 0.193629 |
| linear | 1.113596 | 0.148268 | 0.109663 | 0.507161 | 3.247324 | 0.035628 | 0.198309 |
| markov | 1.155036 | 0.200389 | 0.145545 | 1.279297 | 5.536634 | 0.102953 | 0.289884 |
| pvl | 1.123583 | 0.189623 | 0.128088 | 2.217448 | 5.192012 | 0.025375 | 0.291274 |
| selected | 1.093103 | 0.143220 | 0.103627 | 0.643229 | 3.231302 | 0.057668 | 0.193629 |

Observed mean timeout 1.867188 and reward 37.008437; GRU 1.869792 and 33.831120. Participant bootstrap absolute error contrasts vs linear {'reward': [0.04597005208333346, -0.04847249348958294, 0.1560362955729162], 'timeout': [0.06705729166666663, -0.10808919270833335, 0.3333658854166663]}. No independent cohort, no new neural weights, no production or intervention. Native MLX teacher-forced check (16 people) max error 7.23e-08; normal/-O exact excluding timing; aggregate arithmetic audit 8.88e-16; base code SHA verified against GitHub. Selection grid and calibration hash saved, reloaded. Only two search seeds, previously used validation and no study-level uncertainty; no claim of gain. Sources: https://arxiv.org/abs/1610.09038 (Professor Forcing is motivation, not implemented); https://osf.io/f3t2a/ CC BY 4.0; MindRL public split source identity hidden and no explicit scheduled timeout outcome; Dryad d51c5b08d two offered cards; Eckstein OSF 8xz3w not established independent of prior training. SU02/03 https://doi.org/10.1177/25152459261479197 missing EMA prompt mechanism distinct from latent suffering. Quiz: what does (1,0,0) mean? Keep frozen GRU unchanged. NEXT: explicit persistent latent response-state model on rights-cleared novel data, independent rollout evaluation, no tuning on retired schedule.



# Persistent latent response states (2026-12-15)
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Fitted 2-state Bernoulli HMM and age-dependent 2×3-state duration model (5 and 9 free parameters; age 3+ geometric tail, not full HSMM/HMC). 40 EM updates per initialization × two starts × two architectures = 160 updates; 513 source people ×90 flags, previously used validation 128 people ×70=8960 scheduled outcomes, retired schedule 4 not fit/selected/scored. Fixed calibrated choice model shared across response baselines. 20 observed prefix, 70 free-running trials, 8 seeds, 430080 generated trials. OSF f3t2a license rechecked via API, CC BY 4.0, source SHA256 ad5acb1d3206d5302e2233f9d7aa3cb2eb1d7eb59fdc2c9090710944daec1f0d.
| Response model (fixed GRU choice) | Response NLL | AP | Brier | ECE | Joint NLL | Count W1 | Run TV | Transition TV | Reward W1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| age3 | 0.101423 | 0.201987 | 0.023120 | 0.005895 | 1.092372 | 0.688477 | 0.033528 | 0.141403 | 3.416924 |
| beta | 0.109068 | 0.177360 | 0.023665 | 0.018882 | 1.100016 | 2.212891 | 0.022369 | 0.165365 | 4.408643 |
| gru | 0.102154 | 0.211152 | 0.023287 | 0.006776 | 1.093103 | 0.592773 | 0.056904 | 0.144701 | 3.308525 |
| hmm | 0.103205 | 0.182528 | 0.023585 | 0.005582 | 1.094153 | 0.841797 | 0.031678 | 0.141927 | 3.359004 |
| logistic | 0.103299 | 0.194099 | 0.023384 | 0.007860 | 1.094248 | 0.459961 | 0.040047 | 0.140979 | 3.406348 |
| markov | 0.106118 | 0.186165 | 0.023979 | 0.009540 | 1.097066 | 1.308594 | 0.109582 | 0.148296 | 3.968623 |

Age3 vs GRU response NLL paired participant bootstrap: [-0.0007313951122510703, -0.0036969364797467376, 0.0022884097025126313]; count MAE: [0.16015625, -0.0927734375, 0.40139160156249987]. No established advantage. Age3 reduces run-length TV but worsens count W1; GRU highest AP. HMM mean dwell 294.67/5.22, age3 75.39/2.34 trials; extrapolation outside observed horizon uncertain. Latent states are not identified fatigue or suffering. CPU EM and rollout, Mac MLX GPU verified, native GRU teacher replay 16 people max error 7.23e-08; 8 brute-force filter and 2 causal prefix checks, integrated filter error 1.11e-16; normal/-O receipt equality except time and exact weights bytes. Private weights SHA256 796bfd1f2ee54fefc938d2f5bfaef42c2ac40254a587d6f6b312aff5730481d9; base code verified at cbfb3012531c2426e3f28efa11bca937c3c056d1. Existing environment has no hmmlearn; constrained NumPy EM. Not an independent cohort or full ManagerBench execution; existing private weights needed for end-to-end reproduction. No new spend or production changes.
Sources: https://doi.org/10.1016/j.artint.2009.11.011; https://proceedings.mlr.press/r8/johnson10a.html; https://github.com/hmmlearn/hmmlearn; https://osf.io/f3t2a/. Independent source gate blocked: Dryad d51c5b08d uses two offered cards and exclusions; MindRL source identities hidden. SU02/03 https://doi.org/10.3389/fpsyg.2018.02544 distinguishes nonattachment to self from general nonattachment; no proxy inference from response states. Quiz: constant exit hazard implies geometric dwell. NEXT: independent rights/lineage-cleared response observation study, separate cross-task diagnostic from matched task validation.



> P24.01 independent cross-task gradCPT (2026-12-15, PARTIAL / raw-label diagnostic / no promotion): CC0 pinned ds006040 28 rows, 1960 query go opportunities/373 raw no-press, 28/28 Git blob matches; frozen HMM/Age3 vs source Beta/Markov. Beta NLL .385666 vs Age3 .451107, Age3-Beta +.065441 CI [.042208,.090319]; 313600 generated trials, count W1 Beta 4.2567 vs Age3 8.1975. Official ~5% omission rate not reproduced by raw trial proxy (19.03% slice, 21.67% full go); scoring alignment and matched independent Joint gate blocked. No new training/spend/promotion. See public PR #9610 and private #2013. CF03.01 cursor unchanged. NEXT official response assignment audit and source-only hierarchical response-rate adaptation.


> P24.01 gradCPT assignment audit (2026-12-15 PARTIAL/development/no promotion): pinned CC0 28 people/6300 trials/6011 recorded events; 28/28 source hash. Raw 1001/4620 misses -> independent 70/40 620/4620, 80/40 611/4620; query 373/1960 -> 252/1960. Optimistic one-event adjacent Go matching lower bound 499/4620, so ~5% cannot be matched in this session under these assumptions. Published stimulus source cutoff inconsistency 560/1120 versus comment 320; official final scoring not reproduced. 2461 next-trial assignments require label-availability timestamps. No new training/spend/release; NEXT author processed labels/timing or independent explicitly labeled cohort. CF03.01 cursor unchanged.


### 2026-12-15 P24.01 gradCPT derived provenance / causal availability — PARTIAL
168/168 raw/derivative blob IDs identical; 196 downloaded hashes; 28 paired bytes exact; 69,302 trials across six runs. GRADOFF prefix disagreements lag0 2365/6300, lag1 10/6272, lag2 0/6244; all eligible 0/699328. Two-trial buffering required for this independent assignment algorithm, real timestamps and official label provenance unverified; no live integration, fitting, independent confirmation or promotion.
Evidence: files/eval/managerbench/p24_01_env/gradcpt_derived_availability/receipt-normal.json.


### Response cohort development (2026-12-15)
P24.01 (2026-12-15, PARTIAL/no promotion): ATTLAPSE metadata range 199830 bytes/20 calls, 56 raw+56 derived behavior TSV, CC BY4 and ethics approvals, consent text unverified; no person rows acquired. Fallback ds003690 CC0 150/150 blob matches, 75 people, 6000 Go trials, 50 train/25 held-person development, train 29 omissions/test8; pop/Beta20/EB50/Markov20 NLL .033582/.030190/.030609/.030183, all paired CIs cross zero; -O replay identical, alternate metric audit27 max2.65e-13. No neural fit, official scoring, new independent confirmation, release or efficacy claim. [Protocol and receipt](../../files/eval/managerbench/p24_01_env/attlapse_range_cohort/protocol.md).


### Cross-run response latency (development, 2026-12-15)
P24.01 (2026-12-15, PARTIAL/no promotion): ds003690 conditional latency development; 150/150 blobs, 75 people/6000 scheduled Go, 3969 train/746 query valid. Population/run1 own/wrong/run2 own/combined/unpooled NLL .055588/.107968/.282347/-.058026/-.006023/.191993; run2 own vs population paired95[-.180414,-.044979]; run1 own CI crosses zero. Normal/-O exact; scalar audit max1.39e-16. Old memory not necessarily helpful; official scorer/actual chronology/independent cohort unverified. ATTLAPSE original consent still unverified; no person rows. No new neural weights/release. [Protocol](../../files/eval/managerbench/p24_01_env/rt_cross_run/protocol.md).


### Context-conditioned response latency (development, 2026-12-15)
P24.01 (2026-12-15, PARTIAL/no promotion): context covariance on ds003690 original 50 development participants only, former 25 test untouched. 200 blobs/9000 scheduled; 50 LOO folds, 1492/1989 valid query, same-run NLL -.032542/-.112934 vs population .080694/.099986; context both minus same-run -.010686/+ .010759, both CIs cross zero. 10 donor permutations; scalar max1.11e-16. Offline cross-run/task chronology unverified; independent study and official scorer blocked. No new neural weights or release. [Protocol](../../files/eval/managerbench/p24_01_env/rt_context_loo/protocol.md).

### P24.01 provenance scan repair (2026-12-15, scoped PARTIAL)
Verified all seven original base file digests and all four scanner findings; lossless typed manifest and v1/v2 reader, 10/10 tests in both Python modes, scanner positive controls preserved. [Audit and limitations](../../files/eval/managerbench/p24_01_env/native_token_provenance/scan-migration.md). No independent cohort or promotion.


### Native TwinMemory replay (development)
P24.01 2026-12-15 PARTIAL native LocalTwinMemory retrieval replay (main 8cff7970): 200 verified blobs, 50 former development people only; 992 support records, 100 retrieval and deletion checks, direct/native parity 0.0, 3481 query responses, normal/-O equal. Native10 NLL -.032542/-.112934 vs population .080694/.099986; native5 difference +.015349/+.012347 both CIs include zero. No LLM or independent cohort; ACDC rights/chronology blocked; prior scan repair has 0 checks. No promotion/spend/deploy. [Protocol](../../files/eval/managerbench/p24_01_env/native_memory_replay/protocol.md).


### Native TwinMemory Stroop held-person development
P24.01 2026-12-15 PARTIAL new ds004636 Stroop held-person development: 60 verified blobs/5760 scheduled, fixed 40/20 allocation, 1 train excluded before metrics after eligibility failure, 39 train/20 held, 3505 train valid/1443 held query/384 support; own native NLL -.000941 vs pop .156481 and 10 wrong donors .413400; own-pop paired CI [-.262054,-.064957], 18.35% Log-MAE improvement; native/direct parity0, 20 reopen/delete, normal/-O exact. CC0 and published open-data consent; full historical overlap, condition-aware strong baseline, absolute clocks, formal CI and native LLM unverified. Within-cohort fitting, not frozen cross-study; no promotion/spend/deploy. [Protocol](../../files/eval/managerbench/p24_01_env/ds004636_stroop_memory/protocol.md).


### 2026-12-15: stimulus-conditioned Stroop memory (P24.01, PARTIAL)
83 blobs; 40 train / 43 previously unscored evaluation persons; prior 20 untouched. NLL pooled memory .04288729, condition intercept .01014518, covariance .00844513; covariance minus intercept CI [-.00455220,+.00129398] crosses zero. Native memory parity 1.11e-16. Same study development only; no promotion. See Issue #1092 and research receipt. SU02/03: brief online intervention pilot has limited nonattachment evidence (doi:10.1080/00050067.2026.2751654).


### Frozen cross-study DMCC memory diagnostic (2026-12-15)
PARTIAL, no promotion: 55 persons, 4710 query. Frozen condition intercept NLL -0.188024 vs condition population 0.257117; nominal 90% coverage 97.39%. [Protocol and receipt](../../files/eval/managerbench/p24_01_env/frozen_dmcc/protocol.md). Spoken/manual domain shift; no native LLM or official gate.


### 2026-12-15: joint outcome and log-RT (P24.01, PARTIAL)
Former ds004636 training only, 30 fit/10 development, old 63 test untouched. 760 queries (717 correct, 19 error, 24 omission). Joint NLL own .391545 vs factor .420324, joint population .492092, wrong .642064. Own joint minus factor 95% CI [-.076924,-.003119] conditional on fitted parameters; categorical NLL worsens .259920 to .261041. Native 200 memories, 10/10 deletes, parity 1.11e-16; normal/-O equal except timing. No promotion; independent study and LLM pending. SU02/03 rights and longitudinal invariance unverified (PMID 41408343). See #1092; retain CF03.01 cursor.


### 2026-12-15: frozen joint cross-study marker diagnostic (P24.01 PARTIAL)
ds004602 fixed commit 14f332fc0b94fedb57f224b9ecb2ed3dcd2a6137, 182 persons, 76,440 stimuli, 47,195 query intervals; frozen ds004636 parameters. Response-conditioned joint NLL population 1.967004, own factor .577576, own joint .590448, wrong joint .698210. Person-mean own joint minus own factor +.014022 [+.010589,+.018060]: negative transfer for extra complexity. Category NLL .415010→.374787; missing response markers are not verified omissions; exact original task scoring and raw-to-BIDS transform unverified. Native 3,640 memories, 182 deletions; independent parser 182/182. No LLM, no promotion, formal CI pending. SU02/03 NTS distinct construct (doi:10.3389/fpsyg.2018.02544); no psychological or causal inference. Next: verified omission/accuracy labels and preregistered dynamic latent state. Preserve CF03.01 cursor. See #1092.


### 2026-12-15: dynamic latent state and outcome audit (P24.01 PARTIAL)
P24.01 PARTIAL, development only, no promotion. New public CC0 ds007022 has explicit hit/incorrect/miss labels; 33/36 train-candidate files pass strict response pairing; 3 fail response-count assumption. Remaining 16 persons and later sessions untouched. Do not infer a missing outcome from ambiguous events.
Fallback former ds004636 train only, 30 fit/10 development persons, 2280 fit and 760 development query trials. Two-state HMM, 30 EM updates; joint NLL static personal .420324, online personal .348192, IID mixture .380514, HMM filtered .361121, HMM open-loop .379221. HMM-IID delta -.019393 person bootstrap CI[-.038319,-.001794]; HMM-online +.012929[-.047336,.097592]. Online personal is strongest point estimate; no HMM superiority established. Category NLL .262605 vs online .212822; expected omissions 12.725 vs observed 24; conditional RT 90% coverage 93.89%. Exploratory 10 persons, no multiplicity adjustment, no external validation or clinical/psychological state interpretation. SU02/03: Anasakti scale paper doi:10.1080/13674676.2026.2663988 reports six factors and one-month retest, data on reasonable request; usage rights, longitudinal invariance and equivalence to Buddhist nonattachment unverified. No items/data copied. Next source-level label reconciliation while preserving held persons and sessions. Quiz: HMM vs IID does not imply HMM vs online; forecast before observing current query; missing marker is not necessarily omission.

[Reproduction](../../files/eval/managerbench/p24_01_env/dynamic_stroop/reproduce.md). Preserve CF03.01 #1225; no promotion.

### P24.01 longitudinal audit (2026-12-15, PARTIAL)
36 previously examined ds007022 baseline files, 5184 stimuli, 5181 verified, three ambiguous masked; 144 observed vs 432 documented; no explicit misses. 24/12 development split, 1488 query, HMM .002522 vs online .019874 Joint NLL, conditional person CI [-.033742,-.000176], classification NLL not improved. 16 held and later sessions untouched. No promotion. See files/eval/managerbench/p24_01_env/longitudinal_audit/receipt.json.

### P24.01 temporal provenance (2026-12-16, PARTIAL/BLOCKED_SCOPE)
36 previously opened v2 ds007022 baseline files: all two 72-trial runs, balanced and numbered; 0/36 pass documented six-run scope, 36/36 hash matches. 2026-12-09 release removes participants per journal policy; no old participant records recovered. Held 16 and all later sessions untouched. Frozen 12-person development only, 1488 query: reset filtering .000049 vs continuous .002522, paired delta -.002473 CI[-.007597,.001996]; open reset .043535 vs .047960, delta -.004425 CI[-.008495,-.000460]; no new fit or model selection. 48 prefix checks, normal/-O identical, 6+6 unit tests. See files/eval/managerbench/p24_01_env/temporal_provenance/scope.json and boundary.json.

### 2026-12-16 SRO retest (research-only, PARTIAL)
New held-person two-wave Stroop mean-log-RT diagnostic, 94/55 people; own affine NLL -.850990 vs population -.524630; direct wins MAE; no official benchmark or promotion. [Protocol and receipt](../../files/eval/managerbench/p24_01_env/sro_retest/).


### P24.01 SRO time-aware development (2026-12-16)
63/31 prior-train people; 44,832 key/label checks, development days 59–166; no old-test scoring. Exponential time-aware NLL -0.579874 vs affine -0.696718, delta +0.116845 CI [-0.020100,0.278738]; direct history -0.701561. Official QC IDs not aligned (0 exact matches to author script list). No promotion. Research-only; no native Manager or independent long-term validation.


### P24.01 Bell six-session trait-state (2026-12-16, PARTIAL)
CC BY 4.0 Bell 2019; 20 train / 9 held people, 16,704 main trials, 18 future session aggregates. OU marginal NLL -1.370776 vs static -1.261368; delta -.109408 CI[-.241027,.007512]; joint two-session NLL favors static. OU timescale hits 1000h upper bound; no identified decay, no native Manager or promotion. Nominal times and author labels only.

### P24.01 Bell covariance profile (development only)
[Receipt](../../files/eval/managerbench/p24_01_env/bell_covariance_profile/profile.json): train-only, 39/39 fits, no new held-person score or promotion.


## 2026-12-16 P24.01: 実生活の心理的柔軟性EMA（PARTIAL / no promotion）
Westhoff et al. (2024), https://doi.org/10.1038/s41598-024-58598-3; IRW PBAT v37.0 (CC BY 4.0), https://itemresponsewarehouse.org/tables/westhoff2023_pbat/. 現行openESMのZenodo APIはcurl 28、別の公開IRW表で取得成功。196794行、PBAT-1 10933行、113人を84/29人分離。名目日単位の観測平均、初期14日をsupport、残り7日をopen-loop、203 query日。動的OUのtau格子最良3日。Marginal/Joint NLL: 動的 -.372471/-.573773、静的 -.353257/-.459693、集団 -.111660/-.538486、直近 -.317847/-.317847、別人動的 .794816/-.164841。動的−静的 Joint差 -.114080 CI[-.292485,.033958]、動的−別人 Joint差 -.408933 CI[-.633343,-.211289]（4000人物bootstrap、探索的）。静的MAE .114885、動的 .115663。動的90%被覆84.24%、範囲外確率14.88%。Gaussian有界尺度の欠点、真の時刻・原採点・独立研究再現・LLM汚染・欠測予測未達。PBAT-1を非執着・苦の滅尽の代理としない。No spending, intervention, merge or release. 実行 Mac ARM64 CPU, MLX gpu probe 32768, normal/-O byte-identical, independent eig NLL error 3.55e-15.
[Protocol](https://github.com/Daisuke134/anicca/blob/4c67bed51b8fafff6082dcd5323908d65c1e5c1c/files/eval/managerbench/p24_01_env/ema_daily_1216/protocol.md) / [Receipt](https://github.com/Daisuke134/anicca/blob/89710093401c7804a939ec26b68b68c2f0ba6f32/files/eval/managerbench/p24_01_env/ema_daily_1216/receipt.json). NEXT: bounded predictive likelihood with explicit missingness and held independent study, no tuning on 29.
Quiz: Marginal vs joint? Does tau=3 establish psychological trait? No: trajectory dependency vs marginal and nominal-grid exploratory fit.


### P24.01 bounded EMA candidate (2026-12-16; diagnostic, not release gate)
PARTIAL / NO PROMOTION. Dejonckheere et al. (online 2018-09-30, print 2019), IRW v7.0 CC BY4.0: 100 people, 98 scheduled prompts each; happy slider 0–100 only, presence flags for all five items. Train 74, held 26, 1274 query slots, 155 missing, 13 zero and 134 hundred. Fixed first 49 support, last 49 query. Same discrete probability measure for all 10 models. Own ZOIB trajectory NLL 3.932699 vs raw Gaussian 4.269685 (invalid joint mass 4.1323%) and clipped Gaussian 3.981110, delta vs clipped -.048410 CI[-.089074,-.012265]. Own HMM 3.913568 vs state-only HMM 3.869642, delta +.043927 CI[.003357,.086284]; own vs donor HMM -.120498 CI[-.185270,-.058796]. Own ZOIB vs donor -.392843 CI[-.566992,-.244834]. Missing rate 155/1274; own ZOIB predicted .099057 and Brier .101146; own HMM .105897 and Brier .103309. HMM 40 EM, train log likelihood -29592.110→-28596.939. Independent scaled/brute likelihood error 1.78e-15; normal/-O exact params and receipt. New study different construct, not frozen OU transfer. Conditional on retained 100 of original 104, no clock time, no missingness mechanism identification, no clinical or nonattachment outcome. Raw consent forms not verified; public release rights per IRW. No native LLM, ManagerBench formal scorer, intervention, production, spend or promotion.
See `files/eval/managerbench/p24_01_env/bounded_ema_1216/receipt.json`.


### 2026-12-16 frozen coarse EMA diagnostic
PARTIAL frozen coarse affect proxy, Scharbert IRW v12 CC BY4, 1316/2783 people (1467 excluded), 18424 support + 18424 future observed reports, 0 target shared updates; own HMM joint 1.509616 vs state-only 1.530637 (delta -.021022 CI[-.029280,-.013150]); own categorical 1.523403 vs donor 1.749747; source ZOIB 1.773794 vs clipped Gaussian 1.780844. 3978 independent checks max8.88e-16; normal/-O byte identical; different scale/clock proxy, no missingness/measurement equivalence/LLM promotion.
No same-scale confirmation. See files/eval/managerbench/p24_01_env/frozen_coarse_ema_1216/receipt.json.



### 2026-12-16 P24.01 train-only EMA trajectory router (PARTIAL)
44/15/15 historical training people; old held 26 excluded. 735 future slots. Equal trajectory mix joint NLL 3.758325 vs router 3.759448; no promotion. See files/eval/managerbench/p24_01_env/ema_router_1216/receipt.json.


### 2026-12-16 scheduled coarse EMA transfer (PARTIAL, no promotion)
Corbelli CC BY4 v1/IRW v3.7: 166 people, 6972 future slots, 5402 observed; frozen prior router. Own categorical joint NLL 1.454404 vs router 1.505800 and equal trajectory 1.507550. Exact-scale and clock mismatch, no causal or release claims. Evidence: files/eval/managerbench/p24_01_env/scheduled_coarse_ema_1216/receipt.json.
