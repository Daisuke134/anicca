# Billing disclosure visibility

The paywall stage, a successful offering fetch and a fully visible billing disclosure are separate observations. Measure the last one in PaywallVariantBView with paywall_disclosure_visible through the existing analytics route. This measures layout, not attention, trial starts or revenue.

Require a current selected package, active scene, no purchase or retention cover, and the complete disclosure inside the viewport. Count once per view lifetime for each offering, product, trial availability, displayed eligibility state and regular amount/currency combination. Scroll position is not identity. Include flow_id, offering_id, product_id, has_trial and trial_presentation. Send price_micros and currency_code only as a valid pair. Never send rendered text, account identifiers or receipts in these properties. No change to research consent or purchase behavior.

From apps/mobile/anicca-ios run bash scripts/tests/test_paywall_visible.sh. Verify the native build separately. Until an eligible build emits the event and the analytics provider confirms it, report visibility as unknown. Separate test traffic and deduplicate delivery retries before interpreting the funnel.

Normalize invalid pairs before deduplication. Missing amount and missing currency are the same unpriced observation. In the shared analytics context, classify simulator and sandbox first. Missing or unrecognized receipt names and marked validation builds are unknown, never production. This client tag alone cannot prove a paying customer or exclude review traffic.

A missing or whitespace-only localized price prevents a visibility observation even when a numeric amount exists. Never transmit the rendered price string. Report package availability separately from refresh_succeeded so cached offers cannot prove a successful refresh.

Require a nonblank formatted billing period for every recurring plan. When the disclosure offers an eligible or conditional trial, also require its formatted duration. An ineligible subscription need not show a trial duration. A lifetime purchase has neither a billing period nor a trial. Never include localized text in analytics.
