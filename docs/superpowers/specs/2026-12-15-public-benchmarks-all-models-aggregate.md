# Spec: Connect the Dots — Public-Benchmarks-First All-Models × All-Benchmarks Aggregate Arena

- **File Path:** `docs/superpowers/specs/2026-12-15-public-benchmarks-all-models-aggregate.md`
- **PR:** `Daisuke134/anicca#10016` (`spec/public-benchmarks-all-models-aggregate`)
- **Date:** 2026-12-15 (JST, Updated v2)
- **Status:** Active Company Standard (Supersedes custom-benchmark-first workflow)
- **Owner:** Anicca Autonomous Flywheel (Model / Eval / Product)
- **Website Target:** `https://aniccaai.com/research/model-comparison`

## 1. Core Principle: Connect the Dots & Fill What's Missing (Never Reinvent the Wheel)
1. **Do NOT reinvent custom internal benchmarks or bespoke eval runners.** Our job is to **connect what already exists** (published external benchmark results + open-source evaluation harnesses + unified API gateways) and **fill only what is genuinely missing**.
2. **Exact Market Gap Verified (2026-12-15)**:
   - **BenchLM (`benchlm.ai`)** aggregates 879 general LLM benchmarks across 223 models using published third-party results with explicit provenance and confidence intervals.
   - **However, BenchLM explicitly EXCLUDES human-behavior simulation from its overall ranking** (its `Human Behavior Bench` mirror covers only 13 models on Kaggle U.S. survey agreement and is display-only, excluded from the scoring formula) and does **not** unify **UMich BehaviorBench, SimBench (ICLR 2026), SocSci210 / Socrates, Psych-101 / Centaur, Twin-2K-500, OSim / OdySim, OpinionQA, Hewitt 70-Study RCT, Multi-User Turing / USI / Trickle Test, Collaboration Over Time, MaMe-Re, or Oogiri-Master**.
   - **Anicca fills this exact gap**: we build the **BenchLM + Artificial Analysis for Human Behavior, Society & Intervention Simulation** — connecting published receipts + running every comparable behavior model, open model, frontier LLM, and Anicca Manager via **Vercel AI Gateway**, **OpenRouter**, and **HuggingFace/vLLM** inside standard open-source harnesses (**UK AISI Inspect AI / Inspect Evals**, **EleutherAI `lm-evaluation-harness`**, **Stanford HELM / LightEval**).
3. **Internal Suites Are Regression Gates Only**: Internal suites (e.g., `ClingingBench`) remain internal app QA/regression tests, never our headline public benchmark.

## 2. Canonical External Benchmark Roster (4 Pillars — Connect First, Run Missing Cells)

| Pillar | External Public Benchmark | Source / Existing Harness | Primary Metric (Direction) | License / Boundary |
| :--- | :--- | :--- | :--- | :--- |
| **1. Individual Behavior** | **BehaviorBench** | UMich Foreseer (`arXiv:2606.24162`, `umich-foreseer/behaviorbench_eval`) | Mean Win Rate (↑), MAE / W1 (↓) | CC BY-NC-ND 4.0 (Eval Only) |
| **1. Individual Behavior** | **Psych-101 / Centaur** | Binz et al., Nature 2025 | Choice NLL (↓), Accuracy (↑) | Academic Eval |
| **1. Individual Behavior** | **Twin-2K-500** | Toubia et al., 2025 | Individual Acc (↑), Variance Ratio / EMD | Research Eval |
| **1. Individual Behavior** | **OSim / OdySim** | CMU-LTI (`arXiv:2606.14199`, HF `cmu-lti/osim-post-training`) | Real-User Similarity & Alignment (↑) | MIT / Per-subset check |
| **1. Individual Behavior** | **Salesforce BehaviorBench / OmniBehavior / AgentPersonaBench** | `arXiv:2606.02798`, `2604.08362`, `2610.04379` | Behavioral Fidelity / Persona Consistency (↑) | Research Eval |
| **2. User Sim & Dialogue Realism** | **Multi-User Turing Test (TIDES / TutorMoments) & Trickle Test** | humans& Persimmon (`research.vibrantlabs.com/sources/persimmon`) | Judge Fooled Rate % (↑ toward 50%), Trickle Precision/Recall (↑) | Published Receipt + Reusable Judge Protocol |
| **2. User Sim & Dialogue Realism** | **USI (User Simulation Index) & tau2-bench** | Mind the Sim2Real Gap / tau2-bench | Style / Info / Clarification / Error-Reaction (↑) | Open Eval |
| **3. Society & Group Simulation** | **Human Behavior Bench** | Kaggle Benchmarks (mirrored on `benchlm.ai`) | `1 − TVD` Agreement % (↑) | Published Mirror + Eval |
| **3. Society & Group Simulation** | **SimBench** | Hu et al., ICLR 2026 (`arXiv:2510.17516`, `pitehu/SimBench_release`) | SimBench S (`0`=uniform, `100`=perfect; ↑) | CC BY-NC-SA 4.0 (Eval Only) |
| **3. Society & Group Simulation** | **SocSci210 / Socrates** | Kolluri et al., EMNLP 2025 (`arXiv:2505.10839`) | Wasserstein-1 (↓), Accuracy (↑) | Eval Only |
| **3. Society & Group Simulation** | **OpinionQA** | Santurkar et al., ICML 2023 (`tatsu-lab/opinions_qa`) | Representativeness `1 - WD/(N-1)` (↑) | Open Eval |
| **4. Intervention, Silence & Culture** | **Hewitt 70-Study RCT Mega-Study** | Hewitt et al., Nature 2024 | Treatment-Effect Correlation `r` (↑), MAE (↓) | Academic Eval |
| **4. Intervention, Silence & Culture** | **Collaboration Over Time / CooperBench** | humans& Ampersand v0.1 (`send_message` vs `pass`) | Long-Horizon Value Score (↑), Teamwork % (↑) | Published Receipt + API Eval |
| **4. Intervention, Silence & Culture** | **MaMe-Re & Oogiri-Master** | CyberAgent AI Lab (`arXiv:2602.15842`, `2512.21494`) | Pairwise Acc / Understanding Acc % (↑) | Eval Only |
| **4. Intervention, Silence & Culture** | **PositiveReframing & CleanComedyGold** | SALT-NLP / CC-BY-4.0 | Frame/Valence Score, Human Rating MAE (↓) | Research / CC-BY-4.0 |
| **Anicca 1P Track (Separate)** | **PreSim X-Posts (`n=310`)** + Internal Gate **ClingingBench v2/v3** | `Daisuke134/anicca` | MAE (↓), Spearman (↑), Abstain/Intervene Acc % | Separated from external aggregate |

## 3. Complete Canonical Model Roster & Unified Gateway Routing

All models are evaluated through **unified gateways** (no bespoke per-vendor client rewrites):
- **Vercel AI Gateway** (`vercel`): `humansand/ampersand-v0.1` + major frontier/open providers
- **OpenRouter** (`openrouter`): Frontier APIs + Open-Weights APIs (DeepSeek, GLM, Qwen, Llama, Kimi, Grok)
- **HuggingFace / vLLM (Modal / Local GPU)**: Open-weights specialized behavior/user-sim models + Anicca Manager checkpoints
- **Published External Receipts** (for gated research previews like `Persimmon` and `Jean` until API access is granted)

### Category A: Specialized Behavior, Collaboration & User-Simulation Models
| Model | Developer | Specialty / Paradigm | Access Route |
| :--- | :--- | :--- | :--- |
| **Ampersand v0.1** (`humansand/ampersand-v0.1`) | **humans&** | Collaboration / group-chat behavior model (744B GLM 5.3 + CORO RL; explicit `send_message` vs `pass`) | **Vercel AI Gateway** ($1.00 / $5.20 per 1M) + Agents API |
| **Persimmon** | **humans&** | Dedicated 550B User Model (human distribution matching; 19.8% Turing fooled rate vs ~0.2% frontier) | Gated Research Preview API (ingest published receipts first + request access) |
| **Be.FM-1.5-4B** | **UMich Foreseer** | Behavioral foundation model (individual behavior prediction) | HuggingFace / vLLM + Published BehaviorBench receipts |
| **Centaur** | **Binz et al. (Nature 2025)** | Cognitive / human choice model (Llama-3.1-70B fine-tuned on Psych-101) | HuggingFace / vLLM + Published Psych-101 receipts |
| **OSim-8B / OdySim** | **CMU-LTI** | Open-weights human behavior & agent-eval user simulator (MIT license; 75.6 similarity) | HuggingFace (`cmu-lti/osim-post-training`) / vLLM |
| **MIMESIS (4B & 9B)** | **Meta** | Open-weights user simulator with 13 difficult human behavior archetypes | HuggingFace / vLLM |
| **UserLM-8B** | **Microsoft Research** | Open-weights general chat user simulator (Llama-3-8B fine-tune, MIT license) | HuggingFace / vLLM |
| **Socrates-Qwen-14B** | **Kolluri et al. (EMNLP 2025)** | Social science experiment simulator (trained on SocSci210) | HuggingFace / vLLM + Published SocSci210 receipts |
| **HumanLM-Opinion** | **Academic Open Release** | Content reaction & opinion distribution simulator | HuggingFace / vLLM |
| **Jean** | **Jean Technologies** | Managed user simulator for RL & held-out human-calibrated eval | Hosted Service (published receipts / partner eval) |

### Category B: Top Frontier LLMs (via OpenRouter / Vercel AI Gateway)
- **OpenAI**: `GPT-6.3 Astra`, `GPT-6 Astra`, `GPT-5.6-Luna`
- **Anthropic**: `Claude Opus 5.5`, `Claude Sonnet 5.5`, `Claude Fable 5.2`
- **Google**: `Gemini 4 Argon`, `Gemini 4 Neon`, `Gemini 4 Carbon`, `Gemini 3.8`
- **xAI**: `Grok 4.7`

### Category C: Top Open-Weights General & Roleplay Models (via OpenRouter / Vercel AI Gateway / vLLM)
- **DeepSeek**: `DeepSeek V4.1 Flash` (552B MoE, $0.026–$0.05/M in), `DeepSeek-R1`
- **Z.ai**: `GLM 5.3` & `GLM 5.3 Flash` (Ampersand's exact base model — critical ablation!)
- **Alibaba Qwen**: `Qwen3-4B`, `Qwen3-8B`, `Qwen3-32B`, `Qwen3-235B` (Anicca's exact base control!)
- **Meta / NVIDIA / Moonshot**: `Llama 4`, `Nemotron Ultra Base`, `Kimi K3`

### Category D: Anicca Models
- **`Anicca Manager`** (`v0`, `v3-8B`, `v4-4B`, `v5+`) — explicitly tracked alongside its matched base (`Qwen3-4B` / `Qwen3-8B`) and cost/latency tier.

## 4. Aggregate Ranking Rule (BenchLM + Artificial Analysis Standard)
- Every cell carries explicit provenance (`measured_by_anicca` or `published_external_receipt` with exact source URL, task version, and evaluation date — zero synthetic scores).
- Never average raw incompatible units directly. Compute **Aggregate Rank** via **Mean Normalized Percentile Rank + Mean Pairwise Win Rate** across all paired external benchmarks, displaying:
  1. **Aggregate Score (0–100)** + **90% Confidence Interval**
  2. **Benchmark Coverage** (`k / N` benchmarks + source count; requiring `>= 60%` for Ranked Tier and `>= 80%` for Overall #1 badge)
  3. **Efficiency Tier** (Cost $/1M tokens, Latency/tok/s, Parameter Size — enabling side-by-side "Overall #1" and "Best Small/Edge Behavior Model <= 14B")

## 5. Anti-Conflict Execution Architecture (Additive Receipts + Single Compiler)
- Every benchmark ingestion or run emits **one immutable additive JSON file**: `receipts/<benchmark>__<model>__<date>.json`.
- **Execution Harness Reuse**: Wrap existing open-source harnesses (**Inspect AI**, **`lm-evaluation-harness`**, **LightEval**, official benchmark scorers) targeting **Vercel AI Gateway** (`humansand/ampersand-v0.1`, etc.) and **OpenRouter**.
- A single deterministic compiler builds both `team/bench/LEADERBOARD.md` and the live JSON feed for `aniccaai.com/research/model-comparison`, auto-posting a 1-line Telegram alert and running live URL readback verification on every merge.

## 6. End-to-End Remaining To-Do (Until Live Production)
1. **Merge Spec PR (`#10016`) & Netlify Deploy Fix (`#9929`)** so `aniccaai.com` deploys cleanly on merge.
2. **Build Receipts Schema + Deterministic Compiler (`evals/arena/compile_arena.py`)**:
   - Ingest all **verified published external receipts** first (BehaviorBench, SimBench, Kaggle Human Behavior Bench, SocSci210/Socrates, Psych-101/Centaur, Persimmon Multi-User Turing/USI/Trickle, Ampersand Collaboration Over Time, Hewitt RCT) + all **verified Anicca measured receipts** (SimBench, Oogiri-Master, PreSim X-Posts, ClingingBench v2).
   - Output `products/anicca-products/apps/landing/public/data/model-comparison-arena.json` and `team/bench/LEADERBOARD.md`.
3. **Replace Placeholder UI in `ModelComparisonBody.tsx`**:
   - Render Hero Aggregate #1 Leaderboard (with 90% CI, Coverage %, Cost/Size filters), 4-Pillar Filterable Matrix (`Measured by Anicca` vs `Published External Receipt` badges), and Anicca Manager Spotlight.
   - Verify with live browser screenshot + `pnpm build` + push Draft PR.
4. **Run Missing Model Cells via Unified Gateways (Inspect AI / OpenRouter / Vercel AI Gateway / vLLM)**:
   - Wave 1 (API-ready now): Run `humansand/ampersand-v0.1` (Vercel AI Gateway), `GLM 5.3` (base ablation), `DeepSeek V4.1 Flash`, `Claude Opus/Sonnet 5.5`, `GPT-6/5.6`, `Gemini 4`, `Grok 4.7` on **SimBench**, **BehaviorBench**, **Twin-2K-500**, and **Oogiri-Master**.
   - Wave 2 (Open-weights GPU via Modal/vLLM): Run `OSim-8B`, `MIMESIS-4B/9B`, `UserLM-8B`, `Be.FM-1.5-4B`, `Socrates-Qwen-14B`, `Qwen3-4B/8B`, and `Anicca Manager v4/v5` on the exact same suite.
   - Wave 3 (Gated API): Request `Persimmon` API access from humans& and upgrade its cells from `published_external_receipt` to `measured_by_anicca` when granted.
5. **Wire Continuous Flywheel**: Every new Anicca Manager checkpoint or new external model release emits additive receipt JSONs -> compiler updates `model-comparison-arena.json` + `LEADERBOARD.md` -> live URL verification on `aniccaai.com/research/model-comparison`.
