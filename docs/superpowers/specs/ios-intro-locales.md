# V13 onboarding and plan comparison languages

Use the selected app language for the onboarding questions, examples, choices,
navigation, notification preview, and the Premium/free entry and comparison.
Spanish, French, German, Brazilian Portuguese and Korean must not fall back to English.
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

## Korean practice path

Keep Korean copy for the current set of guided practices, the notification
schedule, and the current menu. Keep the order, trigger, timing, and all existing
languages of the shipping practices intact. Count a practice as localized only
when every script key and visible instruction is covered, including newly
added standing and work exercises. The adaptive bell, delayed gong and interval
label use the same Korean wording in the menu, practice and lock screen.
Keep the user's exercise selection and the existing bell timing intact. When a
practice asks how a wandering mind felt or what it was thinking about, show
the prompt and all choices in Korean. Preserve the option to skip the prompt.

Resolve ko and ko-KR to ko, and bundle Korean system strings. Use the Korean
elder script, practice and record screens, share sheet copy and Premium steps.
Keep all existing message IDs, choices, entitlements and notification times.
Each daily word and the selected notification must use the same Korean wording.
When tomorrow has no regular bells, the Korean message explains that the
optional 10 pm reminder has its own setting.
Local-only participation sends no data. In Korean, explain separately
what sharing the view and sharing the optional answer each permit. Keep the
same default, separate choices and ability to decline as in every other locale.
A Korean-language UI does not establish the user's region for crisis support.
In Korea provide the local 109 and 1577-0199 options. Preserve medication and
immediate-safety routing. Localize the account recovery and withdrawal controls that existing members can still reach from Data Use. Do not add a call or chat surface. Keep recorded
narration independent of the displayed language. Offer silent start even when
only the bell is available. Korean audio, device checks
and store availability each need their own evidence before claiming delivery.

## Simulator evidence

Use one unsigned build from main on a standard GitHub-hosted macOS runner.
Run the existing gate journey on a fresh iOS 26.2 simulator per language.
Check the welcome action and the headings on entry, comparison and reminder,
plus both reminder rows. Capture these four screens per language with synthetic
input. End before the trial CTA. No purchase, consent, chat, private credentials
or raw test logs. Keep only the named PNGs and source revision. A failed locale
must fail the job without suppressing the other languages. Inspect all 24 images
before treating the layout as verified. This is separate from the release gate.

Deny simulator permissions at launch. Use both the stable UI-test device
argument and the subscription SDK test argument. This tests the actual
introductory views only, without initializing RevenueCat or requesting access.
