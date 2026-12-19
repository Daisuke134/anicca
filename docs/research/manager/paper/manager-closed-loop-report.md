# Anicca Manager: Closed-Loop Restraint-First Behavioral Intervention Architecture

**Status:** Pre-R19 technical report documenting the verified architecture, deterministic gates, simulation calibration, and open evaluation benchmarks for the R-20 open release. Final M4 causal uplift results remain pending R-10/R-11/R-12/R-19 real-data gates and are explicitly marked unmeasured below.

## 1. Problem Formulation: Restraint-First Behavioral Intervention

Conventional conversational models optimize engagement and response fluency, which systematically increases interaction cost (unwanted coaching, interruption during Do-Not-Disturb windows, and sycophancy). Anicca formulates intervention as a sequential decision problem over real-world behavioral surfaces (`chat`, `voice`, `group_chat`, `bluesky_stream`, `youtube_live`):

- **Action space:** Explicit binary restraint gate (`pass` / `no_send` vs. `send_message`) paired with typed ontology interventions (`breath_reset`, `cognitive_reframe`, `future_self`, `social_reachout`, `comedy_spark`, `mindful_pause`).
- **Objective:** Maximize net suffering/clinging reduction minus interaction cost, verified via doubly-robust (DR / AIPW) off-policy estimation rather than engagement proxies.

## 2. System Architecture

1. **Ontology v2 & Zero-PII Graphs (`models/manager/ontology/`, `models/manager/graph/`):**
   - Causal schema (`Stimulus -> SufferingState -> Mechanism -> Outcome`) with fail-closed `Surface x Intervention` compatibility and consent validation.
   - WAL-mode SQLite `TemporalPersonalGraph` (exponential decay, strict `real` vs `sim` lane separation) and `SocialInfluenceGraph` (information vs. exposure edges) keyed exclusively by SHA-256 pseudonymous hashes.
2. **Counterfactual Digital-Twin World (`AniccaWorld` + `LLMTwinGameMaster`):**
   - Paired Common Random Numbers (CRN) simulation across direct intervention, indirect catalyst, and control arms.
   - **Verified variance calibration (R-09, PR `#9830`):** Calibrated against HeartSteps V1 (`5,801` randomized decisions, `37` participants, real VR `0.9989`), achieving simulated VR `0.9999` (ratio `1.001`, within `[0.85, 1.15]` across `500–5,000` seeds).
3. **Evaluation & Anti-Gaming Stack (`models/manager/eval/`, `evals/promptfoo/`):**
   - Five-pillar deterministic Promptfoo gate (`Socials`, `Revenue`, `Model`, `Eval`, `Product`).
   - ManagerBench v2 public split (`benchmarks/managerbench/v2/cases.jsonl`) + unified L3 runner against the `last_choice_repeat (0.474)` CI lower-bound gate.
   - Five-axis multi-party group-chat social intelligence eval (`group_chat_social_eval.py`).
   - Full-traffic trajectory auditing (`raven1_trajectory_eval.py`) calibrated against R-11 human labels (`TPR/TNR >= 0.85`) and Nibbling pre-training task auditing (`train_unsloth_dpo.py`).
4. **Sealed Promotion & Open Release Gate (`sealed_bench.py`, `promotion_gate.py`, `release_gate.py`):**
   - Hash-committed sealed L4 holdout (`n >= 1,000`, BIG-bench style canary GUID, Thresholdout query budget) and MOF Class III release gate.

## 3. Verified Pre-M4 Empirical Receipts

| Benchmark / Gate | Source Run / PR | Measured Result (Non-Synthetic) |
| :--- | :--- | :--- |
| Same-arena `full` (`n=20`) | Actions `48692773557` | `ampersand-v0.1` & `ampersand-tutor-v0.1`: `19/20` (`0.950`, CI `[0.76, 0.99]`) |
| OSS GGUF CPU Matrix (`n=20`) | Actions `49195853367` | `osim-8b` `90%/100%`, `mimesis-4b` `90%/95%`, `mimesis-9b` `70%/80%`, `userlm-8b` `60%/85%` |
| MIMESIS-4B Thinking Ablation (R-06) | Actions `48762212263` | Thinking-off `18/20` vs baseline `10/20` |
| HeartSteps V1 Variance Audit (R-09) | PR `#9830` | Sim VR `0.9999` vs Real VR `0.9989` (ratio `1.001` in `[0.85, 1.15]`) |
| OSim-8B Stage-1 Rehearsal (R-12 dev) | `osim8b-stage1` / `#2062` | Choice NLL `0.827 -> 0.690` (Colab L4) / `0.848 -> 0.765` (M4 MLX, 23/24 wins; dev only) |

## 4. Open Blockers Before Final R-20 Public Release

- **R-10 (`is_synthetic=False`):** Collect `50 -> 100` consented real iOS decision records with linked outcomes.
- **R-11:** Human-label `100–200` real traces per failure mode and pass held-out judge calibration (`TPR/TNR >= 0.85`).
- **R-12:** Complete full GPU post-training of MIT-compatible M4 weights (`model.safetensors`) with DR uplift weighting.
- **R-19:** Pass sealed L4 ManagerBench (`n >= 1,000`) and real DR uplift CI lower bound `> 0`.
