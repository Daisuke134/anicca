# Spec 4: Unified Eval Engineering Architecture & Promptfoo 5-Pillar Suite

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Status:** Draft (obra/superpowers Spec-First)
- **Scope:** `evals/promptfoo/` + `.github/workflows/promptfoo-evals.yml`
- **Frameworks Synthesized:**
  1. **Hamel Husain (`ai-evals-course/evals-skills`):** Trace-first `error-discovery` → `write-code-eval` (deterministic) → `write-judge-prompt` → `validate-evaluator` (TPR/TNR calibrated against human labels).
  2. **LangChain (`Towards Automating Eval Engineering`, Jul 2026):** `mine traces → identify failure → build eval → improve harness/model → rerun` with containerized/reproducible verifiers.
  3. **OpenAI (`Testing Agent Skills Systematically with Evals` & `Evaluation best practices`, 2026):** 4-axis skill grading (**Outcome / Process / Style / Efficiency**) + **Promptfoo** CI/CD regression gates (`--fail-on-error`).
  4. **Loop Engineering (`arXiv:2608.21884v1`, Aug 2026):** Hourly 24/7 loop bounded by machine-checkable stop conditions, persistent state, tiered cadence (fast deterministic hourly vs. heavy LLM-judge/GPU on PR/nightly), and strict human escalation boundaries.

## 1. The 5 Anicca Eval Pillars (Covering Distribution → Revenue → Model → Product → Skills)

| Pillar | What It Prevents | Deterministic Code Gates (`$0`, Hourly) | Calibrated LLM-Judge / Live Human Gate (PR / Nightly) |
| :--- | :--- | :--- | :--- |
| **1. Socials Distribution** | Unverified "validated/societal sim" claims, AI slop, weak hooks, character-limit violations | Forbidden unverified claims (`100%`, `scientifically proven`, `validated societal simulation` before M4), length bounds, zero AI clichés | Hook strength & audience-reaction rubric calibrated against real X engagement & `OGIRI-TRACKER.md` |
| **2. Revenue / Paywall / Offer** | Deceptive urgency, missing price transparency, dark patterns, off-brand medical/therapy claims | Clear pricing/trial terms check, zero fake-scarcity / guaranteed-cure claims, single clear CTA | Conversion clarity rubric calibrated against real paywall conversion funnel (`E2E-ANICCA-FUNNEL`) |
| **3. Model & Simulation** | Mode collapse, PII leakage, propensity corruption, interpolation drift (`>1.5pt`) | Spec 1 PII firewall & propensity math, Spec 2 PCHIP midpoint error `<1.5pt`, Spec 3 DR `real_cases >= 100` gate | Tier 1–3 benchmarks (`ManagerBench`, `SimBench`, `SocSci210`, `Twin-2K-500`) |
| **4. Product / Companion UX** | Preachy lectures, generic AI phrasing (`As an AI...`), mixed EN/JA, zero actionable step | `test_text_quality.py` rules (zero AI disclaimers, zero markdown bolding in push/chat, concise length, 1 gentle concrete step) | Empathy + non-preachy tone rubric calibrated against real `benefit_check` outcomes |
| **5. Agent / Skill Reliability** | Skill non-triggering, thrashing, silent regressions on autonomous hourly runs | OpenAI 4-axis check: **Outcome** (tests green), **Process** (spec + receipt present), **Style** (no raw paths/secrets), **Efficiency** (bounded tool/token budget) | Trace audit (`eval-audit` / `error-discovery`) weekly on agent trajectories |

## 2. Optimal Autonomous Loop Frequency Architecture

Empirical loop-engineering guidance (2026): **hourly 24/7 works when and only when you separate fast deterministic checks from expensive LLM/GPU runs**:
- **Every 1 hour (24/7, `$0` LLM cost):** Run deterministic Tier-0 tests (`models/manager/` + `evals/promptfoo/` deterministic suite), check GitHub PR/Issue deltas, advance **at most 1 small TDD Draft PR** if a concrete failure or queued task exists, otherwise exit cleanly (`no-op`).
- **On every PR (Event-driven CI):** Run `npx promptfoo@latest eval -c evals/promptfoo/promptfooconfig.yaml --fail-on-error` + pytest.
- **Daily / Nightly:** Run calibrated LLM-as-Judge rubrics + red-teaming (`promptfoo redteam`) + social/revenue trace mining (`error-discovery`).
- **Weekly / Milestone (GPU):** Run Manager QLoRA post-training + Tier 1–3 benchmarks + `LEADERBOARD.md` update.

## 3. Hard Verification Gates (G1–G4)

- **G1 (Promptfoo Config Validity):** `evals/promptfoo/promptfooconfig.yaml` is valid YAML with providers, prompts, and test cases covering all 5 pillars (`socials`, `revenue`, `model`, `product`, `agent_skill`).
- **G2 (5-Pillar Deterministic Grader):** `evals/promptfoo/anicca_eval_provider.py` passes every positive golden fixture and fails every negative/regression fixture across all 5 pillars (catching unverified claims, dark patterns, AI disclaimers, PII leaks, and missing receipts).
- **G3 (CI Workflow Readiness):** `.github/workflows/promptfoo-evals.yml` runs both pytest verification and `promptfoo eval --fail-on-error` on PRs and nightly schedules.
- **G4 (Zero Regression):** All existing `models/manager/product/tests/` + new `evals/promptfoo/test_promptfoo_evals.py` pass cleanly.
