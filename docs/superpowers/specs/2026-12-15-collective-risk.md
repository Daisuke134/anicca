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

## Transfer to 16 mixed groups (frozen before model inference)

Use the independent human/agent condition from the same CC0 release. Earlier analysis used its final aggregates and the human identity questionnaire, so this is exploratory transfer, not a sealed test. No overlap claim for players. Score all 16 groups and never condition on success. Compare human choices within the mixed condition only, without a causal contrast against the earlier human-only cohort.

* Read only the five-round contribution history into the runner. Randomize seats separately in each group using SHA-256 on the fixed study seed, group index and original seat index, never the role or action. Retain that mapping across rounds. Both models see the same six-seat history and pooled amount, and are told three players are human and three are simulated. No roles, identifiers, future actions or outcomes in the inference file. Use existing 0/2/4 decoding and pinned Qwen3 4B and Manager v2. Reject missing outputs and duplicate inputs.
* Record both prediction files and digests before scoring. Primary outcome: mean absolute error of contributions over the 48 human seats, giving each group equal weight. Separate diagnostics for 48 agent seats. Report exact accuracy, error in the sum of each trio and distance between their pooled empirical choice distributions (Wasserstein-1 in contribution units). No pooled human and agent ranking.
* Freeze one change inspired by errors on the earlier all-human dataset. Keep Manager's action when it agrees with that seat's last move. Otherwise predict equal contribution (2). Compare this fixed rule against unmodified Manager using a paired bootstrap of 16 whole groups (20,000 draws, seed 6561426, percentile interval). Also compare Qwen, repeating the last action and the all-2 baseline. No training, no routing change, no claim of a new L3 pass. Report damage as well as gains.
