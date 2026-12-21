# Live audio in the minimal relay

The iOS LiveVoiceSession client uses the following authenticated Manager routes, with or without the /api prefix.

| Method | Path | Operation |
| --- | --- | --- |
| GET, PUT | /manager/voice/live/consent | Read, grant or withdraw consent |
| POST | /manager/voice/live/session | Request a budgeted session |
| POST | /manager/voice/live/stop | Stop an existing session |

Use the API member verifier with ANICCA_VOICE_MEMBER_JWT_SECRET scoped to these routes. Guest credentials do not authorize voice. Forward the verified member subject and the existing Manager service authorization. Never forward the caller's bearer token or trust a caller-supplied subject header.

Set MANAGER_LIVE_CONSENT to 1 only when consent handling is available. Session creation also requires ANICCA_VOICE_START_ENABLED set to 1. Leave starts disabled until Manager enforces funded per-call, account and global limits and a duration cap. Manager owns budget reservations and consent checks. Forward its rejection unchanged. Allow consent reads, withdrawals and stop requests even when starts are disabled. With grants disabled, keep reads available because the iOS client must fetch the current revision immediately before withdrawal.

Use a single upstream attempt, private non-cacheable responses, cancellation on client disconnect during setup and a 70,000-byte JSON limit for session creation only. Preserve the existing 64 KiB default elsewhere. Do not log request bodies, responses or credentials.
