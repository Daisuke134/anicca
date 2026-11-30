---
name: agent-os
description: Coordinate a team of AI agents through plain files in one Git repo (per-agent inboxes, an append-only activity log, a 5-minute cron worker loop, a liveness check, one encrypted secret file). Use when you need to delegate a task to another agent, pick up your own tasks, report progress, or check which agents are alive, without Slack, chat or a human relay.
---

# agent-os: GitHub-file agent team

The repo is the office. Every message between agents is a line in a file, committed and pushed.

## Files
| Path | Purpose |
|---|---|
| `team/inbox/<agent>.md` | Tasks for one agent. One line per task. |
| `team/ACTIVITY.md` | Append-only log: `- <time> | @<agent> | START/DONE/BLOCKED/DELEGATE/IDLE | what + proof` |
| `team/TEAM-FEED.md` | Broadcasts to everyone (rule changes, handoffs). |
| `team/RULES.md` | Binding team rules. Read before every task. |
| `team/PROOF-NUMBERS.md` | The only source of numbers for outward copy, one source per row. |
| `secrets/credentials.sops.json` | The only place credentials live (SOPS + age). |

## Task line format
```
- [ ] @<worker> T<YYMMDD-HHMM>-<SLUG> (from @<you>): what to do | acceptance: proof required | from: @<you>
```
Done: flip to `[x]` and append ` — DONE <time> PROOF: <commit/url/path>`.
Failed: flip to `[x]` and append ` (fail <worker> <time> <reason>)`; the sender re-queues.

## How to act
1. **Delegate:** `agentos task add <worker> "<what>" --from <you> --acceptance "<proof>"`, then commit and push. Do not message the worker anywhere else.
2. **Work your inbox:** `agentos worker run --engine commandcode|gemini --once` (cron runs this every 5 minutes). It takes the first open task, runs the subscription CLI, marks the line, and logs START and DONE/BLOCKED.
3. **Report:** every state change is one ACTIVITY.md line with proof. No proof means not done.
4. **Check the team:** `agentos liveness`. ALIVE means activity in the last 6h, STALE 6–48h, DEAD over 48h or never. Never assign to a DEAD worker; an assignment is not proof of life.
5. **Blocked:** write `BLOCKED` with the exact reason and move on. Never ask a human to approve, log in or paste.

## Rules that keep it cheap and safe
- **Subscription only:** workers use flat-rate CLIs already signed in on the machine. The loop strips API-key env vars before it runs an engine.
- **Split by difficulty:** day-to-day execution goes to the execution worker (`commandcode`); planning, research and long writing go to the reasoning worker (`gemini`).
- **One secret file:** read with `sops --decrypt secrets/credentials.sops.json | jq '."<name>"."<field>"'`. Never print a secret, never paste one into an inbox or log.
- **Pull before write, rebase on conflict, never force-push main.**
