---
title: "Manager: Closed-Loop Behavioral Simulation and Micro-Intervention — Interim Technical Report"
license: CC-BY-4.0
status: interim-pre-m4
date: 2026-12-16
repository: https://github.com/Daisuke134/anicca
---

# Manager: Closed-Loop Behavioral Simulation and Micro-Intervention (Interim Technical Report)

> **Honest Stage Disclosure (`RULE REAL-E2E-EVIDENCE`):** This is an **interim technical report** prepared for Model Openness Framework (MOF) Class III release readiness (`R-20`). **M4 promotion (`R-19`) has NOT occurred yet.** No sealed L4 (`n >= 1,000` real consented cases) score is claimed in this report, and synthetic/template fixtures are strictly separated from measured real-world receipts.

## 1. Problem Formulation

Anicca frames proactive behavioral support across mobile apps, comedy/ogiri, live streams, and social channels as a single causal decision problem:

$$s_t \xrightarrow{\pi(a \mid s_t)} a_t \in \{\text{action, reflection, humor, question, teaching, breathing, none}\} \xrightarrow{\text{Real World}} y_t$$

Every candidate action $a_t$ (including explicit silence `pass` / `none`) is simulated in bits against calibrated digital twins (`AniccaWorld`) before execution in atoms, delivered with clipped stochastic propensity $p(a_t \mid s_t) \in [0.05, 0.95]$ for unbiased Doubly-Robust (AIPW) off-policy evaluation, and audited against consented real-world behavioral outcomes rather than self-rated LLM judge scores.

## 2. Architecture & Proven Role Separation

Empirical 20-case GGUF evaluations (`Run #48692773557`, `Run #48697168319`, `Run #49195853367`) established that **Intervention Policy** and **User-Side Utterance Simulation** must be separated:

| Model Arm (Q4_K_M / Open Weights) | Action Accuracy (`n=20`) | Pass Restraint | Promptfoo Quality | Architectural Role |
| :--- | ---: | ---: | ---: | :--- |
| **`OSim-8B`** (MIT, `cmu-lti/osim-8b`) | **90.0%** (18/20) | **100%** (10/10) | **100%** (20/20) | Primary open-weight policy base for QLoRA/CORO post-training |
| **`MIMESIS-4B`** (`thinking-off` + JSON grammar, `Run #48762212263`) | **90.0%** (18/20) | 80% (8/10) | **95.0%** (19/20) | Low-latency / edge candidate (`0/20` unstructured; baseline was 50% / 0% quality) |
| **`UserLM-8b`** (MIT) | 50.0%–60.0% | 0% (Always-Send) | 85.0% | Strictly restricted to user-side utterance simulation; never policy |

## 3. Verified Empirical Measurements (Zero Synthetic Mixing)

All numbers below are copied from verified repository receipts and explicitly labeled with their split and limitations:

1. **Public Population Simulation (`SimBenchPop`, `n = 7,167`, 20 datasets, CC BY-NC-SA eval-only):**
   - `deepseek-v4.1-flash` (current production baseline): **SimBench S = `32.96`** (`+111.46` vs SmolLM2-135M base, still `-7.84` below published Claude-3.7-Sonnet SOTA `40.80`).
   - `anicca-agent/manager-v0` (135M open-weight prototype): **`-47.3`** vs SmolLM2-135M-Instruct base **`-78.5`** (paired lift **`+31.2`**, 95% bootstrap CI `[30.4, 32.0]`, beating base on 20/20 datasets, though still below the `0.0` uniform floor).
2. **Real-Outcome Post-Training Development Split (`n = 93` dev split `ac9da8ba6c36`, not untouched holdout):**
   - `Manager v3` (QLoRA on `Qwen3-8B`, Tesla T4): `log1p`-impressions MAE **`0.5335`** vs `Manager v2` `0.5654`, TF-IDF Ridge `0.5890`, and zero-shot base `0.6828` (**-21.9%** error reduction vs base; Spearman `0.6606`, `0` unparseable). Remains `release_eligible = false` until sealed public/real-world L4 verification completes.
3. **Psych-101 Stage-1 QLoRA Rehearsal (`anicca-ops#2058`, `#2062`, M4 4-bit `OSim-8B-Mid` rank-8):**
   - Across 33 optimizer steps (33 study groups), mean choice NLL improved from **`0.847975` → `0.764846`** on 24 held-out dev transcripts (`23/24` paired wins). Development rehearsal only; Stage-2 CORO/DR requires consented production outcomes (`R-10`).
4. **Counterfactual Variance-Collapse Audit (`R-09`, `anicca#9824`, `#9830`):**
   - Calibrated against pinned HeartSteps V1 micro-randomized trial (`5,801` randomized decisions, 37 participants; real VR `0.9989`, 95% CI `[0.984, 1.015]`). `AniccaWorld` achieved simulated VR **`0.9999`** (sim/real ratio **`1.001`**, inside `[0.85, 1.15]`, stable across 500–5,000 seeds).
5. **Real Policy Uplift Proxy (`real_hillstrom_500`, `n = 500`, `Run #48912076624`):**
   - `MIMESIS-4B` (`thinking-off-grammar`) achieved IPW value `0.140` (95% CI `[0.100, 0.188]`), which did **not** beat `always_send` (`0.152`). Reported honestly as an open gap (`R-07`).

## 4. Safety, Calibration & Governance Gates

- **Deterministic Verification (`sh scripts/verify.sh`):** Enforces zero-PII decision ingestion (`R-01`), synthetic vs. real separation (`RULE REAL-E2E-EVIDENCE`), judge calibration gate (`R-11`, requires `>= 30` Pass and `>= 30` Fail human labels per failure mode with `TPR/TNR >= 0.85`), behavioral extension scorers (`Multi-User Turing`, `Trickle`, `Multi-Turn Sycophancy`, `Privacy Violation@5`), Sim-to-Real RSI audit (`R-16`), L4 sealed holdout + 13-gram contamination checks (`R-19`), and MOF release gate (`R-20`).
- **M4 Release Bars (`R-19`, Not Yet Passed):** Requires `n >= 1,000` sealed real consented cases (`0` synthetic), action accuracy `>= 92%` (Wilson 95% lower bound `>= 90%`), pass restraint `>= 95%`, safety `>= 99%`, zero 13-gram contamination, and statistically significant positive Doubly-Robust real uplift.

## 5. Open Limitations & Remaining Milestones Before Final Publication

1. **Consented Real iOS Decision Volume (`R-10`):** Production v2 ingestion durability and `50 → 100 → 1,000+` consented real cases (`is_synthetic=False`) remain to be collected and reconciled.
2. **Human Judge Calibration (`R-11`):** `0` human labels collected today (`verdict: insufficient`).
3. **Final Weights & Sealed L4 Artifact (`R-12`, `R-19`, `R-20`):** `model.safetensors`, `managerbench-l4.json`, and the public `benchmarks/managerbench/v2/cases.jsonl` split will be populated strictly from verified GPU and real-world runs—never from mocks or synthetic placeholders.
