# ManagerBench HeartSteps V1 candidate (GTM02)

Research-only baseline, not a neural Manager result, no production/clinical benefit claim. Reuse original dataset CC BY 4.0: Klasnja et al., https://doi.org/10.1093/abm/kay067 ; https://github.com/klasnja/HeartStepsV1/tree/3016391de426116bdef41880d72bc8cd4b9b2477 .

```sh
git clone https://github.com/klasnja/HeartStepsV1.git
cd HeartStepsV1 && git checkout 3016391de426116bdef41880d72bc8cd4b9b2477
python3 /path/to/replay.py data_files/suggestions.csv
```

Receipt: 8274 rows/37 participants; 6590 eligible; 789 missing. Temporal test 2838 complete cases (36 participants). Context Brier .200952 beats personal .203332 and population .220312. Early vs late complete-case assignment contrast +30.237 / -5.290 steps. Nominal-propensity IPW with fictional burden 10-step proxy: never 0, always -29.748, personal -16.983. Cluster CI personal vs always crosses zero. No promotion. Code emits aggregates only. 8 synthetic stop guard cases are not real delivery evidence. Caution: complete-case selection, repeated measures, nominal propensity, no measured burden/graduate outcome, no cold-start split, no causal proof for a particular person.

Proposed Manager interface: versioned predecision history, eligible and opt-in flags, action-conditioned predictions and uncertainty; independent permission/stop checks before delivery; assignment, propensity and delivery logged separately. Independent ManagerBench evaluation on frozen time and held-person splits; actual model inference plus calibration, causal excursion effect, burden, stop and graduation. Existing MG-06 and DT02 protocols reused. No change to production or champion. Native MRTAnalysis validation and independent review required before acceptance.
