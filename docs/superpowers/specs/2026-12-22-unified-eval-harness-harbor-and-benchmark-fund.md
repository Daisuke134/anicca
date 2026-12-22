# Anicca Unified Eval Harness (Harbor + Inspect AI + Stirrup + Managed Agents) & Benchmark Funding Spec

**Date:** 2026-12-22 JST  
**Repos:** `Daisuke134/anicca` & `Daisuke134/anicca-ops` (`simulacra-twin` strictly excluded)  
**Related Issues:** `Daisuke134/anicca-ops#2099` (社内チャット), `Daisuke134/anicca-ops#2963` (ManagerBench / Kaggle Partnership候補)

---

## 1. Core Thesis (Anicca's Moat)
Existing behavioral and agent benchmarks are fragmented across four disconnected silos:
1. **Micro** (1 person: Twin-2K-500, Centaur/Psych-101, Park 1,000 People, BehaviorBench, Rehearsals' Human Behavior Bench)
2. **Meso** (2–10 agents: SOTOPIA-RL, GovSim, Full-Press Diplomacy, Public Goods, Collaborative Intelligence, ManagerBench multi-agent handoff)
3. **Macro** (population/society emergence: SimBench, SocietyBench, TwinMarket, AgentSociety, SocioVerse2, Light Society)
4. **Live** (zero-contamination real-world outcomes: Anicca app `decision_id` interventions + ForecastBench-style future-resolving tasks)

Connecting all four levels inside **one standardized Eval Harness** (Harbor-compatible containers + unified receipt JSON + Bayesian IRT stitching + Public/Private split) creates both an uncopyable technical moat and a direct **benchmark-funded revenue & compute flywheel** (Kaggle Benchmark Fund, frontier-lab RL environment & training-data sales).

---

## 2. Exact Technical Gap Audit: What Winners Use vs. What Anicca Has vs. What Is Missing

| Layer | Winner Standard (2026) | Current Anicca State (Verified) | Missing Gap to Ship |
|---|---|---|---|
| **Fast CI Gate** | Promptfoo | `evals/promptfoo/` active (5 domains + judge calibration + error discovery) | Complete 12-cell human labeling (R-11) |
| **Harbor Task Format (Kaggle & RL)** | **`harbor-framework/harbor`**: `task.toml`, `instruction.md`, `environment/Dockerfile`, `tests/test.sh` (writes `/logs/verifier/reward.txt` or `.json`, F2P+P2P), `solution/solve.sh` (`oracle=1.0`, `nop=0.0`), **ATIF** trajectories | `#2963` has 8 synthetic cases + 3 scorer acceptance specs (**NOT RUN**, not packaged in Harbor) | Build `evals/harbor/managerbench/` with full Harbor directory layout, pass `harbor run` (`oracle=1.0`, `nop=0.0`) locally |
| **Agent Eval Abstraction** | **UK AISI Inspect AI** (`Task` / `Solver` / `Scorer` / `Sandbox` + Transcript Viewer) | Ad-hoc scripts under `anicca-ops/team/bench/` | Standardize `Task/Solver/Scorer` interface + ATIF trajectory viewer |
| **Cost & Contamination Receipts** | **Artificial Analysis `Stirrup`**: Cost/Task, TTFT, Cache Hit Rate, Public/Private Split, `<24h` new-model turnaround | `open-benchmarks.json` schema stub; `PUBLIC-PRIVATE-SPLIT.md` has **0** private holdouts | Emit unified receipt JSON (`σ ratio`, `W-distance`, MAE/Spearman, Cost/Task, TTFT, Harness digest) + create 80% private holdout split |
| **Isolated Cloud Sandbox** | **Gemini API Managed Agents** (`Interactions API`, remote Linux sandbox, `pre/post_tool_execution` hooks, ~135k compaction, egress secret proxy) + Daytona/Modal | Local Mac mini execution (RAM/swap constrained) | Offload long-horizon Meso/Macro Harbor runs to Managed Agents / Daytona / Modal; enforce deterministic guards via hooks |
| **Cross-Level Stitching** | **Epoch AI Bayesian IRT** (sparse-matrix stitching) | Per-benchmark isolated numbers in `LEADERBOARD.md` | Fit Bayesian IRT across Micro/Meso/Macro/Live without flattening individual axes |
| **Live Ground Truth** | ForecastBench / real-world `decision_id` binding | **0** real app `decision_id` bindings completed (R-10) | Bind consent-verified real interventions (iOS/Bluesky/Aside) 1-to-1 to 24h outcomes |
| **Public Benchmark UI** | Artificial Analysis / Kaggle Benchmarks | `https://aniccaai.com/open/` & `/open/rankings/` show revenue/ops only; **`/open/benchmarks/` does not exist** | Ship `/open/benchmarks/` reading `open-benchmarks.json` (4-axis view, Pareto cost-vs-score, Harness Lock badge, Public/Private badge) |

---

## 3. Kaggle $5M Benchmark Fund (Partnerships Track) — Exact Alignment with Dec 19 RFB

- **Sources:**
  - Launch post (Dec 8, 2026): `https://www.kaggle.com/blog/5m-kaggle-benchmark-fund/`
  - Startup flywheel post (Dec 9, 2026): `https://www.kaggle.com/blog/why-your-startup-should-build-a-benchmark/`
  - RFB post (Dec 19, 2026): `https://www.kaggle.com/blog/rfb-a-request-for-benchmarks/`
  - Build / Apply portal: `https://www.kaggle.com/benchmarks/build`
- **Critical Competitive Finding:** Kaggle already hosts **Rehearsals' `Human Behavior Bench`** (1,244 U.S. adults, 1,199 tasks: 239 public / 960 private, Gemini 4 Argon 80.6%), which covers **static single-turn survey preference distributions (Micro only)**.
- **Anicca's Exact Bullseye (RFB Priority #5 — *Agentic Behaviors: Safety, Swarms, Reliability*):**
  1. *Scheming, deception & reward-hacking traps*: explicitly calls out agents that **"misreport failures as successes"** → exact match to `#2963` ManagerBench (`ack / implemented / verified / shipped / unknown` verification against commit SHAs, CI logs, and independent readbacks).
  2. *Multi-agent coordination & swarms*: explicitly calls out **"merge conflicts, handoffs, peer manipulation, and oversight checks"** → exact match to `#2963` ownership-ledger handoffs + Anicca Meso simulations.
  3. *Behavioral reliability & scoped execution*: explicitly calls out **"pushing back on false premises, avoiding unrequested edits, holding up across repeated trials"** → exact match to Anicca's silence/restraint & behavioral calibration (`σ ratio`, abstention under missing evidence).
- **IP & Revenue Flywheel (`Harbor IP split`):** Publish 20% public dev set on Kaggle to make frontier labs optimize for Anicca's domain; keep 80% private holdout + RL rollout environments (`harbor` generates RL rollouts directly) for internal training and frontier-lab data/environment licensing.

---

## 4. Multi-Fund Benchmark Financing Pipeline (2026–2027)

1. **Kaggle × Google DeepMind `$5M Kaggle Benchmark Fund` (Partnerships Track)** — **APPLY NOW** (rolling review, decisions starting New Year 2027, for-profit eligible; cash + free frontier inference/compute + DeepMind FDEs + Kaggle distribution).
2. **Coefficient Giving (formerly Open Philanthropy)** — Capability Evaluations / Navigating Transformative AI (largest eval grantmaker; prior EOI window closed, monitor next RFP & approach once Harbor v1 ships).
3. **Humanity AI ($500M pooled philanthropic coalition, 2026+)** — Societal & labor impact evaluations (Macro society simulation track).
4. **Amazon Research Awards — AWS Agentic AI CFP** — Monitor next cycle (Fall 2026 closed Nov 11; up to $70k cash + $50k AWS credits; explicitly funds multi-agent systems & scalable trajectory verification).
5. **EU Horizon / AI Funding 2027 Evaluation & Dataset Calls** — Jan–Mar 2027 deadlines (€1M–€10M consortium grants if paired with EU university/research partner).

---

## 5. Immediate Execution Checklist (Owner & Team)
- [ ] Submit **Kaggle Partnerships Track** application on `https://www.kaggle.com/benchmarks/build` (founder sign-off on corporate details).
- [ ] Package `#2963` ManagerBench into **Harbor format** (`evals/harbor/managerbench/task-0001..0008/`) with `task.toml`, `instruction.md`, `environment/Dockerfile`, `tests/test.sh`, `solution/solve.sh` and verify `oracle=1.0` / `nop=0.0`.
- [ ] Ship **`/open/benchmarks/`** UI route in `Daisuke134/anicca` landing app fed by `team/bench/open-benchmarks.json`.
- [ ] Run PoC of **Gemini API Managed Agents** remote Linux sandbox + `pre_tool_execution` / `post_tool_execution` deterministic hooks.
- [ ] Complete R-10 (`decision_id` 1-to-1 live binding) and R-11 (12-cell human labeling + GTVH/Benign Violation/Suls humor SFT tags).
