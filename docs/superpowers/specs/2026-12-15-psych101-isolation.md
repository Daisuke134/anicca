# R-07 Psych-101 choice adapter isolation

The legacy choice benchmark hands the scored record to predictors. That lets a
predictor read the final answer, participant and experiment. The random
reference also samples from final answers in the whole study. In a singleton
study it always guesses the answer, including choices never visible in history.

## Acceptance

1. Each predictor call receives a fresh frozen value with only the visible
   transcript prefix. The answer, participant, study, ID, source, flags and
   hidden record stay with the scorer. Unsupported or crashing adapters count
   as invalid misses. Mutating a view must not affect scoring or another arm.
   This API boundary is for trusted code, not a Python sandbox. The transcript
   itself may contain task cues. Keep the separate masked sequence test for
   comparisons on choices alone.
2. Sample uniformly over the participant's distinct normalized prior choices
   in first-appearance order. No future, target or peer choices enter this
   reference. Keep the first-choice reference. Retain population mode as an
   explicitly retrospective leave-one-out comparison with deterministic
   lexical tie-breaking independent of the held-out answer and its position.
3. Preserve report keys and CLI. Identify changed reference semantics in new
   reports so older random scores are not mistaken for comparable results.
   Existing failure traces are scorer-side, never an adapter input.
4. Demonstrate the old failure, then pass the focused and full evaluation
   tests. Repeat the pinned development benchmark with frozen direct and
   binary submissions. Require identical aggregate outputs on both. Compare
   before and after counts for random guesses outside observed histories.

Implementation order is to cover singletons, peer contamination, tie order
and mutation with small tests, isolate the public input, revise the two
reference calculations and replay the fixed scores. This adds no new L3 cases.

5. For each arm, report accuracy differences against each fixed reference.
   Use the same paired resampling of whole study families as the masked
   sequence protocol. The beats field requires a positive lower bound on
   the paired difference and zero invalid outputs. With one family or fewer, omit the interval and
   never report superiority. Retain individual row-based intervals only
   as descriptive statistics. This diagnostic does not certify promotion.

6. Include the last visible choice in every comparison and in strongest
   reference selection. Preserve repetitions when extracting it. Use the
   same reference in the history classifier. Count every miss including
   invalid outputs, retain synthetic provenance and cap only the preview
   of raw traces at 50. Reject misaligned traces. Recheck the pinned
   development rows with the frozen history model settings and report
   aggregate counts only. These rows remain outside the five-slice gate.
7. Apply the same paired family test to the standalone history classifier.
   Retain its row interval for description. A pass requires valid predictions
   and positive lower bounds against every reference. Report version drift
   separately from the archived receipt. Never replace its scores.

## Reproduce the archived history comparison

Use the pinned source revision from the blind sequence scorer. Report archive
agreement separately from the family comparison. Match training size, ordered
miss hashes, all experiment counts, history score and last-choice score. The
other historical references use different definitions and are excluded.
A different fitted model must never silently stand in for the archived one.

Run `bash models/manager/eval/replay_psych101_history.sh` on Apple Silicon with
Clang, Python 3.12, Cython 3.1.6, NumPy 2.6.0, SciPy 1.18.1 and scikit-learn
1.8.0. Compile only the tree criterion from the installed wheel in a temporary
copy with floating-point contraction disabled, leaving the installation intact.
Exit nonzero on disagreement. Use `on` for the sensitivity check. Report both
outcomes. These development results cannot select a promotion setting.

With identical inputs and seed, contraction off reproduces 310/500 and all
190 archived misses. Contraction on matches the native wheel at 306/500.
The paired lower bound against repeating the last visible choice changes from
+0.59 to −0.88 percentage points. Superiority is sensitive to this setting.
