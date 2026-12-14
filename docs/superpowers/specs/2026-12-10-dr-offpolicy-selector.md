# Spec 3: Doubly-Robust Off-Policy Evaluator & Propensity-Preserving Intervention Selector

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Status:** Draft (obra/superpowers Spec-First)
- **Scope:** `models/manager/eval/` (`dr_offpolicy.py`, `selector.py`)
- **Links:** Connects Spec 1 (`models/manager/product/export_cases.py` v2 causal journal) and Spec 2 (`models/manager/simulation/multifidelity.py` `sim_predictions`) into Anicca's autonomous `Data → Model → Eval → Product` flywheel (`SIM-EVAL-SUITE.md` §3.2 Rule 5, `#9513`, `#9562`).

## 1. Core Design

### 1.1 Doubly-Robust & IPW Off-Policy Evaluator (`models/manager/eval/dr_offpolicy.py`)
- Consumes Spec-1 v2 exported cases (`treatment_assigned`, `assigned_probability`, `chosen_action_id`, `sim_predictions`, `proximal_engagement`, `participant_benefit`, `is_synthetic`).
- **Strictly separates target metrics:** Evaluates `proximal_engagement` and `participant_benefit` independently; never substitutes `app_opened` / engagement for `participant_benefit`.
- **Binary Send vs. No-Send ATE (IPW & Doubly-Robust AIPW):**
  - Reconstructs $e_1(x_i) = P(A=1 \mid x_i)$ from `assigned_probability` (`p` if `treatment_assigned=True`, `1 - p` if `treatment_assigned=False`), clipping to `[min_propensity, 1 - min_propensity]` (default `0.05`) for variance stability.
  - Uses Spec 2 / Manager pre-delivery `sim_predictions` for $\hat{\mu}_1(x_i)$ and $\hat{\mu}_0(x_i) = \text{sim\_predictions}[\text{'no\_send'}]$.
  - Computes per-case Doubly-Robust influence score:
    $$\hat{\psi}_{\text{DR}, i} = (\hat{\mu}_1(x_i) - \hat{\mu}_0(x_i)) + \frac{A_i}{e_1(x_i)}(Y_i - \hat{\mu}_1(x_i)) - \frac{1 - A_i}{1 - e_1(x_i)}(Y_i - \hat{\mu}_0(x_i))$$
  - Reports `dr_ate`, `dr_ci95` (deterministic bootstrap), `ipw_ate`, `effective_sample_size` (Kish ESS), `n_used`, `n_treated`, `n_control`, and `n_skipped_unobserved`.
- **Autonomous Promotion Gate (`evaluate_policy_promotion`):**
  - Enforces `RULE REAL-E2E-EVIDENCE` and `#9562`: filters strictly to `is_synthetic == False` and requires `n_real_used >= min_real_cases` (default `100`).
  - Returns `'HOLD'` (`reason='insufficient_real_cases'`) whenever real observed outcomes are below threshold, regardless of synthetic uplift.
  - Once the checks below pass, returns `'PROMOTE'` iff `dr_ci95[0] > min_uplift`, `'REJECT'` iff `dr_ci95[1] < 0.0`, else `'HOLD'`.

#### G2 evidence contract (2026-12-14)

- Input is a complete, prespecified cohort from the consent-filtered v2 journal export after follow-up. The gate cannot authenticate the journal, detect rows removed before export, or verify the randomizer. Exclude explicitly synthetic rows. Hold the comparison on unspecified provenance, invalid real rows, duplicate `(person_id, case_id)`, a non-stochastic mode, or assignment outside the supported interval (at most [0.05, 0.95]). Never manufacture overlap by clipping at the gate.
- A benefit decision needs ≥100 observed real assignments and two or more distinct participants in **each** arm. This minimal support check does not establish statistical power. Require a prespecified sample size and independent release review. Record both arm counts, including missing outcomes. An explicitly open follow-up window blocks promotion. An incomplete benefit cohort stays on hold pending a prespecified missingness analysis. Keep undelivered assignments in the assigned arm. Engagement is diagnostic only.
- Use the same pre-assignment candidate mixture for the send prediction in both arms. Use at least 1,000 bootstrap draws. Resample people with replacement, retaining all their decisions and recomputing the decision-weighted mean. The resulting percentile interval accounts for repeated observations, but can be unreliable with few people. Case-level Kish ESS is not the number of people.
- For benefit on [0, 1], a contrast outside [−1, 1] by more than 1e-9 signals instability. Hold for review and report the original estimate and interval without clipping.
- This contrast is send versus no-send at an eligible decision. It cannot establish new-versus-incumbent policy superiority, relief of suffering, or full M4 release eligibility by itself.

### 1.2 Propensity-Preserving Causal Intervention Selector (`models/manager/eval/selector.py`)
- `select_intervention(sim_predictions, candidate_ids, *, epsilon=0.10, p_send_bounds=(0.05, 0.95), temperature=0.25, rng=None)`:
  - Computes expected uplift $\Delta(c) = \hat{p}(c) - \hat{p}(\text{no\_send})$ for each candidate.
  - Maps max expected uplift smoothly to `p_send` strictly clipped within `[0.05, 0.95]` (`SIM-EVAL-SUITE.md` §3.2 Rule 5), guaranteeing valid inverse-propensity support for both send and `no-send` controls on every live turn.
  - Builds a full-support `candidate_probabilities` distribution (`sum == 1.0`, every candidate `>= epsilon / K`) so counterfactual candidate reweighting is always well-defined.
  - Outputs a Spec-1 v2 decision payload directly ingestible by `decision_records.ingest()`.

## 2. Hard Verification Gates (G1–G4)

- **G1 (Double Robustness & Variance Reduction):** On a known causal DGP, DR recovers true ATE even when `sim_predictions` is biased, and achieves lower estimation error/variance than IPW when `sim_predictions` is accurate.
- **G2 (Real-Data Promotion Gate & Metric Separation):** `evaluate_policy_promotion` returns `HOLD` when only synthetic cases exist (even 200 synthetic cases with huge uplift), returns `PROMOTE` when `>= 100` real cases show significant positive DR CI, returns `REJECT` on significant negative DR CI, and never conflates `proximal_engagement` with `participant_benefit`.
- **G3 (Propensity-Preserving Selector Contract):** `select_intervention` always keeps `assigned_probability in [0.05, 0.95]`, `sum(candidate_probabilities) == 1.0`, prefers higher-uplift candidates, and produces records accepted verbatim by Spec 1's v2 schema contract.
- **G4 (Zero Regression):** All existing `models/manager/product/tests/` + `models/manager/eval/tests/` pass cleanly.
