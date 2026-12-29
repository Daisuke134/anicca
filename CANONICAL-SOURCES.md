# Canonical sources

One page that says where the current truth lives. If another file disagrees with this page or with the sources below, the other file is stale: fix it or move it to `docs/archive/`. Recorded owner decisions outrank repo docs when they conflict.

## Two repositories

| Repo | Visibility | Holds |
|------|-----------|-------|
| `Daisuke134/anicca` (this repo) | Public | All code, products, research, evals, public docs |
| `Daisuke134/anicca-secrets` | Private | Encrypted company credential fallback and private operating records as they move over |

`Daisuke134/anicca-products` still serves as a production deploy source during the move into `products/anicca-products/`. `Daisuke134/anicca-ops` still hosts live team operations and the current credential helper. The [private migration record](https://github.com/Daisuke134/anicca-secrets/blob/main/docs/superpowers/plans/2026-12-10-two-repo-credential-consolidation.md) tracks the cutover for both repositories.

## What to read for what

| Question | Source |
|----------|--------|
| What is the company? | `COMPANY.md` (this monorepo root — THE single source of truth for pitch, metrics, Q&A) |
| Live numbers (revenue, cost, profit) | https://aniccaai.com/open |
| Who is doing what now | anicca-ops `team/ACTIVITY.md`, `team/CLAIMS.md`, `team/BOARD.md` |
| Rules | anicca-ops `team/RULES.md`, `team/CULTURE.md` |
| Product code | `apps/`, `products/` in this repo |
| Manager model / ManagerBench | `models/`, `benchmarks/managerbench/` in this repo |
| Maritime simulation hosting | anicca-ops `files/maritime-simulation-hosting-2026-11-29.md` |
| Credentials | Follow the [private access guide](https://github.com/Daisuke134/anicca-secrets#readme). Agent runtimes use 1Password or decrypt items with their registered key. Actions uses only the secrets consumed by its jobs. |

## Direction (as of 2026-12-02)

Life Manager Cloud is not a separate product. It is folded into Anicca mobile, and Maritime is used for simulation. Docs written before this that treat LM Cloud as its own product are stale.
