# iOS chat — terminal state for interrupted sends

On the #10014 integration branch the transport has a 20 second upper bound. The view also checks task cancellation and auth generation before and after awaiting the reply. Returning from either check without closing the accepted outbox entry leaves its pending count nonzero. The quick reply gate needs pending == 0. This is an independently forced regression case, not proof of how a production request failed.

- Check membership, generation and cancellation on the main actor immediately before sending and before applying a response.
- Cancellation on the same account clears that turn and exposes its existing manual Retry. A superseded turn or changed login must not post again or expose a retry. No automatic resend, duplicated chat bubble, quota increment or synthetic success.
- Another concurrent turn must stay pending. Exercise cancellation at both boundaries, including a late success from an uncooperative client. Preserve ordinary success, quiet, failure and stale comedy behavior.
- No network, profile data, new persistence, timeout extension or production call. Local Swift state tests and an isolated view-delivery probe precede the signed device check.

## Explicit stop while waiting

- A 44 pt stop control beside the typing indicator has a six-language accessible label and preserves the draft. [Chat UI's accessible stop button](https://github.com/huggingface/chat-ui/blob/9ade48c31be67fe65e209ddfe8fa7e49ebc84620/src/lib/components/StopGeneratingBtn.svelte#L13-L21) illustrates this interaction.
- While pending, consume a standalone stop request in any supported language (e.g. 返信不要, やめて, ストップ, stop, no reply) before quota and submission. Clear the submitted command. Never send, count or track the command. Quotes, questions, longer messages and idle submissions retain normal handling.
- Both paths retire all pending IDs including comedy. Preserve earlier failures. Check membership before sending and after awaiting so late results cannot surface or create retries even after a new turn begins. An already dispatched request may still finish remotely.
- Replay both Return callback orders using the actual outbox and composer. At the quota limit, preserve ordinary drafts and idle stop text. Only an explicit stop during a wait clears its command and retires the editor without spending a turn. Late callbacks must leave the next draft untouched.
