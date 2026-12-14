# R-07 | Group decision prediction and automated discrimination

Before any inference or predictive score, freeze the full control arm of
[Zenodo 6561426](https://zenodo.org/records/6561426), humans_control_dataset.csv (CC0).
12 groups of six, ten rounds. One simultaneous forecast per group for round six.
Use only the five preceding choices of the six anonymous seats and their combined sum.
Order by first appearance within group. Never condition on age, gender, payoffs, success,
player identity, future actions, future sums, treatments or the judge. Exclude no groups.
No imputation. Fail on a changed digest, repeated seat/round, invalid contribution, wrong
shape or incomplete generation. Do not export human rows, transcripts, or identifiers.

Methods: previous round, fixed 2 (equal shares of the threshold), Qwen3 4B Instruct
2507 Q4_K_M, same model with Manager v2. Frozen English description of the rules.
Greedy, grammar limited to six 0/2/4 actions, CPU, 512 context, seed 42. No fitting.
Report correct actions / 72 and per-action MAE (primary), mean absolute group-total
error, exact group matches. Paired cluster bootstrap of MAE differences, using the
12 groups as units, 2,000 resamples, seed 42. Descriptive intervals only.

Auxiliary multi-user test using the existing #9979 scorer: present one actual and
one predicted six-person continuation of the same history to a blind, fixed
statistical judge. Randomize sides with seed 42, balanced 6/6 and identical
assignments for each method. Fit Laplace-smoothed transition probabilities on
rounds 1–5 of the other eleven groups only. Choose the side with a higher product
of transition probabilities from round five. Ties select A. Report tie count,
half-credit expectation and mirrored-order sensitivity. Exact duplicate choices
cannot be discriminated. The judge favors predictable actions and can be gamed.
Its errors are not a human fooling rate or a proxy for forecast accuracy.

Keep this adaptation separate from human evaluations, social spillovers, uplift,
personalization, live chat and L3 promotion. No official Persimmon equivalence.
Human scores are references, models generate counterfactuals offline. Public inputs
may overlap pretraining and earlier uses. No cross-study rank or product claims.

## Existing failure replay

Use the pinned human control CSV and original prediction files. Confirm identical model digests, ordering and scores with the existing replay before labeling any example as observed. Reject duplicate five-round inputs. A model sees one group per input, so an incorrect six-action prediction contributes one failed input regardless of the number of wrong seats. Provide a matched error breakdown at both levels. Keep correct group totals with wrong individual actions visible. Feed only pass/fail and task labels to error discovery. Do not export histories, targets, IDs or individual predictions. Do not increment L3, infer population representativeness or claim intervention effects.
