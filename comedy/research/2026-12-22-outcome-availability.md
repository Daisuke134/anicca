# Outcome-availability-aware humor forecasting (2026-12-22)
Status: PARTIAL / NO PROMOTION. Historical external aggregate votes, not new human evaluation, not proof of personalization or laughter.

Hypothesis: A chronological split by submission date is insufficient when evaluation labels arrive later. Before using a result as preference support, require that it was observable before the prediction. Date-only data: exclude same-day results conservatively. This is a transferable S4/S5 evaluation principle; no runtime Skill change.

Source: [Anicca's existing measurement ledger](https://github.com/Daisuke134/anicca/blob/main/products/anicca-products/apps/landing/public/open/oogiri.json), blob c66bc5edda0052148551b5e1d52de5003ac844c1, read 2026-12-12T21:20:00+09:00. Eleven completed entries (submitted Dec 3–10, results Dec 5–12); 7 positive net, 1 zero, 3 negative, sum +8, missing field size on 2. No voter identities, third-party creative text or new scraping. Treat labels as aggregate net-score sign, not probability that an individual laughs. Do not license platform data by assuming repository MIT covers it. No training/publication of third-party content. Live snapshot retrieval was unsuccessful. Historical generator/model versions and exact exposure not available.

## Reproduction
`node 2026-12-22-outcome-availability/audit.cjs 2026-12-22-outcome-availability/input.json` from comedy/research, or run within the directory. Node v22.16.0 executed; independently reproduced metrics using Python Fraction. JSON rows canonical SHA256 24bf54904eedd8ecf9e67b13d673ed49f1eee1235199d4c6129b93137cc3da15. Local code SHA256 4aa529cdfe6b26ab4f10fedc64822454931714f7387cf67a5fcb9dce12a66428. An initial in-tool computation undercounted leakage; independent execution corrected it.

Forecast net score > 0 with three policies: fixed p=.5; Beta(1,1) using only outcomes with result_published < posted; same posterior using preceding entries in posted-date/round order (invalid availability control). NLL and Brier:

| sample | constant | strict | naive (leaky) |
|---|---|---|---|
| all 11 NLL | .693147 | .743297 | .753091 |
| all 11 Brier | .250000 | .272045 | .276426 |
| warm 4 NLL | .693147 | .831059 | .662302 |
| warm 4 Brier | .250000 | .310625 | .234025 |

29 of 55 possible earlier-entry history links are unavailable under strict date cutoff, affecting 9/11 submissions. Seven submissions have no strictly earlier published outcomes. Warm subset is diagnostic only; on it the leaky comparator appears better than fixed prior whereas strict is worse. All 11: neither adaptive baseline beats fixed. No causal claim, no independent holdout, no person-level data, no exposure-normalized rates, no uncertainty claim from n=4. Actual result-publication timestamp and label-availability timestamp not proven.

## Candidate recipe (S4/S5)
At prediction timestamp freeze support using actual observed-at timestamps, not merely event dates; retain ties/negative/missing separately, distinguish aggregate votes from individual preference and real intervention outcomes; use explicit cold-start baseline and compare with person/scenario heldout controls. Counterexample: label available earlier on same day with verified timestamps can legitimately be used. Failure: reading completed results in original submission order as if already available. Evaluate on untouched prospective cohorts, NLL/Brier/calibration, independent people/scenarios, outcome delay, missingness, and privacy/consent. Do not promote on this retrospective result. Do not change stage contracts (duo default, Dais start/stop, one beat, partner punchline, real emergencies override). Record authorized rehearsal/chat learning immediately, not only scheduled. See #10153 and #10150, teacher 2026-12-06 and Kaneko notes.

References: https://arxiv.org/abs/2601.03103 ; https://arxiv.org/abs/2512.21494 ; https://arxiv.org/abs/2511.09133 ; https://github.com/CyberAgentAILab/oogiri-dataset-builder (code MIT does not transfer to source data); https://github.com/ReubenNarad/Humor-Bench (third-party works, rights not cleared). Research site source verified: products/anicca-products/apps/landing/app/research/page.tsx, no site edits. No new LLM inference/training, independent judging, fixed stage regression, voice or audience metrics. Desktop Commander quota pause, local model dependency/cache/DNS failure. Added paid compute $0; no product changes, posts, or publishing.
