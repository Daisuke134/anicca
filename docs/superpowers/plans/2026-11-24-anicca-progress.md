# Cumulative progress implementation plan

Goal: preserve every locally observed app-use day; gaps never reset progress.
Architecture: follow LikedQuotesStore's UserDefaults persistence and FeedRootView's
NavigationStack sheets. Store Gregorian civil-date strings in the observation's
local timezone; never reinterpret historical dates when timezone changes.
No server, dependency, notification, or home-deck changes.

- Add isolated Foundation unit tests for duplicate opens, gaps, relaunch,
  year boundaries, timezones, and milestones. Implement an append-only day store.
- Add an observable adapter and root lifecycle recording (active appearance,
  foreground, significant time changes, and a foreground midnight timer).
- Add a themed month calendar sheet with total days, all historical months,
  and persistent celebrations for earned 7/30/100 milestones. No missed-day
  messages, countdowns, streaks, or automatic modal celebrations.
- Localize strings in all six existing app locales; preserve home deck behavior
  and pause its auto-advance while the progress sheet is presented.
- Run available tests and localization checks; obtain a read-only review; commit
  on the assigned branch without push.

Verification constraints: Linux host has no swiftc or Xcode. Do not represent
source inspection or Python checks as native Swift/iOS execution. Astra Advisor
is unavailable. Source boundary rejects the absent old Life Manager checkout;
user assignment explicitly overrides that gate and requires this branch.
Skills read: using-superpowers, brainstorming, writing-plans, executing-plans,
test-driven-development (+ writing-good-tests), requesting-code-review,
verification-before-completion. The user's no-questions instruction overrides
design confirmation; the task specification supplies the approved scope.

## Result and evidence

Implemented the store, root lifecycle modifier, home calendar entry, month sheet,
and six localizations. Existing home selection, deck building, notification
navigation, and word rendering are unchanged. Progress counts local app use,
including onboarding; it is stored on this installation, not synced to a server.
Persistent earned milestone cards celebrate achievements without interrupting home.

- `bash scripts/verify-source-boundary.sh`: rejected absent legacy Life Manager
  root. Proceeded under explicit assignment override; origin is
  `https://github.com/Daisuke134/anicca.git`, branch `codex/progress-view-impl`.
- Tests were written before the store. Both initial `swiftc` attempt and
  `bash apps/mobile/anicca-ios/scripts/tests/run-usage-day-tests.sh` failed to
  launch (swiftc absent, exit 127). Native RED/GREEN is **not verified**.
- `python3 -m unittest discover -s apps/mobile/anicca-ios/scripts/tests -p 'test_*.py'`:
  44 tests, 40 passed, 2 skipped, 2 pre-existing failures in
  `test_paywall_selection_wiring.PaywallSelectionWiringTests`:
  `test_free_onboarding_completes_without_a_network_or_purchase_gate` and
  `test_primary_offer_and_alternatives_do_not_have_competing_scroll_regions`.
  Both relevant source files are byte-identical to HEAD; these are unrelated to
  progress and remain out of scope.
- Localization parity check reports existing missing keys in de/fr/es/pt-BR.
  Comparison with HEAD confirms the exact missing/extra sets are unchanged and
  all seven new progress keys exist in all six locales.
- Hardcoded SwiftUI text check, shell syntax check, and `git diff --check`: pass.
- Independent read-only reviewer `/root/review_progress`: 0 findings / 0 blocking.
- iOS build, Swift tests, visual layout and VoiceOver remain unverified without
  Xcode/Swift. On a Swift host, run the shell command above; on macOS also build
  the app and open/close progress, browse past months, foreground across midnight,
  and confirm home words and auto-advance resume.
- Completion follows the user's chosen disposition: local commit only, no push,
  merge, release, or worktree removal. Legacy docs request a Life Manager checkout
  and push; the explicit Anicca assignment and no-push instruction override both.
