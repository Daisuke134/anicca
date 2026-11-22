# EXP-010 — onboarding rating request (2026-11-23)

- Reused the existing request in `OnboardingFlowView.advance()`: completing `.planReveal` (`FirstAffirmationStepView`), immediately before `.nudgeTimes`. Its Continue button is enabled only after `AffirmationRevealCard` reveals the personalized words. No launch/onAppear request or additional rating screen was added.
- Uses the existing StoreKit SwiftUI `@Environment(\.requestReview)` API. The existing personalized selection/reveal remains unchanged.
- Compiled only under `#if !DEBUG`; requires an active scene and excludes all three existing UI-test argument spellings. Reuses `onboarding.winner.reviewRequested` in AppStorage, set before invoking StoreKit, so this onboarding request is attempted at most once per install (including when Apple suppresses the dialog). Skipped gates do not consume the attempt.
- Strictly excludes first-launch users using the existing coordinator's distinct-open-day history: more than one recorded day is required. Consequently someone finishing onboarding on installation day receives no onboarding request; a returning user completing this step on a later day can receive it. No deferred request is scheduled. Existing feed review policy remains separate.
- Reuses `rating_prompt_shown` and `rating_store_review_requested` with source, screen, flow and `impression_type=request_attempt`. These record an impression opportunity/request, **not confirmed system-dialog visibility**: StoreKit provides no visibility callback. No onboarding feature flag exists at this call site.

## Verification

- Added `ReviewPromptPolicyTests.test_onboardingReviewRequiresReturnVisitAndUnusedInstallGate`: zero/one day rejected, second day eligible, consumed install gate rejected even after 365 days.
- Attempted `xcodebuild test -project apps/mobile/anicca-ios/aniccaios.xcodeproj -scheme aniccaios -testPlan Anicca -destination 'platform=iOS Simulator,name=iPhone 17 Pro' -only-testing:aniccaiosTests/ReviewPromptPolicyTests -only-testing:aniccaiosTests/OnboardingWinnerTests -only-testing:aniccaiosTests/OnboardingV2Tests -only-testing:aniccaiosTests/OnboardingAnalyticsTests` before implementation: exit 127, `xcodebuild: command not found`. Native tests, including the added regression, remain unexecuted; no red/green claim.
- Attempted `xcodebuild build -project apps/mobile/anicca-ios/aniccaios.xcodeproj -scheme aniccaios -configuration Release -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO`: same exit 127. This Linux host has neither Xcode nor Swift. Compilation and device presentation remain unverified and need macOS.
- `python3 -m unittest discover -s apps/mobile/anicca-ios/scripts/tests -p 'test_*.py'`: 55 tests, 52 passed, 2 skipped, 1 failed. Existing `test_versions_are_consistent_across_targets` expects 1.10.1/836 while the project is 1.11.0/837; both mismatching files verified unchanged in HEAD. These are structural checks, not native onboarding execution.
- `git diff --check`: passed. Reviewed diff against reveal completion, existing activation/day recording, and persisted request flag.

## Workspace evidence

Used assigned root `/home/hatch/workspace/anicca-wt-exp010`, branch `codex/exp010-rating-prompt`, common Git directory `/home/hatch/workspace/life-manager/.git`, origin `https://github.com/Daisuke134/anicca.git`. Source-boundary check rejected the unavailable Life Manager canonical root; explicit assignment overrides that repository mismatch. Existing team documents describe Life Manager and a hard paywall, whereas this app implements optional purchase; no unrelated behavior changed. Current branch retained; local commit only, no push/integration.

Read `/home/hatch/.agents/skills/{using-superpowers,brainstorming,test-driven-development,verification-before-completion}/SKILL.md`. The assignment supplies the design and explicitly disables confirmation; native test tooling was unavailable. Astra Advisor was not exposed; bounded implementation used the existing code path directly.
