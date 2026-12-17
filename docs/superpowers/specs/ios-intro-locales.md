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
