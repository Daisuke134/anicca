# RevenueCat subscription refresh

Both billing endpoints use the configured RevenueCat project, REST key and entitlement ID.
Only a complete active-entitlements list returned with HTTP 200 can change the plan.
An empty list, an expired entitlement or a list containing only other entitlements permits free.
A matching active entitlement, including one with a null expiration, grants pro.

Missing configuration, transport errors, other HTTP statuses, malformed entries and
unfinished pages leave the stored subscription intact. POST /api/billing/revenuecat/sync
returns the stored state on lookup failure. The webhook reports a failed lookup as an error.

Run the offline contract from the repository root with
`node --experimental-vm-modules --test products/anicca-products/apps/api/test/revenuecat-webhook.test.mjs`.

## Webhook release prerequisite

Configure REVENUECAT_IOS_APP_ID with the intended RevenueCat app ID before deploying
the webhook changes. Verify REVENUECAT_WEBHOOK_SECRET and the project and entitlement
settings at the same time. A missing app ID returns 503 without any persistence.

POST /api/billing/webhook/revenuecat authenticates before processing a body. Read the
type, subscriber and scope together from event, or from the root for legacy string
events. A different app, sandbox or another store receives 200 with no persistence.
Incomplete target subscription events receive 400. Only production App Store
subscription events refresh the stored plan. TRANSFER may be audited without a subscriber.

Save the original JSON envelope, subscriber and type before refreshing. Keep
UNCANCELLATION separate from RENEWAL. A failed audit, profile lookup, entitlement
lookup or write returns 500. A repeat of the same body uses the same audit key and
still rechecks current entitlements so a failed refresh can recover. Subscription
writes upsert by user ID. Repeated updates may change the last refresh timestamp.
