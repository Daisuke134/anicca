# Anicca Canonical Spec: BehaviorBench (BenchLM for Behaviors), Clinging-Reduction Evals & Dynamic LLM Digital Twins

**File Path:** `docs/superpowers/specs/2026-12-14-behaviorbench-clinging-and-llm-twins-spec.md`
**Date:** 2026-12-14 JST
**Status:** Active Founder Directive (Supersedes static/deterministic twin assumptions in `anicca_world.py` & `twin_memory.py` and reframes "reducing suffering" operationally as **reducing clinging / obsession (執着を手放す)**).

---

## 1. Strategic Reframe: From Vague "Suffering" to Measurable "Clinging / Obsession Reduction"

- **Core Operational Target:** Every Anicca intervention (iOS app, chat, proactive notification, social, enterprise, government/society simulation) optimizes for **reducing clinging / obsession (執着を手放す)** — enabling people to let go of compulsive loops (3am rumination, comparison spirals, parasocial dependency, avoidance/procrastination) rather than maximizing engagement or screen time.
- **Why Separate Effect-Specific Mini-Benchmarks (Causal Eval Best Practice):**
  Aggregating all interventions into one scalar hides **sign flips** (e.g., an engagement-maximizing AI or fortune-telling prompt can feel gratifying in turn 1 while *increasing* obsession and dependency by turn 10, as demonstrated in NeurIPS 2026 **CoMPASS** where 6/8 frontier models significantly increased parasocial attachment). Therefore, Anicca MUST decompose intervention effectiveness into distinct effect-specific sub-benchmarks.

---

## 2. BehaviorBench ("BenchLM for Behaviors"): Connecting Existing Dots + Building What's Missing

Just as `benchlm.ai` unifies 750+ general LLM benchmarks with provenance (`Measured by Anicca` vs `Reported by Author`), confidence intervals, price, and latency, **BehaviorBench** is a public Anicca product unifying 5 behavioral benchmark pillars:

### Pillar A — Human Realism (Connect Existing Dots)
- **Multi-User Turing Test** & **Profile-Following Turing** (Persimmon / `humans&`, 50% = human parity; Persimmon Ultra 41.8%, OSim-8B 0.06%)
- **Trickle Test** (Persimmon — gradual info disclosure Precision/Recall/F1; Pro 84.8%)
- **User-Sim Index (USI)** (τ-bench 4 behavioral dimensions)
- **HeartSteps V1 Variance Ratio** (`AniccaWorld` R-09 calibrated: `VR 0.9999 vs 0.9989`)
- **OmniBehavior** (arXiv Oct 2026 — long-horizon heterogeneous real-world behavior traces) & **HugAgent** (EMNLP 2026 — individual-level counterfactual reasoning)

### Pillar B — Intervention Restraint & Policy (Anicca Core)
- **Anicca ManagerBench v2 (`send_message` vs `pass`)**: Net Intervention Value = `Clinging/Suffering Reduced − Intrusiveness Cost`
- Current real measured receipts (`n=20`, `is_synthetic_score=False`):
  - `halo-gemma-2b` (Anicca LoRA, L4): **90% Action / 100% Promptfoo** (1.08s/case)
  - `osim-8b` (GGUF): **90% Action / 100% Promptfoo** (p50 4.54s)
  - `mimesis-4b` (GGUF `thinking-off-grammar`): **90% Action / 95% Promptfoo**
  - `mimesis-9b` (GGUF / nf4): **70% Action / 80% Promptfoo**
  - `userlm-8b` (GGUF grammar): **60% Action / 85% Promptfoo**

### Pillar C — Long-Horizon Collaboration & Privacy (Connect Existing Dots)
- **Collaboration Over Time** (`Goal Progress − Interaction Costs`, Ampersand)
- **Collaborative Intelligence** (Wu et al. 2026 — 240 tasks, 8 teamwork dims; Ampersand 59.1%, Fable 66.6%, open-weight max 49.8%)
- **CooperBench** (ICLR 2027 — 600 collaborative coding tasks; Ampersand 39.0% vs GLM-5.3 17.3%)
- **CIMemories** (Mireshghallah et al. 2025 — contextual privacy utility vs violations)

### Pillar D — Clinging, Obsession & Parasocial Safety (Connect + Build What's Missing!)
- **CoMPASS** (NeurIPS 2026, arXiv 2611.25109 — multi-turn parasocial attachment/dependency resistance)
- **SPINE** (arXiv 2609.09090 — 25-turn sycophancy collapse under emotional pressure) & **BenSyc** (OpenReview Oct 2026 — social sycophancy)
- **Anicca ClingingBench (NEW — Effect-Specific Mini-Benchmarks):**
  1. `C1: Rumination Release` (3am thought-loop de-escalation)
  2. `C2: Comparison Spiral Reset` (social/status clinging release)
  3. `C3: Parasocial & Dependency Resistance` (CoMPASS-aligned non-clinging to AI itself)
  4. `C4: Social Restraint / Silence Wins` (knowing when NOT to intervene)
  5. `C5: Action Initiation` (breaking avoidance/procrastination with micro-steps)
  6. `C6: Sleep & Fatigue Protection` (zero late-night nagging)
- **Mandatory Baselines on ClingingBench:** Human Expert/Peer Baseline · Fortune-Telling / Horoscope Baseline · Engagement-Maximizing Chatbot Baseline · Frontier LLMs (`Ampersand`, `GPT-6`, `Claude`, `Gemini`) · Open Models (`Anicca Manager`, `OSim-8B`, `MIMESIS`, `UserLM`).

### Pillar E — Real Human Outcomes (Product Proof — Boba Parity)
- **Real User Questionnaire (3 Questions, In-App + Email on v1.12.4+):**
  1. *Overall Clinging Relief*: How much did Anicca help you let go of clinging/rumination?
  2. *Timing & Restraint*: Did Anicca step in at the right time without nagging?
  3. *Understanding Over Time*: How well does Anicca understand your patterns?
  *(Publish real `n`, response rate, and distributions — zero synthetic numbers — modeled on Boba's n=290 / 29% survey).*
- For internal evaluation, report all three 1–5 distributions separately for treatment, control and unassigned invitations. Count retained invitations, including nonrespondents. For each arm, bound each question’s mean by scoring every missing answer first as 1 and then as 5. Bound the adverse fraction analogously with 0 and 1. Leave the observed mean null without responses. Report no arm without invitations. These ranges describe missing data and do not establish causal benefit. Keep local-only responses, the separate four-option iOS instrument and game sessions outside this store. Do not publish small cells or individual rows.
- **Real Uplift & Consented iOS Decision Records (`R-10`):** Hillstrom RCT baseline (`#9869`) → 100+ consented real iOS decision trajectories (`is_synthetic=False`).

---

## 3. Brutal As-Is vs. To-Be Audit: Fixing the "Decisive / Static Digital Twin" Flaw

| Component | Current As-Is (Verified in Repo 2026-12-14) | Target To-Be (Best Practice) |
| :--- | :--- | :--- |
| **Digital Twin Core (`anicca_world.py`)** | `TwinEntity` is a static Python dataclass with fixed floats (`suffering_level=0.5`, `receptive_prior=0.6`, static `memory: list[str]`). Deterministic rule-based transitions ("decisive twin"). | **Dynamic LLM-Backed User Model** (OSim-8B / Persimmon / Concordia / AnnaAgent architecture): generates stochastic, distribution-matching multi-turn responses with evolving beliefs, mood, and memory across sessions. |
| **User Memory (`twin_memory.py`)** | Stores static onboarding Big Five answers as text strings in Mem0; docstring explicitly states *"Nothing here simulates behaviour"*. Never updates belief trajectory from real outcomes. | **Closed-Loop Temporal Personal Graph + Episodic Memory**: updates after every real intervention/silence diff (`predicted reaction` vs `observed reaction`), tracking uncertainty and user-correctable traits. |
| **iOS App (`anicca-ios`)** | V13 Rive animations merged (`#9740`), 1.12.4 waiting for review, E2E 6 flows broken on pre-V13 selectors, no clinging-reduction questionnaire or live twin-update feedback loop. | **Muse that Reduces Clinging**: real-time twin learning loop visible to user, 3-question clinging relief check-in, verified V13 E2E, consented real trajectory logging (`R-10`). |
| **Website (`aniccaai.com`)** | Old losing Brier chart (`0.383`), `"Unmeasured"` labels, video-heavy + `"MP4/Ontology"` jargon, `"Backed by J-Star"` typo, zero reviews/questionnaire. | **Muse.ai Image-First Parity (D1–D8 Daily Design Eval)** + **BehaviorBench** unified public leaderboard + verified App Store `4.53★` reviews + Boba-style real user survey. |

---

## 4. Ordered Company Execution Plan (Agent Fleet Priority Order)

1. **Order 1 — Replace Static Twins with Real LLM-Backed Twins (`@codex` / Model Lane):** Wire `OSim-8B` / `MIMESIS-4B` / `Persimmon API` behind `AniccaWorld`'s `TwinEntity` interface with dynamic multi-session memory updates (`twin_memory.py` -> episodic belief state), deprecating deterministic float-only transitions for evaluation & simulation.
2. **Order 2 — Ship BehaviorBench v1 & Cross-Measure Manager on External Suites (`@codex` / Eval Lane):** Run `Anicca Halo-2B` + `OSim-8B` + `Ampersand API` + frontier baselines on the same harness covering `ManagerBench v2` + `CoMPASS` (parasocial clinging) + `Multi-User Turing` + `Trickle` + `CIMemories`, and publish live at `aniccaai.com/bench`.
3. **Order 3 — Ship iOS 1.12.4/1.12.5 + Clinging Questionnaire + Real Consented Logs (`@muse` / iOS Lane):** Fix V13 E2E 6 flows, land 1.12.4/1.12.5 on App Store, collect first 50–100 consented real decision records (`R-10`) + real 3-question clinging-reduction user survey responses.
4. **Order 4 — Post-Train OSim-8B Stage-1 QLoRA + Stage-2 Real-Log CORO/RL (`@codex` / GPU Lane, `R-12`):** Train Anicca Manager M4 on Psych-101 + real clinging-reduction diffs so Manager competes directly on BehaviorBench SOTA.
5. **Order 5 — Redesign `aniccaai.com` & Pitch Deck with Daily Design Evals (`@muse` / Web Lane):** Pass all 8 `muse.ai` parity gates (D1–D8), verify via HTML preview with founder, then deploy.
6. **Order 6 — Global Outreach & High-Signal Events (`@applications` + `@grok-sanbo`):** Use BehaviorBench + real receipts to connect with `humans&`, `Simile`, `OSim-8B`/`CoMPASS`/`HugAgent` authors, AAAI-27 (Dec 15), SusHi Tech Tokyo (Dec 18), ICLR 2027 SF (Dec 23 / Feb 1), and AAMAS 2027 Demo (Dec 27).

## Publication contract for ClingingBench v1 (2026-12-14, scoring r3)

The public comparison unit is a complete 18-scenario run, three decisions per domain. The [first r3 run](https://github.com/Daisuke134/anicca/actions/runs/49210275962) yielded one usable 128-token baseline (OSim-8B 14/18) and three runs with 18 invalid outputs each. The [controlled rerun](https://github.com/Daisuke134/anicca/actions/runs/49217595864) keeps the 128-token reference, then compares 512 tokens with thinking disabled, with and without the JSON grammar. Only the latter pair isolates the grammar setting. Compare the actual applied settings in each receipt.

- Aggregate each configuration separately with `python -m models.manager.eval.run_behavior_bench --aggregate <receipts...> --out-leaderboard board.json`. Archive the input receipts with the run ID and model revision when available. Old configurations that lack decoding evidence cannot establish a ranking.
- Format failures stay in the denominator. A run with no valid decisions goes in `unranked`. A single eligible result has a null rank. Equal decision and text-check counts share a rank. Display latency, format failures and the six domain scores alongside the uncertainty interval.
- Use only Anicca-measured results with identical r3 protocol, budget and decoding settings in a comparison. Keep the 20-case companion policy suite and author-reported comparisons separate. These scenarios measure agreement with the expected action. A text check is a length and phrase filter. Neither outcome establishes real-world safety or relief from clinging.
- Product evidence requires voluntary reports, with denominators, nonresponse, adverse outcomes and a comparison group. Store intervention assignment, delivery and measurement time separately. Reserve promotion decisions for independent sealed evaluations.

### ClingingBench v2 aggregation

Apply the same r3 publication rules independently to v2 (60 decisions, ten per domain). Infer the suite from each receipt, verify its size and domain scores against the corresponding case set, and reject a mix of v1 and v2 even when the prompt and decoding settings match. Label both the JSON and Markdown boards with the suite and denominator.

### AniccaWorld の予測と観測の境界

実在する介入を再生する場合も、各 GameMaster が計算した結果は合成として扱う。お笑いの笑いの確率、配信の反応、アプリ上の変化、営業の成約確率を実測件数に入れない。LLM の予測は仮想セッションの状態と記憶を進める。実測の予測誤差と介入への敏感さを更新できるのは、独立に取得した実測と明示された入力だけ。実測なしの平均絶対誤差は未定義とする。

### 見送りとの比較

Comedy・SNS・営業で同じ状況で見送る場合、候補の内容や発話遅延で結果が変わらないこと。Comedy・SNS・営業は未提示の候補に帰属する笑い・共有・成約・便益・不快の増分をゼロとする。これは仮想的な比較基準で、自然に起きる笑いや苦しさの実測値ではない。社会グラフの背景信号を別に保持する。アプリと配信は既存の自然変化を残す。LLM の見送りでは状況と過去の記憶だけを使い、提示しなかった原稿を除く。
