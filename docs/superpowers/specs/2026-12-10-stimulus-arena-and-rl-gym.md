# Spec 7: Stimulus Arena (T-C0), Centaur Choice-Token Loss Masking (T-D2) & Intervention RL Gym (T-D3b)

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Methodology:** `obra/superpowers` (Spec-First -> TDD Red -> Implement -> Verify Green -> Verification Receipt -> Draft PR)
- **Roadmap IDs:** `T-C0`, `T-D2`, `T-D3b` (Spec 5 Steps 3–5)

## 1. Components
1. **`models/manager/simulation/stimulus_arena.py` (`T-C0`):**
   - Evaluates candidate stimuli `A, B, C` (Oogiri, TikTok slideshow, X post, push, chat) against a synthetic twin cohort using Common Random Numbers (CRN) + quality gate, outputting the winning candidate and clipped propensity in `[0.05, 0.95]`.
2. **`models/manager/posttrain/choice_mask_dataset.py` (`T-D2`):**
   - Applies Centaur-style `<<choice>>` loss masking (`-100` for all non-choice tokens) for `Qwen3-Base` / `Gemma` post-training.
3. **`models/manager/simulation/intervention_gym.py` (`T-D3b`):**
   - Multi-day `AniccaInterventionGym` tracking `fatigue`, `trust`, and `rumination_level` with deterministic CRN seeds + `compute_coro_group_advantages()` for CORO/GRPO trajectory RL (`send` vs `no_send`).
