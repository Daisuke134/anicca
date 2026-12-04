# Canonical sources

One page that says where the current truth lives. If another file disagrees with this page or with the sources below, the other file is stale: fix it or move it to `docs/archive/`. Recorded owner decisions outrank repo docs when they conflict.

## Two repositories

| Repo | Visibility | Holds |
|------|-----------|-------|
| `Daisuke134/anicca` (this repo) | Public | All code, products, research, evals, public docs |
| `Daisuke134/anicca-ops` | Private | Team communication and operating state, archives. No new secrets are added (legacy `secrets/` stays as is until 1Password is ready; no purge, no deletion) |

`Daisuke134/anicca-products` is being folded into `products/anicca-products/` here. It still deploys aniccaai.com until cutover (see anicca-ops `team/TWO-REPOS.md`). Do not start new work there unless it must deploy.

## What to read for what

| Question | Source |
|----------|--------|
| What is the company? | anicca-ops `team/BIBLE.md`, `team/COMPANY-ONE-LINER.md` |
| Live numbers (revenue, cost, profit) | https://aniccaai.com/open |
| Who is doing what now | anicca-ops `team/ACTIVITY.md`, `team/CLAIMS.md`, `team/BOARD.md` |
| Rules | anicca-ops `team/RULES.md`, `team/CULTURE.md` |
| Product code | `apps/`, `products/` in this repo |
| Manager model / ManagerBench | `models/`, `benchmarks/managerbench/` in this repo |
| Maritime simulation hosting | anicca-ops `files/maritime-simulation-hosting-2026-11-29.md` |
| Credentials | Owner decision: 1Password when ready; no purge, no deletion, no new secrets in repos. Existing legacy entries stay as they are. Never copy values into any repo, issue or chat. |

## Direction (as of 2026-12-02)

Life Manager Cloud is not a separate product. It is folded into Anicca mobile, and Maritime is used for simulation. Docs written before this that treat LM Cloud as its own product are stale.
