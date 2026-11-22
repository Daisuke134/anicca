# Guest decisions implementation evidence

Assigned branch: codex/guest-model-decisions-20261122. No push or deployment.
Initial HEAD b20bb35aa lacked ModelWordsService and models/manager/product.
Merged local origin/main 21603ce3e as prerequisite commit 61f00a9bf; resolved
conflicting project entries, timing tests, home dwell and Rive opacity to main's
current behavior while preserving nonconflicting branch changes.

Design: reuse the existing ChatLLMGenerator, InterventionStore, atomic journal,
and home decision validation/display. Guest requests use a persistent random
installation UUID, a separate HMAC ownership namespace and durable spend limits.
The public service origin was read from the delegation's referenced production
record; no JWT or service token is shipped to guests. Login changes invalidate
in-flight results through the existing account check and home request guard.

Verification: product pytest suite passes, including anonymous request -> local
HTTP chat fixture -> actual generator -> SQLite assignment -> response with the
chosen home text. Two different categorical contexts produce different fixture
words. This is a contract integration test, NOT a live-model or device E2E.
Coverage also includes replay, owner separation, persistence of rate limits
across app instances/identity rotation, body bounds, invalid context, missing
provider, and unchanged account authentication. Swift/Xcode is unavailable here.

Combined product/iOS Python suite: 71 passed, 2 skipped, 10 subtests passed,
1 pre-existing failure: test_versions_are_consistent_across_targets expects
1.10.1 although origin/main's project ships 1.11.0. Subsequent added owner
isolation test is included in the final product run. No version edits made.

Skills read: using-superpowers, systematic-debugging, test-driven-development,
verification-before-completion under /home/hatch/.agents/skills. Astra Advisor
is not exposed. No new runtime dependency was added. Source-boundary script
fails because its old canonical checkout is absent; the explicit assignment
overrides that check. Life Manager origin rules conflict with this anicca
assignment. README's historical private-only service description is superseded
only for the explicitly anonymous guest route.

Remaining external acceptance: deploy updated product source, confirm trusted
proxy IP configuration, build iOS, and record unsigned-in home with a real model.
These effects have not been performed or claimed. User's no-push instruction
supersedes delegation's PR requirement. Worktree retained for review.
