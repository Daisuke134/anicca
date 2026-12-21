# Render relay Worker candidate (local only)

The existing `anicca-relay` service runs the minimal Express entry point on the `relay/minimal-entry` branch. The Worker candidate wraps that same app with Cloudflare's Node HTTP adapter. It does not start the full API, a database, or Prisma. It does not change the Render entry point, callers, routes, DNS, or deployment workflows. The config declares no routes and disables the workers.dev and preview URLs.

## Local contract check

From `products/anicca-products/apps/api`, use Node 22 and run:

```sh
npm ci --ignore-scripts
node scripts/relay-worker-smoke.mjs
```

The script runs the Node relay and local workerd against one synthetic loopback upstream. It uses pinned Wrangler 4.176.0, disables telemetry, and passes synthetic fixture bindings. Use a clean checkout without `.dev.vars` or `.env` files. The Node build target is required for Express's Node-only dependencies; the script supplies `WRANGLER_BUILD_PLATFORM=node`. No Cloudflare login or remote session is needed.

The candidate preserves the aliases with and without `/api`, JWT signing and validation, the member and guest contracts, the 64 KiB JSON limit, the fixed upstream method/path map, and the existing 75-second upstream timeout. It forwards a configured service credential and the verified subject, rejects redirects, and does not replay a POST or DELETE after a network failure. A GET can retry once. This relay currently returns JSON, not a streaming response. The test covers both directions of guest-token compatibility, member/expired/missing credentials, aliases, an upstream error response, redirect rejection and failed-write call counts. It is not a hosted performance test.

## Before any separately approved cutover

1. Review fixed URLs, overrides and traffic by caller. The existing manager chat e2e script defaults to the Render origin; the current iOS Manager client defaults to the Railway origin, not Render. Unknown external callers must not be treated as migrated. No caller has been changed by this patch.
2. Decide how to preserve guest and member session compatibility, and check the upstream route and auth on a separately approved staging origin before redirecting traffic. Bind `PROXY_GUEST_JWT_SECRET`, optional `PROXY_AUTH_JWT_SECRET` for member tokens, and `MANAGER_PRODUCT_URL` plus `MANAGER_SERVICE_TOKEN` via the approved settings or secret store. Never put production values in Git, fixtures, or logs.
3. Measure representative CPU, request size/rate, error rate and latency on the actual destination and agree on the caller-level rollback threshold. The documented Workers Free ceilings are 100,000 requests per account per day and 10 ms CPU per HTTP request; local pass does not prove those ceilings or client deadlines are met. Pause rather than cut over if they cannot be met. Do not add write retries in either client or proxy without verified upstream idempotency.
4. Keep Render and its prior caller configuration intact. If a later cutover regresses, restore the previous caller URL or routing configuration; do not replay uncertain writes. Verify the old `/health` and one approved test cohort before resuming. Revert this code commit separately if needed. There is nothing to roll back in production from this draft.

Cloudflare references: [Node HTTP adapter](https://developers.cloudflare.com/workers/runtime-apis/nodejs/http/), [Workers limits](https://developers.cloudflare.com/workers/platform/limits/).
