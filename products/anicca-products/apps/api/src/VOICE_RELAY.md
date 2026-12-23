# Live audio in the minimal relay

The iOS LiveVoiceSession client uses the following authenticated Manager routes, with or without the /api prefix.

| Method | Path | Operation |
| --- | --- | --- |
| GET, PUT | /manager/voice/live/consent | Read, grant or withdraw consent |
| POST | /manager/voice/live/session | Request a budgeted session |
| POST | /manager/voice/live/stop | Stop an existing session |

Use the API member verifier with ANICCA_VOICE_MEMBER_JWT_SECRET scoped to these routes. Guest credentials do not authorize voice. Forward the verified member subject with the appropriate Manager authorization. Never forward the caller's bearer token or trust a caller-supplied subject header.

Set ANICCA_VOICE_MEMBER_SUBJECT privately to one verified member UUID. Consent grants and session starts require an exact match with the authenticated subject. An unset, blank or unmatched value returns 503 without contacting Manager. Keep consent reads, withdrawals and stop requests available to every verified member, including after the configured subject changes. The iOS client needs the current revision to withdraw.

Keep MANAGER_SERVICE_TOKEN for withdrawals, stop and all ordinary routes. Use a distinct MANAGER_LIVE_RELAY_TOKEN only for the configured member's consent GET, explicit grant and session start. If the dedicated token is absent, blank, padded or equal to the common token, deny grants and starts locally and report call_available=false. Read consent with the common token in that case and for other verified members. Configure Manager to accept the dedicated token before enabling it on the relay.

Set MANAGER_LIVE_CONSENT to 1 only when consent handling is available. Session creation also requires ANICCA_VOICE_START_ENABLED set to 1. Leave starts disabled until Manager enforces funded per-call, account and global limits and a duration cap. Manager owns budget reservations and consent checks. Forward its rejection unchanged.

On a 200 consent GET, overwrite any upstream JSON call_available with a boolean. Return true only when this verified member meets the relay's session-start checks and Manager sends X-Anicca-Voice-Start-Enabled equal to 1. Missing or different values mean false. This reports configuration readiness only. It neither grants consent nor reserves a session. Preserve non-200 responses and all write responses unchanged.

Use a single upstream attempt, private non-cacheable responses, cancellation on client disconnect during setup and a 70,000-byte JSON limit for session creation only. Preserve the existing 64 KiB default elsewhere. Do not log request bodies, responses or credentials.

Only session creation has a 15-second relay deadline. Manager can take 8 seconds to create a session and another 5 seconds to attach the stop control. Allow 2 seconds for the relay and response. iOS allows 18 seconds for this request within its existing 25-second connection limit. Client cancellation still aborts setup. The start request is never repeated automatically. Keep the 12-second relay timeout for reading consent, granting, withdrawing and stopping. The call duration still starts from the original reservation.

If Manager sends a 201 for a new session, finish reading the reply within that same deadline even if the caller leaves. When the downstream connection closes before Node finishes writing the reply, ask Manager to stop the known session once. Use the same verified member, a fresh stop deadline, the normal service credential and only the returned printable session ID. Never create a second session. A client disconnect before upstream acceptance still cancels setup. A completed relay write does not prove receipt by the phone. Manager retains the stop watchdog when no valid ID is available or the stop notification fails.

## Startup diagnostic

When the minimal relay starts listening, emit one JSON line with event
`voice_relay_startup` and four booleans. `memberConfigured` indicates a nonblank
member setting. `tokenSeparated` requires a nonblank common token and an unpadded,
nonempty Live token distinct from it. `consentEnabled` and `startEnabled` report
the two switches independently (exactly `1`). Never include setting values,
identifiers or request data. These flags cannot verify a member match, consent,
upstream availability or remaining budget.
