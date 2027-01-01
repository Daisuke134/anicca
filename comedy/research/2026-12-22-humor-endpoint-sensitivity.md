# Humor endpoint sensitivity — 2026-12-22
PARTIAL / NO PROMOTION. Prior temporal study reused, not new votes or an independent holdout.
## Hypothesis
A positive platform score, preference among cast votes, above-mean deviation and relative rank are different outcomes. Optimizing one cannot establish general humor improvement. Current site rules https://jigokuhen.jp/rules say GOOD +1, BAD -2 and deviation mean 50 within room; exact historical rule/version and exposure denominators unknown. We retain recorded scores rather than silently reconstructing them.
## Actual experiment
Source main blob c66bc5edda0052148551b5e1d52de5003ac844c1, snapshot 2026-12-12T21:20:00+09:00; 11 aggregate rows, no prompt/response text or voter IDs. Strict publication-date prior Beta(1,1), constant p=.5 baseline NLL .693147/Brier .25. No tuning. For each endpoint use only earlier dated observed labels (date proxy, actual availability not established), treat ties as nonpositive, rank missing excluded, common cohort shown in receipt.
- net_positive: 7/11, NLL 0.743297, Brier 0.272045, warm n=4 NLL 0.831059
- good_gt_bad: 7/11, NLL 0.743297, Brier 0.272045, warm n=4 NLL 0.831059
- above_mean_deviation: 5/11, NLL 0.680284, Brier 0.244773, warm n=4 NLL 0.657772
- strict_top_half: 3/9, NLL 0.757077, Brier 0.277778, warm n=4 NLL 0.836988
Net positive vs above-mean deviation disagrees on 2/11 (7564,7792); vs top half 2/9. Above-mean and top half agree on observed 9, but 2 missing rank denominators change cohort and available support. GOOD 29, BAD 11, recorded net +8; round 7484 recorded 0 vs reconstructed -1, cause unknown. Reweighted hypothetical sum for BAD weights 0,1,2,3,4: 29,18,7,-4,-15; no weights optimized, no actual counterfactual votes. Current site rules do not prove historic rules. No individual preferences, exposure, unique voter count, laughs or intervention effects measured. Scores across different targets are not head-to-head model comparisons. n=11, warm n=4, descriptive only.
## Skill candidate S4/S5
Freeze the estimand before evaluating; store raw aggregate components and source/rule versions, missing exposure and ranks, timestamp provenance. Separate platform outcomes from actual funniness, audience response and intervention benefit. Never assume vote ratio is a probability of an individual liking a joke. Use common support/query sets for comparisons, no training on this reused dev set. A tie is not evidence of dislike. Independent human/LLM and stage validation required; no change to active Skill or protected scripts. Record authorized new chat/rehearsal feedback immediately.
## References
- https://arxiv.org/abs/2512.21494 ; https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT code not data; no crawl)
- https://arxiv.org/abs/2511.09133 six axes
- https://arxiv.org/abs/2601.03103 preference heterogeneity
- https://jigokuhen.jp/rules current rules
Research site index verified at products/anicca-products/apps/landing/app/research/page.tsx; publication OFF; this is a research draft, no site change.
## Execution
JS compute executed, independent local Python subprocess computed primary metrics; Node CLI not run. Desktop Commander returned monthly usage pause; local runtime lacks model cache/transformers/tokenizers and HF DNS failed. No open-weight model, new generation, training, judge, audience, fixed stage regression, additional paid compute or external posting. See receipt and replay code.
