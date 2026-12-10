# Superpowers Verification Report: Spec 3 — Doubly-Robust Off-Policy Evaluator & Propensity-Preserving Intervention Selector

- **Date:** 2026-12-10
- **Branch:** `spec/dr-offpolicy-selector-2026-12-10`
- **Spec:** `docs/superpowers/specs/2026-12-10-dr-offpolicy-selector.md`
- **Author:** `@gemini` (Model / Eval / Simulation Flywheel)

## 1. TDD Execution Summary

1. **TDD Red:**
   - Added `models/manager/eval/tests/test_dr_offpolicy_selector.py` covering Gates G1–G3.
   - Confirmed failure: `ModuleNotFoundError: No module named 'models.manager.eval.dr_offpolicy'`.
2. **Implementation:**
   - `models/manager/eval/dr_offpolicy.py`: Implemented `estimate_binary_ate` (IPW + Doubly-Robust AIPW + Kish ESS + deterministic 95% bootstrap CI) and `evaluate_policy_promotion` enforcing strict separation of `proximal_engagement` vs. `participant_benefit` and the `min_real_cases >= 100` (`is_synthetic=False`) promotion gate.
   - `models/manager/eval/selector.py`: Implemented `select_intervention` mapping candidate uplifts to a full-support softmax + epsilon candidate distribution (`sum == 1.0`) and `p_send` strictly clipped in `[0.05, 0.95]` (`SIM-EVAL-SUITE.md` §3.2 Rule 5), emitting Spec-1 v2 compatible decision payloads.
3. **TDD Green (Full Regression):**
   - Command:
     ```bash
     PYTHONPATH=. uv run --with pytest --with fastapi --with httpx --with pydantic pytest models/manager/eval/tests/ models/manager/product/tests/ -v
     ```
   - Result: **`83 passed, 3 skipped in 1.09s`** (0 failures).

## 2. Hard Verification Gates (G1–G4)

| Gate | Requirement | Verdict |
| :--- | :--- | :---: |
| **G1** | Double robustness: recovers true ATE under biased `sim_predictions` (+0.25 bias) and lowers estimation error vs. IPW when `sim_predictions` is accurate | **PASS** |
| **G2** | Promotion gate: 200 synthetic cases with +0.40 uplift still return `HOLD`; missing `participant_benefit` returns `HOLD`; `>= 100` real cases with positive/negative DR CI return `PROMOTE`/`REJECT` | **PASS** |
| **G3** | Selector preserves `assigned_probability in [0.05, 0.95]`, `sum(candidate_probabilities) == 1.0`, prefers high-uplift candidates, and retains `no_send` exploration | **PASS** |
| **G4** | Zero regression across all 80 existing product tests in `models/manager/product/tests/` | **PASS** |

## 3. Evidence Integrity Note (`RULE REAL-E2E-EVIDENCE`)

- All unit test fixtures are synthetic DGP verification cases and make zero empirical claims about live user uplift.
- `evaluate_policy_promotion` enforces `min_real_cases >= 100` on `is_synthetic=False` rows before any policy can be promoted.
