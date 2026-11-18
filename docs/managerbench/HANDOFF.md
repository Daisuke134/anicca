# ManagerBench launch handoff — 2026-11-17 UTC

Status: PARTIAL, not full delegation DoD. Source ready for review on `codex/managerbench-launch`; no push, merge or deployment. No API payments or provider messages.

Completed:
- Early incremental commits: historical three-surface scaffold and explicit missing receipts, then app candidate logging/export, review fixes, upstream prior runner and measured receipts.
- Pinned original UMich BehaviorBench data, unchanged upstream task factory/scorer and history-mean prior. Eight multiround subtasks twice; 16 raw outputs, all exit 0 in final run. Full rows, seed 42, identical repeats. Push/pull 0 accuracy (500 invalid of 500 in each run); retained. No pooled score.
- Export local app selections with exact candidates, chosen word, propensity/policy, context ID (delivery ID), timestamp, situation and response. Preserve source/window/closure; reject unknown candidates and misleading home-deck propensity. Private export only.
- Focused Python regression tests: 9 passed. Artifact SHA, denominators, invalid counts and repeated metrics independently read back; push/pull accuracy recalculated from raw predictions. Independent reviewer found three correctness issues; fixed with red→green tests (outcome conditions, denominator double counting, missing subtask omission). Swift tests added but cannot run here.

Outstanding / explicit NOT_MEASURED:
- All six-model same-condition comparisons; no API credentials configured in process environment, Manager localhost:8791 refused, no configured Be.FM weights/server. No claims about account balances beyond this host evidence.
- Other eleven BehaviorBench task families lack a registered upstream prior here. No dummy scores substituted.
- Chumor is gated, no authenticated agent-owned HF session available. HumorDB metadata/license verified, no multimodal endpoint. Second-wave repositories/licenses remain UNVERIFIED, no speculative runs.
- Historical Brier/comedy/MaMe-Re aggregate reports still lack primary run receipts. Historical source digest is not a measurement receipt; rows stay REPORTED_UNVERIFIED.
- Real intervention cases still zero. iOS build, runtime export, production data collection and future Manager-service journal adapter remain unverified. No causal benefit, fairness/generalization or human-calibrated humor-judge claim.
- Muse acceptance/recalculation, publication and public URL remain outstanding. No message was sent; this is a local handoff artifact because the ops clone is unavailable.

Environment discrepancies: assigned origin anicca overrides stale Life Manager source-boundary rule (check exited 2). Requested manager-wiring directory is missing, so its preserved branch `02e7076e9` was read only. Requested bb-eval/bb-data were missing, recovered to `/tmp/managerbench-launch`. Astra Advisor absent. Existing app already logged probabilities/timestamps/outcomes, contrary to the status text; exact candidate IDs were the local gap. Existing home-deck browsing records a fictional uniform propensity; export rejects that source. Manager reported Brier 0.3827 is below prior 0.3869, contrary to the blanket negative statement. HF README multiround file count disagrees with the pinned bundle (see README).

Evidence: `receipts/behaviorbench-runs.json`, `receipts/behaviorbench-data.json`, `receipts/coverage.json`, `receipts/comedy-availability.json`; raw results at `/home/hatch/workspace/codex-runs/artifacts/managerbench-launch-20261117-verified/`. Prior MaMe-Re oracle 11/18,11/18,10/18 is a separate dataset/condition and has not been overwritten or claimed reproduced.

Final reproducibility readback: every final receipt records runner commit `074adefdc` and the same SHA-256 as the committed runner source, upstream harness `ddd646ed2bbecdb79094eb56763ee7664d2f8e1a`, all exit codes 0. Verified 16 raw artifact hashes, 7,246 total rows, 1,000 invalid push/pull responses counted as errors, identical metric dictionaries for each pair. Browser publication and native iOS runtime verification were not performed.
