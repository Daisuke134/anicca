# Minimal relay (no DB)

Render free tier: Root Directory `products/anicca-products/apps/api`
Build: `npm install --omit=dev --ignore-scripts`
Start: `node src/minimalRelay.js`
Env: PROXY_GUEST_JWT_SECRET, MANAGER_PRODUCT_URL, MANAGER_SERVICE_TOKEN (PORT is set by Render)
Routes: GET /health, POST /api/auth/guest, POST /api/manager/{chat,decisions,decide,outcomes}, GET /api/manager/health
Local round trip (fake upstream): guest token -> chat 200 echo; no token 401; unknown path 404.

## Signed-in chat

POST /api/manager/chat, its /manager/chat alias and the daily home request below use ANICCA_CHAT_MEMBER_JWT_SECRET.
Configure it as a reference to the API's member signing key, distinct from the guest key.
Keep PROXY_AUTH_JWT_SECRET unset on this minimal relay. Changing that shared setting would also
enable members on unrelated routes. The full API keeps its existing settings.

Accept the API's HS256 access token for issuer anicca-proxy and audience anicca-mobile
with an unexpired exp and a UUID sub. Forward only the verified subject with the relay's
service authentication. Preserve guest chat and reject member requests without the chat setting.
Run the focused tests with npx vitest run src/managerChat.test.js.

## Signed-in daily home decision

Allow verified chat members to POST exactly `/api/manager/decisions` or `/manager/decisions` without a query.
Require only `delivery_id` (UUID v4) and `context` with exactly these fields:

- `source` = `daily_home`
- `language` = `ja`, `en`, `es`, `fr`, `de` or `pt-BR`
- `time_band` = `morning`, `day`, `evening` or `night`
- `desired_state` = `calm`, `confidence`, `focus`, `self_love`, `letting_go` or `unknown`

Reject other member payloads, including profiles. Keep guest decisions under existing guest authentication.
Never issue a guest token on member failure. This grant excludes `/decide`, observations and research uploads.
Manager persists the assignment under the verified subject and delivery ID. Reuse the ID and context on retry.

## Anonymous chat response counts

For each POST entering the minimal chat handler on either alias, emit one JSON
line when the response closes. Use only these fixed fields and values:

- `event` = `manager_chat`
- `auth` = `member` or `guest` after verification and expiry checks, otherwise `unverified`
- `result` = `http_200` for a completed HTTP 200, `non_200` for other completed
  responses, or `aborted` if the connection closes before the response finishes

Do not include content, errors, identities, credentials, headers or request IDs.
Count by auth and result only. Counts include retries, guest probes and degraded
responses. A completed response does not establish receipt, a unique person or
benefit. Missing data and prior logs cannot establish a zero. Requests rejected
by body parsing before the handler are outside these counts.

## Signed-in decision records and withdrawal

Member requests must carry exactly one `X-Anicca-Record-Scope: account-v2` header.
This marks a client with a per-account queue. It is not proof of identity. Require
the verified member JWT for decisions, observations and withdrawals alike. Reject
unmarked or mismatched member requests with 401 before forwarding, so a legacy
device-wide queue cannot be attributed to the signed-in member. Guest uploads,
including withdrawals, keep their existing authentication and Manager validation.

POST /api/manager/decision-records and /manager/decision-records use the same member
verification as chat with a separate ANICCA_RECORD_MEMBER_JWT_SECRET reference to
the API member signing key. Keep this reference unset until the upstream accepts
the deployed record and withdrawal formats. A chat or voice setting alone does
not authorize records. Preserve existing guest submissions and scope upstream
writes to the verified subject. Never use this reference for summary, location,
twin or other routes. This only authenticates the caller. The private service
still validates consent, records and withdrawal. Run the focused chat and voice
tests before rollout. Removing the reference disables this member path.

For a withdrawal-only rollout with the ordinary member record reference
unset, use the independent ANICCA_WITHDRAWAL_MEMBER_JWT_SECRET reference
to the API member signing key. Only an account-scoped v2 consent_revoked
event in the exact iOS format may use it. Reject mixed payloads, missing
or repeated account markers and expired credentials. The normal record
reference takes precedence when configured. No other member write derives
authority from this setting. The existing guest route remains independent.
Removing this reference disables the withdrawal-only path.

The signed-in record scope covers only `v2` decisions and observations (including
withdrawals) and `voice-report-v1` reports. These formats require the product
service to verify research consent, a linked decision or a withdrawal as
appropriate. Reject missing, legacy or unknown schemas with 401 before
forwarding a member request. Like an unmarked queue, these fall outside the
member scope. Older clients drop non-withdrawal records on a 422.
Legacy guest events keep their original authentication and
format. An account scope marker cannot grant research consent. The separate
member reference remains unset during offline validation.

POST /api/manager/elder-plan and /manager/elder-plan use the same verification as chat
(guests, and members with ANICCA_CHAT_MEMBER_JWT_SECRET). The body carries codes and numbers only;
the private service refuses anything else.

GET /api/manager/elder-plan/:planId/voice and /manager/elder-plan/:planId/voice
verify the same guest or scoped member and forward the verified subject for
the private service to check against the plan owner. A general member key
cannot replace the chat setting. HEAD never requests audio. Live calls and record access keep their own scopes.

For both aliases, forward a decision record (including withdrawal) at most
once per inbound request. On transport failure, return the existing 503
without replaying the write. A dropped response can follow a successful
commit. Only an upstream acknowledgement with the matching record ID
confirms acceptance to the device.
