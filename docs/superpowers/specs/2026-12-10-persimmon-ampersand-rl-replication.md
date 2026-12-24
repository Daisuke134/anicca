# Spec 5: Chaos Map, OSS/API Hands-On Benchmarking & Mini-Persimmon × Mini-Ampersand RL Replication

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Status:** Draft (obra/superpowers Spec-First)
- **Compute Base:** `Daisuke134/halo-manager-posttrain` (`Gemma-2-2B` / `Qwen3-4B/8B-Base`, SocSci210 + Anicca real closed-loop data) + Colab Pro / Modal / Tinker
- **Scope:** `models/manager/posttrain/` + `models/manager/simulation/` + `models/manager/eval/`

## 1. Industry Chaos Map (Behavioral Simulation → Intervention RL → Product)

| Category | Player / Model | Openness / Access | Core Capability & Scale | What Anicca Runs & Learns From It |
| :--- | :--- | :--- | :--- | :--- |
| **A. Open-Weight User Simulators (Run Directly on 4B–9B GPU)** | `cmu-lti/osim-8b` & `osim-8b-mid` | Open Weights (MIT), Code: `sunnweiwei/OdysSim` | `Qwen3-8B` trained on 62 behavioral datasets (21.4M interactions, 5 Soul axes); `τ-USI 75.6` | **Run & Benchmark First:** Midtraining recipe + 5 Soul axes (`CONV/SS/COG/ROLE/EVAL`) |
| **A. Open-Weight User Simulators** | `phanviethoang1512/MIMESIS-4B` & `MIMESIS-9B` | Open Weights, HuggingFace (`transformers >= 5.2`) | `Qwen3.5-4B/9B` with `<think>` private intent + 13 difficult user patterns; `τ-USI 80.17`, `RealUserSim 94.0` | **Run as RL Gym Adversary:** Private `<think>` intention before user turn + difficult-user stress tests |
| **A. Open-Weight User Simulators** | `microsoft/UserLM-8b` | Open Weights (MIT) | `Llama3-8b` trained on real WildChat user turns | **Baseline Comparator:** Measures polite-assistant drift vs. real human turns |
| **A. Cognitive Choice Models** | `marcelbinz/Llama-3.1-Centaur-70B-adapter` | Open Weights (Llama 3.1 License) | `Llama-3.1-70B` QLoRA on Psych-101 (10M+ choices) with `<<choice>>` loss masking | **Training Recipe:** Adopt `<<choice>>` token loss masking on `Qwen3-8B-Base` / `Gemma` |
| **B. Closed / API Intervention RL Labs** | **humans&** (`Persimmon` 550B + `Ampersand v0.1` 744B + `Boba`) | API Open (`ampersand.humansand.ai`, OpenAI-compatible) | Multi-week `Persimmon` rollout + **CORO** off-policy RL + explicit `send_message` vs `pass` | **Run via Paid API & Replicate:** Benchmark `Ampersand v0.1` on Anicca cases; replicate `pass`/`no_send` + CORO |
| **C. Enterprise Survey / Market Simulators** | **Simile** (`simile.ai`), **Aaru** (`aaru.com`), **Artificial Societies** (`societies.ai`), **Vectorial AI** (`SAPIENS`) | Closed SaaS / Enterprise | Interview twins, network opinion assembly (`89.6%` survey overlap), pre-launch screening | **Differentiate:** They stop at *prediction/screening*; Anicca closes the loop into *daily intervention + real DR uplift* |
| **D. Specialized Eval / RL Gym Platforms** | **Jean Technologies** (`jeantechnologies.com`) | Open Leaderboard + Hosted RL Gym | `awesome-foundation-models-of-human-behavior` + User Simulation Leaderboard | **Track & Benchmark:** Submit Anicca Manager checkpoints to open human-behavior leaderboards |

## 2. Step-by-Step End-to-End Execution Plan (Step 0 → Step 7)

### Step 0 — Environment & Existing Foundation (Done / Merging)
- Merge Specs 1–4 (`#9746`, `#9747`, `#9750`, `#9751`) + run 24/7 hourly deterministic loop.
- Maintain persistent loop state (`state/flywheel-loop-state.json`).

### Step 1 — Run All Runnable OSS Simulators & `Ampersand v0.1` API Side-by-Side (Next Immediate Benchmark)
1. **Run `Ampersand v0.1` via API (`ampersand.humansand.ai`):**
   - Replay Anicca chat / notification / group-support scenarios and measure:
     - `pass` (`no_send`) precision when a user needs silence vs. intervention.
     - Latency, hidden reasoning-token cost, and coaching/preachiness failure rate (`evals/promptfoo/`).
2. **Run 4B–9B OSS Models on Halo / Colab Pro GPU:**
   - Load `phanviethoang1512/MIMESIS-4B` (or `9B`), `cmu-lti/osim-8b`, `microsoft/UserLM-8b`, and `halo-manager-posttrain` (`Gemma-2-2B` baseline).
   - Score all 4 on the exact same held-out Anicca benchmark (`SocSci210` valid + Anicca `ManagerBench` + `MaMe-Re` comedy + `Twin-2K-500` dispersion).
   - Output verified comparison table into `team/bench/LEADERBOARD.md`.

### Step 2 — Ontology & Graph Engineering (Spec 6)
1. **Ontology (`models/manager/ontology/taxonomy.py`):**
   - Typed states (`rumination`, `social_comparison`, `isolation`, `overwhelm`, `sleep_drift`), interventions (`breath_reset`, `cognitive_reframe`, `future_self`, `social_reachout`, `comedy_spark`, `no_send`), and separated outcomes (`proximal_engagement` vs. `participant_benefit`).
2. **Personal & Social Graphs (`models/manager/graph/`):**
   - **Temporal Personal Graph:** `(State_t) -> [Intervention do(a)] -> (Outcome_t)` for individualized conditioning.
   - **Social Influence Graph:** Directed **Information Edges** + **Exposure Edges** for rumor, viral, and social-proof dynamics.

### Step 3 — Stimulus Arena (Show A/B/C → Simulate Reactions → Pick Best B)
- Build unified **Stimulus Arena** (`models/manager/simulation/stimulus_arena.py`) connecting Spec 2 (`AdaptiveMultiFidelityEngine` + `CRN`) with `Mini-Persimmon` / `OSim-8B` / `MIMESIS`:
  - **Input:** Candidate stimuli `A, B, C` (Oogiri answers, TikTok slideshow scripts/frames, X posts, push notifications, chat replies).
  - **Simulation:** Present `A, B, C` to the exact same synthetic twin population under CRN (single-turn choice logprobs + multi-step social graph rollout for rumors/virality).
  - **Selection + Gate:** Rank by simulated uplift (`benefit`, `laugh_prob`, `share_prob`), filter through **Promptfoo 5-pillar CI**, and emit the winning candidate `B` with logged propensity (`[0.05, 0.95]`).

### Step 4 — Stage 1 Post-Training: Mini-Persimmon (World / User Simulator)
- Start from **Base checkpoints** (`Qwen3-8B-Base` / `Gemma-2-2B` on Halo/Colab/Modal).
- Train with **Centaur Choice-Token Loss Masking (`<<choice>>`)** on:
  - License-clean `SocSci210`, `Psych-101`, `OdysSim` (`osim-mid-training`), `MaMe-Re` (comedy), and Anicca real logs (`is_synthetic=False`).
- Enforce **Multi-Turn Turing Judge** + **Twin-2K-500 dispersion ratio `[0.85, 1.15]`** + Tier-0 CPU ratchet.

### Step 5 — Stage 2 Post-Training: Anicca Intervention RL Gym + Mini-Ampersand (CORO/GRPO)
- Build **Anicca Intervention Gym** simulating multi-day user episodes (`fatigue`, `trust`, `rumination_level`) where `MIMESIS` + `Mini-Persimmon` act as the dynamic user environment.
- Train **Mini-Ampersand** (`send(action_id)` vs `no_send`) using **CORO/GRPO batch-contrastive trajectory advantage** + dual KL cap so the model learns *when to stay silent* and *which intervention maximizes multi-day suffering reduction*.

#### Pair loss for the existing text trainer (R-12)

The current CLI calculates a weighted probe, then gives only prompt, chosen and rejected strings to stock DPO. Identical text with different weights or penalties therefore follows the same optimization path. Preserve each pair's weight through tokenization, batching and the actual loss. Keep the command, CPU-only dry run, PEFT configuration and output location. Use the existing [TRL 1.20.0 text collator and reference calculation](https://github.com/huggingface/trl/blob/dd872e1bc0a1adae06d3629913d112ba23f679e2/trl/trainer/dpo_trainer.py#L1374-L1415) under Apache-2.0. No new model, corpus or remote run.

For each pair let c and r be the differences between policy and frozen reference log probabilities summed over response tokens for the chosen and rejected answer. Match the existing scalar calculation in float32 and average over pairs. The per-pair loss is `clip(dr_weight, 0.5, 2) * softplus(-beta * (c - r)) + beta_kl * (c² + r²) / 2`. The last term is a squared log-ratio penalty. It provides no bound on KL divergence. Reject nonfinite weights or invalid coefficients. Keep prompt/padding tokens out of both sums and keep pair metadata out of the model input. Abort if the selected backend cannot honor this contract.

Verify with two asymmetric synthetic pairs on CPU. Check the value and gradient against the scalar objective, swap the weights, vary the penalty and compare the unit-weight zero-penalty case to standard sigmoid DPO. Use a small local model initialized from a configuration, a real TRL batch and a PEFT reference. Do not download weights, invoke a training job, persist a model or use participant records. Record what the run actually verifies. Trajectory advantages, a dual KL cap, verified data rights, participant consent and the promotion criteria below remain separate work.

For this text-only path, preserve whitespace from JSONL, tokenize the prompt once and encode each completion separately without a second beginning-of-sequence token. Append EOS once when absent. Fail on empty, indistinguishable or truncated pairs. Require an explicit boolean synthetic flag instead of treating a missing value or the string "false" as synthetic. The flag describes provenance and never grants consent.

Count pairs over the entire accumulation window on one process. A two-pair microbatch followed by a one-pair microbatch must produce the same gradient as all three pairs together. Reject unsupported distributed configurations. Verify the CLI parser, boundary example, actual Trainer backward pass without an optimizer step, and invalid coefficients supplied directly to the tensor function.

Local CPU verification uses TRL 1.20.0, Transformers 5.24.1, PyTorch 2.11.0 and PEFT 0.22.0. Run `python -m pytest models/manager/posttrain/tests/test_coro_trainer.py` with these optional dependencies to exercise the trainer, including the split-window backward pass. Skipped optional checks do not establish gradient parity.

A separate offline probe used the Qwen3-4B-Instruct-2507 tokenizer and a tiny randomly initialized Qwen3 with a perturbed adapter. With three synthetic English/Japanese prompts, two of six concatenated inputs changed the prompt prefix. Separate encoding preserved all six. The single batch and 2 + 1 window each gave mean loss 0.8653848 with maximum absolute gradient difference below 8e-9. No optimizer update, saved model, human response or intervention outcome was involved.

### Step 6 — Reality Calibration & Anti-Simulator-Hacking (Spec 3 Gate)
- Collect consented real outcomes (`apps/mobile/` 4 surfaces + X analytics + Ogiri human votes).
- Once `real_cases >= 100`, run Spec 3 **Doubly-Robust (AIPW)** uplift evaluation on `participant_benefit` to recalibrate Mini-Persimmon and promote Mini-Ampersand policies only when `DR CI95 lower > 0`.

### Step 7 — Ship Society View / Future Selves & Open-Weight Release
- Ship `Society View` + `Future Selves` UX in `apps/mobile/` (`experimental` until Sealed Test M4 passes).
- Publish open weights, dataset cards, reproducible `ManagerBench` + `Promptfoo` suites, and share benchmarks directly with `humans&`, `Jean Technologies`, and SF builders.

## 3. Hard Verification Gates (G1–G4)

- **G1 (Halo & OSS Harness Reproducibility):** Standardized evaluation harness scores `osim-8b`, `MIMESIS-4B/9B`, `UserLM-8b`, `halo-manager-posttrain`, and `Ampersand v0.1` API on identical splits with zero data leakage.
- **G2 (RL Gym Determinism & `no_send` Dynamics):** Anicca Intervention Gym tracks multi-step fatigue/rumination deterministically under CRN seeds, rewarding `no_send` when fatigue is high.
- **G3 (CORO/GRPO Batch Advantage):** Trajectory-level contrastive advantage computation has zero NaN/Inf, zero-mean per group, and preserves `[0.05, 0.95]` exploration propensity.
- **G4 (Reality Calibration Gate):** Policy promotion remains strictly gated on Spec 3 (`real_cases >= 100`, `is_synthetic=False`) and Spec 4 (`Promptfoo 5-pillar CI`).

## 4. Deep Dive: Multimodal Intervention Simulation (Text / Image / Audio / Video)

Anicca's ultimate goal is simulating **multimodal interventions** — not only text notifications/chat, but also Oogiri, TikTok slideshows, X posts, short videos, and comedy delivery (M-1 / R-1 / King of Conte timing, pause/ma, vocal prosody, and visual framing) — to predict both **cultural resonance (laughter, buzz, share)** and **suffering reduction**:
1. **Multimodal Perception Layer (`Gemini 3 Flash` / `Qwen 3 Omni` + Audio/Frame Extraction):**
   - Extract structured cues from candidate stimuli `A, B, C`: visual composition, text overlay pacing, vocal tempo/pauses (`間`), punchline timing, and emotional arc (following multimodal synthetic-participant research, e.g., arXiv:2606.07541).
   - Calibrate against known MLLM mean-shift bias and subgroup flattening via real human ratings (Ogiri votes, TikTok/X watch-through & share rates, live comedy audience laughter curves).
2. **Individual Twin Reaction (`Stage 1: Mini-Persimmon` + `T-B2 Personal Causal Graph`):**
   - Condition each digital twin on demographic/psychographic traits + personal causal history `(fatigue, trust, rumination_level, humor_taste)` + MIMESIS-style private `<think>` reasoning to predict `laugh_prob`, `share_prob`, `watch_retention`, and `participant_benefit`.
3. **Society & Viral Rollout (`T-B3 Social Influence Graph` + `Spec 2 CRN`):**
   - Propagate candidate reactions through directed **Information Edges** (peer laughs, word-of-mouth, judge consensus) and **Exposure Edges** (algorithmic feed amplification) under identical CRN seeds so `A vs B vs C` differences are pure causal uplift, not Monte Carlo noise.

## 5. Autonomous Research & Skill Self-Improvement Loop (AutoResearch × Inner/Outer Loop)

To automate both **research** and **engineering/product skills** 24/7:
1. **Inner Loop (Hourly Execution — Karpathy AutoResearch Pattern):**
   - Immutable eval harness (`prepare.py` equivalent: `models/manager/` tests + `evals/promptfoo/` + `simulator_benchmark.py`) vs. mutable target (`train.py` / `SKILL.md` / prompts / policy code).
   - Binary Yes/No eval assertions (`eval.json` / Promptfoo) + hard numerical metrics (`val_loss`, `MAE`, `DR CI95`).
   - Strict **Ratchet**: keep only verified improvements (`Draft PR`); automatically discard regressions.
2. **Outer Loop (Nightly / Weekly Meta-Improvement — Warp Inner/Outer Skill Loop):**
   - Ingest zero-PII failure traces (`T-C1 trace_ingestor.py`) -> run `error-discovery` -> auto-propose edits to `SKILL.md`, prompts, and rubrics -> validate Judge TPR/TNR against human labels (`T-C2 validate_judge.py`) -> open improvement PRs.
3. **Team Delegation via GitHub Issues (`#9757`, `#9758`, `#9759`):**
   - Gemini orchestrates Specs, Evals, and Architecture; Codex / Instinct / GPU runners execute live API benchmarks, FastAPI/mobile wiring, and GPU QLoRA/RL runs asynchronously.
