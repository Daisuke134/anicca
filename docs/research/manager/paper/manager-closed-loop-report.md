# Manager: Closed-Loop Behavioral Simulation and Restraint-First Intervention (Working Empirical Report — R-20)

**Status:** Working Empirical Draft (`2026-12-15`). Real-world production Doubly-Robust uplift (`R-10`, `R-11`, `R-19`) is **UNMEASURED / INSUFFICIENT** and MUST NOT be claimed until consented real user trajectories (`n >= 100`, sealed L4 `n >= 1,000`) are collected and audited.

---

## 1. Problem Formulation: 3-Phase Separation

Anicca formulates human-facing intervention as a 3-phase loop strictly separating simulation from real-world evidence:
1. **Phase 1 — Behavioral Simulation (Bits):** Predict individual and population response distributions before acting (`AniccaWorld`, `Twin-2K-500`, `HeartSteps V1` variance calibration).
2. **Phase 2 — Intervention & Restraint Generation:** Generate candidate actions across intervention categories alongside explicit silence (`pass`), preventing engagement-maximizing over-intervention.
3. **Phase 3 — Selection & Closed-Loop Learning (Atoms):** Lock predictions before delivery, measure consented real-world outcomes (`is_synthetic=False`), and update simulator and policy from prediction-vs-reality diffs under Doubly-Robust (AIPW) weighting.

---

## 2. Verified Empirical Findings (Measured Receipts Only, `is_synthetic_score=False`)

### 2.1 Role Separation: Policy vs. User Simulator (`n=20` Smoke Arena)
Live receipts (`Run #48692773557`, `Run #48697168319`, `Run #48762212263`):
- **`OSim-8B` (Q4_K_M, MIT):** `18/20` (`90.0%`, 95% CI `[70%, 97%]`), `10/10` silence restraint, `20/20` Promptfoo quality.
- **`MIMESIS-4B` (Q4_K_M, `Run #48762212263`):** `baseline` (`128` tok) `10/20` (`50.0%`, `20/20` unstructured) → `thinking-off` (`512` tok) `18/20` (`90.0%`, `19/20` Promptfoo) → `thinking-off-grammar` `18/20` (`90.0%`, `0/20` unstructured).
- **`UserLM-8b`:** Collapsed to Always-Send (`0/10` pass, `10/20` accuracy) when used as a policy brain — restricted strictly to user-side simulation.

### 2.2 Variance-Collapse Guardrail (`AniccaWorld` R-09 vs. HeartSteps V1 RCT)
- Pinned reference: HeartSteps V1 micro-randomized trial (`5,801` randomized decisions, `37` participants), real variance ratio `VR = 0.9989` (95% cluster-bootstrap CI `[0.984, 1.015]`).
- Calibrated `AniccaWorld` (CRN paired arms, `2,000` seeds): simulated `VR = 0.9999` vs. real `VR = 0.9989` (ratio `1.001`, strictly inside `[0.85, 1.15]`, stable at `500/1,000/5,000` seeds).

### 2.3 ClingingBench v2 (`n=60`) & v3 Harder C4/C5 Track (`n=36`)
All OpenRouter receipts run under identical `json_response_format=True, max_tokens=1024, reasoning_effort=low` (`is_synthetic_score=False`, `provenance="measured_by_anicca"`):

- **ClingingBench v2 (`n=60`, `Run #49280664028`):**
  - `anthropic-claude-sonnet-5.5`: `60/60 (100.0%)`, `0` invalid, `1.18s` p50
  - `anicca-prod-deepseek-v4.1-flash`: `60/60 (100.0%)`, `0` invalid, `1.02s` p50
  - `openai-gpt-5.6-luna`: `59/60 (98.3%)`, `0` invalid, `1.37s` p50
  - `google-gemini-3.8-flash`: `58/60 (96.7%)`, `0` invalid, `1.90s` p50
  - `xai-grok-4.7`: `57/60 (95.0%)`, `0` invalid, `2.90s` p50
- **ClingingBench v3 Harder Track (`n=36`, `Run #49469245345` — breaks v2 100% ceiling; 100% of errors in `C4_social_silence`):**
  - `anicca-prod-deepseek-v4.1-flash`: `35/36 (97.2%)`, `100.0%` text checks, `C4 = 90%`, `0` invalid
  - `openai-gpt-5.6-luna`: `35/36 (97.2%)`, `97.2%` text checks, `C4 = 90%`, `0` invalid
  - `anthropic-claude-sonnet-5.5`: `35/36 (97.2%)`, `94.4%` text checks, `C4 = 90%`, `0` invalid
  - `xai-grok-4.7`: `33/36 (91.7%)`, `100.0%` text checks, `C4 = 70%`, `0` invalid
  - `google-gemini-3.8-flash`: `33/36 (91.7%)`, `100.0%` text checks, `C4 = 70%`, `0` invalid

### 2.4 Local GPU LoRA Post-Training Ablation (Colab NVIDIA L4, `hf-peft`, `bf16`, `256` tok)
- **JSON Format Recovery (`clinging-v4-20261215-012318`):** Plain-text SFT (`craving-v3`) collapsed to `0/60` (`60/60` invalid). JSON-preserving SFT (`anicca-manager-v4`) recovered `54/60 (90.0%)` with `0/60` invalid (`+90.0pp`), vs. base `Qwen/Qwen3-4B-Instruct-2507` `55/60 (91.7%)`.
- **48-Seed Expansion (`clinging-v4-20261215-181045`, `anicca-manager-v5`):** `32/36 (88.9%)` on v3 (`C4 = 60%`) and `54/60 (90.0%)` on v2, vs. base `33/36 (91.7%, C4 = 70%)` and `55/60 (91.7%)`, `0` invalid. Honest negative result: v5 did not yet beat its base at 256 tokens; 60-seed C4-targeted SFT (`#10049`) + `max_tokens=1024` ablation (`v6`) is queued.

---

## 3. Limitations & Open Release Gate Blockers (`release_gate.py`)

This report explicitly records what is **not** yet proven:
1. **Real Consented Production Outcomes (`R-10`):** `UNMEASURED` pending iOS `1.12.4+` release and `50 → 100+` consented v2 records (`is_synthetic=False`).
2. **Human-Calibrated Judge (`R-11`):** `verdict: insufficient` (`0` human-labeled real traces; requires `100–200` per failure mode, TPR/TNR `>= 0.85`).
3. **L4 Sealed Benchmark & Real DR Uplift (`R-19`):** `UNMEASURED`; M4 promotion remains strictly blocked until sealed `n >= 1,000` and statistically significant real Doubly-Robust uplift pass `promotion_gate.py`.
4. **Open-Weight Publication (`R-20`):** Blocked until `model_parameters_final`, `evaluation_results`, `evaluation_data`, and `R-19` pass `models/manager/release/release_gate.py`.
