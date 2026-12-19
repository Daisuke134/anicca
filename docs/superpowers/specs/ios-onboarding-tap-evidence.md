# Onboarding tap evidence

Run center, leading and trailing tap tests on separate fresh simulators. Keep the one-hour job limit. Bound the test step to 58 minutes for setup and failure evidence upload. Timeout is a failure.

Collect the run's source.txt, direct logs, result summaries and complete xcresult bundles. DerivedData contributed 5,171 of 5,316 files in run 49979695119. Retain all 145 remaining files on replay. Missing evidence fails. Keep assertions, signing, triggers and publication unchanged.

After the simulator succeeds, require exactly one run directory, the checked-out SHA and nonempty log, JSON and xcresult/Info.plist for each tap position. A partial run fails but still reaches the unconditional upload. Keep the workflow contract test in .github/scripts so changes to CI alone do not trigger Apple builds.
