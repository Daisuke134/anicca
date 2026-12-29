# Spec 1: Micro Causal Intervention Loop & ManagerBench Intake

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Status:** Draft Spec (Superpowers Spec-First / Eval-Driven)
- **Target Repo:** `Daisuke134/anicca`
- **Linked Issues:** `#9513` (Chapter20 producer-to-ManagerBench intake gap), `#9562` (per-turn outcome logging & consented export), `#9566` (intervention decision logging across all surfaces)
- **Related Strategy / Eval Docs:** `anicca-ops/team/MISSION-SIMULATION.md`, `anicca-ops/team/STRATEGY.md`, `anicca-ops/team/research/SIM-EVAL-SUITE.md`, `anicca-ops/team/bench/LEADERBOARD.md`

---

## 1. Problem Statement & Why This Is the #1 Bottleneck

Anicca's mission is to build **Manager**, an open-weight behavioral foundation model that simulates individuals and societies under candidate interventions `do(a)` and delivers the intervention that reduces suffering.

Right now, **`ManagerBench` has 0 real Anicca app intervention cases**. All existing causal uplift measurements (MG-06) rely on a public email proxy (Hillstrom), and the Chapter20 synthetic probe accepted **0/3 rows** (`#9513`). Auditing the actual codebase in `models/manager/product/` reveals **five concrete architectural gaps** that prevent closed-loop causal learning:

1. **Conflated Propensity Semantics (`decision_records.py`):**
   `ingest()` currently validates only a single scalar `stimulus.assigned_probability`. It has no `treatment_assigned` boolean (`send` vs. `no-send`), no `binary_send_probability` ($P(\text{send})$), and no full `candidate_probabilities` vector ($q(a \mid \text{send})$). For example, when candidates have $q = [0.4, 0.3, 0.3]$ and $P(\text{send}) = 0.7$, substituting chosen candidate $q$ for binary treatment propensity biases Weighted & Centered Least Squares (WCLS) and Doubly-Robust off-policy evaluation (OPE).
2. **`no-send` Control Decisions Are Silently Dropped (`export_cases.py`):**
   `reaction_label()` requires `delivered = any(o['event'] == 'notification_delivered')`. Consequently, every `no-send` control decision (`treatment_assigned = False`) receives `label = None ('delivery_unconfirmed')` and is excluded from learning. Without control-arm outcomes, true causal uplift $\mathbb{E}[Y \mid S_t, \text{do}(\text{send})] - \mathbb{E}[Y \mid S_t, \text{do}(\text{no-send})]$ cannot be estimated.
3. **Missing Consent, Availability & Pre-Decision Provenance Gates (`#9513`, `#9562`):**
   Neither `decision_records.py` nor `export_cases.py` enforces `consent.research_data == True`, `available == True`, or pre-decision `personal_history` / `persona_version` provenance hashes. Unconsented rows must be structurally blocked from entering any export or benchmark.
4. **No Pre-Delivery Simulation Forecast Logged (`SIMULATE BEFORE REALITY`):**
   Decisions do not record Manager's pre-delivery counterfactual predictions (`sim_predictions`: predicted response probability for each candidate and for `no-send`). Without freezing predictions *before* reality unfolds, we cannot measure calibration error (Brier / ECE / MAE) or feed simulation residuals back into Manager post-training.
5. **Conflation of Engagement Proxy with Suffering Reduction (`export_cases.py`, `#9513`, `STRATEGY.md`):**
   `reaction_label()` maps `app_opened` to `0.5` (`engaged_in_window`). Opening an app is an engagement proxy, **not** proof of participant benefit or reduced suffering (dukkha / craving). The schema must strictly separate `proximal_engagement` from `participant_benefit` / `suffering_delta`.

---

## 2. Architecture & Data Flow

```
[Surface: home | push | chat | poyo_tap]
        │
        ▼  (1) Freeze Pre-Decision State S_t (consent, available, persona_version, history_hash)
[Manager Policy Engine]
        │  - Evaluates candidate set A = {no_send, a_1, ..., a_k}
        │  - Produces pre-delivery counterfactual forecasts P_hat(Y | S_t, do(a))
        │  - Samples binary send ~ Bernoulli(p_send), p_send ∈ [0.05, 0.95] (or deterministic flag)
        │  - If send=True, samples action a* ~ q(a | send)
        ▼  (2) Durable Write BEFORE Display (decision_records.py -> journal.jsonl)
[intervention_decided record]
        │
        ▼  (3) Delivery & Observation Window (WINDOW_SEC = 1800 default, configurable)
[Follow-up Events: delivered / shown / opened / replied / thumbs / dismissed / benefit_check]
        │  - Preserves no-send outcomes (evaluated over the same window without requiring delivery)
        │  - Preserves missingness (never silently imputes 0 for open windows or lost callbacks)
        ▼  (4) Read-Only Consented Projection (export_cases.py -> ManagerBench JSONL)
[ManagerBench Intake Gate]
        │  - Hard filter: consent.research_data == True AND synthetic == False (for real-case counter)
        │  - Zero PII assertion (no raw message text, name, email, phone, DOB)
        ▼
[WCLS / Doubly-Robust OPE + Calibration Eval + Simulation-Informed Post-Training]
```

---

## 3. Canonical Data Contract (v2 Schema)

iOS sends `X-Anicca-Record-Scope: account-v2` on member uploads from its per-account
queue, including decisions, observations and consent withdrawals. The relay contract
is in [MINIMAL_RELAY.md](../../../products/anicca-products/apps/api/MINIMAL_RELAY.md#signed-in-decision-records-and-withdrawal).

For members, the optional research switch controls collection on this
device. Turning it off stops local recording and discards unsent study
data. It never creates or cancels a withdrawal. Default off does not
establish whether the account has records elsewhere.

Offer a separate account-wide withdrawal in the menu even on a fresh
install with the switch off. Explain in all six locales that the request
applies across devices once received and cannot be undone. Allow cancel.
Only an explicit confirmation for the same signed-in member and login
generation can queue it. Guests and unresolved identities cannot use this
action. Preserve guest case withdrawals. Distinguish pending delivery from
confirmed withdrawal, keep pending requests until matching acknowledgment,
and block re-enrollment in either state.

With local cases, keep the existing case-specific withdrawal events.
Without them, a confirmed member withdrawal queues one v2
`consent_revoked` event with reserved `case_id` `account-withdrawal`
and no `delivery_id`. Only the authenticated owner determines the scope.
The marker creates no decision, delivery, outcome or history entry.

### 3.1 `intervention_decided` Record (`models/manager/product/decision_records.py`)

Every decision point on `home`, `push`, `chat`, or `poyo_tap` MUST emit one immutable, replay-safe record **before** any UI/push delivery occurs.

| Field | Type | Required | Contract / Validation Rule |
|---|---|---|---|
| `record_id` | `str` (64-char hex) | Yes | Deterministic idempotency key; conflicting replay raises `ValueError` |
| `case_id` | `str` (non-empty) | Yes | Stable join key across decision, delivery, exposure, and outcome |
| `person_id` | `str` (hashed) | Yes | Pseudonymous salted hash (`owner`); raw user IDs/PII forbidden |
| `delivery_id` | `str \| null` | Conditional | Required non-empty when `treatment_assigned=True`; `null` allowed when `treatment_assigned=False` (`no-send`) |
| `surface` | `enum` | Yes | One of `home`, `push`, `chat`, `poyo_tap` |
| `decision_point_at` | `float` (Unix UTC) | Yes | Timestamp when decision was made |
| `available` | `bool` | Yes | Whether participant was eligible/available at decision time; `False` rows excluded from OPE |
| `consent` | `object` | Yes | `{"simulation": bool, "research_data": bool, "consent_version": str}` |
| `personal_history` | `object` | Yes | Pre-decision provenance `{"persona_version": str \| null, "history_hash": str, "prior_turns_count": int}` with **zero raw text/PII**. iOS hashes the persona version, prior turn count and sorted question–answer pairs defined by the onboarding choices, scenarios and interview choices or scales. Exclude free input, unknown keys and values invalid for their question before hashing. |
| `treatment_assigned` | `bool` | Yes | Binary treatment indicator (`True` = send intervention, `False` = `no-send` control) |
| `assigned_probability` | `float` | Yes | **Binary treatment propensity** $P(\text{treatment\_assigned} = \text{actual})$. For `q=[0.4, 0.3, 0.3]` with `P(send)=0.7`: `0.7` if sent, `0.3` if no-send. Strictly in `(0, 1]`; stochastic policy clipped to `[0.05, 0.95]` |
| `policy_mode` | `enum` | Yes | `stochastic` or `deterministic` (if `deterministic`, `assigned_probability == 1.0` and marked non-OPE-eligible) |
| `candidate_ids` | `list[str]` | Yes | Full ordered list of candidate intervention IDs considered (excluding or explicitly marking `no_send`) |
| `candidate_probabilities` | `dict[str, float]` | Yes | Conditional probability $q(a \mid \text{send})$ over `candidate_ids`; values finite, `>= 0`, sum to `1.0 ± 1e-6` |
| `chosen_action_id` | `str \| null` | Yes | Selected intervention ID (must be in `candidate_ids`) when `treatment_assigned=True`, or `"no_send"` when `False` |
| `intervention_type` | `str` | Yes | `affirmation \| humor \| practical_step \| reflection \| breathing \| comfort \| no_send \| other` |
| `sim_predictions` | `dict[str, float] \| null` | Recommended | Pre-delivery Manager predicted outcome probability per candidate + `"no_send"` (enables Brier/ECE calibration audit) |
| `policy_version` | `str` | Yes | Exact Manager / policy version identifier |
| `backend` | `str` | Yes | Execution backend (`manager-v1`, `manager-v3`, `local_rule`, etc.) |
| `fallback` | `bool` | Yes | `True` if fallback policy executed instead of primary Manager model |
| `is_synthetic` | `bool` | Yes | `True` for test/probe fixtures; **hard-blocked from real-case counts** |

### 3.2 Outcome & Missingness Semantics (`models/manager/product/export_cases.py`)

We explicitly decouple **Delivery**, **Proximal Engagement**, **Participant Benefit**, and **Missingness**:

1. **When `treatment_assigned == True` (Sent arm):**
   - Delivery unconfirmed (`notification_delivered` / `shown` missing): `proximal_outcome = None`, `outcome_status = "delivery_unconfirmed"` (never silently imputed as `0.0`).
   - Delivery confirmed, window still open (`now < decision_point_at + outcome_window_sec`): `proximal_outcome = None`, `outcome_status = "window_open"`.
   - Delivery confirmed, window closed:
     - `proximal_engagement`: `1.0` (`replied` / `completed_step` / `thumbs_up`), `0.5` (`opened` / `saved` / `shared`), `0.0` (`skipped` / `thumbs_down` / `no_reaction_after_delivery`).
     - `participant_benefit`: Separate field (`float | None`, e.g., self-reported calm/distress delta or habit completion). **Never populated from `app_opened`.**
2. **When `treatment_assigned == False` (`no-send` control arm):**
   - Delivery is **not required** (by definition nothing was sent).
   - If `now < decision_point_at + outcome_window_sec`: `outcome_status = "window_open"`, `proximal_outcome = None`.
   - Once the window closes, set `control_observed` for a recorded interaction or `control_unobserved` otherwise. A separate, explicit participant rating (including zero) can be scored against a reviewed pre-action benefit forecast in either case, subject to consent for this use. Never substitute it for missing engagement or exposure. Conflicting latest ratings at the same instant set `benefit_conflict` and leave both benefit endpoints unknown. A newer unambiguous response resolves the conflict. No new forecasting policy or consent version is approved here.
3. **Consent Revocation & Export Hard Gate:**
   - Any row with `consent.research_data != True` or revoked consent timestamp MUST be skipped by `export_cases()` and logged only as an aggregate exclusion count (`excluded_no_consent`).
   - Any row with `is_synthetic == True` MUST be emitted only when `--include-synthetic` is explicitly passed, and NEVER counted toward real ManagerBench cases.
4. **PII Firewall:**
   - Exported rows are checked against a strict allowlist of schema keys plus regex PII guards (email, phone, raw free-text fields rejected).

---

## 4. Verification & Hard Eval Gates (Superpowers TDD / Eval-Driven)

Before any PR implementing this spec can leave Draft / merge, ALL gates below must pass with logged receipts under `.superpowers/sdd/2026-12-10-micro-intervention-loop/`:

| Gate ID | Verification Check | Hard Pass Criterion |
|---|---|---|
| **G1 — Propensity Math** | Unit test: `q = {"a": 0.4, "b": 0.3, "c": 0.3}`, `P(send) = 0.7` | Sent arm logs `assigned_probability == 0.7` (NOT `0.4`/`0.3`); `no-send` arm logs `assigned_probability == 0.3`; invalid sum or out-of-range raises `ValueError` |
| **G2 — Chapter20 Intake** | Replay the 3-draw synthetic fixture (`#9513`) through `ingest()` → `export_cases()` | **3/3 synthetic rows accepted** with complete provenance (`case_id`, `available`, `personal_history`, `treatment_assigned`, `assigned_probability`, `proximal_outcome`), while real-case count remains **0** |
| **G3 — Negative Controls** | Negative control test suite (`#9513`) | Rejects/handles: (a) missing required fields, (b) conflicting replay, (c) late/out-of-window events, (d) duplicate events, (e) `no-send` control preservation, (f) `research_data=False` / revoked consent excluded 100%, (g) PII field injection rejected |
| **G4 — Proxy vs. Benefit** | Schema & label assertion test | `app_opened` NEVER populates `participant_benefit`; `no-send` control rows report engagement independently of ratings after window close |
| **G5 — Regression Safety** | Full existing test suite in `models/manager/product/tests/` | 100% existing tests PASS (zero regressions on legacy rows) |

---

## 5. Implementation Plan (File-by-File)

1. **`models/manager/product/decision_records.py`:**
   - Extend `ingest()` with v2 contract validation (`case_id`, `surface`, `available`, `consent`, `personal_history`, `treatment_assigned`, binary `assigned_probability`, `candidate_ids`, `candidate_probabilities`, `policy_mode`, `sim_predictions`, `is_synthetic`) while maintaining backward compatibility for legacy v1 records.
2. **`models/manager/product/export_cases.py`:**
   - Add `no-send` control-arm outcome evaluation (`control_observed` or `control_unobserved`), separate `proximal_engagement` vs. `participant_benefit`, enforce `consent.research_data == True` and `--include-synthetic` boundary, and add PII allowlist verification.
3. **`models/manager/product/tests/test_micro_intervention_loop.py`:**
   - Write TDD test suite covering Gates G1–G5 first (verify failure before implementation, then verify 100% pass after).
4. **`.superpowers/sdd/2026-12-10-micro-intervention-loop/verification-report.md`:**
   - Record exact pytest/unittest outputs, Chapter20 3/3 synthetic intake proof, and negative control results.

---

## 6. Non-Goals & Safety Boundaries

- No real user data or production telemetry is committed to public GitHub (`Daisuke134/anicca`).
- No forced enrollment or covert manipulation: `consent.research_data` defaults to `False` unless explicitly granted.
- Does not claim real-world policy efficacy until ≥100 source-verified real consented outcome rows exist (`#9562`).

### R07 prospective research decisions

The research worker calls `forecast_trial.issue_decision` with a person, a fresh case, surface and reviewed policy. Only the reviewed registry can supply an active enrollment lookup, allowed candidates, a local forecaster and a private signing key. The lookup must verify current research and simulation consent, authorization for random assignment and the exact endpoint, eligibility and real provenance. It returns the original enrollment version and prior history digest. Match the registered consent version at issue, commit and scoring. Reject the retired research-v1 consent. Abort if the history digest or count changes before commit. Later history changes do not invalidate an earlier decision. A client flag, an existing iOS consent or a deterministic chat receipt cannot register a trial. No producer is enabled by default.

Freeze the no-send and all candidate predictions before using the existing stochastic selector. Authenticate the complete assignment including the subject, case, endpoint, forecast time, decision time, history, probabilities and selected action. Only return the choice after durable journal append. Under the writer lock reject prior events, repeat assignments, revocation, deletion or lost enrollment. Never dispatch from this worker. Verify the receipt and active enrollment again on the original row before counting a mature outcome in the 30-minute journal audit. A missing signature, changed assignment or stale enrollment cannot earn a pair. This diagnostic confers no L3 qualification.
