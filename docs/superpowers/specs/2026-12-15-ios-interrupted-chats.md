# iOS chat — terminal state for interrupted sends

On the #10014 integration branch the transport has a 20 second upper bound. The view also checks task cancellation and auth generation before and after awaiting the reply. Returning from either check without closing the accepted outbox entry leaves its pending count nonzero. The quick reply gate needs pending == 0. This is an independently forced regression case, not proof of how a production request failed.

- Check membership, generation and cancellation on the main actor immediately before sending and before applying a response.
- Cancellation on the same account clears that turn and exposes its existing manual Retry. A superseded turn or changed login must not post again or expose a retry. No automatic resend, duplicated chat bubble, quota increment or synthetic success.
- Another concurrent turn must stay pending. Exercise cancellation at both boundaries, including a late success from an uncooperative client. Preserve ordinary success, quiet, failure and stale comedy behavior.
- No network, profile data, new persistence, timeout extension or production call. Local Swift state tests and an isolated view-delivery probe precede the signed device check.
