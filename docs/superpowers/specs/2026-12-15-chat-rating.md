# R-10 • Optional immediate reply rating on iOS

On a verified App Store installation, allow a participant to rate a single successful, ordinary chat reply. Never solicit a rating on a comedy check-in (which explicitly stays local), a silent turn, a failed send, a restored message or a reply whose request crossed account or consent epochs. Never gate conversation on research consent. Do not change any prompt, routing or score prediction.

Keep one invitation in volatile view state bound to the message UUID and a distinct, fresh research UUID. Do not reuse a research identifier for the reply API or analytics. Resolve the invitation only for the same consenting account after showing the reply. Dismiss on a new turn, expiry, opt-out or submission. Require an explicit, localized disclosure about exactly what goes to Anicca for research and an affirmative submission. Leave unanswered cases missing.

Record lighter, same, worse as 1, 0.5, 0 on v2 benefit_check from display up to 1,800 seconds inclusive. This measures a voluntary, immediate self-report only. Keep the 7-day survey separate. No reply text, account identity, rating analytics or marketing linkage. Recheck permission and known case at queue time. One rating per case, with a stable record ID for offline retries. Never evict other events to fit a rating. Existing withdrawal must remove queued ratings. Do not use the assignment probability as a predicted benefit or infer a treatment effect.

Test serialization, mixed push/chat activity, zero rating, double submission, owner changes, expiry, withdrawal and re-consent. Verify the payload against the v2 receiver using only synthetic records. Release requires running the iOS target and checking the real signed flow, including accessibility and outside-production suppression.

## Receipt requirement after review

A consent toggle cannot establish renewed permission on the server. Require the existing matched, positive server receipts for both the decision and the shown event before offering or enqueuing a rating. A 422, missing or mismatched receipt cannot unlock it. Do not wait on receipts to render chat. Invalidate pending UI invitations on account transitions, even if the original account returns. "Shown" indicates an application display event and does not prove the message was read.
