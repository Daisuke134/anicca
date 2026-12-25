# Billing disclosure visibility

The paywall stage, a successful offering fetch and a fully visible billing disclosure are separate observations. Measure the last one in PaywallVariantBView with paywall_disclosure_visible through the existing analytics route. This measures layout, not attention, trial starts or revenue.

Require a current selected package, active scene, no purchase in progress, and the complete disclosure inside the viewport. Count once per view lifetime for each offering, product, trial availability, displayed eligibility state and regular amount/currency combination. Scroll position is not identity. Include flow_id, offering_id, product_id, has_trial and trial_presentation. Send price_micros and currency_code only as a valid pair. Never send rendered text, account identifiers or receipts in these properties. No change to research consent or purchase behavior.

From apps/mobile/anicca-ios run bash scripts/tests/test_paywall_visible.sh. Verify the native build separately. Until an eligible build emits the event and the analytics provider confirms it, report visibility as unknown. Separate test traffic and deduplicate delivery retries before interpreting the funnel.

Normalize invalid pairs before deduplication. Missing amount and missing currency are the same unpriced observation. In the shared analytics context, classify simulator and sandbox first. Missing or unrecognized receipt names and marked validation builds are unknown, never production. This client tag alone cannot prove a paying customer or exclude review traffic.

## Purchase attempts

Generate a fresh, in-memory UUID per purchase attempt on the main paywall. Declining a purchase opens no second offer (anicca-ops RULE CORE-BUDDHIST-INTERVENTIONS). Use the same `purchase_attempt_id` for `purchase_started`, `purchase_result` (including cancellation and failure) and any `trial_started`. On the main paywall, record `purchase_requested` before validation and either start or record `purchase_blocked` with the same UUID and reason (`package_changed`, `storefront_changed` or `storefront_unverified`). For a current lifetime package, report `storefront_changed` only if the revision changed or both the live and app country codes are known and differ. Missing country information without a revision change is `storefront_unverified`. Ignore repeated taps during purchase and empty selections. Capture the offering and trial presentation at tap time. Use `unknown` for an unspecified presentation. Include the regular price and currency on start using the same pair validation as disclosure.

Keep transaction identifiers local to deduplication. A missing or repeated transaction emits only an `unverified` result. For a new transaction, record SDK success with entitlement state `unknown` unless the active entitlement matches the selected product. Only a matching active trial emits `trial_started`. These observations do not establish settled revenue or change access, pricing or purchase handling. Never use a person or transaction identifier as the attempt key.

## Chat limit before the paywall

Record `chat_limit_shown` when a blocked send first displays the free-message limit notice. Keep one in-memory `limit_notice_id` (random UUID) while that notice persists, including repeated sends and returns from the plans sheet. Record `chat_limit_plans_tapped` for each distinct selection of View plans from that notice. Exclude plans opened from the menu. The notice has no independent close action.

Use the existing analytics context with only `flow=v13`, `surface=chat` and `limit_notice_id` as event-specific properties. Do not include messages, drafts, account or subscription details. These events measure notice display and navigation. They establish neither a rendered price nor a purchase. Keep the existing quota, draft and purchase behavior.

When a returning user opens the app already at the daily limit, apply the same bounded launch queue and StoreKit environment check to both events as to opening chat. Preserve their original times and order.
