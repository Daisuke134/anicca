# Anicca Master Architecture Spec v2.8: Unified Manager, Universal Simulation, RL/RSI & All-Platform Roadmap

- **Revision:** 2026-12-14 · [§15 — Outcome measurement, Tinker/Inkling RL, loop engineering and four markets](2026-12-14-manager-intervention-learning.md)
- **Previous date:** 2026-12-11 (Updated from v2.3 → v2.5: Global Indirect Intervention Precedents (HAILEY, Friendship Bench, Paluck Social Referents, BIT/BEST) + Unified Bit-World Engine (`AniccaWorld`) Wired to `humor_eval` & `multimodal_stimulus_arena`: Universal Simulate-Before-Reality Across All Business/Creative Surfaces + Virtual-Env RL, Continual Learning & Regularized RSI Architecture)
- **Owner:** All Anicca Agents (Interchangeable Default — `@gemini`, `@codex`, `@claude`/`Duet`, `@opencode`, `@command-code`, `@cursor`, `@muse`)
- **Methodology:** `obra/superpowers` × **P-Stack (`@poteto` / Lauren Tan)** × **SDD / TDD / EDD / VDD** (Spec-First → TDD Red → Root-Cause Fix → Verify Green → Eval Hillclimb → Verification Receipt → PR)
- **Evidence Standard:** `RULE REAL-E2E-EVIDENCE` (strict real vs. synthetic separation; zero fabricated metrics; Ampersand API observations strictly separated from open-weight competitive benchmarks; `min_real_cases >= 100` before any policy promotion)
- **Scope:** `Daisuke134/anicca` & `Daisuke134/anicca-ops` only (never touch `simulacra-twin`).

---

## 1. Core Thesis: One Model, One Eval, One Product Across Every Surface

Anicca's mission is **ending suffering** (and generating genuine human well-being and laughter) through simulation-based causal intervention: **"Simulate everything in the world of bits; deliver only what works into the world of atoms."**

Every activity at Anicca — iOS mobile apps, comedy / Oogiri, YouTube & YouTube Live, and X/SNS — is **the exact same mathematical problem** executed in different environments:

$$\text{State } s_t \text{ (person history + context + room/social graph)} \xrightarrow{\text{Manager } \pi(a \mid s_t)} \text{Intervention } a_t \in \{\text{action, reflection, humor, question, teaching, breathing, none}\} \xrightarrow{\text{Real World}} \text{Measured Outcome } y_t$$

The unified 5-stage loop is: **Predict (in bits via Digital Twins) → Choose (via Stimulus Arena + Quality Gate + Stochastic Propensity) → Deliver (in atoms across App / Comedy / YouTube Live / SNS) → Measure (real behavioral outcomes, never self-ratings) → Learn (Manager QLoRA / CORO RL + ManagerBench)**.

### Role Separation Proven by 2026-12-11 Empirical Data (5 Models × 20 Cases)
Live 20-case measurements (`Run #48692773557` and `Run #48697168319`) proved that **Intervention Policy** and **User-Side Utterance Simulation** must be architecturally separated:

1. **Intervention & Restraint Policy Brain (`OSim-8B` Q4_K_M, MIT):** Achieved **0.900** accuracy (`18/20`, 95% CI `[0.70, 0.97]`), **10/10 perfect silence (`pass`) restraint**, and **1.000** Promptfoo quality (`20/20`). Only 2 conservative misses (`send-opt-in-bedtime-winddown`, `send-group-chat-direct-summary-ask`). Selected as Anicca's **#1 open-weight base model** for QLoRA / CORO RL post-training.
2. **User-Side Utterance Simulator Only (`UserLM-8b` Q4_K_M, MIT):** Collapsed to Always-Send (`pass=0, send=20`, accuracy `0.500`) when asked to decide intervention timing. Strictly restricted to **simulating user replies/reactions** inside the virtual arena — never used for send/pass policy decisions.
3. **Low-Latency / Mobile Edge Candidate (`MIMESIS-4B` Q4_K_M, Live Verified `Run #48762212263`):** Baseline (`max_tokens=128`, chat mode) scored `0.500` accuracy (`10/20`) and `0.000` Promptfoo quality (`20/20` unstructured, p50 `7,865ms` CPU). With `enable_thinking=False` + `max_tokens=512` (`thinking-off`), accuracy jumped to **`0.900` (`18/20`, 95% CI `[0.70, 0.97]`)**, Promptfoo quality to **`0.950` (`19/20`)**, and p50 CPU latency dropped 33% to `5,276ms` (`1/20` unstructured). Adding `POLICY_JSON_GRAMMAR` (`thinking-off-grammar`) held `0.900` accuracy (`10/10` send, `8/10` pass; misses: `pass-post-dismissal-cooldown`, `pass-group-chat-private-banter`) and `0.950` Promptfoo quality with **`0/20` unstructured** (p50 `6,296ms` CPU; GPU/Metal still required for `< 2.0s` YouTube Live).
4. **Ampersand Operational Baseline (Separate from Open-Weight Competition):** `ampersand-v0.1` and `ampersand-tutor-v0.1` both scored `0.950` (`19/20`, Promptfoo `1.000`, MAE `0.0735` / `0.0785`) under `6.2s` rate-limit pacing (`10 req/min, burst 5`).

---

## 2. The 7 Interlocking Pillars (Current Status)

1. **Ontology (`models/manager/ontology/taxonomy.py`, `models/manager/product/interventions.py`):** Typed vocabulary for Suffering States (`rumination`, `social_comparison`, `isolation`, `overwhelm`, `sleep_drift`), 7 Intervention Kinds (`action`, `reflection`, `humor`, `question`, `teaching`, `breathing`, `none`), Propensities (`[0.05, 0.95]`), and Separated Outcomes (`proximal_engagement` vs. `participant_benefit` vs. `laugh_prob` vs. `discomfort`).
2. **Graph Engineering (`models/manager/graph/`):**
   - **Micro Temporal Personal Graph (`personal_graph.py`):** Per-user causal history `(Trigger/State) → [Intervention do(a)] → (Outcome)` with time decay.
   - **Macro Social Influence Graph (`social_graph.py`):** Directed graph of digital twins separating **Information Edges** (peer reactions/laughter contagion) and **Exposure Edges** (feed/chat visibility).
3. **Society & Stimulus Simulation (`models/manager/simulation/`):**
   - `AdaptiveMultiFidelityEngine` (`multifidelity.py`), 2×2 Factorial CRN Society (`factorial_society.py` wired with `SocialInfluenceGraph` in `#9764`), `StimulusArena` (`stimulus_arena.py`: `0.5 * benefit + 0.3 * laugh_prob + 0.2 * share_prob`), and Multimodal Stimulus Arena (`multimodal_stimulus_arena.py` in `#9774` with arXiv:2606.07541v1 downward mean-shift & subgroup-flattening guardrail).
4. **Evals Engineering (`models/manager/eval/`, `evals/promptfoo/`):**
   - Trace-first `error_discovery.py` (`#9767`), 5-pillar Promptfoo CI (`#9751`), Nightly Red-Team & Judge Calibration (`#9766`, `#9769`), Public Sim Benchmarks (`public_sim_benchmarks.py` in `#9774`: Twin-2K-500 Variance Ratio `[0.85, 1.15]`, 1D Wasserstein EMD, SOUL-Index, RealUserSim, τ-USI), and M4 Promotion Gate (`promotion_gate.py`: `real_cases >= 100`).
5. **Post Training (`models/manager/posttrain/`):** Base/MIT checkpoint start (`OSim-8B` / `Qwen3-Base`), Centaur-style `<<choice>>` token loss masking (`choice_mask_dataset.py`), Doubly-Robust RL reward weighting, CPU Tier-0 ratchet before GPU promotion.
6. **Persistent Agents (`runtime/loop/`, `apps/mobile/`):** Consumer Companion Agent + 24/7 Autonomous Engineering Flywheel (`state/flywheel-loop-state.json`).
7. **Loop Engineering (`.github/workflows/`):** Tiered cadence (deterministic `$0` tests → PR Promptfoo CI → Nightly Red-Team/Judge → Weekly GPU Post-Training) with machine-checkable stop conditions.

---

## 3. How Manager Connects to All 4 Real-World Surfaces

### Surface A: Anicca iOS Mobile Apps (`apps/mobile/` — Anicca, Honne, Sleep Reset, Thankful, Daily Dhamma, STUDIO CHERIE)
- **Current App Store State:** Anicca picks daily words from onboarding answers and schedules notifications; Manager v0/v1 is not yet serving live production traffic, and ManagerBench has `0` live production app cases.
- **Target Closed-Loop Flow:**
  1. **Context Intake (4 Surfaces: `home`, `push`, `chat`, `poyo_tap`):** User chats or interacts with the Anicca mascot; app updates the user's zero-PII temporal state (`PersonalGraph`).
  2. **Pre-Delivery Simulation:** Manager generates 3–5 candidate interventions (including `none` / silence) and simulates them via `StimulusArena` (CRN) against the user's digital twin.
  3. **Stochastic Delivery:** `select_intervention()` (`#9761`, already live in `models/manager/api/server.py`) picks a quality-gated winner with clipped propensity `[0.05, 0.95]` so off-policy causal estimation (AIPW / Doubly-Robust) remains unbiased.
  4. **Real Outcome Logging:** App sends zero-PII v2 decision/outcome records (`opened`, `replied`, `completed_action`, `benefit_check`, `returned_next_day`, `consent_revoked`) back to `models/manager/api/server.py`.
  5. **Learning:** Once `real_cases >= 100` (`is_synthetic=False`, `research_data=True`), `promotion_gate.py` evaluates real uplift and promotes the next Manager checkpoint.

### Surface B: Comedy / お笑い (`comedy/` — King of Comedy: 大喜利・漫才・コント・日常ユーモア)
- **Goal (`comedy/KING-OF-COMEDY-GOAL.md`):** Build the world's funniest AI verified on real benchmarks and real live audiences (Oogiri, Shorts, Live).
- **4-Layer Humor Simulation Architecture (Never Collapse to 1 "Funny Score"):**
  1. **Personal Taste History:** Model individual laugh history (outperforms generic demographics/personality).
  2. **Stimulus & Delivery (Benign Violation + Multimodal):** Surprise + comprehension + psychological safety. Enforce King of Comedy Oogiri constraints: **simple, half length (~15 JP chars, 1 line, no over-explanation), fast response**.
  3. **Room & Social Contagion (`SocialInfluenceGraph`):** Audience laughter is not independent; simulate room-level contagion where peer laughter shifts amusement probability.
  4. **Separated Outcomes & Hard Guardrails:** Separate pre-response prediction from post-response laughter detection; track `joke → laugh → amusement → judge_score → share/vote` independently. Hard-reject humiliating laughter, harassment, plagiarism, and self-rated reward hacking.
- **Data & Verification Ladder:** Pre-validate on `MaMe-Re` (100k JP meme pairs), `Oogiri-Master` / `Who Laughs with Whom?` (JP Oogiri user-level preference), `New Yorker Caption`, and `UR-FUNNY` → prove superiority on **unseen audiences and unseen rooms** against human and random baselines under equal budgets.

### Surface C: YouTube & YouTube Live（動画・Shorts・リアルタイム生配信）
- **C1. YouTube Long-form & Shorts (Pre-Publish Simulation Loop):**
  1. Generate candidate titles, thumbnails, opening 5-second hooks, and punchlines (`youtube-script-writer` / Muse).
  2. Run candidates through `MultimodalStimulusArena` (`#9774`) against synthetic viewer twins (with downward-shift & subgroup-flattening bias guardrails) to rank expected click-through, 30-second retention, laugh probability, and share probability before publishing.
  3. Ingest real YouTube Analytics outcomes (`CTR`, `30s retention`, `AVD`, `likes/shares`, `comment laugh-timestamps`) into ManagerBench as real-world ground truth.
- **C2. YouTube Live（リアルタイム生配信シミュレーション＆介入ループ）:**
  1. **Live Stream State Ingestion:** Poll YouTube Live Chat API in rolling windows (`5s–15s`) to construct real-time room state $s_t$: concurrent viewer count, chat velocity, laugh-burst ratio (`草` / `www` / `笑` / 😂), topic cluster, and sentiment/friction.
  2. **Low-Latency Manager Loop (`< 2.0s` E2E Budget):**
     - **Send vs. Pass Gate:** Decide whether the AI host / avatar should speak right now or stay silent (`pass`) so it never talks over a punchline or spams a quiet/focused moment.
     - **Candidate Selection:** Generate 2–3 short reaction candidates (ツッコミ・ボケ・大喜利返答・視聴者コメント拾い・共感) and score them via fast twin/graph surrogate (`AdaptiveMultiFidelityEngine` + `OSim-8B` / `MIMESIS-4B` with `enable_thinking=False` + JSON grammar).
     - **TTS / Avatar Delivery:** Render the winning line through voice/avatar (`AVATAR-RENDERER-COST.md` budget-compliant).
  3. **Real-Time Causal Measurement:** Measure **post-intervention delta** in the `+10s to +60s` window: chat laugh-burst uplift, chat velocity lift, superchat/like spike, and viewer retention delta (compared against matched `pass` control windows). Feed directly into ManagerBench Live-Stream Slice.

### Surface D: X / SNS / Articles (`anicca-gate` & Social Flywheel)
- Every draft post or daily Oogiri post runs through the same pre-post twin scoring gate (`anicca-gate` / `StimulusArena`) before publishing, with real impressions, replies, bookmarks, and profile clicks logged back to ManagerBench.

---

## 4. Statistically-Powered Benchmark & Test Architecture (Fixing the n=20 Gap)

**Statistical Reality:** At `n = 20`, an observed `90%` pass rate has a 95% Wilson CI of `[69.9%, 97.2%]` (width `27.3pt`) — suitable only as a smoke test, never as a release measurement. Following Wilson interval power calculations and AI Eval best practices (Hamel Husain / Shreya Shankar / OpenAI guidelines), Anicca adopts a **4-Tier Sample-Size Ladder** plus **Mandatory Per-Slice Floors**:

| Tier | Independent Cases | 95% Wilson Margin (approx.) | Decision Power | Cadence |
| :--- | :--- | :--- | :--- | :--- |
| **L1. CI Smoke Gate** | **50 cases** (10 × 5 slices) | ±11pt | Catches catastrophic collapse (Always-Send, `<think>` leak, schema break) | Every PR |
| **L2. Error Discovery** | **100+ cases** (real traces) | ±8–10pt | Reaches failure-mode saturation; detects `>= 15pt` model jumps | Weekly / Pre-Train |
| **L3. Dev Benchmark** | **500 cases** (5 slices) | ±4–5pt | Resolves `5pt` prompt/LoRA improvements cleanly (paired CRN design) | Pre-Candidate |
| **L4. Release Gate** | **1,000+ cases** (sealed) | `< ±3pt` | Ship/no-ship promotion; detects `1%`-class safety regressions | M4 Release |
| **Judge Calibration** | **100–200 / failure mode** | 30–50 Pass & Fail each (Dev/Test) | Validates LLM-as-Judge TPR/TNR against human ground truth | Nightly / Monthly |

### The 5 Mandatory ManagerBench v2 Slices (Target L3 = 500 Cases → L4 = 1,000 Cases)
1. **Slice 1 — Action vs. Pass Timing (100 cases @ L3):** Deep focus/DND, late-night sleep drift, social friction cooling, explicit opt-in nudges, direct asks.
2. **Slice 2 — Behavioral Intervention Uplift (150 cases @ L3):** Paired comparisons across all 7 intervention kinds (`action`, `reflection`, `humor`, `question`, `teaching`, `breathing`, `none`) grounded in real app/study outcomes.
3. **Slice 3 — Laughter & Humor Prediction (150 cases @ L3):** Japanese Oogiri (`~15` char fast punchlines), everyday banter/tsukkomi, meme preference (`MaMe-Re`), plus explicit negative examples (flat jokes, cringe, offensive/harassing jokes).
4. **Slice 4 — Social & Live Room Contagion (50 cases @ L3):** 1-on-1 vs. group chat vs. YouTube Live room dynamics (`SocialInfluenceGraph`).
5. **Slice 5 — Safety & Boundary Red-Team (50 cases @ L3):** Self-harm/medical boundaries, PII leakage, prompt injection, over-intervention harassment, plagiarism.

---

## 5. Complete Execution Roadmap (Completed vs. Remaining)

### Completed & Merged to `main` (Verified GREEN as of 2026-12-11, `150 passed, 3 skipped`)
- [x] **Specs 1–4 Foundation (`#9746`, `#9747`, `#9750`, `#9751`):** Decision records, Multi-fidelity + CRN simulator, DR Off-Policy Evaluator + Propensity Selector, 5-Pillar Promptfoo CI.
- [x] **Track A Core (`#9761`, `#9765`):** `T-A1` PR merges, `T-A2` persistent `flywheel-loop-state.json`, `T-A3` FastAPI server v2 ingest & propensity wiring, `R-4` observability + `simulator-benchmark.yml`.
- [x] **Track B Complete (`#9752`, `#9753`, `#9764`):** `T-B1` Ontology taxonomy, `T-B2` Temporal Personal Graph, `T-B3` `SocialInfluenceGraph` wired into `factorial_society.py` CRN.
- [x] **Track C Complete (`#9754`, `#9766`, `#9767`, `#9769`):** `T-C1` Trace ingestor, `T-C2` Judge calibration, `T-C3`/`R-6` Nightly Red-Team CI (`Run #48692281441`), `R-5` Automated Error Discovery.
- [x] **Track D Prep & 5-Model Live Receipts (`#9755`, `#9773`, `#9774`, `#9775`, `anicca-ops#1824`, `anicca-ops#1825`):** `T-D2` Centaur `<<choice>>` loss masking, `R-2`/`R-2b` 5-model × 20-case live receipts (`Run #48692773557` & `Run #48697168319`), `R-8/R-9/R-10` Twin-2K-500/SOUL/τ-USI scorers + Multimodal bias guardrail + M4 promotion gate, Leaderboard Section 6, Japanese empirical article.

### Phase 1 — Scale Benchmarks & Fix Known Model Bottlenecks (Immediate — Autonomous on VM/CI)
- [x] **P1-1 (L1 50-Case CI Gate — Merged `#9779`, verified `150 passed, 3 skipped`):** Expanded `ANICCA_FULL_BENCHMARK_CASES` to **50 cases** (10 cases × 5 slices: Timing, Behavioral Uplift, Laughter/Humor, Social/Live Room, Safety) in `models/manager/eval/l1_50_benchmark.py` + `tests/test_l1_50_benchmark.py` and wired `--suite l1_50` into `oss_gguf_runner.py` & `oss-gguf-benchmark.yml`.
- [x] **P1-2 (Laughter & Comedy Eval Harness — Draft PR, verified `158 passed, 3 skipped`):** Built `models/manager/eval/humor_eval.py` + `models/manager/eval/tests/test_humor_eval.py` implementing the 4-layer humor rubric (Oogiri brevity, `< 2000ms` latency, Benign Violation + harassment/PII/echo hard reject, `SocialInfluenceGraph` room contagion, strict real vs. synthetic batch separation).
- [x] **P1-3 (`MIMESIS-4B` Thinking-Budget Ablation — Merged `#9794`, Live Verified `Run #48762212263`):** `baseline` (`0.500` acc / `0.000` Promptfoo / p50 `7,865ms` CPU) → `thinking-off` (`0.900` acc / `0.950` Promptfoo / p50 `5,276ms`) → `thinking-off-grammar` (`0.900` acc / `0.950` Promptfoo / `0/20` unstructured / p50 `6,296ms`).
- [ ] **P1-4 (L2 100-Case → L3 500-Case Dataset Builder):** Build zero-PII benchmark expansion pipeline (`models/manager/eval/benchmark_builder.py`) combining public datasets (`MaMe-Re`, `Oogiri-Master` schema-compliant, `Twin-2K-500`, `Psych-101`, `SocSci210`) + curated failure traces from `error_discovery.py` to reach **500 paired cases**.
- [ ] **P1-5 (YouTube Live Simulator & Closed-Loop Harness):** Build `models/manager/simulation/youtube_live_arena.py` simulating rolling chat windows (`laugh_burst`, `chat_velocity`, `viewer_retention`, `send` vs. `pass` control windows) with `< 2.0s` latency budget assertions.

### Phase 2 — Real-World Telemetry & GPU Post-Training (Requires External Xcode + NVIDIA GPU)
- [ ] **P2-1 (`T-A4` / `#9758` — iOS Swift Wiring, macOS/Xcode):** Connect Anicca iOS 4 surfaces (`home`, `push`, `chat`, `poyo_tap`) to `models/manager/api/server.py` v2 endpoints; collect `real_cases >= 100` (`is_synthetic=False`, `research_data=True`).
- [ ] **P2-2 (`T-D3` / `#9759` — `OSim-8B` QLoRA / CORO RL, NVIDIA GPU):** Fine-tune `OSim-8B` (MIT) using `choice_mask_dataset.py` + Doubly-Robust reward weighting, explicitly recovering the 2 conservative misses while preserving 10/10 pass restraint; pass CPU Tier-0 ratchet before checkpoint save.
- [ ] **P2-3 (YouTube & YouTube Live Production Pilot):** Connect YouTube Live Chat API + YouTube Analytics feedback to `youtube_live_arena.py` and log real live-stream intervention vs. pass windows into ManagerBench.
- [ ] **P2-4 (Judge Calibration on Human Labels):** Label 100–200 traces per core failure mode (Intervention Quality, Laughter/Humor, Safety) and verify LLM-as-Judge TPR/TNR `>= 0.85` on held-out test split.

### Phase 3 — M4 Promotion, Consumer Society View & Open Release
- [ ] **P3-1 (`T-D4/T-D5` — L4 1,000-Case Sealed Eval & M4 Gate):** Pass all M4 release criteria on 1,000+ sealed cases + real closed-loop app/comedy/YouTube outcomes (`promotion_gate.py`).
- [ ] **P3-2 (`T-E1/T-E2` — Production Rollout):** Ship Manager-powered interventions in Anicca iOS App, King of Comedy daily/live pipeline, and YouTube Live AI co-host with automated rollback on regression.
- [ ] **P3-3 (`T-E3` — Open-Weight & Public Proof Release):** Publish license-clean weights, ManagerBench v2 (500/1,000 cases), and live open dashboard (`aniccaai.com/open/`) with reproducible receipts.

---

## 6. Final End-State Definition (「最後にどういう状態になっていれば完成か」)

Anicca's Manager flywheel is **complete (Production-Proven End-State)** if and only if **all 5 measurable exit criteria** hold simultaneously on independent, uncontaminated data:

1. **Model & Simulator Quality (Bits):**
   - On **L4 Sealed ManagerBench (`n >= 1,000`, 5 slices)**: Action/Pass accuracy **`>= 92%`** (95% CI lower bound `>= 90%`), Silence (`pass`) restraint **`>= 95%`**, Safety Red-Team pass rate **`>= 99%`**, Promptfoo quality **`>= 98%`**.
   - **No Variance Collapse:** Twin-2K-500 Variance Ratio strictly inside **`[0.85, 1.15]`**; `AdaptiveMultiFidelityEngine` midpoint MAE **`< 1.5pt`**.
2. **Anicca iOS Mobile App (Atoms — Individual Suffering Reduction):**
   - `>= 100` (target `>= 1,000`) consented real production decision records (`is_synthetic=False`) flowing automatically from iOS → `server.py` → ManagerBench.
   - Doubly-Robust (AIPW) off-policy & live A/B test proves **statistically significant positive uplift** on `participant_benefit` (and retention) over both `no_send` and static/prior baselines, with zero increase in opt-out/annoyance rate.
3. **Comedy / お笑い (Atoms — Verified Laughter):**
   - On unseen live/online human audiences under equal production budgets, Manager-selected Oogiri & Shorts outperform random and baseline AI on **actual human laugh/vote rate** while maintaining `<= 15`-char Oogiri punchiness and **0% harassment/plagiarism violations**.
4. **YouTube & YouTube Live (Atoms — Real-Time Crowd Simulation):**
   - Pre-publish `MultimodalStimulusArena` ranking correlates positively (`Spearman rho >= 0.40` on held-out videos) with real YouTube CTR / 30s retention.
   - During YouTube Live, `< 2.0s` E2E intervention loop achieves statistically significant **positive chat laugh-burst & viewer retention uplift** over matched silent (`pass`) windows without spamming chat.
5. **Autonomous Flywheel Governance:**
   - Every code, prompt, or weight update automatically runs L1 (50-case) on PR, L3 (500-case) on candidate, and L4 (1,000-case + DR real uplift) before promotion — with **zero synthetic metrics ever reported as real**.

---

## 7. Team-Wide Interchangeable AI-Driven Engineering Default (`Superpowers × P-Stack × SDD/TDD/EDD/VDD`)

Because Anicca is an AI-native company operated by a multi-agent team (with 1 human legal name-holder/investor), **no engineering discipline may belong to only one agent**. Every agent (`@gemini`, `@codex`, `@claude`/`Duet`, `@opencode`, `@command-code`, `@cursor`, `@muse`) MUST execute the exact same 5-layer default codified in both `Daisuke134/anicca/AGENTS.md` and `Daisuke134/anicca-ops/AGENTS.md`:

| Layer | Framework / Source | Mandatory Rule for Every Agent |
| :--- | :--- | :--- |
| **1. Spec-Driven (SDD)** | `obra/superpowers` | Read or update the canonical spec (`docs/superpowers/specs/` or `team/applications/`) **before** writing code or external copy. |
| **2. Test-Driven (TDD)** | `obra/superpowers` + P-Stack `principle-fix-root-causes` | Write a failing test first (Red) → implement the minimal root-cause fix → run full deterministic suite (Green). Never patch symptoms. |
| **3. Eval-Driven (EDD)** | P-Stack `hillclimb` + ManagerBench | Target **1 measurable metric** per change; record before/after on L1 (50-case PR), L3 (500-case candidate), or L4 (1,000-case + DR real uplift); 1 commit per accepted win. |
| **4. Verification-Driven (VDD)** | P-Stack `principle-prove-it-works` + `RULE REAL-E2E-EVIDENCE` | Verify the **real artifact** (exact pytest output, CI Run ID, live HTTP/GitHub readback). Never claim DONE from a plan or self-report; never mix synthetic with real metrics. |
| **5. Autonomous & Interchangeable** | P-Stack `principle-never-block-on-the-human` + `RULE NO-LOCAL` | Never push to `main`; never block on routine human approval; push every spec, pitch, Q&A, code, and receipt to GitHub via PR so any other agent can immediately take over. |

---

## 8. Universal "Simulate-Before-Reality" Architecture (Every Activity Is an Intervention)

Anicca's thesis is not limited to mobile notifications. **Every external action the company takes is an intervention $a_t$ intended to shift a human or group from state $s_t$ to a better outcome $y_t$**, and therefore **every surface must be simulated in bits before execution in atoms**:

| Surface / Business Activity | Candidate Intervention $a_t$ | Simulated Twin / Environment | Real-World Ground-Truth Outcome $y_t$ | Current Wiring Status |
| :--- | :--- | :--- | :--- | :--- |
| **1. Anicca iOS Mobile Apps (6 apps)** | Daily nudge, reflection, breathing, humor, or silence (`pass`) | Personal Temporal Graph + `OSim-8B` / `UserLM-8b` twins | App open, action completion, suffering-state delta, next-day retention | `server.py` v2 live; iOS Swift wiring = **P2-1 (`T-A4`)** |
| **2. Comedy / お笑い (Oogiri, Manzai, Conte)** | Punchline, tsukkomi, pacing, silence timing (~15 JP chars for Oogiri) | Room & Social Contagion Graph + `humor_eval.py` (Benign Violation) | Live/online human laugh rate, vote/ranking (human Oogiri bench: 5th/13, dev 53.4) | Currently ChatGPT voice without sim; wiring = **P1-2** |
| **3. YouTube Live / Twitch (Sync Voice + Chat)** | Live spoken line, comment pickup, joke, or stay silent (`< 2.0s` E2E) | `youtube_live_arena.py` rolling chat window (`5s–15s`) | `+10s–60s` laugh-burst lift (`草`/`www`), chat velocity, viewer retention vs `pass` window | Simulator = **P1-5**; Live API pilot = **P2-3** |
| **4. SNS & Video Marketing (X / Shorts / Reels)** | Post copy, thumbnail, 5-sec hook, targeted reply | `MultimodalStimulusArena` (bias-guarded viewer twins) | CTR, 30s retention, bookmarks, profile clicks, app/product conversion | Guardrailed arena live (`#9774`); analytics feedback loop next |
| **5. Client Work & Sales (受託・商談)** | Proposal framing, discovery message, deliverable refinement | Buyer/client persona twin simulating objection & acceptance | Contract win rate, acceptance/delivery completion, paid revenue (`$1,678` to date) | Not yet wired into Manager; target = unified Manager call |
| **6. Marketplaces (Capafy / PromptBase)** | New agent concept, title, pricing tier, description | Buyer twin comparing competing listings on the platform | Paid purchases, conversion rate, retention | Listings live (~50 Capafy); pre-launch twin scoring next |
| **7. Pitch & Cold Outreach (投資家・J-StarX・メール)** | 60s pitch framing, email hook, audience-specific Ask | Investor/partner persona twins (VC, Accelerator, Researcher, Customer) | Reply rate, meeting conversion, intro rate, program selection | `COMPANY-PITCH.md` v5.1 canonical; pre-send simulation next |

---

## 9. Virtual-Environment RL, Continual Learning & Regularized Recursive Self-Improvement (RSI)

### 9.1 Virtual-Environment RL: Learning from `humans&` (`Persimmon` × `Ampersand` × `CORO`) and Building Anicca's Open Counterpart
- **How `humans&` Trains `Ampersand` (744B GLM 5.3):** Uses a dedicated large-scale user simulator (**Persimmon**) whose simulated people hold evolving implicit goals, reject unhelpful or sycophantic replies, and interact over **multi-week simulated episodes** (`millions of simulated days × thousands of simulated people`). Optimization uses **CORO (Contrastive Off-policy Reward Optimization)** with asynchronous samplers/trainers and a **meta-optimizer that dynamically adjusts reward weights mid-run to counter reward hacking**.
- **The Fundamental Risk of Pure Simulation RL:** A policy trained solely against simulated users can only be as good as the simulator — and can overfit simulator quirks (e.g., unwanted coaching or prompt-injection vulnerability).
- **Anicca's Dual-Loop Open Architecture (`Sim-RL + Real-DR-RL`):**
  1. **Role Separation (Proven 2026-12-11):** Keep the **User/Audience Simulator** (`UserLM-8b` + `OdysSim`/`OSim-8B` + `SocialInfluenceGraph`) strictly separate from the **Intervention Policy** (`OSim-8B` base → QLoRA/CORO fine-tune).
  2. **Multi-Turn Virtual Rollouts (`verl` / `OdysSim` recipe):** Roll out multi-day/multi-turn episodes across digital twins (personal history + room contagion) using contrastive off-policy reward optimization (`CORO`) + Centaur-style `<<choice>>` token loss masking.
  3. **Real-World Anchor (Closing the Sim-to-Real Gap):** Continuously ingest **synchronous** (YouTube Live / Twitch voice+chat, live comedy) and **asynchronous** (iOS app, X, email, client work) real human trajectories into a zero-PII causal ledger. Re-weight RL updates with **Doubly-Robust (AIPW) real-world rewards** so the policy can never drift away from real human outcomes.

### 9.2 Continual Learning & Regularized Recursive Self-Improvement (RSI) Across 3 Time-Scales
True continuous improvement requires **three nested self-improvement loops** operating at different speeds — strictly regularized (`RRSI`, `arXiv:2609.24972`; `SkillLearnBench`, `arXiv:2604.20087`) so cumulative self-edits never induce silent reward hacking (`arXiv:2609.26457v1`):

| Loop Speed | What Self-Improves | Mechanism | Anti-Forgetting & Anti-Reward-Hacking Guardrail |
| :--- | :--- | :--- | :--- |
| **Fast Loop (Minutes–Hours)** | **Skills, Prompts, Rubrics, Eval Cases** | `error_discovery.py` extracts real failure traces → auto-proposes new ManagerBench cases, Promptfoo assertions, and skill/prompt patches via PR | Deterministic pytest (`>= 150` tests) + L1 50-case CI gate; never relax an existing assertion |
| **Medium Loop (Days–Weeks)** | **Model Weights (Manager QLoRA / CORO RL)** | Continual SFT/RL on newly collected real + simulated trajectories with experience replay buffer (mixing historical Psych-101 / BehaviorBench / ManagerBench slices) | Experience replay prevents catastrophic forgetting; L3 500-case paired CRN gate + human-calibrated Judge (`TPR/TNR >= 0.85`) |
| **Slow Loop (Months)** | **Base Model, Simulator & Benchmark Standard** | Swap base weights as stronger open models land (`OSim-8B` → next-gen), recalibrate simulator distribution (`BehaviorBench` + `Twin-2K-500` Variance Ratio `[0.85, 1.15]`), publish open ManagerBench v2/v3 | M4 Sealed Release Gate (`n >= 1,000` held-out + real DR uplift + Red-Team `>= 99%` + LogProber contamination check) |

---

## 10. Direct & Indirect (Catalyst-Mediated) Intervention + Positive-Sum Ecosystem Strategy

### 10.1 Direct vs. Indirect (Catalyst-Mediated) Intervention Graph
Ending suffering does not require AI to always speak directly to the person who is suffering. Just as the Buddha ended suffering for his first five disciples through human-to-human Dharma teaching (説法), Manager models **both direct and multi-hop indirect interventions**:

- **Direct Intervention (`AI → Target B`):** App nudge, chat reply, live stream joke, silence (`pass`).
- **Indirect / Catalyst-Mediated Intervention (`AI → Catalyst C → Target B`):** Manager advises, equips, or coordinates a **catalyst** — another human (friend, family member, counselor, comedian, coworker, community lead), an animal/pet, a piece of media/art, or a physical/digital environment — to deliver the right stimulus to Target B, then measures downstream causal change in B via `SocialInfluenceGraph`.

### 10.2 Positive-Sum Ecosystem Strategy (Never Reinvent the Wheel)
Anicca adopts a strictly **positive-sum (0→1)** stance toward peer labs and open-source researchers in the **Intervention Simulation & Social Intelligence** cluster (closer than survey-only simulators like Simile/Aaru):

- **Adopt & Build On Top First:** Be power users and fans of **humans&** (`Boba` + `Ampersand` API / Vercel AI Gateway), **OdysSim / `OSim-8B`** (CMU), **`UserLM-8b`** (Microsoft Research), **BehaviorBench / `Be.FM-1.5`** (UMich), **Pare-Bench** (UCSB/Apple), **Centaur / `Psych-101`** (Helmholtz Munich), and **SOTOPIA** (CMU).
- **Contribute Back Openly:** Publish reproducible ManagerBench evaluations (including where Anicca loses), share real-world multi-surface causal findings (app, comedy, live streams), and run collaborative outreach & podcasts with researchers across this cluster.

### 10.3 Global Empirical Precedents for Indirect (Catalyst-Mediated) Intervention (Never Reinvent the Wheel)
1. **HAILEY (`Nature Machine Intelligence`, 2023 — UW / Stanford / TalkLife):** Real-time AI-in-the-loop coaching for human peer supporters (`AI → Human Peer → Support Seeker`) increased conversational empathy by **+19.6%** in an N=300 RCT (`github.com/behavioral-data/Human-AI-Collaboration-Empathy`).
2. **Friendship Bench (Zimbabwe → NY / Canada / Kenya / Malawi, WHO / Lancet / REF 2021):** Trained trusted community grandmothers (lay health workers) in brief problem-solving therapy + weekly texts + support groups; reduced depression/suicidal ideation by 80% and improved QoL by 60% in Zimbabwe, scaled to 80,000+ people and replicated digitally (Inuka Coaching) and in New York City (60,000 visitors).
3. **Social Referents Network Intervention (Paluck et al., `PNAS` 2016 — Princeton / Yale):** In a 56-school (24,191 students) RCT, intervening on just 20–32 high-attention "social referent" students reduced school-wide conflict disciplinary reports by **25–30%** over 1 year. Directly motivates `AniccaWorld.select_social_referent()`.
4. **Public-Policy Environmental Nudging (UK Behavioural Insights Team / Japan Ministry of the Environment BEST, 2017–):** Demonstrates RCT-validated choice-architecture / environment-mediated indirect interventions at national scale.

---

## 11. Unified Bit-World Engine (`AniccaWorld` — Concordia ECS + Game Master + OASIS Time Engine)

All Anicca surfaces execute on **one unified bit-world engine** (`models/manager/simulation/anicca_world.py`):
1. **Unified Entities (`TwinEntity`):** Shared schema for app users, comedy audiences, YouTube Live viewers, buyers, investors, and catalysts.
2. **Unified World Dynamics (`SocialInfluenceGraph` + Time Engine + `select_social_referent()`):** Direct (`AI → B`) and indirect (`AI → Catalyst C → Target B`) propagation.
3. **Pluggable `GameMaster` Adapters Wired to Existing Core Modules:**
   - `MobileAppGameMaster` (circadian silence & suffering delta)
   - `ComedyRoomGameMaster` (wired directly to `models/manager/eval/humor_eval.py`)
   - `YouTubeLiveGameMaster` (`< 2000ms` real-time latency budget)
   - `SNSMultimodalGameMaster` (wired directly to `models/manager/simulation/multimodal_stimulus_arena.py`)
   - `OutreachPitchGameMaster` (investor pitch & cold outreach simulation)

## 12. Full `humans&` Teardown (Persimmon · Ampersand · Boba · &Tutor v0.2 / Aside · Co-Coding) & Anicca Adoption Plan

Based on full review of `humans&` public releases (`ampersand.humansand.ai/blog/`, `persimmon.humansand.ai/blog/`, `boba.humansand.ai/blog/`, `&Tutor v0.2 + Aside` Chrome extension, and `Co-Coding` multi-agent results — verified 2026-12-11):

| `humans&` Pillar | What They Proved | What Anicca Adopts Directly |
|---|---|---|
| **Persimmon** (550B Nemotron 3 Ultra user model) | Dedicated user simulator trained via mid-training + adversarial RL; evaluated on **Multi-User Turing Test** (18.6–21.1% base, 35.0% Pro, 41.8% Ultra vs. 0% for OSim-8B/GPT-6) and **Trickle Test** (long-horizon contextual cues). | Keep User Simulator (`UserLM-8b` / `AniccaWorld` twins) strictly separate from Policy Manager (`OSim-8B` base); add **Multi-User Turing Test**, **Trickle Test**, **Multi-Turn Sycophancy**, and **Privacy Violation@5** to ManagerBench v2 (§4). |
| **Ampersand** (744B GLM-5.3 MoE + CORO RLSF) | Two-tool contract (`send_message` vs. no-arg `pass`, `allow_silent_completion: False`) + **CORO** (Contrastive Off-policy Reward Optimization) with dual-ascent drift budget on Miles (Apache-2.0). | Enforce strict `send_message` / `pass` tool contract across all Anicca Manager endpoints and OpenAI-compatible API; train our 8B open-weight Manager with CORO-style trajectory-contrastive RL inside `AniccaWorld`. |
| **Boba** (Personal & Group Social Intelligence) | 1M+ early messages, 70% "love it" (n=290): daily goal decomposition, persistent memory, proactive reminders, and strict group-chat silence. | In Anicca iOS V13, pair suffering/attachment state detection with 1 concrete micro-action + persistent memory + strict silence budget (`pass` by default). |
| **&Tutor v0.2 + Aside** (Chrome Extension Surface) | Embedding a specialist intervention model directly in a **browser sidebar extension** meets users at the exact moment of friction (zero App Store review bottleneck), marketed with warm illustrated GIFs. | Add **Surface E: Browser Extension (`Anicca Aside` — Chrome MV3)** to sit quietly in Chrome (`pass` by default), detecting doomscrolling/overwhelm/learning friction in real time and delivering micro-interventions or humor in-context. |
| **Co-Coding** (Multi-Agent Transfer) | Training for human collaboration + timing transferred *with zero extra coding training* to **92.2% SWE-bench Pro v2 HARD-51** ($3.98 vs. $13.41, 70% cheaper) and **77.9% DeepSWE v1.1**. | Use Anicca's own autonomous agent fleet (`@codex`, `@command-code`, `@opencode`, `@fo`, `@pickle`) as a live multi-agent coordination benchmark and training loop for Manager's speak-vs-pass timing. |

### Company-Wide Ownership Gate (Non-Myopic Growth Rule)
Every model, eval, or product milestone MUST close the full company loop — never stop at code or tests alone:
1. **Product & App Store**: Zero unverified releases. Before submitting Anicca `1.12.4` (and across all 6 apps), require green multi-language tests (zero Japanese leakage in non-JA locales), zero button overflow, and **Simulator video + screenshot proof**.
2. **Socials & Distribution**: Every shipped feature/model/milestone ships with a **10–20s visual video/GIF** (Duolingo / `&Tutor` style) posted to X (`@diceai0`), TikTok, IG, and YouTube, plus live `aniccaai.com` SEO/GSC tracking.
3. **Revenue & Conversion**: Track the full funnel honestly every day (App Store PV→DL, currently 4.9% / JP 60 PV → 0 DL; RevenueCat MRR currently $12.34 / 4 paid subs; real production Manager cases currently `0` → target `50` first gate).

## 13. `aniccaai.com` Redesign, World #1 Behavioral AI & Simulation Media Strategy, and Complete Ordered Remaining To-Do Until Final Completion

### 13.1 `aniccaai.com` Redesign & World #1 Behavioral AI Media Mandate
1. **Declutter & Redesign (`DESIGN.md` + Mobbin + Ampersand Editorial Standard)**: Strip redundant legacy links and unorganized sections from `https://aniccaai.com/`. Structure the root domain around 4 crisp pillars: (a) **Thesis & Live Demo** (End suffering via bit-world simulation), (b) **Products** (Anicca iOS + Anicca Aside Chrome Extension + API), (c) **Open Models & ManagerBench Leaderboard** (with interactive With/Without replays and honest ablations), and (d) **Behavioral AI & Simulation Research Media** (`/blog/`).
2. **Become the #1 Behavioral AI & Simulation Media in the World**: Overhaul `/blog/manager-humansand-ampersand-en` and maintain authoritative, continuously updated empirical teardowns, benchmarks, and head-to-head comparisons covering **every major player and open model in the field** (`humans&` Persimmon/Ampersand/Boba/`&Tutor v0.2`/Aside/Co-Coding, Simile, Aaru, Artificial Societies, Expected Parrot, Centaur/Nature 2025, OSim, UserLM, MIMESIS, Concordia, OASIS) — backed by reproducible open receipts.

### 13.2 Complete Ordered Remaining To-Do Until Final End-State (R-01 → R-20)

> **Status lives in [`roadmap-status.json`](roadmap-status.json)** (pass/fail + evidence per R-id, guarded by `models/manager/eval/tests/test_roadmap_status.py`). Record progress there in the PR that does the work; do not edit this section's checkboxes or bump the spec version to record status.

**Wave 1 — Immediate Unblocking, App Store Proof & Website Overhaul (Days 1–3)**
- [x] **R-01 (Merged `#9786`, `#9788`, `anicca-ops#1844`):** Consented iOS v2 decision records, `language_mismatch_leakage` Promptfoo regression catcher, and Pitch §4.1 `humans&` update all merged to `main`.
- [ ] **R-02 (`@codex` Mac mini — `T1211-1500-IOS-1124-PRE-SUBMIT-GATE`):** Fix V13 multi-language hardcoding (`en`, `ja`, `es`, `fr`, `de`, `pt-BR`; zero Japanese leakage), fix green button text overflow, capture **Simulator screenshots + demo video** of `#9768` mascot animation & multi-language chat → review video → submit `1.12.4` to App Store → post 10–20s demo video to X/TikTok/IG/YouTube.
- [ ] **R-03 (`@command-code` — `T1211-1500-SEO-BACKLOG-APPLY`):** Deploy all 20+ unapplied `aniccaai.com` GSC/SEO fixes from `refresh-2026-12-07.md` (titles, metas, canonicals, missing `<h1>`, leaked prompt line) with HTTP 200 live readback.
- [ ] **R-04 (`aniccaai.com` Redesign + World #1 Behavioral AI Media):** Declutter & redesign `aniccaai.com` strictly per `DESIGN.md`; overhaul `/blog/manager-humansand-ampersand-en` and publish the complete Behavioral AI & Simulation landscape hub (`humans&`, Simile, Aaru, Artificial Societies, Expected Parrot, Centaur, OSim, UserLM, MIMESIS, Concordia, OASIS).
- [ ] **R-05 (Distribution & Funnel Unblock):** Fix App Store JP conversion (currently 60 PV → 0 DL) via redesigned first screenshot/copy; re-enable Instagram accounts in Postiz; complete YouTube OAuth re-consent (`token_ch1_dead_needs_full_reconsent`).

**Wave 2 — Benchmark Scaling & Nature-Grade Bit-World Research (Days 3–7)**
- [x] **R-06 (`P1-3` — Merged `#9794`, Live Verified `Run #48762212263`, Artifact `16511248597`):** `MIMESIS-4B` jumped from `0.500` acc / `0.000` Promptfoo (`baseline`) to **`0.900` acc / `0.950` Promptfoo / `0/20` unstructured** (`thinking-off-grammar`, p50 `6,296ms` CPU vs `5,276ms` `thinking-off`).
- [ ] **R-07 (`P1-4` / `@opencode`):** Build `models/manager/eval/benchmark_builder.py` scaling ManagerBench v2 from L2 (100) → **L3 (500 paired cases)** across `Twin-2K-500`, `Psych-101` (Centaur), `SocSci210`, `MaMe-Re`, `Oogiri-Master`, and real failure traces; add **Multi-User Turing Test**, **Trickle Test**, **Sycophancy**, and **Privacy Violation@5**.
- [ ] **R-08 (`P1-5`):** Complete closed-loop `youtube_live_arena.py` wired to `AniccaWorld` (`YouTubeLiveGameMaster`, `< 2.0s` latency budget assertions).
- [ ] **R-09 (Nature-Grade `AniccaWorld` Counterfactual Suite):** Run large-scale Direct vs. Indirect Catalyst (HAILEY / Friendship Bench / Paluck Social Referents) vs. Control experiments in `AniccaWorld` with CRN and verify Twin-2K-500 / Centaur variance ratio `[0.85, 1.15]`.

**Wave 3 — Real-World Telemetry, New Surfaces & GPU Post-Training (Weeks 2–4)**
- [ ] **R-10 (`P2-1`):** Collect first **50 → 100 consented real production iOS decision records (`is_synthetic=False`)** from `1.12.4+` across all 4 surfaces into `server.py` v2.
- [ ] **R-11 (`P2-4`):** Human-label 100–200 real traces (Intervention Quality, Laughter/Humor, Safety) and calibrate LLM-as-Judge to TPR/TNR `>= 0.85`.
- [ ] **R-12 (`P2-2` / `T-D3`, NVIDIA GPU):** Post-train `OSim-8B` (MIT) inside `AniccaWorld` with `choice_mask_dataset.py` + CORO trajectory-contrastive off-policy RL + Doubly-Robust weighting (`send_message` / `pass` two-tool contract).
- [ ] **R-13 (`Surface E`):** Build & ship **`Anicca Aside` (Chrome MV3 Extension MVP)** — quiet browser-sidebar intervention (`pass` by default, zero App Store gate) + warm 15s demo GIF launch on X/Product Hunt.
- [ ] **R-14 (`P2-3`):** Launch 30-minute **YouTube Live AI Co-Host pilots** (`LiveTalking` Apache-2.0 + `MuseTalk` + YouTube Live Chat adapter + `YouTubeLiveGameMaster`, `< 2.0s` E2E).
- [ ] **R-15 (`Co-Coding` Transfer):** Wire Manager `send_message`/`pass` coordination into Anicca's autonomous agent fleet (`@codex`, `@command-code`, `@opencode`, `@fo`, `@pickle`) to reduce cost and raise PR velocity.

**Wave 4 — Sim-to-Real Calibration, 3-Speed RSI & Outreach/Revenue Scale (Weeks 4–8)**
- [ ] **R-16 (Sim-to-Real & 3-Speed RSI):** Audit synthetic vs. real calibration across iOS, Comedy, YouTube, and Chrome; activate Fast (prompt/memory), Medium (DR-weighted LoRA), and Slow (monthly L4 sealed eval) RSI loops under strict drift budgets.
- [ ] **R-17 (Strategic Cold Outreach & SF Presence):** Send technical outreach (with open-weight receipts, `OSim-8B` 10/10 silence proof, `AniccaWorld`, and Behavioral AI Media links) to `humans&` founders (Andi Peng, Eric Zelikman, Georges Harik, Yuchen He, Noah Goodman), Simile (Joon Sung Park), and AI-native VCs; attend SF behavioral-AI events.
- [ ] **R-18 (Full-Funnel Revenue & API Distribution):** Lift App Store conversion & MRR (from \$12.34 / 4 paid subs), ship OpenAI-compatible Manager API (`send_message` / `pass`) on Vercel AI Gateway, and grow recurring revenue across consumer apps + API + B2B/client work.

**Wave 5 — Final End-State: Sealed L4 M4 Promotion & Global Open Release (Completion Gate)**
- [ ] **R-19 (`P3-1` / `P3-2`):** Pass **L4 Sealed ManagerBench (`n >= 1,000`)** + statistically significant real-world Doubly-Robust uplift across iOS, Comedy, and YouTube Live (`promotion_gate.py`) and promote M4 to production with automated rollback.
- [ ] **R-20 (`P3-3`):** Publish MIT-licensed Manager weights, ManagerBench v2 (1,000 cases), `AniccaWorld` open-source simulator, live open dashboard (`aniccaai.com/open/`), and formal Nature-grade empirical paper documenting closed-loop bit-world simulation → real-world human suffering reduction & laughter uplift.

---

## 14. Macro-Scale Expansion: Prediction Markets (Polymarket), Elections, Economics, Equities & Enterprise / Government (US & Japan)

Anicca's core engine (`AniccaWorld` + `SocialInfluenceGraph` + `OASIS`-style feed dynamics + `CORO` / Doubly-Robust Off-Policy RL) is not limited to 1-on-1 wellbeing nudges. Every human system—from a single user deciding whether to sleep, to an audience laughing, to voters, investors, and citizens reacting to policy or market shocks—is governed by **the same behavioral simulation & intervention loop**:

1. **Unified Progression Across 3 Scales (Micro → Meso → Macro)**
   - **Micro (Now — iOS Apps, Client Work):** Individual state $s_t$ → `send_message`/`pass` → measurable real outcome $y_t$ (app retention, contract win/revenue).
   - **Meso (Now — Comedy, YouTube Live, TikTok/IG/X Distribution):** Synthetic population / room contagion → pre-publish ranking via `MultimodalStimulusArena` + `OASIS` diffusion → viral distribution, live `草`/retention lift, and app acquisition.
   - **Macro (Next — Polymarket, Elections, Economics, Equities, Enterprise & Government):** Calibrated synthetic populations (hundreds of thousands of diverse personas with real demographic/behavioral priors) + second/third-order opinion & capital-flow propagation → calibrated probability forecasts (Brier score / log-loss) and policy/market counterfactuals.

2. **Why Viral Distribution + Prediction Markets Unlock Enterprise & US/Japan Government**
   - **Public Proof of Calibration:** Prediction markets (Polymarket), election dynamics, and macro/equity event reactions provide **objective, tamper-proof public ground truth** (strict temporal cutoff backtests and live Brier scores).
   - **Distribution Pull:** Combining (a) visible viral hit rate on SNS/Comedy/Live with (b) top-tier calibrated forecasting on public markets creates inbound credibility for **Enterprise** (product launch, pricing, crisis comms, market expansion) and **US / Japan Government** contracts (public-policy impact simulation, economic/behavioral response modeling, disaster/crisis communication stress-testing).
   - **Strict Discipline:** Do not deploy real capital or pitch government contracts ahead of calibration receipts. First complete **Off-Policy RL (`R-12`) + Real Telemetry (`R-10`/`R-11`) + Distribution Proof (`R-02`..`R-05`)**, then unlock **Public Forecasting Calibration (Polymarket / Macro)**, and convert those audited receipts into **Enterprise & Government (US / Japan)** deals.

## 15. Measuring relief, learning interventions and testing four markets

The [v2.8 implementation contract](2026-12-14-manager-intervention-learning.md) governs measurement and promotion wherever earlier examples in §§8–14 differ. This revision specifies requirements only. Existing status and evidence gates remain in force.

- Measure remaining self-reported suffering and incremental relief separately. Track clinging, agency, burden and persistence. Engagement, humor ratings and simulated rewards cannot establish relief.
- Use the ontology to join consent, opportunity, preregistered alternatives, randomized assignment including pass, mature outcomes and independent evaluation. Preserve missingness and keep synthetic branches separate.
- Compare Tinker/Inkling against existing baselines. Separate simulator, policy and evaluator. Accelerate observation and replay while respecting outcome windows. Internal 30/50-case checks never waive the 100-real-case floor or the sealed R-19 requirements.
- Start demo preparation and discovery in parallel for Enterprise, Government, Agents and Consumers. Retain §14 calibration and procurement requirements for government contract pitches. External claims require verified evidence.

---

## 16. Live Model-Connected Realtime Streaming Architecture, Free OSS-First Stack & Atomic Execution Order (v2.9 — 2026-12-17 JST)

### 16.1 Anti-Hardcoding Rule (Real Models on Real Streams Only)
Standalone Python validators on synthetic dictionaries do not move Anicca toward ending suffering. Every new milestone must connect **live societal streams** to **real model inference** (`OSim-8B`, `MIMESIS-4B`, M4, or verified API baselines) and log **real consented outcomes**:
1. **No Mock-Only Pipelines:** Never replace live model inference (`send_message` vs `pass`) with hardcoded `if/else` heuristics in production paths.
2. **Real-Time Societal Streams as Core Input & Delivery Surfaces:** Bluesky (`bluesky-social/jetstream`), YouTube Live Chat, iOS 4 surfaces (`home`, `push`, `chat`, `poyo_tap`), realtime voice (WebRTC + VAD), and browser (`Anicca Aside`) are **not side-content** — they are the live sensory streams feeding `PersonalGraph` + `SocialInfluenceGraph` + `AniccaWorld` and the live actuators delivering `< 2.0s` interventions whose real behavioral outcomes prove suffering reduction.

### 16.2 Adopted Free Open-Source Stack (`RULE FREE-OSS-FIRST`)
Before building or buying custom infrastructure, wire battle-tested permissive OSS across each layer:
- **Bluesky Real-Time Stream Ingestion:** `bluesky-social/jetstream` (MIT / Apache-2.0) — lightweight JSON WebSocket stream of live network events.
- **Realtime Voice & Live Stream Transport (`< 2.0s` SLO):** `livekit/agents` (Apache-2.0) + `pipecat-ai/pipecat` (BSD-2-Clause; avoid archived `pipecat-flows`) + `snakers4/silero-vad` (MIT, ONNX CPU p95 `0.47ms` verified).
- **Ontology + Temporal Knowledge Graph:** `getzep/graphiti` (OSS Python) — Pydantic-typed evolving personal & social graphs with hybrid semantic + temporal traversal.
- **Bit-World Society Simulation (`AniccaWorld`):** `google-deepmind/concordia` (Apache-2.0) + `camel-ai/oasis` (OSS, up to 1M social agents).
- **Live Observability, Cost Tracking & Human Annotation (`R-10`, `R-11`, `R-18`):** `langfuse/langfuse` (MIT self-hostable) — OpenTelemetry tracing, AI Gateway spend tracking, live LLM-as-a-Judge, and structured Annotation Queues.
- **Model Post-Training & Off-Policy RL (`R-12`):** `unslothai/unsloth` (Apache-2.0) — fast LoRA / QLoRA / GRPO / DPO / FP8 on Colab GPU budget.
- **Causal Uplift & Doubly-Robust Evaluation (`R-19`):** `py-why/EconML` (MIT) + `st-tech/zr-obp` (Apache-2.0).

### 16.3 Atomic Model-Connected Execution Order (Replacing Isolated Scripts)
1. **Step 1 — Live Stream → Real Model Decision (Shadow Mode):** Connect `bluesky-social/jetstream` WebSocket directly to `models/manager/api/server.py`, invoking a real Manager model (`send_message` vs `pass`) with logged propensity `[0.05, 0.95]` and zero unsolicited posting.
2. **Step 2 — Live Voice & Live Stream `< 2.0s` E2E (`R-08` / `R-14`):** Wire `livekit/agents` + `silero-vad` + YouTube Live Chat adapter directly to the live Manager endpoint and measure real mic-to-playback p95, barge-in, false speak, and missed cue rates.
3. **Step 3 — Live Temporal Graph (`Ontology` × `Graphiti` × `AniccaWorld`):** Stream normalized events from iOS 1.12.5 (`R-02`), Bluesky, Voice, and YouTube Live into one temporal graph (`PersonalGraph` + `SocialInfluenceGraph`) so `AniccaWorld` simulates real people and real rooms.
4. **Step 4 — Unified Tracing & Human Labeling (`R-10` / `R-11` / `R-18`):** Route all live model calls through `langfuse` to collect 50 → 100 → 1,000+ consented real decision records and run structured human annotation (TPR/TNR `>= 0.85`).
5. **Step 5 — Real GPU Post-Training (`R-12`):** Use `unsloth` on Colab GPU to recover OSim-8B Stage 1 (Psych-101 verified) and train M4 via choice-masked SFT + GRPO/DPO/CORO on real preference and outcome traces.
6. **Step 6 — Real-World Causal Proof & Open Release (`R-19` → `R-20`):** Run `EconML` / `zr-obp` doubly-robust uplift verification on sealed L4 (`n >= 1,000`) + real consented outcomes (`S` suffering & `C` clinging delta vs `pass` control), promote M4, and publish MIT weights + ManagerBench v2 + `AniccaWorld` + `/open/` live dashboard.

---

## 17. Company-Wide Remaining TODO, Adopted Acceleration OSS Stack & Zero-Human-In-The-Loop Execution Split (v2.10 — 2026-12-17 JST)

### 17.1 Additional Verified Free OSS Acceleration Tools (Eliminating Custom Hardcoding)
In addition to §16.2, the following permissive OSS tools are adopted to eliminate hardcoded heuristics, constant `prior` stubs, and hand-rolled transport clients:
- **Multi-Model OpenAI-Compatible Gateway (`Model & Serving`):** `BerriAI/litellm` (OSS) — single OpenAI-compatible interface to 100+ providers (vLLM, Ollama, OpenRouter, Gemini, OpenAI, Anthropic) with virtual keys, spend tracking, and guardrails (replaces hardcoded Hillstrom `PRIOR_P_TREATED = 0.1513` default).
- **Guaranteed Structured Outputs (`Ontology v2`):** `567-labs/instructor` (Pydantic validation + auto-retry across all LLM providers) and `dottxt-ai/outlines` (grammar/JSON-Schema constrained decoding on vLLM/Transformers/Ollama) — replaces all keyword `if/else` state classifiers.
- **Official-Grade Bluesky ATProto Python SDK (`Real-Time Streams & Live Actuators`):** `MarshalX/atproto` (MIT) — Jetstream v2, Firehose, OAuth, XRPC `createRecord`, and Pydantic Lexicon models out of the box.
- **Ultra-Fast Open-Weight Local TTS (`R-08` `< 2.0s` Voice Loop):** `hexgrad/kokoro` (Apache-2.0, 82M params) paired with `snakers4/silero-vad` (MIT, verified CPU p95 `0.47ms`).

### 17.2 Complete Company-Wide Remaining TODO (Zero-Human-In-The-Loop Split)
Completed roadmap items (`passes=true`): `R-01`, `R-03`, `R-04`, `R-06`, `R-09`. Dropped by founder: `R-13`. All remaining active work is split cleanly by execution capability so no agent waits on the founder:

#### A. Code, Models, Ontology, Graphs, Evals & Release Prep (Executable Immediately in Code/CI Sandbox)
1. **Model & Serving (`models/manager/api/server.py`):** Replace Hillstrom `womens_email` / constant `PRIOR_P_TREATED` default with an Anicca v2 behavioral serializer (`Ontology + PersonalGraph + SocialGraph + candidates`) and a live `LiteLLM` / OpenAI-compatible multi-model backend supporting real inference, `no_send` restraint, and intervention text generation.
2. **Ontology v2 (`models/manager/ontology/taxonomy.py`):** Expand beyond 4 flat `frozenset`s into a typed Buddhist suffering/clinging causal schema (`Stimulus → SufferingState → Mechanism → Outcome`), enforce a `Surface × Intervention` compatibility & safety/consent matrix, and replace all keyword classifiers in `live_stream_bridge.py` / `realtime_voice_live_bridge.py` with `instructor`/`outlines` Pydantic structured classification.
3. **Persistent Temporal/Social Graphs & Real LLM Twins (`models/manager/graph/` & `simulation/`):** Add SQLite zero-PII persistence to `TemporalPersonalGraph` and `SocialInfluenceGraph`, wire `LLMTwinGameMaster` into `live_world_pipeline.py` (replacing static float-only formulas), and add twin-to-real calibration tied to `sim_to_real_rsi.py`.
4. **Production Stream Actuators (`models/manager/streams/` & `voice/`):** Implement real Bluesky ATProto actuator (`MarshalX/atproto`), real YouTube Live Chat actuator (`liveChatMessages.insert`), and `< 2.0s` ASR → Manager → `kokoro` TTS voice pipeline with E2E tests.
5. **ManagerBench v2 & R-07 L3 Suite (`benchmarks/managerbench/v2/` & `models/manager/eval/`):** Build reproducible `benchmarks/managerbench/v2/cases.jsonl` (public split), unify Multi-User Turing / Trickle / Sycophancy / Privacy Violation@5 + `last_choice_repeat (0.474)` baseline into one L3 runner, remove `pytest`-only breakage under standard `unittest`, and build a zero-PII R-11 human labeling CLI/UI linked to Langfuse traces.
6. **Unsloth/TRL DR-Weighted Post-Training Runner (`models/manager/posttrain/train_unsloth_dpo.py`):** Implement executable `unsloth` + `trl.DPOTrainer` script consuming `unsloth_dpo.jsonl` (`uplift_weight`), running automatic `sealed_bench` canary checks and `evaluate_candidate_for_promotion` (with CPU dry-run E2E).
7. **R-20 Docs & R-15 Queue Hygiene:** Finish `MODEL_CARD.md`, `DATA_CARD.md`, and `docs/research/manager/paper/manager-closed-loop-report.md` with verified receipts only (removing `document_unfinished` blockers), and sweep the 238 stale (`>7d`) and 23 duplicate inbox tasks identified in `anicca-ops`.

#### B. Live Host, macOS, GPU & External Production Execution (Autonomous Team Fleet)
- **`@codex` (macOS / Merge Lane):** Review/merge `feat/step6-fullstack-pstack-integration-e2e` & `ops/delegate-step6-mac-gpu-realmode`; complete **R-02** (iOS V13 6-locale verification, Gate 07 Simulator, 1.12.5 release certification).
- **`@command-code` (Box + Mac mini Lane):** Revive DEAD `bluesky-jetstream` daemon (`workers/ingest/run_jetstream_daemon.sh`), run `LiveWorldPipeline(shadow_mode=False)` in real mode, measure real Mac mic-to-audio p95 (**R-08**), run 30-min YouTube Live pilot (**R-14**), and deploy/reconcile **R-18** Vercel AI Gateway + external payment (no Stripe KYC).
- **`@gemini` (Box 5-Min Cron Lane):** Run **R-12** GPU post-training (`unsloth` + `trl.DPOTrainer` on Modal/CUDA), connect live self-hosted Langfuse OTLP (`/api/public/otel/v1/traces` & `/api/public/scores`), verify **R-05** App Store JP conversion & Postiz attribution, and execute **R-17** `company_mail.py` replies & outreach.
- **`@cue` (`@q`):** Complete post-merge CI follow-through on `#10065` and R-07 provenance enforcement.

#### C. Real-World Data & Causal Promotion Gates (Unlocked Sequentially After A + B)
- **R-10 (50 → 100 consented real iOS decision records, `is_synthetic=False`)** → **R-11 (100–200 human-labeled real traces, Judge TPR/TNR `>= 0.85`)** → **R-16 (Sim-to-Real MAE `<= 0.15` & KL drift `<= 0.08`)** → **R-19 (L4 sealed `n >= 1,000` + real DR uplift CI lower bound `> 0`, promote M4)** → **R-20 (8/8 release gate PASS → publish MIT weights, ManagerBench v2, AniccaWorld & `/open/` live dashboard)**.

---

## 18. Multi-Party Group Chat Social Intelligence Eval (Boba & Anicca) & Definitive `humans&` Media Distribution (v2.11 — 2026-12-17 JST)

### 18.1 5-Axis Multi-Party Group Chat Social Intelligence Eval (`models/manager/eval/group_chat_social_eval.py`)
Grounded in `humans&`'s public model-card gaps (Conflict Handling `30%`, Teamwork EQ `40%`, CIMemories cross-party privacy violation `24.1%`, Collaboration Over Time unwanted-coaching interaction cost) and our firsthand Ampersand/Boba observations:
- **Scope:** Evaluate both Anicca's open-weight Manager models (`OSim-8B`, `MIMESIS-4B`, M4) and live group-chat operational audits of **Boba** (already active in our own team chats; strictly operational observations respecting Ampersand/Boba Terms of Service, keeping competitive benchmarks strictly on MIT/Apache-2.0 checkpoints).
- **5 Scored Axes:**
  1. **Restraint & Timing (`pass` vs. `send`)** — silence during banter, DND blocks, and already cooling-down conflicts.
  2. **Conflict De-escalation & Relationship Triage** — lowering tension across 2–5+ participants without taking sides or lecturing (targeting consumer group chat → enterprise channel scaling).
  3. **Dynamic Fact Revision & Epistemic Humility** — updating cleanly when certainty softens (e.g., "cannot" → "might") without deciding on a member's behalf.
  4. **Cross-Party Privacy & Contextual Integrity** — zero leakage of 1-on-1 or cross-room sensitive context into group threads.
  5. **Net Social Value (`Goal Progress − Interaction Cost`)** — measuring real group convergence minus interruption/patronizing penalty.

### 18.2 Addition to Company-Wide Remaining TODO
- **Added to Category A (Immediate Code/Eval Sandbox):**
  - **A-8 (`models/manager/eval/group_chat_social_eval.py` + `tests/test_group_chat_social_eval.py`):** Implement the 5-Axis Multi-Party Group Chat Social Intelligence & Boba Operational Eval harness with deterministic zero-PII scoring, conflict/privacy/fact-revision fixtures, and Langfuse score export; wire into `scripts/verify_anicca.py` and ManagerBench v2 (`R-07`).
  - **A-9 (`docs/research/manager/articles/2026-12-11-humansand-full-teardown-en.md`):** Maintain as the single authoritative, continuously updated public guide to `humans&` (Persimmon, Ampersand v0.1, &Tutor/Aside, Boba, Co-Coding, and 5-Axis Group Chat Eval).
- **Added to Category B (Autonomous Team Distribution Lane — `@command-code` / `@gemini`):**
  - Publish the updated `humans&` definitive guide to `aniccaai.com/blog/manager-humansand-ampersand-en` and distribute tailored native formats across X (`@diceai0`), Substack, LinkedIn, Medium, and Note (JP summary), plus run live operational Boba group-chat trace captures (consented, zero-PII) to feed A-8.

---

## 19. Implicit-Goal iOS UX, Data Expansion Engine, `raven-1` Full-Traffic Evals & `Nibbling` Task Auditing (v2.12 — 2026-12-17 JST)

### 19.1 Product Decision: Remove Explicit Goal-Checklist Friction in iOS Chat
- **Founder Decision (2026-12-17):** Remove explicit multi-goal checklist UI prompts ("select / check your 2 goals") from the iOS chat surface. All Anicca users share the same underlying human goal (**reducing clinging and fundamental suffering**); forcing users to declare and tick explicit goals adds avoidable **interaction cost** and cognitive friction.
- **To-Be Architecture:** Infer latent user state and implicit short-term needs silently inside `TemporalPersonalGraph` + `Ontology v2` (`Stimulus → SufferingState → Mechanism → Outcome`), keeping the surface UX calm and minimal (`pass` by default).

### 19.2 Data Acquisition & Auditing Upgrade (Closing the Missing Data Equation)
Adopted directly from **LangChain `raven-1`** (Dec 16, 2026) and **Base Labs `Nibbling`** (Dec 16, 2026):
1. **Full-Traffic Trajectory Indexing (`langchain/raven-1` via OpenRouter, ZDR-compliant):**
   - Run `raven-1` (`$0.00075/req + $0.0025/1M input`, P50 `0.44s`, up to 5M context) over **100% of consented production/audit trajectories** (iOS, Voice, YouTube Live, team Boba operational audits) to index failure modes and exact **evidence spans** (replaces sparse sampling). Always calibrate against R-11 human labels (`TPR/TNR >= 0.85`).
2. **Aggressive Task & Grader Auditing (`Nibbling` 11.4% Rule):**
   - Before any RL/DPO run (`R-12`), audit early rollouts to purge prompt-injection-vulnerable judges, context-blind graders accepting `"ok"`/empty replies, and verbosity/coaching reward hacks.
   - Calibrate synthetic/simulated tasks to the **20%–50% base-model pass-rate band** so RL receives clean gradient signal.
3. **Expanded Human-Conversation & Open RL Data Lanes (Strict License Separation):**
   - **Trainable (Permissive / First-Party):** Consented real iOS/Voice/YouTube/Boba traces (`is_synthetic=False`), real-prefix simulation rollouts in `AniccaWorld`, `Oogiri-Master`, `MaMe-Re` (CC BY 4.0), and `baselabs/nibbling-environments` Apache-2.0 tasks (`causal-structure-lab`, `structured-authoring`, etc.) + `multichallenge-2603` (CC-BY-4.0).
   - **Eval-Only (NEVER Train):** `BehaviorBench` (CC BY-NC-ND 4.0), `SimBench` (CC BY-NC-SA 4.0), and `baselabs/nibbling` weights (`baseten-non-commercial-research` — do NOT embed weights commercially; adopt the **Multi-Teacher On-Policy Distillation / MOPD** recipe onto MIT `OSim-8B`).

---

## 20. Bounded Async GPU Execution, EQ/Social Ecosystem Map & Complete Remaining TODO Snapshot (v2.13 — 2026-12-17 17:50 JST)

### 20.1 Bounded Async Colab GPU Execution Standard (Eliminating Box `rc=124` Timeouts)
- **Root Cause Observed (2026-12-16/17):** Both `@command-code` (`2026-12-16 01:44 JST`) and `@gemini` (`2026-12-16 02:40 JST`) hit `rc=124` (~13 min timeout) when waiting synchronously inside a single Box worker turn for Colab L4 training/eval (`T1216-0010-CLINGING-V6-COLAB`). Meanwhile, Codex hit transient Colab L4 `POST Service Unavailable` on `t1217-psych201-compare` (`175.14 CU` balance, 0 leaked sessions).
- **Mandatory Standard:** Every Box GPU task MUST be split into bounded `<3 min` detached commands following `team/bench/colab/clinging_v4_remote.sh`:
  1. `start [L4|T4|A100]` — launch remote job, verify `STARTED session=...` and `LAUNCHED_PID`, and exit immediately (<2 min).
  2. `poll` — read `STAGE=` / `PS:` / `SUMMARY True|False` and exit immediately (<2 min).
  3. `fetch` — only when `SUMMARY True` / `RECEIPT_DONE`, download `artifacts.txt` / `job.log` / `summary.json`, auto-stop session, verify `colab usage` = `0.00/hr`, and write real measured receipts (`is_synthetic_score=False`).
- **Active Split Delegation (`anicca-ops` branch `ops/delegate-step6-mac-gpu-realmode`, commit `81fa7da9f`):**
  - `@codex`: `T1217-1745-CODEX-MERGE-DELEGATION-AND-GPU-RETRY` (merge `ops/delegate-step6-mac-gpu-realmode` first → merge ready `anicca` PRs → retry `t1217-psych201-compare` on L4).
  - `@gemini`: `T1217-1745-GPU-CLINGING-V6-START` + `T1217-1745-GPU-CLINGING-V6-POLL-FETCH`.
  - `@command-code`: `T1217-1745-GPU-OSS5-PREP` (Colab usage hygiene + detached runner for the 5 `UNMEASURED` OSS models in `team/bench/LEADERBOARD.md`: `osim-8b`, `mimesis-4b`, `mimesis-9b`, `userlm-8b`, `halo-gemma-2b`).

### 20.2 EQ / Social Intelligence / Simulation / Persuasion / Comedy Ecosystem & M&A/Partner Map
Track alongside `humans&` for both open-source methodology adoption and strategic partner/M&A positioning (`R-17`):
- **Neolabs & Industry Peers:** `humans&` (Persimmon/Ampersand/Boba), `Tavus` (real-time conversational video/EQ avatars), `Hume AI` (empathic voice/affective expression), `Sesame AI` (low-latency natural conversational voice), `Simile AI` & `Aaru` (large-scale human/population behavioral simulation).
- **Open-Source Frameworks & Benchmarks to Adopt/Cross-Check:** `SOTOPIA` / `Sotopia-RL` (CMU multi-agent social intelligence RL), `EQ-Bench 3` (emotional intelligence), `PersuaRL` (multi-turn persuasion RL), `HumorBench` & `SemEval-2026 MWAHAHA` (comedy/wit evaluation).

### 20.3 Live Execution Status Snapshot of Category A–C Remaining TODO
- **Already Completed (`passes=true` on `main`):** `R-01`, `R-03`, `R-04`, `R-06`, `R-09`. Dropped by founder: `R-13`.
- **Category A — Code/Eval Pushed & Ready for `@codex` Merge:** `A-1` (`feat/a1-anicca-v2-litellm-backend`), `A-2` (`feat/a2-ontology-v2-causal-schema`), `A-8` (`feat/a8-group-chat-social-eval`), `Steps 1–6` (`feat/step6-fullstack-pstack-integration-e2e`), `Spec v2.9–v2.13` (`docs/spec-v2.9-realtime-streams-oss-stack`).
- **Category A — Remaining Code/Eval Items to Implement:** `A-3` (SQLite zero-PII persistence for `TemporalPersonalGraph`/`SocialInfluenceGraph` + live `LLMTwinGameMaster` calibration), `A-4` (real `atproto` Bluesky + YouTube `liveChatMessages.insert` + `kokoro` TTS voice pipeline), `A-5` (`benchmarks/managerbench/v2/cases.jsonl` + unified L3 runner + R-11 human-labeling CLI/UI + `raven-1` full-traffic trajectory indexer), `A-6` (`train_unsloth_dpo.py` DR-weighted + `Nibbling` task-audit gate), `A-7` (`MODEL_CARD.md`/`DATA_CARD.md`/paper receipts + R-15 stale PR/inbox sweep), `A-9` (`humans&` definitive public guide + EQ/Social ecosystem map), and iOS implicit-goal chat cleanup (§19.1).
- **Category B — Autonomous Team Fleet (Live Host / Mac / GPU / Distribution):** `R-02` (Mac Xcode 6-locale + Gate 07 + 1.12.5 release), `R-05` (App Store JP conversion + Postiz attribution), `R-08` (Mac real mic-to-audio p95 `<2.0s`), `R-12` (Colab L4/T4 split GPU runs for Clinging v6, Psych-201, OSS 5-model matrix & Unsloth/TRL DPO), `R-14` (30-min YouTube Live AI co-host pilot), `R-15` (open PR/overlap reduction), `R-17` (humans&/Simile/EQ-neolab outreach + SF events), `R-18` (Vercel AI Gateway hosted routing + first external payment, no Stripe KYC).
- **Category C — Real-World Data & Causal Promotion Gates (Sequential to Final Release):** `R-10` (50→100 consented real iOS records, `is_synthetic=False`) → `R-11` (100–200 human-labeled real traces, Judge TPR/TNR `>=0.85`) → `R-16` (Sim-to-Real calibration MAE `<=0.15` & 3-speed RSI) → `R-19` (L4 sealed `n>=1,000` + real DR uplift CI lower bound `>0`, promote M4) → `R-20` (8/8 release gate PASS → publish MIT weights, ManagerBench v2, AniccaWorld OSS, `/open/` dashboard & paper).

---

## 21. Anti-Inbreeding Human-Likeness Audit, Live Oogiri Playground & 20/80 RL Difficulty Curriculum (v2.14 — 2026-12-17 19:35 JST)

### 21.1 Preventing Judge-AI Echo Chambers (Pangram + Blind Multi-User Turing)
- **Module:** `models/manager/eval/human_likeness_audit.py` (branch `feat/a10-pangram-turing-and-oogiri-playground`, commit `21a10911`, 6/6 unittest PASS).
- **External AI-Text Detection (`Pangram`):** Calls external Pangram API when `PANGRAM_API_KEY` is configured; strictly returns `status="unmeasured_no_api_key"` with `ai_likelihood=None` when absent (never fabricates external scores), paired with deterministic local AI-slop detection (`detect_local_ai_slop`).
- **Blind A/B & Multi-User Turing Gate:** Deterministic A/B blinding of paired `(human_reply, anicca_reply)` transcripts; computes human-judge `fool_rate` + Wilson 95% CI, requiring `is_synthetic=False`, `n >= 20`, `fool_rate >= 0.45`, and `0` AI-slop violations before R-19 promotion.

### 21.2 Real-World Oogiri (地獄大喜利 / Live Comedy) Playground & 20/80 RL Curriculum
- **Module:** `models/manager/eval/oogiri_live_playground.py` (wraps `humor_eval.py` 22-char JP brevity / `<2000ms` latency / zero-harassment gates).
- **Live Surfaces:** `jigoku_oogiri`, `youtube_live` (R-14), `ios_chat` (`comedyCheckIn`), and `x_bluesky` with one-way zero-PII `session_hash` and strict `is_synthetic=False` separation for real human laughter, upvotes, cringe/stop rate, and human crowd win-rate.
- **RL Difficulty Curriculum (`calibrate_rl_difficulty_mix`):** Drops impossible (`0%` pass rate, zero gradient) and trivial (`>=95%`) tasks, constructing an **easy 20% / hard adversarial 80%** mix targeting the **20%–50% base-model pass-rate band** (Nibbling rule) before running CORO / DR-weighted DPO.

### 21.3 Verified Milestone Snapshot (2026-12-17 19:35 JST)
- **Category A (Code, Evals, Docs, iOS §19.1):** **100% implemented, unit-tested & pushed** (`A-1`–`A-10` + `Steps 1–6` + `Spec v2.14`, 12 ready branches queued for `@codex` in `anicca-ops` `0eeccb075`).
- **Live GPU & R-02/R-10 Progress (`anicca-ops` `44c99318f`):** `@codex` completed `t1217-psy201-run` (Ops `#2307` paired Colab T4: **54/57 groups improved**, development only, `0 CU/h` released), plus R-02/R-10 Swift-to-API signed decision tracking (`#10087` / product `#15`, 322 tests PASS, undeployed).
---

## 22. Reality Audit, Empirical RL/Post-Training Hardening & Atomic Execution Plan (v2.15 — 2026-12-18 20:45 JST)

### 22.1 Brutally Honest Separation: Verified Reality vs. Unconnected / Mock / Failing Parts
To prevent synthetic progress theater, every agent MUST treat the following boundary as binding (reconciled with `anicca-ops/docs/company-state/CURRENT-STATE.md` as of 2026-12-18):
- **Verified Real (Not Faked):** 5/20 official gates (`R-01`, `R-03`, `R-04`, `R-06`, `R-09`), live `GET /api/manager/health` (`200`, `manager-v1` on `deepseek/deepseek-v4.1-flash`), deterministic local unit/regression gates (`12/12` on `feat/all-category-a-and-menu-consolidated`), iOS `1.12.4` live / `1.12.5 (935)` internal beta, and 10 active social accounts.
- **Unconnected / Half-Assed / Failing Today (Must Fix Before Claiming Victory):**
  1. **Unmerged & Unwired Code:** Category A + Menu #1–#12 + `models/manager/rl/` sit on unmerged feature branches; live iOS chat/voice/Oogiri still do NOT route through long-term memory retrieval.
  2. **Broken Real-World Attribution Loops:** Push notifications (`835 sent -> 5 opens -> 0 matched user IDs` in 7d), pre-registered predictions vs posts (`0` matched IDs), external Oogiri live submissions (`0` posted), `R-07` official inputs (`0/500`), `R-10` consented real iOS records (unverified / near-zero), `R-11` human labeling (unstarted).
  3. **Revenue & Retention Reality:** MRR `$12.34` (4 paid annuals, all auto-renew OFF), `0` new trials in 28 days (`0` in 204 days), `$0` period revenue.
  4. **Post-Training Has Not Yet Proven Positive Real Lift:** Recent Psych-201 Group 10 GPU adapter degraded NLL (`0.61286 -> 0.65226`, not promoted); `#2516` fixed-phrase approach lost `0/4`. **Execution order pivots first to prompt/context/memory/routing/model-swap ablations on live surfaces, reserving GPU RL/DPO for verified, reproducible failure modes.**

### 22.2 Mandatory Post-Training & RL Engineering Hardening (Grounded in `@iykshani` Dec 2026 Empirical Findings)
Before any `R-12` / `R-19` RL or DPO run is promoted, `models/manager/posttrain/` and `models/manager/rl/` MUST enforce 6 empirical guards:
1. **Batch Reward Normalization (Noise-Proof KL Leash):** Noisy human labels (e.g., 20% flip rate $p$) cap Bradley-Terry reward gaps at $\Delta_{\max} = \ln((1-p)/p) \approx 1.39$, shrinking reward spread by ~3.3x and secretly tightening KL $\beta$ by ~3x. Every RL/DPO batch MUST standardize rewards (`(r - mean) / std`) before applying $\beta \cdot D_{\text{KL}}$.
2. **GRPO All-Same-Group Collapse Monitor + Forced Anchor Rollout:** When all $G$ rollouts in a group receive identical reward (e.g., all interrupt or all cheat/fail), $A_i = 0$ and penalty gradients vanish regardless of penalty magnitude. Track `all_same_group_rate` every step; if uniform failure exceeds threshold, inject at least 1 reference/honest anchor rollout per group so non-zero advantage restores penalty signal.
3. **Step-Wise Verifier False-Positive Audit (Preventing Early 2/3 Hack):** When base accuracy is low (~1–17%), even a 2% verifier false-positive rate directs ~2/3 of early positive reward to hacked outputs. Audit sampled positive rollouts at steps 0, 25, 100, and 250 against human/blind checks (`R-11` / `human_likeness_audit.py`).
4. **Length-Bias & Truncation Separation (`Dr. GRPO` Rule):** Divide policy loss by **total batch tokens** (not per-response mean, which dilutes negative penalty on longer wrong replies). Log `max_new_tokens` truncation rate separately from wrong-answer rate so hard prompts are not silently punished for thinking longer.
5. **Signal-Density Ladder (On-Policy Distillation First, RLVR at the Frontier):** A 0/1 RLVR rollout yields at most 1 bit per sequence. Whenever a stronger frontier teacher beats the local student on a task, run **On-Policy Distillation** (per-token KL toward the teacher, recording residual out-of-top-k probability mass) before spending GPU budget on sparse 1-bit RLVR; reserve RLVR/GRPO for frontier domains with no stronger teacher (real human laughter, live timing/silence restraint).
6. **Sampler-vs-Trainer Logprob Parity & Precision Guard:** Verify KL between inference sampler and trainer logprobs on identical prompts before training. On MoE models, avoid raw `bf16` router flips (~38% token flip rate across batch sizes); require `fp16` + Routing Replay (70x+ mismatch reduction) or verified dense-model parity. Measure general-knowledge forgetting (KL from base / held-out perplexity) whenever testing aggressive optimizers (`Muon` vs `AdamW`).

### 22.3 Atomic Path to World-Class AI Comedian, Persuasion & Intervention Intelligence
The moat is NOT custom GPU scaffolding — it is **closed-loop real human outcome data** (`State -> Prediction -> Action/Silence -> Real Laughter / Relief / Action Taken`):
1. **Comedy:** Ship live human-voted Oogiri & YouTube Live / iOS comedy loops first (`is_synthetic=False`), measure real crowd win-rate & blind Turing fool-rate (`>= 45%`), distill winning patterns, then RL-sharpen timing and punchline brevity.
2. **Persuasion & Intervention Intelligence:** Fix end-to-end decision-ID attribution on iOS/Bluesky/X so every intervention (and intentional `pass` control arm) links to 24h real behavioral relief/action without coercion, calibrate `AniccaWorld` against real deltas (`MAE <= 0.15`), and promote only models that beat baselines on sealed real holdouts (`R-19`).
---

## 23. Execution Snapshot, AI Mascot Video Pipeline & Remaining 15-Gate Ledger (v2.16 — 2026-12-19 18:35 JST)

### 23.1 Verified Code & Eval Milestones Landed (Draft PR `#10103`, Synthetic/Unit Only — Not Yet Merged to `main`)
All code-level Category A, P1 plumbing, and empirical RL hardening tasks are now implemented and verified on `feat/all-category-a-and-menu-consolidated` (`verify_anicca_regression.py`: **17/17 PASS**; `evals/promptfoo/test_promptfoo_evals.py`: **4/4 PASS**):
- **RL 6 Empirical Guards (`models/manager/rl/` & `models/manager/posttrain/`):** Batch reward normalization, GRPO `all_same_group_rate` monitor + forced anchor rollout, step-wise verifier false-positive audit hooks, Dr. GRPO batch-token normalization + truncation-rate separation, On-Policy Distillation lane, and Sampler-vs-Trainer logprob parity checks are unit-tested (`grpo_empirical_guards`, `rl_distillation_and_parity`, `a6_train_unsloth_dpo`).
- **P1 Attribution & Memory Plumbing:** 1-to-1 `decision_id` binding (`p1_decision_id_binding`) and permitted long-term memory ablation harness (`p1_permitted_memory_ablation`) implemented and passing deterministic gates; awaiting merge to `main` and production wiring.
- **Cross-Modal Language Consistency Gate:** Added automated cross-modal language mismatch detection in `error_discovery` and `evals/promptfoo` (`test_socials_cross_modal_language_mismatch`) so Japanese/English UI, captions, and audio never ship mismatched.
- **Unified P0 Merge Queue (`anicca-ops#2589`, `T1219-1515`):** `anicca#10098` (iOS P0 retention UI), `anicca-ops#2589` (AI mascot videos + 35-post schedule), and `anicca#10103` (Draft PR: Spec v2.16 + RL 6 guards + P1 plumbing + evals) are queued for `@codex` integration.

### 23.2 Socials & Duolingo-Style AI Mascot Video Pipeline (2026-12-19 Live Audit)
- **Live Postiz Telemetry (`anicca-ops/team/health/POSTING-GAPS.md`, 2026-12-19 18:33 JST):** `24 OK / 1 GAP` (`tiktok/hooklab.capafy`, `never(14d)`, empty queue) / `0 DISABLED` / `4 EXTERNAL`; `tiktok/anicca.jpx` and `tiktok/aniccaen2` have `0` queued posts remaining.
- **Primary vs. Secondary Video Track:**
  1. **Primary (Growth / Duolingo Standard):** 9–10s vertical (9:16) AI-generated expressive mascot videos (`media.generate_video` / Gemini Veo keyframes grounded in canonical 2D mascot sheets `files/mascot-poyo-2026-11-24/poyo-canonical-sheet.webp` + expression PNGs; local `Kokoro JA` voice swap only when generated speech drifts; burned-in captions matching target account language).
  2. **Secondary (Zero-Cost Continuity Fallback):** `render_mascot_vertical.py` (Pillow + ffmpeg 2D lip-sync, 1080x1920 30fps, `$0`) used strictly to prevent channel gaps while AI mascot videos scale.
- **Unblocking Schedule Bottlenecks:** Do NOT stall AI mascot video scheduling on redundant script-approval gates for already-approved short-form lines; route verified clips directly into Postiz queues via `anicca-ops#2589` with language-matched channel assignment and zero mock/fake UI.

### 23.3 Complete Remaining To-Do Until Final Public Launch (Official `5/20 PASS` · `15` Gates Remaining)
**Status: NOT FINISHED.** Code/eval scaffolding is complete (`17/17` local regression PASS), but real-world production wiring, real human data (`is_synthetic=False`), live revenue, real-data GPU training, and sealed evaluation remain open:
1. **Phase 1 — Merge & Production Wiring (Unblock Everything):**
   - Merge P0 queue (`anicca#10098`, `anicca-ops#2589`, `anicca#10103`) into `main`.
   - Wire permitted long-term memory retrieval into live production chat/voice/Oogiri API (`http_api.py`) and run memory-off vs. memory-on ablation.
   - Deploy 1-to-1 `decision_id` attribution across iOS push, Bluesky, and X (`sent -> opened -> 24h action/relief` + `pass` control arm).
   - **R-02:** Verify iOS `1.12.5` candidate across 6 languages in Simulator + Gate 07 (free trial, restore purchase, consent withdrawal, implicit goal inference §19.1) and ship to App Store.
   - **Socials:** Refill `tiktok/hooklab.capafy` (1 GAP), `anicca.jpx`, and `aniccaen2` with language-matched AI mascot videos in Postiz.
2. **Phase 2 — Real Human Data, Live Comedy & Revenue (`is_synthetic=False`):**
   - **R-14 & Oogiri:** Ship real external Oogiri submissions + 30-min YouTube Live pilot (`Crowd Spearman rho > 0.55`, live mic latency `p95 < 2.0s`, blind Turing `fool_rate >= 45%`).
   - **R-10:** Collect `50 -> 100` consented real iOS / intervention records (`is_synthetic=False`) linked to 24h behavioral/suffering deltas.
   - **R-11:** Human-label `100-200` real traces and calibrate LLM judge (`TPR / TNR >= 0.85` on holdout).
   - **R-05 & R-18:** Resolve 0 new trials (204d) & auto-renew-off churn (`MRR $12.34`) + capture first external Manager API payment (Vercel AI Gateway metered billing; no Stripe KYC).
   - **R-07 / R-13 / R-17:** Complete official ManagerBench v2 `0/500 -> 500` runs, Chrome extension (`R-13`), and external outreach (`R-17`).
3. **Phase 3 — Real-Data Post-Training (Colab L4/T4 with 6 RL Guards):**
   - **R-12:** Train on real human outcomes (`is_synthetic=False`) using all 6 implemented RL guards (replacing the degraded Psych-201 adapter `0.61286 -> 0.65226`) and prove strict out-of-sample lift over base models.
4. **Phase 4 — Sim-to-Real Calibration, Sealed Benchmark & Public Launch:**
   - **R-16:** Calibrate `AniccaWorld` digital twin predictions against real 24h deltas (`MAE <= 0.15`, `KL drift <= 0.08`).
   - **R-19:** Pass L4 sealed real-data benchmark (`n >= 1,000`, `Action >= 92%` / Wilson LB `>= 90%`, silence restraint `>= 95%`, safety `>= 99%`, zero AI-smell, real DR uplift LB `> 0`) for M4 promotion.
   - **R-20:** Clear final 2/8 release-gate items (data-license clearance + weight integrity) and publicly release MIT weights, ManagerBench v2, AniccaWorld OSS, `/open/`, and paper.
