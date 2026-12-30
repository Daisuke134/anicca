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
