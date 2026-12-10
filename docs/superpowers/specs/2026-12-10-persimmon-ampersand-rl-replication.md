# Spec 5: Mini-Persimmon × Mini-Ampersand RL Replication & Halo Post-Training Architecture

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Status:** Draft (obra/superpowers Spec-First)
- **Compute Base:** `Daisuke134/halo-manager-posttrain` (`Gemma-2-2B` / `Qwen3-4B/8B-Base`, SocSci210 + Anicca real closed-loop data)
- **Scope:** `models/manager/posttrain/` + `models/manager/simulation/` + `models/manager/eval/`

## 1. Strategic Objective: Replicate → Calibrate → Surpass

Replicate the two-model closed-loop RL architecture pioneered by **humans&** (`Persimmon` user simulator + `Ampersand` policy + `CORO` off-policy trajectory comparison) and open-source simulators (`UserLM-8b`, `MIMESIS-4B/9B`, `OSim-8B`) on Anicca's Halo/Colab/Modal compute, then **surpass** simulation-only systems by grounding both the simulator and the RL reward in **real causal human outcomes** (`RULE REAL-E2E-EVIDENCE`).

| Component | Industry Reference | Anicca Open-Weight Implementation | Surpassing Edge |
| :--- | :--- | :--- | :--- |
| **World / User Simulator** | `Persimmon` (550B Base + Multi-turn Turing Judge), `OSim-8B`, `MIMESIS` | **Mini-Persimmon (`Qwen3-8B-Base` / `Gemma`):** SFT with **Centaur Choice-Token Loss Masking** on `SocSci210` + `Psych-101` + Anicca real logs + Ogiri votes | **Ontology + Temporal Personal Graph** conditioning + **Twin-2K-500** dispersion gate (`[0.85, 1.15]`) |
| **RL Environment (Gym)** | Multi-week simulated group chats | **Anicca Intervention Gym:** Multi-day user trajectories `(State_t, Graph_t) -> do(a_t) -> (State_{t+1}, Outcome_t)` including `no_send` (`pass`) | Explicit **notification-fatigue & rumination-drift dynamics** + **Social Influence Graph** (Info vs. Exposure edges) |
| **Intervention Policy** | `Ampersand` (`send_message` / `pass`) + **CORO** | **Mini-Ampersand:** Group/batch-contrastive RL (GRPO / CORO-style trajectory comparison + dual KL cap) | **Spec 3 Doubly-Robust Reward Calibration** against `real_cases >= 100` (`benefit_check`) |

## 2. Two-Stage Post-Training & RL Pipeline

### Stage 1 — Mini-Persimmon (Behavioral & Societal World Model)
1. **Base Checkpoint Requirement:** Start strictly from Base checkpoints (never heavy RLHF chat models) to prevent mode collapse.
2. **Choice-Token Loss Masking:** Compute NLL loss exclusively on observed human choice/reaction tokens (`<<choice>>`), ignoring cover-story/prompt tokens.
3. **Multi-Turn Distribution & Turing Gate:** Evaluate generative rollouts on:
   - Held-out `SocSci210` (`W1 < 0.151`), `SimBench` (`> 40.80`), `Twin-2K-500` variance ratio (`[0.85, 1.15]`).
   - Multi-turn Real-vs-Simulated Discriminator pass rate (avoiding robotic/over-polite `49%` LLM phrasing).

### Stage 2 — Mini-Ampersand (Long-Horizon Causal Intervention RL)
1. **Action Space (Aligned with Spec 1):**
   - `send(candidate_id)` with typed Ontology tag (`breath_reset`, `cognitive_reframe`, `future_self`, `social_reachout`, `comedy_spark`) vs. explicit `no_send` (`pass`).
2. **Contrastive Batch RL (CORO / GRPO):**
   - Sample $G$ rollouts per initial user/society graph state inside Mini-Persimmon over $T$ simulated days.
   - Compute trajectory-level relative advantage within the batch (eliminating unstable critic/value networks over long horizons) with adaptive KL constraint against Stage-1 reference.
3. **Anti-Simulator-Hacking Reality Anchor:**
   - Every policy candidate must beat the incumbent on **Spec 3 Doubly-Robust ATE** over real consented `participant_benefit` logs once `real_cases >= 100` before promotion.

## 3. Hard Verification Gates (G1–G4)

- **G1 (Halo Baseline Reproducibility):** `halo-manager-posttrain` baseline evaluation (`eval/run_eval.py`, `eval/verify_adapter.py`) runs cleanly and logs exact held-out loss/accuracy.
- **G2 (RL Gym Determinism & `no_send` Dynamics):** Anicca Intervention Gym tracks multi-step notification fatigue and rumination state transitions deterministically under CRN seeds, rewarding `no_send` when fatigue is high.
- **G3 (CORO/GRPO Batch Advantage):** Trajectory-level contrastive advantage computation has zero NaN/Inf, strictly sums to zero mean per group, and preserves `[0.05, 0.95]` exploration propensity.
- **G4 (Reality Calibration Gate):** Policy promotion remains strictly gated on Spec 3 (`real_cases >= 100`, `is_synthetic=False`) and Spec 4 (`Promptfoo 5-pillar CI`).
