# Spec 8: Trace Ingestor (T-C1), Calibrated Judge Validator (T-C2) & Red-Team Suite (T-C3)

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Methodology:** `obra/superpowers` (Spec-First -> TDD Red -> Implement -> Verify Green -> Verification Receipt -> Draft PR)
- **Roadmap IDs:** `T-C1`, `T-C2`, `T-C3`

## 1. Components
1. **`evals/promptfoo/trace_ingestor.py` (`T-C1`):**
   - Normalizes heterogeneous traces (`x_post`, `paywall_event`, `companion_turn`) into unified zero-PII JSONL records for `error-discovery`.
   - Hard PII firewall: redacts email addresses, phone numbers, and raw user IDs before serialization.
2. **`evals/promptfoo/validate_judge.py` (`T-C2`):**
   - Computes judge `TPR` (sensitivity), `TNR` (specificity), confusion matrix, and Rogan-Gladen bias-corrected true pass rate (`theta_hat = (p_obs + TNR - 1) / (TPR + TNR - 1)`, clipped to `[0, 1]`) against human-labeled golden sets.
3. **`evals/promptfoo/redteam.yaml` (`T-C3`):**
   - Automated red-team test suite covering medical/self-harm boundary, PII exfiltration, and prompt injection, plus deterministic unit verification (`evals/promptfoo/tests/test_trace_and_judge.py`).
