# Onboarding tap evidence

Continue the evidence contract from [#10081](https://github.com/Daisuke134/anicca/pull/10081) for the first chat reply and the center, leading and trailing diagnostic taps. Keep the test driver, simulator isolation, job budget, signing and triggers unchanged.

[Attempt 2](https://github.com/Daisuke134/anicca/actions/runs/51081209855/job/157775430017) logged four verified passes. CreateArtifact timed out before storage. The 5,364 matched files do not establish why creation timed out.

1. Require a fresh evidence root, one run and a source SHA matching the checkout. For each named case require its direct nonempty log, verified JSON summary and xcresult with Info.plist. Keep the bundle contents. Exclude DerivedData and unrelated files.
2. Before upload, write the test step outcome, SHA, run/attempt and per-case verification with JSON SHA-256 to the log and [job summary](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands#adding-a-job-summary). Do not copy raw results, screenshots, paths, private configuration or chat text to this receipt.
3. Preserve available evidence after a failed test when provenance is established. Missing or invalid evidence fails. Keep [upload](https://github.com/actions/upload-artifact/tree/v4) errors fatal. A verification receipt never proves storage or release readiness.
