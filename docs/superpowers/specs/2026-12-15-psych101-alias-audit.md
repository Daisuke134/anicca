# R-07 sensitivity of binary decisions to arbitrary labels

Follow-up to [direct prediction](2026-12-15-direct-sequence.md). Freeze the
submitted model files before scoring. This is an exploratory check on known
development histories, with no new L3 cases and no production routing.

* Keep all cases whose last 24 visible choices contain exactly two unique
  normalized values, even when the final answer is novel. Pin the source,
  original full list of encoded keys and the binary subset. Count decisions
  on cases, deduplicate model calls only.
* Reuse the two original full AB submissions. For every sorted binary key in
  the prepared input, render A as C and B as D in the choice sequence only,
  keeping the instruction and model fixed. Store the original binary key and
  the two probabilities in C,D order using the original JSONL wire format.
  Do not pass IDs, study names, free text or targets to the model.
* Primary outcome is within-CD prediction changes after swapping and then
  decoding the labels. Track raw fixed letters, total variation, ties,
  top-choice accuracy and changes across the two alphabets. For ties pick
  the earliest observed option after decoding. Never infer robustness from
  averaging a pair and evaluating that same average against its reversal.
* Compare a fixed routing rule to both the pooled model and the transition
  rule. Where both decoded predictions agree, return the model decision.
  On disagreement use the most frequent successor to the last choice,
  breaking ties in favor of the most recent successor, defaulting to the last
  choice. This fallback does not depend on outcomes. No fitted threshold.
* Pair cases within study families, resampling families 20,000 times, seed
  101500. Check CD routed accuracy minus pooled, CD routed accuracy minus
  transition, and reduction in cross-alphabet changes relative to pooling.
  A descriptive improvement requires positive lower 95% bounds on all three.
  This does not demonstrate real treatment benefit or generalization.
* Reject unaligned or unverified inputs. Return aggregate counts only.
  File digests cannot establish that an external submitter used the declared
  model. Record model and inference provenance separately.

From the repository root, run the following in addition to the direct test.

```sh
python3 -m models.manager.eval.psych101_alias_audit prepare /path/to/new-private-binary-keys.json
python3 -m models.manager.eval.psych101_alias_audit score \
    --candidate-ab ab.jsonl --candidate-ab-sha256 "$AB" \
    --candidate-cd cd.jsonl --candidate-cd-sha256 "$CD" \
    --reference-ab ref-ab.jsonl --reference-ab-sha256 "$REF_AB" \
    --reference-cd ref-cd.jsonl --reference-cd-sha256 "$REF_CD"
```
