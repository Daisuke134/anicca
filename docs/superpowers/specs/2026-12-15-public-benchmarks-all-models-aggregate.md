# Spec: Public-Benchmarks-First All-Models × All-Benchmarks Aggregate Arena

- **Date:** 2026-12-15 (JST)
- **Status:** Active Company Standard (Supersedes custom-benchmark-first workflow)
- **Owner:** Anicca Autonomous Flywheel (Model / Eval / Product)
- **Website Target:** `https://aniccaai.com/research/model-comparison`

## 1. Core Mandate (Why This Spec Exists)
1. **Stop inventing custom internal benchmarks as our headline arena.** External public benchmarks built by academia and industry are the shared yardstick the world trusts. Internal suites (such as `ClingingBench`) remain **internal product regression gates only**, never our primary public leaderboard.
2. **All Major Public Benchmarks × All Major Models + Aggregate Ranking.** We evaluate **every major frontier model, specialized human-behavior model, and Anicca Manager** across **all major external behavior, society, and intervention simulation benchmarks**, and publish both the full per-benchmark matrix and an **aggregate rank** showing which model is genuinely best overall.
3. **Zero Unmeasured Cells & Zero Synthetic Estimates.** Every cell in the matrix must be backed by an immutable receipt (`is_synthetic_score: false`, `provenance: "measured_by_anicca"` or verbatim cited public receipt with explicit condition tag). Unrun cells are displayed transparently as `QUEUED` until measured—never estimated or hidden.

## 2. Canonical External Benchmark Roster (3 Pillars)

| Pillar | Benchmark | Primary Source | Primary Metric (Direction) | License / Boundary |
| :--- | :--- | :--- | :--- | :--- |
| **Behavior (Individual)** | **BehaviorBench** | UMich Foreseer (`arXiv:2606.24162`) | Mean Win Rate (↑), MAE / W1 (↓) | CC BY-NC-ND 4.0 (Eval Only) |
| **Behavior (Individual)** | **Psych-101 / Centaur** | Binz et al., Nature 2025 | Choice NLL (↓), Accuracy (↑) | Academic Eval |
| **Behavior (Individual)** | **Twin-2K-500** | Toubia et al., 2025 | Individual Acc (↑), Variance Ratio / EMD | Research Eval |
| **Behavior (Individual)** | **OSim / OdySim** | CMU-LTI (`arXiv:2606.14199`) | Distribution & Choice Alignment (↑) | Per-subset license check |
| **Society (Group)** | **SimBench** | Hu et al., ICLR 2026 (`arXiv:2510.17516`) | SimBench S (`0`=uniform, `100`=perfect; ↑) | CC BY-NC-SA 4.0 (Eval Only) |
| **Society (Group)** | **SocSci210 / Socrates** | Kolluri et al., EMNLP 2025 (`arXiv:2505.10839`) | Wasserstein-1 (↓), Accuracy (↑) | Eval Only |
| **Society (Group)** | **OpinionQA** | Santurkar et al., ICML 2023 | Representativeness `1 - WD/(N-1)` (↑) | Open Eval |
| **Intervention / Causal** | **Hewitt 70-Study RCT** | Hewitt et al., Nature 2024 | Treatment-Effect Correlation `r` (↑), MAE (↓) | Academic Eval |
| **Intervention / Cultural** | **MaMe-Re & Oogiri-Master** | CyberAgent AI Lab (`arXiv:2602.15842`, `2512.21494`) | Pairwise Acc / Understanding Acc % (↑) | Eval Only |
| **Intervention / Reframing** | **PositiveReframing & CleanComedyGold** | SALT-NLP / CC-BY-4.0 | Frame/Valence Score, Human Rating MAE (↓) | Research / CC-BY-4.0 |

## 3. Canonical Model Roster (Same-Condition Evaluation)
- **Frontier APIs**: `anthropic/claude-sonnet-5.5` (or latest Claude), `openai/gpt-5.6-luna` (or latest GPT), `google/gemini-3.8-flash` / `gemini-pro`, `xai/grok-4.7`, `deepseek/deepseek-v4.1-flash`
- **Specialized Human-Behavior Models**: `Be.FM-1.5-4B`, `Centaur`, `Socrates-Qwen`, `OSim`
- **Anicca Models**: `anicca-manager-v4` / `v5+` (and its matched base control `Qwen3-4B-Instruct-2507` / `Qwen3-8B`)

## 4. Aggregate Ranking Rule (Transparent, Non-Misleading)
- Never pool raw incompatible metrics (e.g., MAE + Accuracy + SimBench S) directly.
- Compute the **Aggregate Leaderboard Rank** using **Mean Reciprocal / Normalized Percentile Rank (and Mean Win Rate across paired same-condition benchmarks)**, requiring `coverage >= 80%` of the roster to qualify for the Overall #1 badge. Always display exact per-benchmark scores alongside the aggregate.

## 5. Anti-Conflict Execution Architecture (Additive Receipts + Single Compiler)
- Every benchmark run emits **one immutable additive JSON file**: `receipts/<benchmark>__<model>__<date>.json`.
- A single deterministic compiler builds both `team/bench/LEADERBOARD.md` and the JSON payload consumed by `aniccaai.com/research/model-comparison` (eliminating multi-agent merge conflicts on shared markdown/code files).
- Every merged receipt PR auto-triggers a 1-line Telegram notification and live readback verification on `aniccaai.com/research/model-comparison`.
