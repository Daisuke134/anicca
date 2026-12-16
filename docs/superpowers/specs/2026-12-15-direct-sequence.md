# ManagerBench R-07 | Psych-101 direct sequence predictions

A reusable, model-independent development track. The earlier predictor router
compares two predictions using their historical hit counts. This track asks a
model to predict a person's next action directly from up to 24 prior choices.
It withholds real answer text, trial instructions, names, IDs and outcomes.
It cannot answer whether an intervention helped or model a national population.

1. Reuse the pinned methods and byte checksum in the Psych-101 500-case loader.
   Keep the original final answer sealed until scoring. Map the visible window
   to A through X by first occurrence and include the reversed label mapping.
   Deduplicate identical inputs. Provide a deterministic prompt and candidate
   order to each adapter. Only experimenters hold the private vectors.
2. Require a complete distribution per input from each model, restricted to
   the labels in that window, in alphabetical order. Reject duplicate, missing,
   foreign, non-finite, invalid, out-of-order or changed submissions as a unit.
   Keep model revision and inference settings with each run. Score only after
   both prediction files are frozen. Input and submission digests identify
   the exact artifacts. Never expose individual rows in the report.
3. Map both distributions back to choices, average probabilities, and take
   argmax with first observed label as tie breaker. Report orientation-specific
   hits and flips, window coverage ceiling, singleton windows, matched changes
   and both-correct/both-wrong counts. Compare repeat, mode and first-order
   transition using the same window. Break frequency ties by recency and use
   repeat if the last action has no observed successor.
4. Every case stays in the denominator including novel final choices. Report
   paired difference and resample study families together, 20,000 replicates,
   seed 101500, percentile positions 500 and 19500. Row Wilson intervals are
   descriptive. The public development set is reused. No L3 increment or
   deployment promotion. No training or model inference from CI tests.

## Local adapter contract

Run from the Anicca root. Requires access to the pinned public data. Use
a private directory with permissions restricted to the experimenter.

```bash
umask 077
python3 -m models.manager.eval.psych101_blind_sequence prepare /path/to/new-private-keys.json
python3 -m models.manager.eval.psych101_blind_sequence score \
    --candidate candidate.jsonl --candidate-sha256 "$CANDIDATE_SHA256" \
    --reference reference.jsonl --reference-sha256 "$REFERENCE_SHA256"
```

For each string in the prepared JSON array, send prompt(key) as a single
user turn. Do not include history outside the key. Restrict the first answer
token to A through the final label in that key. Apply softmax to these raw
logits. Use an adapter with one token per allowed letter at the answer
position. For example, private JSONL for the key ABA could contain
`["ABA",[0.65,0.35]]` followed by a newline. Include *every* key in order.
A model without the required logit access remains unmeasured in this track.
Compute SHA-256 over each submitted file immediately after generation and
seal both digests before scoring. Checksums detect later changes but do not
independently prove model identity or absence of training contamination.

Keep model revisions, tokenizer and prompt wrapper, inference engine,
precision and generation settings in a separate receipt. The scorer checks
the bytes and trial population. It cannot audit how a vendor ran inference.
Publish aggregates only, including the number of eligible cases. The
protocol compares decisions within the observed window. It does not assign
zero probability to novel human choices in general.

Input delivery checks must reject servers ignoring byte ranges before
reading any payload, require the expected Content-Range and verify the
length with a bounded read. Verify the sample hash before scoring. Changes
to this shared loader must preserve the earlier marker checks. The report
also includes a diagnostic subset with at least two labels and the answer
in-window. Compute both models' paired differences versus last-choice repeat
on the entire sample, including answers outside the visible window.
