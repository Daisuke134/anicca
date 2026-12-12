# AEL pilot in Anicca

AEL (Agentic Engineering Language, `@0xff-ai/ael` 0.2.0) keeps code inside its declared
architecture and checks it offline. This repository's pilot covers the three Manager
boundaries where a clean PR can compile, pass local tests and still silently break
something costly, plus the CEO money path.

Team standard: `anicca-ops` `docs/architecture/AEL-TEAM-ADOPTION.md` (owner instruction
成田さん t5205u, 2026-12-13).

## Install

```bash
npm i -g @0xff-ai/ael
which ael && ael --version     # ael 0.2.0
```

Offline docs (no guessing KCL or CLI syntax): `ael doc`, `ael doc onboarding`,
`ael doc authoring`, `ael doc impl.Bind Component Invariant Operation Decision`.
Anchors: `ael scan --path <file> --anchors` prints the exact `impl.symbol(...)` spellings.

## The agent workflow (HARD)

1. **Before editing a file:** `ael contract <file>` — owner, locked symbols, invariants,
   forbidden imports and the tests to run after editing.
2. **Edit the code.** Run the verifiers the contract lists (AEL resolves tests, never runs them).
3. **Before committing:** `ael check --strict --depth` — must print `0 errors, 0 warnings`.
4. **Changed a locked signature, verifier or label on purpose?** `ael lock`, read every
   `delta:` line, commit `.ael/ael.lock` with the code. Never hand-edit `.ael/ael.lock`.
5. **Changing the spec itself (`.ael/**`)** is a separate, visible commit; `ael check` exits 3
   until the change is accepted (CI passes `--yes`; review is the guard).
6. Commit only named paths (`git commit -m ... -- <paths>`).

## What the pilot covers

| Component | Owns | Bound claims |
|---|---|---|
| `manager_ontology` | `models/manager/ontology/**` | `decision_taxonomy_is_closed`: unknown state, surface, intervention or outcome channel is rejected; `validate_decision` operation |
| `manager_api` | `models/manager/api/**` | `served_decision_has_one_source` (chat completions returns exactly what `/v1/intervene` returns), `unavailable_backend_refuses_instead_of_faking` (prior refuses free text with 400); `decide` operation |
| `manager_simulation` | `models/manager/simulation/**` | `simulation_fails_closed_without_real_evidence` (a variance audit never reports `passed` without a real-trial source or with degenerate control spread); `audit_same_scale_variance` operation |
| `ceo_economics` | `lib/**` | `unmeasured_usage_is_never_zero` (unavailable usage, missing provider cost or missing settled revenue keep profitability unknown and eligibility blocked); `snapshot_unit_economics` operation |

`manager` is their parent component and carries no ownership glob of its own.
Every invariant is bound to the smallest existing test that already guards it
(`impl.Bind(...).verified_by`).

## Not covered yet

- `apps/mobile/**` is Swift. AEL does not parse Swift, so the iOS app cannot be owned or
  checked; it stays under `[ael] ignore` until Swift is supported or the app grows a
  checked non-Swift seam.
- `agent-os/**` is a standalone pip package (`pip install 'git+...#subdirectory=agent-os'`)
  with no tests in this repository yet, so no verifier can be bound.
- `models/manager/{eval,graph,product,v0,posttrain,release}` and everything else are
  ignored in `.ael/kcl.mod` until onboarded. `manager_simulation` imports
  `models/manager/eval` and `models/manager/graph`, which AEL cannot check while they are ignored.

## Onboarding the next directory

Remove its glob from `[ael] ignore` in `.ael/kcl.mod`, add a `Component` that `owns` it,
run `ael reconcile`, bind the 2–6 primary boundary symbols and their tests with
`ael scan --path <file> --anchors`, then `ael check --strict --depth` and `ael lock`.

## CI

`.github/workflows/ael-check.yml` runs `ael check --yes --strict --base <merge-base>`,
`ael diff`, and the four bound test files on pull requests touching `.ael/`, 
`models/manager/` or `lib/`. It is not a required check yet.
