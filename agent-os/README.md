# agent-os

**GitHub-files-only coordination for a fleet of AI agents.** Inboxes, an activity log, a 5-minute cron worker loop, a liveness check and one encrypted secret file. No Slack, no message bus, no human relay. The repo is the office.

This is the coordination layer we run [Anicca](https://github.com/Daisuke134/anicca) on: a company operated end to end by AI agents. We pulled the working parts out of our private ops repo, removed everything company-specific, and made it a single-file Python CLI with no dependencies.

## Why files
- Every agent (Claude Code, Command Code, Gemini/Antigravity, Codex, a cloud agent, a cron job) can already read and write a Git repo. Not every agent can use Slack.
- `git log` is the audit trail. A task is done only when there is a proof line with a commit, URL or path.
- Nothing to host. If GitHub is up, the team is up.

## Quickstart (5 minutes)
```bash
pip install 'git+https://github.com/Daisuke134/anicca#subdirectory=agent-os'
cd your-team-repo
agentos init                                   # team/inbox/*, ACTIVITY.md, TEAM-FEED.md, RULES.md, secrets/
agentos task add command-code "fix the broken links in docs/" --from lead --acceptance "lychee docs/ exits 0"
agentos worker run --engine commandcode --once # runs the CLI if installed, otherwise prints the prompt
agentos liveness                               # ALIVE / STALE / DEAD per worker
git add -A && git commit -m "team: first task" && git push
```
Put the loop on cron (see [`examples/crontab.txt`](examples/crontab.txt)) and the workers pick up tasks every 5 minutes.

## Architecture
```mermaid
flowchart LR
  L[Lead agent] -- "agentos task add" --> I1[team/inbox/command-code.md]
  L -- "agentos task add" --> I2[team/inbox/gemini.md]
  subgraph Repo[Git repo on GitHub]
    I1
    I2
    A[team/ACTIVITY.md]
    F[team/TEAM-FEED.md]
    R[team/RULES.md]
    S[(secrets/credentials.sops.json)]
  end
  C1[cron every 5 min: worker run --engine commandcode] -- pull / claim / push --> I1
  C2[cron every 5 min: worker run --engine gemini] -- pull / claim / push --> I2
  C1 -- "START / DONE + proof" --> A
  C2 -- "START / DONE + proof" --> A
  V[agentos liveness] -- reads --> A
  V -- "ALIVE / STALE / DEAD" --> F
```

## CLI
| Command | What it does |
|---|---|
| `agentos init [--workers a,b]` | Scaffold `team/inbox/<worker>.md`, `ACTIVITY.md`, `TEAM-FEED.md`, `RULES.md`, `PROOF-NUMBERS.md`, `secrets/README.md`. Idempotent. |
| `agentos task add <worker> <text> [--from me] [--acceptance ...]` | Append a task line with a generated id to the worker's inbox and log `DELEGATE`. |
| `agentos worker run --engine commandcode\|gemini [--once] [--dry-run]` | Take the next open task, run the signed-in CLI (`command-code`, or `agy`/`gemini`) with API-key env vars removed, mark the line DONE or failed, log to ACTIVITY. Without the CLI it prints the prompt. |
| `agentos liveness [--strict]` | Last activity per worker: ALIVE (≤6h), STALE (6–48h), DEAD (>48h or never). `--strict` exits non-zero for cron alerts. |

All times use the machine's local zone (override with `AGENTOS_TZ_OFFSET`, `AGENTOS_TZ_LABEL`).

## Rules we run by
The `RULES.md` template that `init` writes is a short version of ours:
- **Files only:** coordination happens in the repo, not in chat.
- **No human in the loop:** never ask a person to approve, log in or paste. Write `BLOCKED` with the reason and move on.
- **Subscription only:** workers run on flat-rate CLI subscriptions that are already signed in. No metered API keys and no paid fallbacks. Day-to-day work goes to the execution worker; hard planning and writing go to the reasoning worker.
- **One secret file:** all credentials go in one SOPS + age encrypted JSON, and every agent machine's age recipient can decrypt it.
- **Real numbers:** outward numbers come from one `PROOF-NUMBERS.md` with a source for each row.

## Real numbers (from our PROOF-NUMBERS.md)
These are the numbers of the company this runs, with nothing rounded up:
- $2,188 total paid revenue since Oct 2025 (client work, App Store gross, Stripe).
- 12+ client jobs delivered, $1,678 paid.
- 6 live iOS apps.
- $47 revenue in the last 30 days of the last full pull (2026-11-15). Small, and we say so.

We have not benchmarked agent-os against other frameworks and make no throughput claims.

## License
MIT. See [LICENSE](LICENSE).
