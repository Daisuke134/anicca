# Spec: Connect the Dots — Public-Benchmarks-First All-Models × All-Benchmarks Aggregate Arena

- **File Path:** `docs/superpowers/specs/2026-12-15-public-benchmarks-all-models-aggregate.md`
- **Date:** 2026-12-15 (JST)
- **Status:** Active Company Standard (Supersedes custom-benchmark-first workflow)
- **Owner:** Anicca Autonomous Flywheel (Model / Eval / Product)
- **Website Target:** `https://aniccaai.com/research/model-comparison`

## 1. Core Principle: Connect the Dots & Fill What's Missing (Never Reinvent the Wheel)
1. **Do NOT reinvent custom internal benchmarks or bespoke eval runners.** Our job is to **connect what already exists** (published external benchmark results + open-source evaluation harnesses) and **fill only what is genuinely missing**.
2. **Exact Market Gap Verified (2026-12-15)**:
   - **BenchLM (`benchlm.ai`)** aggregates 879 general LLM benchmarks across 223 models using published third-party results with explicit provenance and confidence intervals.
   - **However, BenchLM explicitly EXCLUDES human-behavior simulation from its overall ranking** (its `Human Behavior Bench` mirror covers only 13 models on Kaggle U.S. survey agreement and is display-only, excluded from the scoring formula) and does **not** unify **UMich BehaviorBench, SimBench (ICLR 2026), SocSci210 / Socrates, Psych-101 / Centaur, Twin-2K-500, OSim, OpinionQA, Hewitt 70-Study RCT, MaMe-Re, or Oogiri-Master**.
   - **Anicca fills this exact gap**: we build the **BenchLM for Human Behavior, Society & Intervention Simulation** — connecting published receipts + running missing models via standard open-source harnesses (**UK AISI Inspect AI / Inspect Evals**, **EleutherAI `lm-evaluation-harness`**, **Stanford HELM / LightEval**) and filling only the missing causal-intervention & Anicca Manager cells.
3. **Internal Suites Are Regression Gates Only**: Internal suites (e.g., `ClingingBench`) remain internal app QA/regression tests, never our headline public benchmark.

## 2. Canonical External Benchmark Roster (3 Pillars — Connect First, Run Missing Cells)

| Pillar | External Public Benchmark | Source / Existing Harness | Primary Metric (Direction) | License / Boundary |
| :--- | :--- | :--- | :--- | :--- |
| **Behavior (Individual)** | **BehaviorBench** | UMich Foreseer (`arXiv:2606.24162`, `umich-foreseer/behaviorbench_eval`) | Mean Win Rate (↑), MAE / W1 (↓) | CC BY-NC-ND 4.0 (Eval Only) |
| **Behavior (Individual)** | **Psych-101 / Centaur** | Binz et al., Nature 2025 | Choice NLL (↓), Accuracy (↑) | Academic Eval |
| **Behavior (Individual)** | **Twin-2K-500** | Toubia et al., 2025 | Individual Acc (↑), Variance Ratio / EMD | Research Eval |
| **Behavior (Individual)** | **OSim / OdySim** | CMU-LTI (`arXiv:2606.14199`, HF `cmu-lti/osim-post-training`) | Distribution & Choice Alignment (↑) | Per-subset license check |
| **Society (Group)** | **Human Behavior Bench** | Kaggle Benchmarks (mirrored on `benchlm.ai`) | 1 − TVD Agreement % (↑) | Published Mirror + Eval |
| **Society (Group)** | **SimBench** | Hu et al., ICLR 2026 (`arXiv:2510.17516`, `pitehu/SimBench_release`) | SimBench S (`0`=uniform, `100`=perfect; ↑) | CC BY-NC-SA 4.0 (Eval Only) |
| **Society (Group)** | **SocSci210 / Socrates** | Kolluri et al., EMNLP 2025 (`arXiv:2505.10839`) | Wasserstein-1 (↓), Accuracy (↑) | Eval Only |
| **Society (Group)** | **OpinionQA** | Santurkar et al., ICML 2023 (`tatsu-lab/opinions_qa`) | Representativeness `1 - WD/(N-1)` (↑) | Open Eval |
| **Intervention / Causal** | **Hewitt 70-Study RCT** | Hewitt et al., Nature 2024 | Treatment-Effect Correlation `r` (↑), MAE (↓) | Academic Eval |
| **Intervention / Cultural** | **MaMe-Re & Oogiri-Master** | CyberAgent AI Lab (`arXiv:2602.15842`, `2512.21494`) | Pairwise Acc / Understanding Acc % (↑) | Eval Only |
| **Intervention / Reframing** | **PositiveReframing & CleanComedyGold** | SALT-NLP / CC-BY-4.0 | Frame/Valence Score, Human Rating MAE (↓) | Research / CC-BY-4.0 |

## 3. Canonical Model Roster (All Models Compared)
- **Frontier APIs**: Claude (Opus/Sonnet/Fable), GPT (6.x / 5.6), Gemini (4 / 3.8 / 3.1 Pro), Grok 4.7, DeepSeek v4.1
- **Specialized Human-Behavior Models**: `Be.FM-1.5-4B`, `Centaur`, `Socrates-Qwen`, `OSim`
- **Anicca Models**: `anicca-manager` (v4/v5+) + matched base control (`Qwen3-4B` / `Qwen3-8B`)

## 4. Aggregate Ranking Rule (BenchLM-Grade Provenance + Transparency)
- Every cell carries explicit provenance (`measured_by_anicca` or `published_external_receipt` with exact source URL, task version, and evaluation date — never mixing unverified estimates).
- Never average raw incompatible units directly. Compute **Aggregate Rank** via **Mean Normalized Percentile Rank + Mean Pairwise Win Rate** across all paired external benchmarks, displaying confidence intervals, source count, and coverage % (requiring `>= 80%` coverage for the Overall #1 badge).

## 5. Anti-Conflict Execution Architecture (Additive Receipts + Single Compiler)
- Every benchmark ingestion or run emits **one immutable additive JSON file**: `receipts/<benchmark>__<model>__<date>.json`.
- **Execution Harness Reuse**: Wrap existing open-source harnesses (**Inspect AI**, **`lm-evaluation-harness`**, **LightEval**, official benchmark scorers) rather than rewriting evaluation logic.
- A single deterministic compiler builds both `team/bench/LEADERBOARD.md` and the live JSON feed for `aniccaai.com/research/model-comparison`, auto-posting a 1-line Telegram alert and running live URL readback verification on every merge.
