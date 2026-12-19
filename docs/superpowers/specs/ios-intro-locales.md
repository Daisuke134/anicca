# V13 onboarding and plan comparison languages

Use the selected app language for the onboarding questions, examples, choices,
navigation, notification preview, and the Premium/free entry and comparison.
Spanish, French, German and Brazilian Portuguese must not fall back to English.
Keep Japanese and English text, step order, option IDs, answer values, and
all navigation and consent behavior unchanged. Premium is a shared product name.
Use the same language for the reminder screen, its two relative day choices,
calendar labels, and notification title and body. Keep the existing three-day
copy and Japanese and US English date formatting. This changes only display
text and formatting. Trial eligibility, checkout, reminder dates, defaults and
scheduling stay unchanged.

From apps/mobile/anicca-ios run
    python3 -m unittest scripts.tests.test_intro_locales scripts.tests.test_onboarding_ship_gate.OnboardingShipGateContracts.test_step_numbers_match_the_onboarding_order

The Swift check exercises the strings and answer structure. Check wrapping and
tap targets in the simulator separately using -ANICCA_LANG with each locale.

## Six-language simulator evidence

Use one unsigned build from main on a standard GitHub-hosted macOS runner.
Run the existing gate journey on a fresh iOS 26.2 simulator per language.
Check the welcome action and the headings on entry, comparison and reminder,
plus both reminder rows. Capture these four screens per language with synthetic
input. End before the trial CTA. No purchase, consent, chat, private credentials
or raw test logs. Keep the named PNGs, source revision and restricted diagnostics below. A failed locale
must fail the job without suppressing the other languages. Inspect all 24 images
before treating the layout as verified. This is separate from the release gate.

Deny simulator permissions at launch. Use both the stable UI-test device
argument and the subscription SDK test argument. This tests the actual
introductory views only, without initializing RevenueCat or requesting access.

Each language has its own 18-minute Actions step after a successful build.
A failure or step timeout must leave later languages eligible. The existing
150-minute job limit and one runner remain unchanged. Collect partial PNGs
even on failure. Maestro 2.14.0 [resolves the test output directory first](https://github.com/mobile-dev-inc/Maestro/blob/cli-2.14.0/maestro-cli/src/main/java/maestro/cli/report/TestDebugReporter.kt#L216-L225).
Read commands.json under the same per-language test directory as the PNGs.
The separate debug log directory is never evidence for a failed command.
Alongside the revision and screenshots, retain only the
last fixed phase, screenshot count, failed command index and allowed command
type per language. Never upload raw command arguments, logs or debug folders.
Missing or duplicate screenshots fail validation. All six steps and all
24 screenshots are required. Partial evidence cannot establish success.
Reserve 108 minutes for six language steps, 30 for the build, seven for
checkout and preparation, and four for collection and upload. Keep one
minute unassigned. The previous hosted build took about seven minutes.

Keep the artifact collector and its tests in .github/scripts. The app's
existing six_intro.py owns the locales and renders the same six flows.
A diagnostics-only change must leave the monitored iOS source tree unchanged.
Run the collector tests before configuring any SDK. Require a completed
phase and all four named screenshots per language. Preserve partial evidence
on failure without treating an interrupted run as a pass.

Record whether each locale's commands.json is missing, ambiguous, invalid
or readable. Only a readable report can identify a failed command. These
diagnostics do not replace the Maestro exit status, completion phase or
four required screenshots. Do not export raw step data or parser errors.

Before the first welcome check, reuse only the pinned Gate 06 startup guard on
the English simulator. Tap Cancel only for the Apple Account sign-in alert.
Keep the original locale, every screen assertion and screenshot, and stop before
consent. Include missing screenshot stage names from the four fixed labels in
diagnostics. A missing image cannot establish which command failed.
