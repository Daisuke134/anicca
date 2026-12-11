# Plan: real, consented intervention data from the iOS app (anicca#9758, P2-1)

Status: in progress (2026-12-11). Owner: agent thread "iOS intervention + real data".
Spec: `docs/superpowers/specs/2026-12-10-micro-intervention-loop.md` §3 (Spec 1 v2).

## Why

Manager learns only from real cases: a decision, its delivery, and an outcome,
with consent and without personal data. On 2026-12-11 the V13 app stored none:
it posted `delivered` / `goal_done` to `/manager/outcomes`, names the server
rejects, for delivery IDs that were never decided.

## Step 1 — this PR (feat/ios-v2-decision-records)

- [x] Contract test on the server side with the exact iOS payloads
      (`models/manager/product/tests/test_ios_decision_records_contract.py`).
- [x] `DecisionRecorder`: Spec 1 v2 records for `chat` and `push`, persisted
      replay-safe queue, `consent_revoked`.
- [x] Optional research-data switch on the consent screen and in the menu
      (default off; app fully usable without it).
- [x] Remove the broken `/manager/outcomes` path from V13.
- [x] Swift tests (`DecisionRecorderTests`), docs updated.
- [ ] CI green (macOS build + `aniccaiosTests`), merge.

## Step 2 — needed before the data counts

- [ ] App Store privacy label: add Usage Data → Product Interaction, linked to
      neither identity nor tracking, purpose Analytics/research. Privacy policy:
      describe the research record. Both are public changes: show the owner
      side first, do not submit from an agent without that step.
- [ ] Ship a build that contains this PR (current submission lane: 1.12.4 build
      887 from main; rejection 881 causes — background location and
      untranslated permission strings — are already fixed on main).
- [ ] Verify the production journal is durable on the hosting volume, then count
      real cases with `export_journal_cases` (target 100+, no synthetic mixed in).

## Step 3 — make the data usable for learning (humans& lesson)

humans& (Ampersand v0.1) decides *whether to speak* before speaking. Our
equivalent is a logged speak/wait decision:

- [ ] Push and home: call `select_intervention` (`/v1/intervene`) with a no-send
      arm, propensity clipped to [0.05, 0.95], and log `policy_mode: stochastic`
      with the real probability (required for off-policy evaluation; arXiv:2605.15108).
- [ ] Server-sent push: the sender writes the decision record and puts the case
      ID in the APNs payload.
- [ ] `poyo_tap`: add a decision point when the V13 home character gets a tap
      interaction.
- [ ] Option, not decided: use humans&' public API for the speak/wait call
      instead of building it. Needs a paid API key, so it is shown to the owner
      side before any key is created.
