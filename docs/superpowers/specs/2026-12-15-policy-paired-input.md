# R-07 | Hillstrom adapter boundary and paired IPW comparisons

The scorer owns the logged assignment, propensity, outcome, row identity,
dataset and metadata. The adapter receives a fresh immutable two-field
value with `surface` and `context` only. Keep the text seen by the existing
GGUF runner unchanged. An adapter that relies on case IDs or labels must
not work on this path. Copy the evaluation rows before invoking any adapter
so that changing the original list or mutating an input cannot change the
scoring rows or subsequent inputs. This protects the callback interface,
not against malicious Python with process or file access.

Use only the seven historical attributes rendered by the existing context
builder. Validate numeric fields, purchase flags and the known regions and
channels before interpolation. Extra keys must not enter the prompt.
The common treatment description and visit objective are fixed instructions.
Keep the pinned source, deterministic stratified draw and existing invalid
output accounting. Callers supplying custom cases own their context text.

For every candidate, compare to always-pass, always-send and the original
single seeded uniform random action vector fixed before resampling. Hold all
actions fixed. Compute one IPW contribution per row for each policy.
Bootstrap the mean of paired row differences with the same sampled row
indices as the marginal IPW intervals. Do not compare marginal interval
bounds with a baseline point or subtract independently computed quantiles.
Preserve existing arm and baseline fields. Return each signed difference and
its percentile 95% interval under `paired`. Keep `beats` a descriptive flag
only when the reported paired lower bound is strictly positive and there
were no invalid candidate actions. Do not claim superiority when no action
was measured. Keep unavailable arms unmeasured. Explain the comparison in
the output and show signed intervals in Markdown.

Check that identical policies always give zero contrast, including on
uncertain samples. Cover an example where a marginal comparison would pass
and a paired one would not. Verify by independent recomputation with fixed
seeds on synthetic inputs. Test the real GGUF prompt boundary with a fake
model and run the full deterministic evaluation suite. Do not emit source
rows or participant records. This is a development diagnostic for visits on
a reused sample. It is not an equal-contact-budget comparison, a simultaneous
interval over many models, a model promotion, or evidence of reduced distress.
