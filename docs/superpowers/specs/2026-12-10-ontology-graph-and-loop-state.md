# Spec 6: Persistent Flywheel State (T-A2), Ontology (T-B1) & Personal/Social Graph Engineering (T-B2, T-B3)

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Methodology:** `obra/superpowers` (Spec-First -> TDD Red -> Implement -> Verify Green -> Verification Receipt -> Draft PR)
- **Roadmap IDs:** `T-A2`, `T-B1`, `T-B2`, `T-B3`

## 1. Scope & Architecture
1. **`T-A2` Persistent Flywheel Loop State (`runtime/loop/flywheel_state.py`, `state/flywheel-loop-state.json`):**
   - Tracks `completed_tasks`, `active_prs`, `last_verified_commit`, `last_test_summary`, `consecutive_noop_cycles`, and machine-checkable stop/escalation state so the 24/7 hourly loop never duplicates work or drifts.
2. **`T-B1` Typed Behavioral Ontology (`models/manager/ontology/taxonomy.py`):**
   - Canonical enums/sets for:
     - `SufferingState`: `rumination`, `social_comparison`, `isolation`, `overwhelm`, `sleep_drift`
     - `Surface`: `home`, `push`, `chat`, `poyo_tap`
     - `InterventionType`: `breath_reset`, `cognitive_reframe`, `future_self`, `social_reachout`, `comedy_spark`, `mindful_pause`, `no_send`
     - `OutcomeChannel`: `proximal_engagement`, `participant_benefit`
   - Strict `validate_decision_taxonomy()` rejecting unknown types or conflated proxy/benefit fields.
3. **`T-B2` Temporal Personal Causal Graph (`models/manager/graph/personal_graph.py`):**
   - Stores per-twin time-ordered causal edges `(state -> [do(intervention)] -> outcome)` with exponential time decay (`exp(-lambda * delta_hours)`), zero-PII export, and personalized uplift estimation `expected_benefit(state, intervention)`.
4. **`T-B3` Directed Social Influence Graph (`models/manager/graph/social_graph.py`):**
   - Separates **Information Edges** (`info`: observed peer choices/shares) from **Exposure Edges** (`exposure`: algorithmic feed amplification) to simulate rumor propagation, social proof, and viral spread without collapsing the two mechanisms.
