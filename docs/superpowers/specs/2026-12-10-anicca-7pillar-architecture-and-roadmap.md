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
  - Report `requested_total` and `requested_mic_to_audio_p95_ms` across all policy sends before the deadline gate, including blocked responses and excluding voluntary passes. Keep `mic_to_audio_p95_ms` and the budget verdict scoped to executed sends. Each p95 is null for an empty cohort or any missing, negative or non-finite STT, model or TTS time in that cohort. Synthetic example: 900 and 1100 ms spoken, 2300 ms blocked → 3 requests, requested p95 2300 ms, spoken p95 1100 ms.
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


## 16. 2026-12-15 Master Addendum (v2.9): Market Demand Proof, As-Is → To-Be Wiring, All-Models Aggregate Arena, iOS Craft & Grok SDLC

### 16.1 Verified Market Demand & Willingness-to-Pay (Why Buyers Actually Pay)
1. **Enterprises & Healthcare (Proven $2B+ Demand)**:
   - **Simile** raised **$100M Series A (Feb 2026)** and **$200M–$210M Series B at $2B valuation (Jul–Sep 2026)**, growing revenue **5x in 5 months** by selling agentic digital twins to Fortune 100s (**CVS Health** ran 400,000 twins to optimize medication adherence interventions; **Deloitte**, **Wealthfront** pay per panel size).
   - **Why Enterprises Pay for Manager + Interventions Everywhere**: Reactive chatbots wait for users to open an app. Proactive AI agents that monitor telemetry and decide **when to intervene vs. stay silent** reduce churn, prevent fraud, and boost satisfaction (+210 pts in J.D. Power outage outreach) while avoiding notification fatigue and regulatory breaches (GDPR / EU AI Act / TCPA).
2. **AI Labs & Agent Builders (Proven $3B+ Evals & Post-Training Demand)**:
   - **Mercor** hit **$3B annualized gross run rate / $20B valuation (Nov 2026)**, **Surge AI** hit **$1.4B revenue / ~$24B valuation**, **Scale AI** hit **$29B valuation**.
   - **Why Labs & Researchers Pay for Evals & User Simulators**: As Mercor's CEO stated, lab budgets go to *"evals and post-training — tests that measure how well an AI model does a job, and extra training to fix what the tests find."* `humans&` Persimmon proved frontier LLMs score `0%–0.22%` on Multi-User Turing tests, meaning current synthetic RL/eval loops are poisoned by fake-sounding users. Labs and agent builders urgently need **independent, uncontaminated behavior/intervention evals** (BenchLM explicitly excludes Human Behavior Bench from its overall score) plus **realistic user-sim/manager policies** (`send_message` vs `pass`).
3. **Governments & Public Policy**:
   - Policy agencies, public health (adherence, mental health, disaster alerts), and defense (Scale AI $500M Pentagon expansion) pay to simulate population-level behavioral response and counterfactual policy effects *before* rolling out interventions.
4. **Consumers**:
   - Consumers do NOT want "another chat app to remember to open." They want a calm, ambient partner that **already knows their patterns, simulates consequences before speaking, stays silent when words add friction, and meets them where life actually happens** (lock screen, iOS, voice, calendar, messaging).

### 16.2 Honest As-Is vs. True To-Be (Eliminating "Raw DeepSeek in 1 App")
- **Honest As-Is (2026-12-15)**:
  - Interventions currently run on **only 1 channel** (iOS app).
  - Inside the iOS app, live replies still call raw `DeepSeek v4.1 Flash` directly rather than running **Ontology → Live Twin Simulation → Counterfactual Uplift Manager → Channel Selection**.
- **Mandatory To-Be Architecture (Every Surface Wired to Real Simulation)**:
  1. **Unified Behavioral Ontology** (`User State + Traits + Clinging Loops + Channel Context + Historical Outcomes`) stored per consented user.
  2. **Live Pre-Intervention Twin Simulation**: Before speaking, run fast counterfactual rollouts (`Guided Reframe` vs `Mindful Silence / pass` vs `Catalyst/Indirect`) on the user's twin + ontology — never bypassing directly to an ungrounded base LLM.
  3. **Manager Policy Engine (`Anicca Manager`)**: Chooses **(a) whether to act (`send` vs `pass`), (b) which intervention framing, and (c) which surface/timing** maximizes long-term calm/goal uplift under notification-fatigue budgets.
  4. **Interventions Everywhere (Multi-Surface Rollout)**:
     - Surface 1: **iOS App** (Home, Interview, 30-Day Future Sim, Lock-Screen Widget, VoiceDuet)
     - Surface 2: **Messaging & Work Channels** (LINE, SMS/iMessage, Slack, Calendar nudges)
     - Surface 3: **Public / Social / Broadcast** (YouTube Live AI Co-Host, X/SNS comedy & behavioral insights)
     - Surface 4: **B2B / Agent API** (OpenAI-compatible `Anicca Manager API` on Vercel AI Gateway + Stripe metering for external agents, healthcare/CX enterprises, and researchers)
  5. **Closed-Loop Outcome Telemetry → Sim-to-Real RSI**: Every real reaction updates the ontology and feeds `R-10 → R-11 → R-12 → R-16 → R-19`.

### 16.3 Public-Benchmarks-First All-Models Aggregate Arena
- Canonical spec: `docs/superpowers/specs/2026-12-15-public-benchmarks-all-models-aggregate.md`.
- Connects published external receipts + Inspect AI / Vercel AI Gateway (`humansand/ampersand-v0.1`) / OpenRouter / vLLM runs across **all specialized behavior models** (`Ampersand v0.1`, `Persimmon`, `OSim-8B`, `MIMESIS 4B/9B`, `UserLM-8B`, `Be.FM-1.5-4B`, `Centaur`, `Socrates-Qwen-14B`, `HumanLM-Opinion`, `Jean`), **open models** (`GLM 5.3`, `DeepSeek V4.1 Flash`, `Qwen3`, `Llama 4`, `Nemotron Ultra`, `Kimi K3`), **Frontier LLMs**, and **Anicca Manager** on `aniccaai.com/research/model-comparison`.

### 16.4 iOS Duolingo / Muse-Grade UI/UX & Animation Plan
- Canonical UI spec: `docs/superpowers/specs/2026-12-14-phone-ui.md` + Rive mascot (`anicca#9740`).
- **Sprint A (1.12.5/1.12.6 Ship Gate)**: Fix tab-to-composer overlap & 6-locale overflow; pass 6-locale Simulator video/screenshot gate.
- **Sprint B (Duolingo/Muse Craft)**: Spring choreography + haptics + Rive state machine across Onboarding/Twin Level-Up, Home Living Mascot + Chat Bubbles, 30-Day Future Sim Interactive Curve Morph, and Goal Celebration.
- **Sprint C (Mechanical Visual QA)**: Automated Simulator Snapshot Visual Regression Gate in CI.

### 16.5 Grok "Reinvent the SDLC Around Superintelligence" 4-Pillar Harness
1. **Anti-Conflict & Merge Hygiene (`R-15`)**: CI path-claim preflight (`agent_fleet_coordinator.py --check`), additive-only receipts + single compiler, bulk cleanup of stale >7-day PRs (`622 -> <20`, overlap `60.2% -> <10%`).
2. **Single Fast Verification Harness (`./scripts/verify.sh`, <60s)**: `models/manager/` tests + `evals/promptfoo/` 5-domain suite + mechanical `NO-MOCK-REAL-UI-ONLY` & `is_synthetic_score=False` lint + Playwright/Simulator visual eyes.
3. **Codebase as Living Memory**: Lean `AGENTS.md` + 1-bug = 1-permanent-regression-test rule.
4. **Tiered Human Escalation**: 100% autonomous code/eval/compile/visual-verify; human gate only for App Store submit, public SNS post, external outreach, and paid billing/keys.


### 16.1B Empirical Proof: Why People Specifically Need Unified Behavior & Simulation Evals (The 2026 Trust Crisis)
1. **The Gap Between Vendor Claims and Independent 2026 Science**:
   - Closed vendors self-report `85%–99%` accuracy (Simile) or `89.6%` across 1,000 surveys (Artificial Societies).
   - Yet four independent 2026 studies exposed severe failure modes in naive synthetic twins:
     - **Nature Human Behaviour (Oct 2026, 67,201 people / 74 countries)**: Synthetic twins explained only **1.3% of individual variation** and **4.2% of country variation**, agreeing with each other more than with real humans.
     - **Columbia Business School "Funhouse Mirrors" (2026, Twin-2K-500, 19 pre-registered studies)**: Twin-to-human correlation averaged only **`r = 0.20`**, with **variance collapse in 93.9% of comparisons**, and 500-question twins (`0.748`) barely beat demographic-only twins (`0.746`).
     - **When Synthetic Users Fail (Jul 2026, GSS & 63-country WVS)**: Models inflated segment gaps **2x–4x**, picked the **wrong target segment in 50%–72% of cases**, and attributed up to **67%** of attitude variance to political leaning vs. **1.5%** in real humans.
     - **HHAI 2026 & CMU / tau2-bench / Persimmon**: Synthetic users showed artificial consensus (`0.814` vs human `0.189`), LLM judges overestimated realism by **55%**, `tau2-bench` simulators had **16%–47% error rates**, and frontier LLMs scored **0%–0.22%** on Multi-User Turing.
2. **What Buyers & Researchers Actually Demand From a Unified Eval (6 Concrete Requirements)**:
   - **Distribution & Variance Collapse Audit** (Wasserstein / JS divergence + Variance Ratio vs. real human spread — never mean-only vanity scores).
   - **Human Test-Retest Ceiling Denominator** (e.g., `81.72%` human self-consistency in Columbia's panel) shown beside every model score.
   - **Contamination & Memorization Gate** (sealed unseen studies / exact-match & 13-gram overlap checks).
   - **Failure-Mode & Segment Decision Map** (explicitly marking where a model is reliable to `Lead`, `Support`, or `Explore` only, including non-Western / Japanese / cultural slices).
   - **Causal Intervention & Silence (`send` vs `pass`) Uplift Verification** (measuring whether simulated intervention lift matches real RCT/field outcomes, not just static survey answers).
   - **Cost × Size × Latency Pareto Frontier** (a16z Feb 2026: **81% of enterprises run 3+ model families**; CB Insights: **94% use 2+ providers**).

### 16.1C Why Open-Source & Open-Weights Everything Is Anicca's Decisive Moat
1. **Neutrality & Industry Standard (The Scale AI Lesson)**: After Meta acquired 49% of Scale AI, OpenAI and Google pulled back because labs refuse to be graded by a closed competitor. Only an **open-source, MIT-licensed, reproducible unified eval** can become the neutral industry standard.
2. **10x Simulation Unit Economics**: Persistent agentic/population simulation loops multiply token usage **10x–50x** (1M–100M tokens/day). Running 10,000 agentic tasks/day costs **$50K–$80K/day ($18M/yr)** on proprietary APIs vs. **$5K–$8K/day ($1.8M/yr)** on open-weight models; **85% of enterprises** rate open-source AI as important (NVIDIA State of AI 2026).
3. **Privacy, Healthcare & Sovereign Governance**: Hospitals (HIPAA), banks, and governments (GDPR / EU AI Act / sovereign data) cannot send sensitive patient or citizen behavioral records to closed third-party APIs (like Simile or humans& Ampersand). **Open-weight behavior/manager models + self-hostable evals** are the only deployable architecture for regulated real-world human data.
4. **Open-Core Distribution Flywheel**: Open-sourcing **Unified Behavior Evals + Open-Weight Anicca Manager + AniccaWorld OSS** makes Anicca the default global standard that researchers, labs, and enterprises adopt and cite — while Anicca monetizes the **consumer ambient app, managed Vercel AI Gateway API, private sealed L4 enterprise audits, and custom Sim-to-Real calibration**.


### 16.6 Monorepo SSOT, 5-Category + Layer-2 Sim-to-Real Intervention Taxonomy & Multi-Agent Context/Health Architecture (2026-12-15)

1. **Monorepo Single Source of Truth (`Daisuke134/anicca/COMPANY.md`)**:
   - `COMPANY.md` lives at the root of the `Daisuke134/anicca` monorepo (not scattered across `anicca-ops/team/applications/`).
   - Every agent (`Instinct`, `Claude`, `Gemini`, `Codex`, `ChatGPT`, `Dots`, `Pally`, `Fo`, `Pickle`, `Boba`, `Muse`, `Grokbot`) MUST read `/COMPANY.md` for company positioning, verified metrics, contact email (`keiodaisuke@gmail.com`), zero-dissing policy, and Q&A.
2. **2-Layer Intervention Evaluation & Selection Taxonomy (`BehaviorBench`)**:
   - **Layer 1 — 5 Intervention Categories** (measuring how effective each intervention modality is per context):
     1. Humor / Perspective Shift (e.g., `Oogiri-Bench` / `Oogiri-Master`)
     2. Voice / Acoustic Comfort
     3. Conversational / Psychological Intervention (reframe, acceptance, letting go)
     4. Visual / Ambient / UI Intervention (Rive mascot, calming curves, lock-screen surfaces)
     5. Habit / Behavioral Nudge (including calibrated silence / `pass`)
   - **Layer 2 — Sim-to-Real Optimal Intervention Selection**:
     - Head-to-head comparison of `Manager`, `EmPerson`, `OSim`, `Ampersand`, `MIMESIS`, `UserLM`, and frontier LLMs on one concrete question: *When a model simulates candidate interventions for a specific human and picks the #1 best intervention, does that choice actually produce the best real-world outcome?*
3. **3-Layer Multi-Agent Context Sharing & Health Architecture** (full spec in `anicca-ops/docs/architecture/MULTI-AGENT-CONTEXT-AND-HEALTH-2026-12-15.md`):
   - **Layer 1 (Unified Context Bus)**: Root `COMPANY.md` + append-only structured `EVENT-LOG.jsonl` (`actor_agent`, `action_type`, `target`, `result`, `contact_email`, `timestamp`) + `STATE-SNAPSHOT.json` injected at session start so zero agents ever ask "was that you?" or drift across stale files.
   - **Layer 2 (Zero-Drift Submission Guardrails)**: Mandatory `actor_agent` attribution (banning `?`), `keiodaisuke@gmail.com` email lint, zero-dissing lint, and single canonical pitch deck lock.
   - **Layer 3 (Agent Health & Watchdog)**: Heartbeat TTL, stuck-task auto-reclaim, conflict-free file claims, and automated PR hygiene (`622 -> <20` open PRs).
