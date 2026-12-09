# Twin-2K-500 first demo: frozen forecast and rules (pre-registration)

Frozen before any score was seen. Binding pre-registrations:
- anicca-ops #1562 comment 7499754051 and #1587 comment 7499754319 (build plan A+B)
- anicca-ops #1587 comment 7499869887 (Test D: short vs long interview)

Script: `team/bench/twin2k500/twin2k500_demo.py` (same commit as this file).

## Sample

- Seed 20261208, 200 participants drawn from wave4_response_label.csv pids, sorted.
- Sample list SHA-256: `fad72023844ac11bf4de97f735dc129f1e3b7d9d5c93d71cc0840d71d4cf36dc`
- Verify: `python3 twin2k500_demo.py --check-sample fad72023844ac11bf4de97f735dc129f1e3b7d9d5c93d71cc0840d71d4cf36dc`

## Fixed rules

- TARGETS: wave-4 categorical columns (MC single-answer or Matrix Likert rows) with >=2 distinct non-null labels among the 200; 108 columns selected by this rule. A person is scored only on items they answered in wave 4.
- PANEL: first 20 pricing-block columns (QID9_1..QID9_20).
- ARMS: DEMO = demographics (QID11-24); SHORT = DEMO + Big Five rows 1-5; LONG = DEMO + Big Five rows 1-44. One call per person per arm; all targets answered in one JSON object (option index).
- MODEL: openai/gpt-4.1-nano, temperature 0, seed 20261208, max_tokens 2000. gpt-4.1-mini was estimated at ~$2.80 for the full run (zero margin under the $3 cap), so nano was chosen BEFORE any score was seen. The published GPT-4.1-mini imputed file does not cover the wave-4 targets (0 of 126 columns), so published results are cited as unverified context only, not reused.
- BASELINES: population-mode per target; the person's own wave1-3 answer to the same column = test-retest ceiling.
- COST: cap $3.00 total on the shared OpenRouter key; the run stops launching calls at $2.80 of summed reported call cost; account usage logged before and after.
- ONE RUN, no tuning on the scored set.

## Frozen forecasts (hypotheses, written first)

From comment 7499754051 / 7499754319:
1. Our twin beats the population-mode baseline on individual accuracy by at least 3 points.
2. It does not reach the test-retest ceiling.
3. Panel MAE is above 5 points on at least half of the 20 questions.
4. Variance ratio below 1 (collapse).

From comment 7499869887 (Test D):
5. Long beats short by 0 to 4 points; most likely about +2; chance the interval excludes 0 on 200 people: about 40%.
6. Long stays below the test-retest ceiling.

## Frozen pass rules

- "Twin predicts a real person better than demographics-only": paired per-person difference LONG-DEMO, 95% bootstrap CI (10k, seed 20261208) entirely above 0. Otherwise "not shown".
- "Depth helps": paired LONG-SHORT CI excludes 0 AND mean >= +2 points. Otherwise "not shown".
- Any result, including misses, is reported on #1587/#1562.
