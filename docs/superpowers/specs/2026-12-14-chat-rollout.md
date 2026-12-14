# iOS mascot chat recovery · Railway mirror · 2026-12-14

The deployed bundle at 2eb7089d allows a 30 s model wait and 400 completion tokens. An empty or failed generation returns 503. Installed clients may remain on “Anicca is thinking”. The main repository contains fixes #9860 and #9914. Apply only chat changes to this deployment bundle.

## Acceptance

1. Keep authentication, malformed request (422), unconfigured service (503) and ordinary reply contracts. Never echo hidden reasoning or pass the name field onward.
2. For valid chat use 1500 completion tokens. Once an authenticated request has a valid parsed message, use one monotonic deadline of 9.8 seconds (reserving 200 ms within 10 seconds for scheduling and serialization) across personalization, generation and optional writes. Existing clients can stop waiting after 12 seconds. Network and authentication time are outside this local budget. Allow at most one retry on an empty, reasoning-only, invalid or transiently failed completion. Each model socket timeout must fit the remaining budget, capped at 6 seconds. Stop waiting even when the provider ignores the socket timeout.
3. On exhausted generation return a short, nonempty Japanese or English reply, HTTP 200 with degraded=true. Do not store a fallback in memory, learning or reaction history. Add no message, context or user logs.
4. Test using the real route and local fixtures only. Keep unrelated endpoints, deployment settings, twin activation and dependencies unchanged. No release or real chat calls. Confirm the production branch and build separately at release time.

## Additional acceptance for optional one-turn comedy and measurement

5. Mirror the canonical one_liner and ogiri request contract. Send only the explicit format and supported locale as context. Skip twin reads and all writes (including feedback) regardless of client flags. Keep support and crisis instructions ahead of humor. The next ordinary message retains its existing consent behavior.
6. For each /manager/chat request, emit exactly one response result with status, elapsed milliseconds and generated/fallback/error only. Do not include prompts, replies, tokens, identifiers, model, format, language or exception text. Keep the localized degraded fallback compatible with older clients. Updated iOS uses degraded=true to offer manual retry instead.

## Route budget and persistence

7. Allow 950 ms total for optional profile and memory lookup. Ignore late results and move on with only the available context. The remaining time includes model queueing and retries.
8. Send a generated reply even if an optional record fails or times out. Run the delivery reaction off the event loop. Do not start new work after expiry, repeat writes, or replace a generated response with a fallback. A synchronous operation already running may finish in the background.
9. Test delayed profile, recall, model, delivery observation, memory and learning writes using local fixtures. Preserve authentication and request validation responses.

## Duet addendum (after deployment 060925c4)

These requirements extend the opt-in iOS human/AI duet in docs/superpowers/specs/2026-12-14-anicca-duet.md. No autoplay or new service.

10. Accept only context.duet_style in comic, listen, encourage or auto. Reject any other explicit style, including null and misplaced top-level style, with 422 before generation or personal lookup. Retain only this style and a supported language as context, even if old comedy fields, consent, delivery or forged memory accompany it.
11. Use the existing Anicca companion and the partner's confirmed text for one short spoken turn. Listen reflectively, encourage without pressure, riff on the setup when invited, or select a response sensitively. Do not joke about pain, claim to be a therapist, diagnose or validate an unsupported belief. Support and emergency guidance take priority over comedy.
12. No duet memory read, memory write, learning, delivery reaction or new logs. Only a non-empty generated duet response receives duet=true. Preserve the existing degraded fallback with no duet marker so the client can block playback. Keep normal chat and older comedy unchanged.

## Simulation before delivery (supersedes 10–12 for new clients)
13. Typed opt-in uses context.intervention_channel=chat. For calls, require message="" (an old server must reject before personal lookups), duet_text, allowed duet_style, optional duet_scene=conversation/duo/solo/viewers and private in-session duet_history <=800 chars. No twin, consented writes, or reaction recording for these turns. The latest utterance determines whether to continue, wait or support. Never speak over the performer's introduction, laughter or stop request. No live audience ingestion in this implementation.
14. Keep a single Anicca persona across channels. One provider proposes two alternatives and silence, predicting immediate helpfulness and intrusion for each. Rank by predicted helpfulness minus twice intrusion, prefer silence on ties, block inappropriate styles in support cases and block silence and comedy in danger. Reject incomplete or malformed predictions instead of reading candidate JSON aloud. Never expose forecasts to users or treat them as measured benefit. A single-turn pass must be explicit, not a timeout. Provider is replaceable behind the same contract.
15. Require duet=true (voice only), simulated=true and choice on success. No automatic speech or embedded token in this server. Existing installed apps and ordinary unaffiliated requests keep the bounded chat path. Use artificial fixtures only.

## Scene and character addendum after 2aa566a9

16. With explicit comic intent or a confidently invited playful premise in auto, simulate two different in-character comic replies and pass. Select the better low/moderate-intrusion reply by projected helpfulness minus twice intrusion, allowing an invited reply on a tie with silence. Pass if both predict high intrusion or if silence scores higher. Where a suggestion is invited, give an honest reason, leave an easy opt-out, and never pressure the listener. Refuse malformed or duplicate comic candidates. In all styles stop, support and danger override humor. Keep noncomic chat and voice reply contracts.
17. Carry forward the role and a concrete detail from the current setup or this scene's supplied history. Use short original incongruity and callbacks without explaining the joke.
18. Allow an ad scene only for an ethical general-audience draft, never publication. Forbid personal targeting, disease or efficacy claims and coercive sales pressure. Require a positive draft self-check for non-safety spoken ad lines. No new external actions, telemetry or personalization.

## Live response budget after 000e7b04

19. Synthetic rehearsal produced five degraded results in nine opt-in requests. Use OpenRouter DeepSeek V4.1 Flash's supported JSON object mode and effort none on simulated turns only. Keep all three explicit forecasts. Validate before returning, retry an invalid plan once inside the same wall-clock budget. Leave ordinary clients, other models and hosts unchanged.
20. An explicit stop or rejected ad must never generate a spoken draft. Permit a compact stop object without unused lines. Use short Japanese, retain the role, and do not promise timing or efficacy. Test malformed, unsafe, empty and legacy traffic separately.

## Shorter forecast contract after 952ad8ed
21. In two separate nine-case replays, the solo request degraded twice. Remove the need to reproduce nested action labels and blank pass lines. Forecast two short lines and silence with explicit bounded scores. The server maps intent and safety state to actions. For an invited reason, offer two honest options. For general advertising, choose only a relevant non-coercive draft or pass. Do not advertise to someone in distress. Preserve the legacy array parser, validate scores, prefer silence to harmful humor. Preserve rejection on invalid output.
