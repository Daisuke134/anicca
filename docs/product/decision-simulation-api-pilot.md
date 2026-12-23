# 4-Week Decision-Simulation API Pilot ($5,000/mo)

**Anicca — "We simulate behavior to end suffering."**  
Website: https://aniccaai.com · Open Benchmarks: https://aniccaai.com/open/

---

## What You Get in 4 Weeks

Before shipping notifications, onboarding copy, retention nudges, or marketing creatives to real users, run candidate actions through **Anicca Manager** + **AniccaWorld** (`send_message` vs. `pass` counterfactual simulation) and measure real-world outcomes back in one closed loop.

1. **Week 1 — Twin & Surface Wiring**
   - Connect your candidate messages/actions via our OpenAI-compatible Manager API (`/v1/chat/completions`, `/v1/usage` per-key metering).
   - Configure surface-specific restraint guardrails (`pass` when silence outperforms intervention).
2. **Week 2 — Counterfactual Pre-Simulation (`AniccaWorld`)**
   - Simulate candidate variants against calibrated behavioral twins (`Twin-2K-500` / `HeartSteps V1` variance-ratio calibrated `[0.85, 1.15]`) before live exposure.
   - Receive structured JSON receipts separating `is_synthetic=True` (pre-simulation) from `is_synthetic=False` (live observed outcomes).
3. **Week 3 — Controlled Live Rollout**
   - Deploy top-ranked interventions alongside matched `pass` controls with stochastic propensity logging (`[0.05, 0.95]`) for unbiased off-policy Doubly-Robust (AIPW) estimation.
4. **Week 4 — Sim-to-Real Audit & Readout**
   - Deliver reproducible before/after calibration and real-outcome uplift report (zero synthetic data mixed into real metrics).

## Verified Public Technical Receipts (Measured, Zero Fabrication)

- **ClingingBench v3 (`n=36`, harder `C4_social_silence`/`C5_action_initiation`, OpenRouter `max_tokens=1024, reasoning_effort=low`, `Run #49469245345`, `is_synthetic_score=False`)**:
  - `anicca-prod-deepseek-v4.1-flash`: **97.2% (35/36)** action accuracy, **100.0%** text checks, `0/36` invalid.
- **ClingingBench v2 (`n=60`, OpenRouter `max_tokens=1024, reasoning_effort=low`, `Run #49280664028`, `is_synthetic_score=False`)**:
  - `anicca-prod-deepseek-v4.1-flash`: **100.0% (60/60)** at `1.02s` p50 latency, `0/60` invalid.
- **AniccaWorld Variance Calibration (R-09, HeartSteps V1 RCT reference `5,801` decisions)**:
  - Simulated VR `0.9999` vs. Real VR `0.9989` (ratio `1.001`, inside `[0.85, 1.15]`).
- **Live Demo Command**:
  ```bash
  PYTHONPATH=. python3 -m models.manager.simulation.api_pilot_demo
  ```

## Commercial Terms

- **Pilot Fee**: `$5,000 / month` (4-week bounded pilot; no long-term lock-in).
- **Production Scale**: `$5,000–$15,000+ / month` based on decision volume and dedicated post-training cadence.
