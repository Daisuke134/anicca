---
name: verify-anicca
description: Project-local pstack verification skill for Anicca. Proves behavior with real runtime execution across Manager API, Promptfoo 5-pillar evals, ManagerBench/landing, and release gates; marks host-blocked checks inconclusive instead of guessing.
disable-model-invocation: true
---

# Verify Anicca (`pstack` Project-Local Verification Skill)

Applies `backnotprop/pstack` core principles to every Anicca PR across all agents (`codex`, `claude`, `cursor`, `opencode`, `gemini`, `antigravity`):

1. **`principle-prove-it-works`:** Never report done from mocks, compilation, or static reading. Run `python3 scripts/verify_anicca.py --json` and paste the actual receipt. Any check that cannot run on the current host (e.g. iOS Simulator on Linux, blocked egress) MUST be reported as `inconclusive`.
2. **Independent Verifier:** The agent that authored a diff must not be the sole verifier; run `/interrogate` with a different model/agent before merge.
3. **`subtract-before-you-add`:** Delete dead code, redundant validators, and throwaway compatibility shims before adding new code.
4. **Autonomous Reversible Work:** Execute reversible engineering steps without blocking on humans; pause only for irreversible actions (force-push, production deploy, deletion, outbound messages/posts, billing).
5. **`principle-encode-lessons-in-structure`:** When the same mistake happens twice, encode the fix in code, types, lints, or `scripts/verify_anicca.py`—not prose.

## Feature Map & Runnable Checks

| Area | Path | Verification Command | Host Requirement |
| :--- | :--- | :--- | :--- |
| Promptfoo 5-pillar + Judge Gate | `evals/promptfoo/` | `PYTHONPATH=. python3 -m unittest discover -s evals/promptfoo -p "test_*.py"` | Any |
| Manager API + PII Firewall | `models/manager/api/` | `PYTHONPATH=. python3 -m unittest discover -s models/manager/api/tests -p "test_*.py"` | Any |
| Manager Eval + Roadmap Spec | `models/manager/eval/` | `PYTHONPATH=. python3 -m unittest discover -s models/manager/eval/tests -p "test_*.py"` | Any |
| R-20 Release Readiness Gate | `models/manager/release/` | `PYTHONPATH=. python3 -m unittest discover -s models/manager/release/tests -p "test_*.py"` | Any |
| Landing & ManagerBench Web | `apps/landing/marketing/` | `node --test apps/landing/marketing/tests/*.test.mjs apps/landing/marketing/scripts/*.test.mjs` | Node 20+ |
| iOS 1.12.5 Gate 07 E2E | `apps/mobile/` | Hosted macOS / local Xcode iOS 26 Simulator Maestro run | macOS only (`inconclusive` on Linux) |

## Quick Run

```bash
python3 scripts/verify_anicca.py --json
```
