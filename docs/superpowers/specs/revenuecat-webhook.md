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
settings at the same time. A missing configured target app ID returns 503 without any persistence.

POST /api/billing/webhook/revenuecat authenticates before processing a body. Read the
type, subscriber and scope together from event, or from the root for legacy string
events. After authentication, event type validation and target configuration checks,
return HTTP 200 with `{"ignored":true,"received":false}` for a different app, sandbox,
a recognized non-App-Store source or VIRTUAL_CURRENCY_TRANSACTION. These notifications
never reach audit storage or entitlement lookup. An explicit other store can identify
an excluded event without an app ID. Currency events need no environment or store.
For subscriptions still in scope, missing or malformed app and store values receive 400.
Only production App Store subscription events refresh the stored plan. TRANSFER may
be audited without a subscriber.

Save the original JSON envelope, subscriber and type before refreshing. Keep
UNCANCELLATION separate from RENEWAL. A failed audit, profile lookup, entitlement
lookup or write returns 500. A repeat of the same body uses the same audit key and
still rechecks current entitlements so a failed refresh can recover. Subscription
writes upsert by user ID. Repeated updates may change the last refresh timestamp.

## Concurrent lookups

Both refresh paths reserve a PostgreSQL transaction ID before the provider request.
A successful upsert stores that order as a decimal string in the profile metadata.
An older result cannot replace a later successful refresh for the same profile, even
when requests run in different workers or one is a webhook and one is a sync.
An unavailable order leaves the plan untouched. No connection or database lock is
held across the network request. Both operations require the same writable PostgreSQL
cluster with pg_current_xact_id() available. Review saved order values after moving
data to a different transaction ID history.

Before release verify REVENUECAT_ENTITLEMENT_ID against the project's V2 entitlement
ID. A display name or lookup key may not match the IDs returned by the provider.
The subscription refresh types are INITIAL_PURCHASE, RENEWAL, UNCANCELLATION,
BILLING_ISSUE, CANCELLATION, EXPIRATION and PRODUCT_CHANGE. Other in-scope types,
including SUBSCRIPTION_EXTENDED, REFUND_REVERSED, NON_RENEWING_PURCHASE and TRANSFER,
are audit only. Profile lookup uses the mapped app_user_id and does not follow aliases.

The audit key identifies exact body bytes. Different serializations of the same
event can produce separate audit rows. Count logical events using the scoped event
ID, checking event_timestamp_ms and payload consistency across retries. The original
event timestamp does not order fresh entitlement lookups.

## Stored rights during outages

A RevenueCat row marked active cannot extend access beyond an explicit expiration.
Use the payload's expiration (ISO date or milliseconds), falling back to the stored
period end when the payload is absent, unreadable or has no expiration. A past
deadline yields free/expired without writing the row. Keep active access with no
deadline, current trials and the existing grace-period behavior for future deadlines.
This read path is shared by the sync fallback, mobile entitlement and notification jobs.
