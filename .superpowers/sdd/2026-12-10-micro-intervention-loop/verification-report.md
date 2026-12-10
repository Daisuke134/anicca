# Superpowers Verification Report: Spec 1 — Micro Causal Intervention Loop & ManagerBench Intake

- **Date:** 2026-12-10
- **Branch:** `spec/micro-intervention-loop-2026-12-10`
- **PR:** https://github.com/Daisuke134/anicca/pull/9746
- **Spec:** `docs/superpowers/specs/2026-12-10-micro-intervention-loop.md`
- **Tracked Issues:** `#9513`, `#9562`, `#9566`
- **Author:** `@gemini` (Model / Eval / Simulation Flywheel)

## 1. TDD Execution Summary

1. **Baseline (before edits):**
   - `80 passed, 3 skipped` (`models/manager/product/tests/`)
2. **TDD Red:**
   - Added `models/manager/product/tests/test_micro_intervention_loop.py` covering Gates G1–G4.
   - Confirmed failure: `ImportError: cannot import name 'export_journal_cases' from 'models.manager.product.export_cases'`.
3. **Implementation:**
   - `models/manager/product/decision_records.py`: Added `schema_version == 'v2'` validation for both decision and event records, strict binary propensity (`assigned_probability`) vs. candidate distribution (`candidate_probabilities`) separation, `no-send` control support (`delivery_id=None`), `sim_predictions` logging, and recursive PII firewall (forbidden keys + email/phone regexes). Preserved 100% legacy v1 compatibility.
   - `models/manager/product/export_cases.py`: Added `export_journal_cases(path, now=None, include_synthetic=False, window_sec=WINDOW_SEC)` enforcing consent gating (`research_data=False` and `consent_revoked`), availability gating, strict real vs. synthetic separation, `no-send` control preservation (`window_open` vs. `control_observed`), and separation of `proximal_engagement` vs. `participant_benefit` (strictly from `benefit_check`, never from `app_opened`). Preserved legacy `reaction_label` and `export_cases`.
4. **TDD Green (Full Regression):**
   - Command:
     ```bash
     PYTHONPATH=. uv run --with pytest --with fastapi --with httpx --with pydantic pytest models/manager/product/tests/ -v
     ```
   - Result: **`86 passed, 3 skipped in 0.59s`** (0 failures).

## 2. Hard Verification Gates (G1–G5)

| Gate | Requirement | Test Coverage | Verdict |
| :--- | :--- | :--- | :--- |
| **G1** | Binary send/no-send propensity (`assigned_probability`) separated from `candidate_probabilities` (`q`); invalid sum, deterministic mismatch, or out-of-set action rejected | `Gate1PropensityMathTest::test_binary_send_and_nosend_propensity_separated_from_candidate_q`, `test_rejects_invalid_candidate_probability_sum_and_deterministic_mismatch` | **PASS** |
| **G2** | Chapter20 3-draw synthetic fixture accepted (`3/3` when `include_synthetic=True`) without inflating `real_cases` (`0/0` when `include_synthetic=False`); `sim_predictions` retained | `Gate2Chapter20IntakeTest::test_three_draw_synthetic_fixture_accepted_without_inflating_real_count` | **PASS** |
| **G3** | Negative controls: missing `personal_history`, PII keys/emails rejected; `research_data=False`, `consent_revoked`, and `available=False` excluded 100%; replay idempotency & late-event window enforcement | `Gate3NegativeControlsTest::test_missing_fields_conflicting_replay_pii_and_consent_revocation`, `test_late_and_duplicate_events` | **PASS** |
| **G4** | Proxy vs. Benefit separation (`app_opened` -> `proximal_engagement=0.5`, `participant_benefit=None`; `benefit_check` -> `participant_benefit=0.8`) and `no-send` control lifecycle (`window_open` -> `control_observed`) | `Gate4ProxyVsBenefitAndControlTest::test_app_opened_never_sets_participant_benefit_and_nosend_preserved` | **PASS** |
| **G5** | Zero regression on all existing product tests | All 80 existing tests in `models/manager/product/tests/` | **PASS** |

## 3. Evidence Integrity Note (`RULE REAL-E2E-EVIDENCE`)

- All test fixtures above are explicitly tagged `is_synthetic=True` and counted strictly under `synthetic_cases`, keeping `real_cases = 0`.
- No policy uplift or real-user efficacy claims are made by this PR; real-world uplift evaluation remains gated on `real_cases >= 100` consented production turns (`#9562`).
