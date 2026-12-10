# Spec 2: Adaptive Multi-fidelity Manager Probability Engine & Factorial Intervention Simulator

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Status:** Draft (obra/superpowers Spec-First)
- **Scope:** `models/manager/simulation/` (`multifidelity.py`, `factorial_society.py`)
- **Motivation:** In Anicca's 768-world / 1,920,000-event Factorial Social Influence experiment, uniform 5-point linear interpolation (`{0, 0.25, 0.5, 0.75, 1.0}`) against direct Manager forward passes on held-out midpoints (`{0.125, 0.375, 0.625, 0.875}`) exhibited **MAE = 5.36pt** (max error **13.79pt**) — larger than the measured Information Effect itself (**+3.10pt**). To simulate both macro societies and counterfactual interventions `do(a)` reliably at 1M+ event scale without prohibitive GPU cost, Anicca needs an adaptive multi-fidelity probability engine with provable error bounds and online high-fidelity fallback.

## 1. Core Design

### 1.1 Shape-Preserving Monotone Cubic Surrogate (`PchipSurface`)
- Uses Fritsch–Carlson monotone cubic Hermite interpolation (PCHIP) over queried oracle knots `(x_i, p_i)` with `x_i in [0, 1]` and `p_i in [0, 1]`.
- Guarantees:
  - Exact reproduction at every queried oracle knot (`|f(x_i) - p_i| < 1e-9`).
  - Zero spline overshoot (`f(x) in [0, 1]` for all `x in [0, 1]`), even on steep threshold/tipping-point social influence curves.
  - Strictly preserves local monotonicity between adjacent knots.

### 1.2 Adaptive Refinement & High-Fidelity Fallback (`AdaptiveMultiFidelityEngine`)
- Maintains an independent cached knot table per slice key `(persona_type, order, intervention_id)`.
- **Coarse Warm-Start:** Initializes each slice with coarse knots (default `(0.0, 0.25, 0.5, 0.75, 1.0)`).
- **Curvature-Driven Adaptive Refinement (`refine_slice`):**
  - Scores each interval `[x_i, x_{i+1}]` by an explicit local error proxy combining interval width `h_i = x_{i+1} - x_i` and local second-derivative / slope-change curvature `|s_{i+1} - s_i|` (plus boundary slope steepness).
  - Queries the real high-fidelity oracle (`oracle_fn(slice_key, x)`) at the midpoint of the highest-uncertainty interval until either `max_interval_uncertainty <= target_tol` or `slice_oracle_calls >= max_oracle_calls`.
- **Online High-Fidelity Fallback (`predict`):**
  - At simulation time, if a query `x` falls inside an interval whose estimated uncertainty exceeds `fallback_tol` and budget remains, the engine invokes `oracle_fn` directly, caches the exact probability at `x`, and updates the surrogate online.
  - Every oracle call is memoized by `(slice_key, round(x, 9))` so duplicate forward passes never occur.
- **Multi-Fidelity Audit (`audit_surface`):**
  - Evaluates held-out test points (default `(0.125, 0.375, 0.625, 0.875)`) directly against `oracle_fn` without leaking test points into the surrogate, returning `mae`, `max_error`, `linear_baseline_mae`, `linear_baseline_max_error`, and `oracle_calls`.

### 1.3 2×2 Factorial Social Influence & Counterfactual Intervention Simulator (`factorial_society.py`)
- Implements deterministic, seeded multi-agent artificial market / society worlds across 4 factorial conditions:
  - **Condition A (`info=False, exposure=False`):** Popularity info fixed at `0.5`, uniform exposure.
  - **Condition B (`info=True, exposure=False`):** Real popularity info, uniform exposure.
  - **Condition C (`info=False, exposure=True`):** Popularity info fixed at `0.5`, popularity-weighted exposure.
  - **Condition D (`info=True, exposure=True`):** Real popularity info, popularity-weighted exposure.
- Computes exact 2×2 decomposition:
  - $E_{\mathrm{info}} = \frac{(Y_{10} - Y_{00}) + (Y_{11} - Y_{01})}{2}$
  - $E_{\mathrm{exposure}} = \frac{(Y_{01} - Y_{00}) + (Y_{11} - Y_{10})}{2}$
  - $E_{\mathrm{interaction}} = Y_{11} - Y_{10} - Y_{01} + Y_{00}$
  - Both selection/download rate and Gini concentration across items.
- **Counterfactual Intervention `do(a)` Evaluation (`compare_interventions`):**
  - Runs baseline `do(a_0)` vs. candidate intervention `do(a_1)` (e.g., exposure dampening, diversity boost, or mindful nudge modifying the exposure/info policy or Manager slice) under **Common Random Numbers (CRN)** across identical world seeds.
  - Returns paired mean uplift $\Delta$ and deterministic 95% bootstrap confidence interval `[ci_low, ci_high]`.

## 2. Hard Verification Gates (G1–G5)

- **G1 (Bounds & Knot Exactness):** `PchipSurface` reproduces every queried knot within `1e-9` and never overshoots `[0, 1]` on steep step/tipping curves.
- **G2 (Multi-Fidelity Accuracy vs. 5-Point Linear Baseline):** On steep nonlinear social-influence curves where 5-point linear interpolation has `MAE > 0.05` (`5pt`) and `max_error > 0.12` (`12pt`), `AdaptiveMultiFidelityEngine` achieves `MAE < 0.015` (`1.5pt`) and `max_error < 0.03` (`3.0pt`) within a bounded oracle budget (`<= 11` calls per slice), with zero duplicate oracle calls.
- **G3 (Online Fallback & Bit-Exact Determinism):** Queries in high-uncertainty intervals trigger online fallback once and cache the result; identical seeds yield bit-for-bit identical factorial and intervention outputs.
- **G4 (2×2 Factorial Math & CRN Counterfactual Intervention):** Verifies exact algebraic identities for $E_{\mathrm{info}}$, $E_{\mathrm{exposure}}$, $E_{\mathrm{interaction}}$, Gini calculation, and paired CRN uplift with 95% bootstrap CI showing a diversity/exposure intervention reduces Gini concentration on the same seeds.
- **G5 (Zero Regression):** All existing tests in `models/manager/product/tests/` plus all new tests in `models/manager/simulation/tests/` pass cleanly.
