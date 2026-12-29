# Life Manager project instructions

社内エージェントは着手前の担当宣言、重複時の返信、公開前の再照合、完了報告を共通チャットで行う。→ [One Flesh の共同作業（社内）](https://github.com/Daisuke134/anicca-ops/blob/main/team/CULTURE.md#L278)

**One Bible · One Model（Manager）· One Eval（ManagerBench）· One Product（Aniccaモバイルアプリ）** — 成田さん 2026-11-27 t4388u / t4389u. Canonical: https://github.com/Daisuke134/anicca-ops/blob/main/team/BIBLE.md . The four Ones are the engine, not a cap. Many products (6 apps, Capafy, services on every platform, data sales, client work) run on Manager + ManagerBench + the data flywheel. The flagship is the Anicca mobile app. Goal: a monopoly on every platform, App Store included.

## Company rules (GitHub, all agents) — 2026-11-27 t4385u–t4391u

- **RULE LIVENESS-CHECK:** Before assigning work to another worker, run `python3 team/scripts/worker_liveness.py` in [anicca-ops](https://github.com/Daisuke134/anicca-ops) (or read `team/WORKER-LIVENESS.md` if generated in the same minute). Never assign to a DEAD worker. For a STALE worker, assign with an ALIVE backup owner. If every specialist is dead, the assigner (参謀's executor or a Cursor cloud agent) runs the work — do not wait. ALIVE = real self-output or heartbeat within 6h; STALE = 6–48h; DEAD = >48h or never. Routing/ASSIGN lines are not proof of life.
- **RULE IMPLEMENT-ORDER:** Implementation tasks go to Gemini first, then OpenCode, then Command Code. Check liveness first and skip anyone DEAD.
- **RULE ONE-OF-EACH:** One Bible, one model (Manager), one eval (ManagerBench), one flagship product (the Anicca mobile app). Not a cap: many products run on that engine and may be pitched.
- **RULE COMPANY-WIDE-FIX:** When any agent is corrected, put the fix into the shared identity files on GitHub first, not only that agent's own settings or memory. Shared files: `AGENTS.md`, `IDENTITY.md` / `identity.md`, `CLAUDE.md`, `GEMINI.md`, `team/ONBOARDING.md`, `team/RULES.md` in anicca-ops, and the same filenames in the anicca, anicca-products, and life-manager repos.

Canonical rules: https://github.com/Daisuke134/anicca-ops/blob/main/team/RULES.md

- **RULE PSTACK-ALL (Lauren Tan / `@poteto` P-Stack):** Read `anicca-ops/team/vendor/pstack/VENDOR.md` at the start of non-trivial work. Mandatory principles: **`hillclimb`** (1 metric · hypothesis → before/after measurement → 1 commit per accepted win), **`principle-prove-it-works`** (verify the real artifact, not a self-report), **`principle-fix-root-causes`**, and **`principle-never-block-on-the-human`**. Entry point/router: `poteto-mode`.
- **RULE AI-DRIVEN-DEV-DEFAULT (Superpowers × P-Stack × SDD/TDD/EDD/VDD — 全エージェント共通デフォルト, 成田さん 2026-12-11, HARD):** Every agent working on `Daisuke134/anicca` (Gemini, Codex, Claude/Duet, OpenCode, Command Code, Cursor, Muse, and any future worker) is **interchangeable** and MUST follow the same 5-part AI-driven engineering workflow by default:
  1. **Spec-Driven (SDD / Superpowers):** Read or update the canonical spec (`docs/superpowers/specs/`) BEFORE writing code.
  2. **Test-Driven (TDD / Superpowers):** Write failing test first (Red) → minimal root-cause fix (`principle-fix-root-causes`) → run full deterministic suite (Green).
  3. **Eval-Driven (EDD / P-Stack `hillclimb`):** Optimize 1 metric at a time with before/after measurement on ManagerBench (L1 50-case on PR, L3 500-case on candidate, L4 1,000-case + DR real uplift before promotion).
  4. **Verification-Driven (VDD / P-Stack `principle-prove-it-works`):** Attach exact command outputs, pytest counts, or live run IDs as verification receipts; never fabricate metrics or mix synthetic with real data (`RULE REAL-E2E-EVIDENCE`).
  5. **Autonomous & Branch-Clean (`principle-never-block-on-the-human`):** Branch from `origin/main` → verify → PR → merge → sync; never push directly to `main` or block on routine human approval.
- **RULE OVERLAP-PREFLIGHT (R-15, 2026-12-11):** Before branching, run `python3 -m models.manager.simulation.fleet_overlap --check <path>` for every file you plan to change (repeat `--check`; set `GH_TOKEN` or pass `--snapshot`). Exit `3` / `pass` means an open PR from the last 7 days with green CI already changes that file: do not open a second PR on it; take the next roadmap item, or ask that PR's owner in anicca-ops#1412 (`send_message`). Exit `0` lists older PRs on the file as `stale (ignored)`; they no longer own it. Why: DORA trunk-based development (https://dora.dev/capabilities/trunk-based-development/) — three or fewer active branches, merged at least daily; on 2026-12-11, 63% of 253 open PRs overlapped another open PR.

## Comedy Stage v8 two-minute cut — 2026-11-22 follow-up
After the second failed voice performance, the **next rehearsal's primary script** is `comedy/sagi-injury-help-2min-live.md`. The previous `comedy/sagi-injury-help.md` v8 is preserved, not overwritten. Read the latest `comedy/feedback/REVIEW-2026-11-22-INJURY-RETRY.md` and `comedy/prompts/INJURY-STAGE-LOCK-2MIN.md`. The AI's first two lines must match v8 exactly; **do not fall into repeated location/window questions**. The stage dialogue must progress from fictional diagnosis to concrete dispatch errors and human reactions. This is not a guarantee of live Voice compliance; test the actual device before stage. Follow `skills/comedy-agent/SKILL.md` v0.2.


## Comedy Agent Skill — shared by ChatGPT / Grok / Muse / Codex
Use [`skills/comedy-agent/SKILL.md`](skills/comedy-agent/SKILL.md) as the cross-model implementation and comparison contract. The `comedy/` folder contains character bibles, Kaneko feedback, the selected phone-to-AI stage framing, objective gate tests and an internal development loop. Current stage sketch remains "痛い痛い!" v8; the spoken script is unchanged. External X/contest auto-posting is not enabled merely by writing a skill. Read usage policies and verify appropriate account authority before any external effects.



## Comedy live performance (all AI performers, mandatory)

For any comedy sketch, rehearsal, stage event or voice performance under `comedy/`, read **[`comedy/AGENTS.md`](comedy/AGENTS.md)** first, then `comedy/HANDOVER.md`, `comedy/README.md`, the selected script, **[`comedy/characters/README.md`](comedy/characters/README.md)**, the AI + human performer sheets and the selected CAST sheet, and `comedy/IMPROV-PLAYBOOK.md`. The goal is to develop funny performers who can improvise in character, not only memorize scripts. **Dais speaks first; AI stays silent before his cue.** During the sketch, respond only to Dais, not to audience/staff/ambient speech. These are performance instructions, not a guarantee of speaker-verification technology. See the local Comedy protocol for exceptions and details. This section applies to Comedy only.

This repository is the source authority for Life Manager. The canonical remote is
`https://github.com/Daisuke134/life-manager.git`; the normal local checkout is
`/Users/anicca/Projects/life-manager-main`.

## ★ Baked-in operating facts (Dais 2026-09-29 — read before any Life Manager work) ★

1. **One SSOT.** TODO / order / state live only in `docs/superpowers/specs/2026-09-25-life-manager-unified-ssot.md`. Every other spec and `skills/earn/gig/TODO.md` is reference only. Never create another "SSOT".
2. **Copy successful people first.** Every decision (price, model, plans, product idea, marketing format, app, investment) starts from what the top sellers on that platform do, never from our own listings or failures. Capafy market data: `POST /agent/agents/search` with JSON body `{"query":..,"page":1,"pageSize":30}` (1,025-agent sweep in `~/.local/state/life-manager/state/capafy-market-agents-*.json`). Keep this data refreshed continuously.
3. **Charge more, spend less.** Default hosted model = cheap (DeepSeek V4.1 Flash). Price at the successful sellers' band (weekly $9.99-19.99, monthly $19.99-29.99, always a yearly plan). No product may lose money per order.
4. **We are logged in forever. Never log in again.** Browser-to-platform mapping: `~/.config/ai/registry/browsers.toml` (lease with `skills/browser/browser-guard.sh acquire <identity>`). Logins are banked in `~/.cloak/vault/<profile>/auth-state.json` via `skills/browser/scripts/session_vault.py` (`SESSION_VAULT_PORT`, `SESSION_VAULT_DIR`). Read the mapping first. Capafy seller console = identity `coconala:kosuke` (gig-daily-driver). Never touch Dais's Chrome (`interactive:dais`).
5. **Life Manager agents and Claude/Codex are browser-using agents.** If the UI can fix it now (e.g. stop a money leak), look at the real screen and act; do not over-engineer a pipeline for a 2-second fix.
6. **Read the existing loop before describing it.** Writer earns by selling articles (note paywall, Substack paid, aniccaai.com preview+paid); Ebook = monk factory to "The Anicca Reset" via Stripe (Amazon KDP not yet connected); Capafy, apps, PromptBase already exist. Check `skills/<loop>/SKILL.md` and `skills/earn/marketing-engine/registry/products/*.json` first.
7. **Reply to Dais in Japanese only.**
8. **Every money skill = a build loop + a sell loop** (verified 2026-09-29; ids are `config/loop-registry.json` keys):
9. **Copy a sibling loop before any fix.** Before editing, find the existing loop that already solves the same problem class (browser, login, posting, submission, readback) in `config/loop-registry.json` and this SSOT, and copy its shape, changing only names/paths/ports. Never tune the symptom (timeouts, retries) instead. If no sibling exists, say "no precedent" first. Verify claims about runtime state against live processes before agreeing. Example: Capafy lacked the keep_alive `*-browser` owner loop every other site has (2026-09-29).

   | Skill | Build loop (makes products) | Sell loop (brings buyers, `ct=` tracked) | Money readback |
   |---|---|---|---|
   | Capafy | `capafy-loop-daily` (every 15 min, submits agents) | `capafy-distribute-daily` (every 3 h: free aniccaai.com article + X via Postiz, rotates skills) | `capafy_hourly_reconcile` + daily bank-profit Telegram |
   | PromptBase | `promptbase-loop-daily` (daily 04:20 JST, 4 distinct real examples per listing) | same `capafy-distribute-daily` rotation (`promptbase-hook-lab`, `?via=keipanda` = 0% fee) | `promptbase-sales.json` (Sales tab) |
   | Writer (paid articles) | `article-daily` (06:00 JST; the article itself is the product) | the article + its X post | writer money ledger |
   | Mobile apps | app factory (not yet re-verified) | `life-manager-anicca-*` / `life-manager-honne-*` posting lanes via Postiz | App Store Connect + RevenueCat in `business-outcomes.jsonl` |

10. **Never touch a seller; ship new; market the sellers (Dais 2026-10-11).** Every version update to an Agent that sold (Hook Lab 9/29 DeepSeek switch, 10/06, 10/10 price restore) preceded its sales stopping, and a seller update under review also fills one of Capafy's five new-Agent slots, so it blocks new Agents too. Sellers live in `skills/capafy/FROZEN.json` and no exception field reaches them. Factory order: finish/create NEW Agents first; iterate (price, description) only non-selling Agents, and only when no new Agent can ship. Marketing goes all in on the sellers: the top earner (Hook Lab) takes half of all distribution slots.

11. **Distribution costs $0 and runs on every channel (Dais 2026-10-13).** Never pay creators, ads, boosts or paid tools; only owned free accounts and the user's AI subscription. Keep articles and X, add vertical video everywhere, and fix a channel's reach (link placement, account, format) instead of dropping it. Every slot carries a registered `ct` link a buyer can open. Plan and evals: SSOT section "Capafy distribution maximization + evaluation-driven development plan — 2026-10-13".

## Before any development action

- Confirm the Git root, current branch, common Git directory and `origin` before reading or editing source. If the root or remote is not Life Manager, stop and report the mismatch.
- Run `bash scripts/verify-source-boundary.sh` before editing or pushing. It accepts only this canonical checkout or one of its temporary `.worktrees` and the canonical Life Manager `origin`.
- Read the current `superpowers:using-superpowers` skill first. If the harness exposes native skill names, the equivalent entry is `using-superpowers` backed by the linked Superpowers source in `~/.agents/skills/superpowers`. Then read and follow every Superpowers skill that applies to the task before its step. Use the installed skill text as the procedure; do not rely on a copied or stale stage list.
- For substantial software work, use Astra Advisor orchestration when the harness exposes it; if it is unavailable, record that mismatch and continue with the applicable Superpowers path.
- Use Ponytail as the minimal-solution check inside that workflow: reuse existing code, native tools and installed dependencies before adding anything.
- For Life Manager loop, launchd, release, runtime-event, provider-routing or cleanup changes, read `skills/loop-development/SKILL.md` before acting.
- Preserve unrelated edits, active worktrees, runtime state, credentials and immutable releases. Do not edit another checkout to make a Life Manager change.
- When a repository's documentation and its existing code disagree, follow the conventions used in the existing code, and in your final reply point out each inconsistency you found between the documentation and the code.

## Development and evidence

- Use a dedicated worktree and branch for repository changes, based on current `origin/main`. Work in the normal checkout only when a documented runtime store requires it.
- Follow the applicable Superpowers path: design or clarification, implementation plan when required, test-first implementation for behavior changes, focused verification, review when the skill requires it, and branch finishing.
- Record observable evidence for the steps that matter: the skill path read, tests or checks run, the commit and remote, integration result, and worktree disposition. A prose claim that a skill was used is not evidence.
- Do not claim completion from a plan, a draft, a process exit code, or a local mock when the requested result requires an external readback.
- Development and production are separate planes. The worktree owns source edits, focused tests and private fixtures; production owns immutable releases, launchd, admission, browser profiles, credentials and provider effects. Promote only through PR/checks → merged `origin/main` → complete immutable release → targeted loaded-idle apply → natural terminal → official readback → replay-zero. See `docs/agent-engineering/WORKTREE-PROMOTION-CONTRACT.md`.

## Repository and runtime boundaries

- `Daisuke134/life-manager` is the only active Life Manager source repository. Required app, mobile, capability, workflow and deployment source belongs under this repository.
- Runtime state, credentials, browser profiles, logs, receipts, ledgers, and immutable releases stay outside Git in their existing owner-controlled stores. They are not alternate source repositories.
- Local and cloud are host adapters for one implementation. Do not create a second loop implementation in another checkout or home-directory skill tree.

- Reviews follow `REVIEW.md` (failure definitions from real incidents, finding rules, convergence cap, risk tiers). Merge with `bin/merge-when-green <pr>` so nothing merges while a check is pending or failed.

## Finish and cleanup

- Before integrating, verify the tests on the tree being integrated and confirm the base branch. Push the named branch and use the repository's normal PR or merge path.
- Keep a worktree while an open PR may still receive fixes. After its work is integrated, verify the merged commit, no unique uncommitted files, no active process or lease, and remove that exact worktree without force. Prune its Git registration and read it back.
- Never delete a worktree, branch, repository, or runtime directory based only on age, name or lock state. Classify its owner, dirty state, integration state and runtime use first.

## Safety

- Never expose credentials or private data in source, logs, commits or chat.
- In a remote session, do not issue launchd commands that reach `gui/$UID`; identify the exact call path first. For an allowed macOS launchd mutation by the normal owner, use the repository's `bin/launchctl-safe`; if its preflight fails, stop and follow the documented recovery runbook. Do not use Terminal or AppleScript as a bypass.
- Do not restart, replace or create a competing production owner while another owner is active. Inspect the loaded immutable release and state before changing an operational path.

## AGMSG orchestration contract

- Codex `codex-money-printer` is the primary orchestrator and integration owner for Life Manager. It may also implement bounded work, but it owns the TODO cursor, file ownership, release promotion, official readback, and final DONE decision.
- AGMSG is a communication bus, not an automatic hierarchy. Registration is not liveness; `send` does not start a stopped seat. Use `spawn --boot-prompt` for a new independent seat, then verify `READY`/`WORKING`/`DONE` through `team`, `peek`, `inbox`, process evidence, and the actual diff.
- Use the smallest non-overlapping team: Opus (or another explicitly selected planner) may produce a read-only plan; Sonnet and Luna are implementation workers in separate owned worktrees; Sol is the independent read-only reviewer. Do not run Fable for Life Manager work unless Dais explicitly requests it.
- Every delegated task states purpose, owned files, forbidden files/effects, evidence to read, focused verification, report format, and a DONE condition. A reviewer is read-only. A worker never reverts another worker's edits.
- Parallelize only independent lanes (for example PromptBase readback, Capafy readback, CFO source audit, Mobile/Connector audit, or one contract-work provider). Serialize shared browser leases, ledgers, SSOT edits, immutable release/apply, effect-unknown reconciliation, and provider mutations.
- A plan, test pass, process exit 0, or local mock is not business completion. Completion requires the requested external effect plus authoritative provider receipt/readback and replay-zero where applicable. `unknown` is never converted to zero.
- Implementation handoff is: dedicated worktree from current `origin/main` → focused tests/diff check → commit/push → PR → primary review/merge → immutable release → targeted loaded-idle apply → natural terminal → official readback → SSOT/Telegram evidence. Do not merge, release, or apply from an unverified worker claim.
- Model choice is explicit and truthful: record the actual CLI `--model`/model readback. Do not describe a default Claude session as Opus or Sonnet without evidence. Report model and effort in the AGMSG handoff.

## Anicca Company team (all agents)

- Team mission, rules, ownership, board and specs live in `docs/team/` (README, RULES, OWNERSHIP, BOARD, WORKFLOW, specs/). Read them before work and append one log line to `docs/team/BOARD.md` after. Top rule: copy the winners; reuse existing repos instead of creating new ones.

### RULE DESIGN-SYSTEM-FIRST (Astryx, every screen, every agent)
- Every UI or UX change (iPhone app, website, web app, extension, game) uses **[Astryx](https://github.com/meta/astryx)**, Meta's open-source design system. Before you design or edit a screen, read root [`DESIGN.md`](DESIGN.md): it says what to use for each kind of screen, including the ones where Astryx's React components can't run. Anicca's own look is the theme in `design/astryx/theme/`. Don't type colors, text sizes, corners or spacing by hand.
- Before you open the pull request, run `python3 design/astryx/gate.py`. The same check runs on every pull request and stops UI lines that don't use Astryx, unless the reason is written in the code. Put before and after pictures, light and dark, in the pull request.
- Every iOS release candidate MUST pass multi-language localization verification (all major locales: `en`, `ja`, `es`, `fr`, `de`, `pt-BR`; zero Japanese leakage in non-Japanese sessions), zero button text overflow, and visual proof (screenshots + screen-recording video) before App Store submission.

### RULE PR-VIDEO-ANTI-AI-DIRECTION (PR動画の「AIっぽさ」排除・全社標準)
- Every Anicca PR, SNS, and product demo video storyboard MUST pass `python3 skills/video/pr_direction_gate.py <spec.json>` before rendering/publishing (canonical starter spec: `skills/video/specs/anicca_ios_pr_v1.json`, full skill in `anicca-ops/team/skills/pr-video-anti-ai-direction/SKILL.md`).
- Enforces: real UI capture only (`NO-MOCK-REAL-UI-ONLY`), swipe-library `reference_id`, `>= 2` camera angles, continuous micro-motion (`<= 4.0s`/beat), zero consecutive `hard_cut` transitions (Tip 01 seamless element continuity), and tactile micro-details.
