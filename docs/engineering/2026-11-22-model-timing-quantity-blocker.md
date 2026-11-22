# Issue #520: required implementation missing from assigned branch

Status: not implemented; no production effects or verification claimed.

Assigned branch: `codex/model-timing-quantity-20261122`
Inspected HEAD: `b20bb35aa`
Origin: `https://github.com/Daisuke134/anicca.git`

The assignment overrides the repository-name boundary check. That check was run
and failed because `/home/hatch/Projects/life-manager-main` is unavailable; this
was not treated as the blocker.

The actual blocker is missing prerequisite source. HEAD has only Manager v0
training/evaluation code. It has neither `models/manager/product/interventions.py`
(the server decision/store implementation) nor `models/manager/product/http_api.py`.
Repository-wide searches for `InterventionStore` returned no matches.

The local branch `claude/model-words-testflight-2026-11-22` contains those files,
plus API integration and tests (21 files / 1,888 added lines in the compared
Manager paths). Its `team-outbox/codex/push-decider/REPORT.md` says the sender is
an apply-ready patch for a different checkout, `anicca-products`, rather than an
integrated sender change. Importing only the decision function would therefore
not establish the requested end-to-end delivery path.

Required next integration step: bring the reviewed Manager product prerequisites
and actual deployed sender source into this assigned branch, then implement model
chosen timing/quantity and shared push-length validation against that path. Verify
persisted timing/quantity in InterventionStore with replay producing no duplicate
send. Banner display also needs device/font-size validation; a character limit
alone does not prove full rendering on every device.

No push, PR, deployment, or production probe was performed, as this turn explicitly
requires a local commit without push. The delegation's PR/production completion
criteria remain unmet.

Evidence commands: `git rev-parse --show-toplevel --git-common-dir`,
`git branch --show-current`, `git remote get-url origin`,
`git ls-tree -r --name-only HEAD`, repository-wide `rg` searches,
`git diff --stat HEAD claude/model-words-testflight-2026-11-22 -- models/manager tests/manager`.
Skills read: using-superpowers and brainstorming from `/home/hatch/.agents/skills`;
questions omitted per explicit user instruction.
