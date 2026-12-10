# Anicca Master Architecture Spec: 7 Interlocking Pillars & Atomic Execution Roadmap

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Methodology:** `obra/superpowers` (Spec-First → TDD Red → Implement → Verify Green → Verification Receipt → Draft PR)
- **Evidence Standard:** `RULE REAL-E2E-EVIDENCE` (strict real vs. synthetic separation; zero mock metrics; `min_real_cases >= 100` before policy promotion)
- **Scope:** `Daisuke134/anicca` & `Daisuke134/anicca-ops` only.

## 1. The 7 Interlocking Pillars

Anicca's mission (ending suffering via individual + societal behavioral simulation and optimal causal intervention `do(a)`) is engineered as a 7-layer closed loop:

1. **Ontology (`models/manager/product/` + `models/manager/ontology/`):**
   - Canonical typed vocabulary for Suffering States (`rumination`, `social_comparison`, `isolation`, `overwhelm`, `sleep_drift`), Context/Surface (`home`, `push`, `chat`, `poyo_tap`), Candidate Interventions (`breath_reset`, `cognitive_reframe`, `social_reachout`, `mindful_pause`, `no_send`), Propensities (`assigned_probability`, `candidate_probabilities`), and Separated Outcomes (`proximal_engagement` vs. `participant_benefit`).
2. **Graph Engineering (`models/manager/graph/`):**
   - **Micro Temporal Personal Graph:** Per-user time-ordered causal graph `(Trigger/State) -> [Intervention do(a)] -> (Outcome)` enabling multi-hop personal memory beyond flat vector RAG.
   - **Macro Social Influence Graph:** Directed weighted graph of digital twins capturing both **Information Edges** (observed peer choices) and **Exposure Edges** (algorithmic feed amplification).
3. **Society Simulation (`models/manager/simulation/`):**
   - Multi-agent artificial societies combining Graph Engineering + `AdaptiveMultiFidelityEngine` (PCHIP surrogate + curvature-driven oracle refinement + online fallback, MAE `< 1.5pt`) + Common Random Numbers (CRN) counterfactual intervention comparison (`do(a_1)` vs `do(a_0)`).
   - Hard variance-collapse guard: Twin-2K-500 dispersion ratio `in [0.85, 1.15]`.
4. **Evals Engineering (`models/manager/eval/` + `evals/promptfoo/`):**
   - Trace-first `error-discovery` (`ai-evals-course/evals-skills`) → `$0` deterministic code evals → human-calibrated LLM-as-Judge (TPR/TNR) → Promptfoo 5-pillar CI (`Socials`, `Revenue`, `Model`, `Product`, `Agent Skills`) → Doubly-Robust (AIPW) real-world uplift gate (`real_cases >= 100`).
5. **Post Training (`models/manager/posttrain/` + `SIM-EVAL-SUITE.md`):**
   - Base-checkpoint start (`Qwen3-Base` / `Llama-3.1-8B` / `Gemma-4-E2B-PT`) to avoid RLHF mode collapse.
   - Centaur-style **Choice-Token Loss Masking (`<<choice>>`)** on license-clean public datasets (Psych-101, SocSci210) + consented Anicca real closed-loop trajectories (`is_synthetic=False`) with Doubly-Robust RL reward weighting.
   - CPU Tier-0 ratchet gate before every GPU checkpoint promotion.
6. **Persistent Agents (`runtime/loop/` + `apps/mobile/`):**
   - **Consumer Companion Agent:** Long-lived personalized twin tracking temporal state transitions, intervening stochastically with clipped propensity `[0.05, 0.95]`, and updating personal graph memory on real outcomes.
   - **Autonomous Engineering & Growth Agent:** Hourly 24/7 loop maintaining version-controlled persistent state (`state/flywheel-loop-state.json`), executing atomic specs, and opening verified Draft PRs.
7. **Loop Engineering (`.github/workflows/` + `state/flywheel-loop-state.json`):**
   - Tiered cadence separating `$0` deterministic hourly checks from PR-triggered Promptfoo CI, nightly LLM-Judge/Red-Team/trace-mining, and weekly GPU post-training.
   - Machine-checkable stop conditions, strict token/compute budgets, zero-regression ratchets, and explicit human escalation boundaries (`main` merge, production deploy, spend approval).

## 2. Completed Foundation Specs (Draft PRs Open)

- [x] **Spec 1 (`#9746`):** Micro Causal Intervention Loop & ManagerBench v2 Intake (`decision_records.py`, `export_cases.py`, PII firewall, `no-send` control, proxy vs. benefit separation).
- [x] **Spec 2 (`#9747`):** Adaptive Multi-fidelity Manager Probability Engine & 2×2 Factorial / CRN Intervention Simulator (`multifidelity.py`, `factorial_society.py`).
- [x] **Spec 3 (`#9750`):** Doubly-Robust Off-Policy Evaluator, `min_real_cases >= 100` Promotion Gate & Propensity-Preserving Selector (`dr_offpolicy.py`, `selector.py`).
- [x] **Spec 4 (`#9751`):** Unified 5-Pillar Promptfoo Eval Suite & CI Workflow (`evals/promptfoo/`, `.github/workflows/promptfoo-evals.yml`) + Hourly 24/7 Loop active.

## 3. Remaining Atomic TODOs (Machine-Checkable Units for Hourly Loop)

### Track A — Integration & Persistent Loop State (Specs 5)
- [ ] **T-A1:** Mark PRs `#9746`, `#9747`, `#9750`, `#9751` ready after CI passes and merge to `main` (human approval gate).
- [ ] **T-A2:** Add `state/flywheel-loop-state.json` schema + reader/writer (`runtime/loop/flywheel_state.py`) with TDD tests so hourly loops track completed atomic IDs, last test hash, and stop cleanly on no-op.
- [ ] **T-A3:** Wire Spec 1 v2 ingest + Spec 3 `select_intervention` into `models/manager/api/` decision & observation endpoints with full FastAPI integration tests.
- [ ] **T-A4:** Wire mobile client (`apps/mobile/`) 4 surfaces (`home`, `push`, `chat`, `poyo_tap`) to send v2 decision/event payloads + `benefit_check` + `consent_revoked` with zero PII.

### Track B — Ontology & Graph Engineering (Spec 6)
- [ ] **T-B1:** Create `models/manager/ontology/taxonomy.py` defining typed Suffering States, Intervention Types, and Outcome Types with strict validation tests.
- [ ] **T-B2:** Implement `models/manager/graph/personal_graph.py` (Temporal Personal Causal Graph: state → intervention → outcome edges with time decay and zero-PII export) + TDD suite.
- [ ] **T-B3:** Implement `models/manager/graph/social_graph.py` (Directed Social Influence Graph separating Information Edges vs. Exposure Edges) and connect it to Spec 2's `factorial_society.py`.

### Track C — Trace-Driven Evals & Socials/Revenue Calibration (Spec 7)
- [ ] **T-C1:** Build `evals/promptfoo/trace_ingestor.py` to normalize zero-PII traces from X posts, Paywall funnel events, and App companion turns into unified JSONL for `error-discovery`.
- [ ] **T-C2:** Add calibrated LLM-as-Judge rubrics + `validate_judge.py` (TPR/TNR & bias-corrected pass-rate calculator against human labels) for Socials, Revenue, and Product UX.
- [ ] **T-C3:** Add `evals/promptfoo/redteam.yaml` (medical/self-harm boundary, PII exfiltration, prompt injection) and wire into nightly GitHub Actions.

### Track D — Real Data >= 100 & Post-Training GPU Ratchet (Spec 8)
- [ ] **T-D1:** Verify live production journal reaches `real_cases >= 100` (`is_synthetic=False`, consented `research_data=True`) and run first real `evaluate_policy_promotion()` report.
- [ ] **T-D2:** Build `models/manager/posttrain/choice_mask_dataset.py` implementing Centaur-style `<<choice>>` token loss masking formatter with deterministic unit tests.
- [ ] **T-D3:** Run GPU QLoRA post-training from Base checkpoint (`Qwen3-4B/8B-Base`) on Colab Pro / Modal / Tinker; pass Tier-0 CPU incumbent ratchet before checkpoint save.
- [ ] **T-D4:** Plug trained Manager checkpoint into Spec 2's `AdaptiveMultiFidelityEngine(oracle_fn=...)` and verify real-model midpoint MAE `< 1.5pt` across 768-world / 1.92M-event simulation.
- [ ] **T-D5:** Run Tier 1–4 benchmark suite (`Psych-101`, `Twin-2K-500` variance ratio `[0.85, 1.15]`, `SimBench > 40.80`, `SocSci210 W1 < 0.151`, `ManagerBench`) + 320-post Sealed Test (M4), updating `LEADERBOARD.md` and `aniccaai.com/open/`.

### Track E — Persistent Consumer Society View & Open-Weight Release (Spec 9)
- [ ] **T-E1:** Implement server-side `Society View` endpoint (`N` simulated twins reacting to a user's draft/choice, labeled `experimental` until M4 passes) + mobile UI + consent update.
- [ ] **T-E2:** Enable autonomous closed-loop policy promotion (human-approved deploy) driven by Spec 3 DR gate + Spec 4 Promptfoo gate.
- [ ] **T-E3:** Publish license-clean open weights, dataset card, and reproducible ManagerBench evaluation scripts on Hugging Face & GitHub.
