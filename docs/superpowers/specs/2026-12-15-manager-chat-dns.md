# Minimal relay · Chat DNS resilience

On 2026-12-14 the two synthetic chat requests returned 503 after successful guest auth. DNS resolution can fail before the private service receives a request.

- Scope this change to POST /api/manager/chat and /manager/chat in minimalRelay. Keep the existing token validation, expiry, subject, service auth, body and response contract. Other paths and the full API remain unchanged.
- Attempt the system resolver for each new connection. If resolution times out or is temporarily unavailable, reuse only a successful result for the same configured HTTPS hostname and address family for less than 60 seconds. Never cache failures or extend expiry on a cache hit. Fail closed on permanent errors, empty cache and expired entries. Keep the URL, TLS verification and SNI intact. No other resolver or fixed IP.
- Send exactly one upstream POST. Include DNS, connection and reading the response in an 11 s relay timeout, below both the current 18 s and earlier 12 s iOS request limits. Preserve non-2xx JSON, including explicit errors and degraded outcomes. Keep logs free of messages, addresses and credentials.
- A locally produced 503 must carry a Boolean retryable flag. Set it false for configuration failures or uncertain delivery and true only for a confirmed pre-connect EAI_AGAIN. Preserve upstream response bodies.
- Measure offline with deterministic injected DNS and local requests. Confirm first failure, transient recovery, expiry, family separation, no retry on ambiguous transport failure, and unrelated routes.

## Local verification

Run from `products/anicca-products/apps/api` with the lockfile dependencies installed.

- `npx vitest run src/managerChat.test.js` passed 15/15. The original relay made two calls when the upstream connection closed ambiguously. The changed relay makes one.
- A separate loopback HTTPS check used a local test CA, certificate for a test hostname, forced connection close and the real Undici Agent. Normal DNS, EAI_AGAIN and ENOTFOUND yielded 200, 200, 503 with three DNS attempts, two upstream POSTs and correct SNI.
- `npx vitest run --maxWorkers=4 --minWorkers=1` passed 609/621. All 12 failed tests in problemNudgeApnsSenderJob and problem_nudges/catalog also failed on the unchanged 7aa80fe5a2 base.

A cold process has no fallback address. The relay cannot fix an unavailable Manager or guarantee the whole iOS round trip fits its deadline. Confirm the running service uses this entrypoint before deployment.
