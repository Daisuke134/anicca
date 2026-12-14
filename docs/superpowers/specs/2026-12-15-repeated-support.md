# R-02 / R-08 · repeated quick support in typed chat

Observed 2026-12-15 06:54 JST. With the 1.12.5 guest networking code on Linux and the live API, the sequence Later, Feeling low, Feeling low produced three nonempty replies. The last two English replies matched in full (77 characters each). The corresponding Japanese pair differed. State and alternatives were not captured. The observation cannot establish that either plan had an equally good alternative.

## Decision contract
- Preserve the existing three-way forecast, validation and single delivery. Provide the current message and its existing transient history to the final selector for typed chat only. Keep the history out of logs, durable storage and output. Issue no additional inference requests.
- For a repeated English or Japanese low-mood quick message, including exact typed equivalents, promote the other listening line only for automatic chat in support state if the normal winner is identical to the immediately preceding answer. Require a valid final pair with literal iOS U/A separators, a distinct alternate, equal net score, and no higher intrusion. No fallback to generated filler.
- Retain the original when unsafe, untied, unclear, or an intervening turn occurred. Keep danger, stop, silence ties, ads, voice, ordinary and comic decisions unchanged. History provides a comparison string only and never supplies any new text.
- Check both CLI selection and the HTTP contract with synthetic data. Compare the same two live guest sequences after rollout. A different reply alone cannot prove which internal branch ran, user benefit or phone readiness.
