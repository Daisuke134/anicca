# Public release review — 2026-11-18

Reviewed launch tip `b20adef70`. Selectively copied docs/managerbench and the
prior worker, prior runner, renderer and focused tests. Did not merge the entire
branch: it includes unrelated changes and app-side private export machinery.
No raw intervention records, personal me-data, upstream dataset text, or weights
were added by this release.

Findings and limits:
- Historical scores lack complete provenance and remain REPORTED_UNVERIFIED.
- Prior receipts report two deterministic repeats, not independent statistical
  evidence. Prior is a heuristic, not a trained Manager model.
- Push/pull failures and undefined correlations are preserved. Three receipt
  regression tests pass locally; original external runs were not repeated here.
- Raw receipt paths belong to the original execution environment. Hashes permit
  later audit but public readers cannot inspect those private artifacts. Do not
  call their availability independently verified in this release.
- App export source existing on launch is not evidence of wired app decision
  collection. Real intervention cases remain zero.
- The full ops delegation file at the supplied path is absent. Work follows the
  explicit task in this conversation. Andon/Horizon templates were not available;
  README supplies measurement definition, reproduction and results table.
- Astra Advisor unavailable. No independent scientific acceptance is claimed.

## Latest-model comparison blocker

Process environment check on 2026-11-18: OPENROUTER_API_KEY absent. Therefore the
already-paid balance and auto-reload state could not be verified through an
authenticated account session. No model calls, payments or reload operations were
attempted. Balance is unknown, not zero. Comparison status is NOT_MEASURED;
measured provider cost is unavailable, not a fabricated zero-dollar model run.
No latest model IDs or rankings are asserted without live verification.

## Assignment and verification

The assigned branch is codex/managerbench-public-release; origin is
https://github.com/Daisuke134/anicca.git. Source-boundary check exited 2 because
its configured Life Manager checkout is unavailable. The user's assignment
explicitly overrides that stale repository constraint and requires this branch.
using-superpowers was read from /home/hatch/.agents/skills/using-superpowers/SKILL.md.
The minimal implementation reuses the launch runner and standard Python library.
The synthetic baseline is independently reproducible without external packages.
No push, merge, deployment or publication URL is claimed; this is committed public
release content for a subsequent authorized push.
