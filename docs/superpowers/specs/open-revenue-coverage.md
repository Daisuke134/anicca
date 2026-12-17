# Preserve revenue coverage before publishing Open metrics

Compare the sanitized candidate with the checked-out main dashboard after
generation, before copying, committing or publishing it. Use the shared
RevenueCat coverage checker and its tests from the existing operations
checkout. Stop on loss of an observed chart, all values of a previously
populated series (including cohort cells), or an app-level breakdown.
Require fresh observations and preserve legitimate zeros. A failed check
must leave the previous snapshot intact and skip deployment. Never log
chart payloads. Keep existing repository permissions and triggers.
