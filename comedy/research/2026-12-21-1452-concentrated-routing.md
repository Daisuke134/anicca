# Concentrated routing errors and fallback risk — 2026-12-21
Status: PARTIAL / NO PROMOTION. Historical model-output replay, not new inference or training.

## Question
Previous uniform error-rate break-even obscures item-specific loss. For exactly k substituted roles, compute the exact best/worst mean NLL delta vs unified and enumerate all subsets for fresh 8 and k<=4 (plus k=24) on all24. Compare wrong-role substitution, base fallback, and unified fallback. Same source input SHA and target checked within each group. No independent holdout; fresh-on/off are same scenarios. All 24 includes fresh-on.

## Results
- 144 rows, 36 groups. All24 correct-route delta -0.1207679957151413. Worst-case loss begins at 3 errors (3/24), vs 17.95% uniform expected threshold. At k=3, 2014/2024 subsets beat unified; k=4 6613/10626. These are combinatorial fractions, not actual router probabilities.
- Fresh-on: one wrong role yields -0.05731433629989624 to 0.06812575459480286 delta, 3/8 win; two wrong 2/28 win; three 0/56. Fresh-off same 3/8 and 2/28, not independent replication.
- If exactly two ambiguous fresh-on turns use unified rather than opposite expert, all 28 subsets retain lower mean NLL; base fallback only 4/28. Unified fallback is not safe or funny by default: FRESH-T03-off unified response has repeated では; see receipt. Fresh-on mean repeat-prefix rates at k=2: swap 0.15625, unified 0.28125, base 0.09375. No promotion based on NLL or lexical proxy.

## Candidate Skill: Cost-sensitive uncertainty and safe abstention
Active authorized stage turn only, use explicitly established role; never change cast from punctuation. On ambiguity prefer preserving known role, waiting for legitimate cue, or outside stage ordinary support. Unified model fallback is an experimental NLL comparator only, not approved runtime choice. Safety/stop override and human reaction ownership fixed. Counterexample: maximizing NLL performance while repeating a prefix or stealing the partner's line. Evaluate native adapter dispatch, confidence calibration/risk-coverage, independent scenario-family holdout, one-beat/stop, validity, human funniness and audio separately. Record rehearsal/chat learning immediately as unverified candidate.

## Reproduction
Pinned source: https://github.com/Daisuke134/anicca/blob/f57d4733150d902729e9d6cdba2f3f58f437f1ec/comedy/research/2026-12-21-0055-balanced/public-outputs.jsonl. Run node audit.cjs path/to/public-outputs.jsonl. Same function executed in V8; separate Node process NOT_RUN. Model mlx-community/Qwen2.5-1.5B-Instruct-4bit, revision 8b403126fc14f14cfc99bb4cfa72ecbc129ea677, prior skill SHA256 182e81e7f011999232675d1710bc2d60a1f8b36e81958a81c1197ac1ff432cbc; settings in receipt. No rights-cleared independent human labels, new training/inference, voice or audience measurement. Research site source path confirmed products/anicca-products/apps/landing/app/research/page.tsx; publication OFF. No script changes, no additional paid compute.

## Sources / rights
Selective classification (2017) https://arxiv.org/abs/1705.08500 and SelectiveNet (2019) https://proceedings.mlr.press/v97/geifman19a.html motivate risk/coverage, not reproduced. Oogiri builder code MIT does not transfer to source works https://github.com/CyberAgentAILab/oogiri-dataset-builder; New Yorker data noncommercial https://nextml.github.io/caption-contest-data/index.html. No external works imported. AAAI landing access denied this run; six-axis design retained from canonical project, not reverified in primary text this run.
