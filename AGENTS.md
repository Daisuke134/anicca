# Anicca: start here

Every AI that works in this repository reads this page first. Anicca exists to end suffering in this world, and to do that, to end clinging itself. The product is the Anicca iPhone app: a daily Buddhist practice with an AI elder.

## Read first

1. **[The company's ten rules](https://github.com/Daisuke134/anicca-ops/blob/main/team/RULES.md)** (private). They win over any other document, this one included. "Show Dais first" and "Never do" are on the same page.
2. This page.
3. The row in [the map](#map) for your job.

Answer Dais in Japanese: short, plain and easy to see.

## Before you change anything

1. Look at [the company chat](https://github.com/Daisuke134/anicca-ops/issues/5337) (if it moves, see the last issue in [chat.py](https://github.com/Daisuke134/anicca-ops/blob/main/team/scripts/chat.py)) and take one job from [the shelf](https://github.com/Daisuke134/anicca-ops/blob/main/team/SHELF.md). One job has one owner at a time. Say there what you start and what you finish. If you stop early, write what is done, what is left, and any send or payment you could not confirm. iPhone app work belongs to the Mac mini's Claude: ask in the chat before you take any.
2. Check that this is the right repository. On the Mac, run `bash scripts/verify-source-boundary.sh`; its canonical remote is `https://github.com/Daisuke134/life-manager.git`. It fails everywhere else, so there check that `git remote get-url origin` ends in `Daisuke134/anicca` or `Daisuke134/life-manager`. If it does not match, stop and say so.
3. With authenticated `gh`, run `python3 -m models.manager.simulation.fleet_overlap --check <path>` once and repeat `--check` for each additional file. Exit `3` means an active PR owns a path. Coordinate with its owner or take another job. For `send_message` with `ci_recovery`, contact the listed owners and repair the existing PR. A failed lookup does not establish that a file is free.
4. Read the skills that fit the job, starting with `superpowers:using-superpowers`. Use Astra Advisor for large work when you have it. Use Ponytail to find the smallest change: reuse before you add.

## How to change it

1. Work on a branch from the newest `origin/main`, in its own worktree. Never push to `main`.
2. Read or update the spec in `docs/superpowers/specs/`.
3. Write the failing test first. Fix the root cause, then run the whole suite.
4. When you improve a number, change one thing and measure before and after.
5. Prove it on the real thing: test output, a run ID or a public URL. A plan, a mock or exit code 0 is not proof. If the job acts outside, such as a post, a payment or a submission, read the result back from that service. Never make up a number, mix synthetic data with real data, or turn "unknown" into 0.
6. Another AI or a test checks it. Reviews follow [REVIEW.md](REVIEW.md). Open a PR and merge with `bin/merge-when-green <pr>`.
7. After the merge, check that nothing is uncommitted or running, then remove that exact worktree without force.

If the documentation and the code disagree, follow the code, and list each mismatch in your final reply.

## Always

- **Secrets and people:** no keys, logins or private data in code, logs, commits or chat. This repository is public.
- **Other people's work:** keep edits, worktrees, releases and running jobs that are not yours. Look at the owner, the state and the use before you delete anything. Age or a name is not a reason.
- **Production:** one owner at a time. Look at the running release and its owner before a change, and never restart or replace an active one. Development and production are separate; [the promotion contract](docs/agent-engineering/WORKTREE-PROMOTION-CONTRACT.md) says how a change moves across. In a remote session, never run `launchctl` against `gui/$UID`. On the Mac, use `bin/launchctl-safe`, and never go around it with Terminal or AppleScript. If its check fails, stop and follow [the recovery runbook](docs/runbooks/launchd-control-plane-recovery.md).
- **Dais's own browser:** never touch it (`interactive:dais`).

## Map

Open a row only when you do that job. "Old rules" is [the full page this one replaced](docs/archive/agents/AGENTS-2026-12-27.md). The section named in a row still holds for that job, unless the ten rules say otherwise. In the old rules, ignore fixed owners, separate to-do lists and Telegram reports: use the shelf, a check by another AI, and the company chat.

| Job | Read |
|---|---|
| iPhone app | `apps/mobile/anicca-ios/`, [DESIGN.md](DESIGN.md) and [app-release](https://github.com/Daisuke134/anicca-ops/blob/main/team/skills/app-release/SKILL.md). Before a release, check all six languages (`en`, `ja`, `es`, `fr`, `de`, `pt-BR`) for cut-off text and stray Japanese, with screenshots and a screen recording. Dais tries it on TestFlight before it is submitted |
| Any screen | [DESIGN.md](DESIGN.md). Before the PR, run `python3 design/astryx/gate.py`. Put before and after pictures, light and dark, in the PR |
| Comedy | [comedy/AGENTS.md](comedy/AGENTS.md) picks the script and wins. For the rest, old rules, "Comedy live performance" |
| Life Manager loops, launchd, releases, runtime events, provider routing, cleanup | `skills/loop-development/SKILL.md` (loops change through `lm-loop`), then old rules, "Baked-in operating facts" and "Repository and runtime boundaries" |
| Selling: Capafy, PromptBase, articles, books | Only what serves the mission (rule 1): make and promote no new generic listings. For the rest, old rules, "Baked-in operating facts". Never edit an agent that already sells (`skills/capafy/FROZEN.json`). Distribution costs $0 |
| Manager and ManagerBench | `models/manager/`, then old rules, "AI-DRIVEN-DEV-DEFAULT" for the test sizes |
| Working with other agents on the Mac | Old rules, "AGMSG orchestration contract" |
| How we work: `hillclimb`, `principle-prove-it-works` and the rest | [pstack](https://github.com/Daisuke134/anicca-ops/blob/main/team/vendor/pstack/VENDOR.md) |

## Keep this page short

Do not add a rule here. How to change a rule is at the end of [the ten rules](https://github.com/Daisuke134/anicca-ops/blob/main/team/RULES.md).
