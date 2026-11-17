# BehaviorBench attempt — 2026-11-17

Status: BLOCKED / NOT_MEASURED. Baseline execution requirement is not fulfilled.
No model quality conclusion can be drawn. No previous scores were substituted.

Exact command (runner exit 2):
```sh
python3 models/manager/api/bench/run_behaviorbench.py --harness /tmp/behaviorbench-official --data /home/hatch/workspace/.scratch/bb-data --output models/manager/api/bench/behaviorbench-results-2026-11-17
```

The specified .scratch directory is absent on this host, and localhost:8791 refuses connections. Official code was cloned to /tmp only after confirming the specified clone was absent. No dataset was downloaded or committed. No paid inference was invoked. Remote paid arms were skipped. The existing prior predicts Hillstrom visits and cannot generate BehaviorBench responses; inventing a personality prior would change the adopted benchmark.

Adapter uses upstream EvaluationRunner and metrics with identical task paths, sample request 10, seed 42, unchanged string prompts and 512 generation tokens. Manager server fixes temperature 0.8/top_p 0.95 and does not expose generation seeds. Structured prompts fail explicitly; workflow grouped BLEURT support remains unimplemented. This integration has not been verified against real data. Missing data blocks every task; it is not a negative model result. Counts below are measured tasks' sample counts, not inferred from the requested limit.

Documentation discrepancies: status file claims local clone/data and active API, none present here. Repository source-boundary requires an unavailable Life Manager canonical root; assignment override authorizes this Anicca worktree/current branch. using-superpowers was read; its dispatched-task exemption applies. Astra Advisor is unavailable.

| Task | Arm | Scored n | Metric | Status |
|---|---|---:|---|---|
| pers_score_pred | manager-v1 | 0 | N/A | NOT_MEASURED |
| surv_resp_pred | manager-v1 | 0 | N/A | NOT_MEASURED |
| missing_surv_resp | manager-v1 | 0 | N/A | NOT_MEASURED |
| seq_surv_resp | manager-v1 | 0 | N/A | NOT_MEASURED |
| demo_pred_age | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossdim_pers_score | manager-v1 | 0 | N/A | NOT_MEASURED |
| workflow_idea_generation | manager-v1 | 0 | N/A | NOT_MEASURED |
| workflow_method_recommendation | manager-v1 | 0 | N/A | NOT_MEASURED |
| workflow_outcome_prediction | manager-v1 | 0 | N/A | NOT_MEASURED |
| workflow_title_prediction | manager-v1 | 0 | N/A | NOT_MEASURED |
| workflow_impact_prediction | manager-v1 | 0 | N/A | NOT_MEASURED |
| ieo_economics | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_dictator | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_ultimatum_proposer | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_ultimatum_responder | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_trust_investor | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_trust_banker | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_public_goods | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_bomb | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_guessing | manager-v1 | 0 | N/A | NOT_MEASURED |
| game_behavior_push_pull | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_dictator | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_trust_investor | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_trust_banker_inv50 | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_trust_banker_inv100 | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_public_goods | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_bomb | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_guessing | manager-v1 | 0 | N/A | NOT_MEASURED |
| multiround_behavior_push_pull | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_dictator | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_ultimatum_proposer | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_ultimatum_responder | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_trust_investor | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_trust_banker | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_public_goods | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_bomb | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_guessing | manager-v1 | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_push_pull | manager-v1 | 0 | N/A | NOT_MEASURED |
| strategic_gameplay_guessing | manager-v1 | 0 | N/A | NOT_MEASURED |
| pers_score_pred | prior | 0 | N/A | NOT_MEASURED |
| surv_resp_pred | prior | 0 | N/A | NOT_MEASURED |
| missing_surv_resp | prior | 0 | N/A | NOT_MEASURED |
| seq_surv_resp | prior | 0 | N/A | NOT_MEASURED |
| demo_pred_age | prior | 0 | N/A | NOT_MEASURED |
| acrossdim_pers_score | prior | 0 | N/A | NOT_MEASURED |
| workflow_idea_generation | prior | 0 | N/A | NOT_MEASURED |
| workflow_method_recommendation | prior | 0 | N/A | NOT_MEASURED |
| workflow_outcome_prediction | prior | 0 | N/A | NOT_MEASURED |
| workflow_title_prediction | prior | 0 | N/A | NOT_MEASURED |
| workflow_impact_prediction | prior | 0 | N/A | NOT_MEASURED |
| ieo_economics | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_dictator | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_ultimatum_proposer | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_ultimatum_responder | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_trust_investor | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_trust_banker | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_public_goods | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_bomb | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_guessing | prior | 0 | N/A | NOT_MEASURED |
| game_behavior_push_pull | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_dictator | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_trust_investor | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_trust_banker_inv50 | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_trust_banker_inv100 | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_public_goods | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_bomb | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_guessing | prior | 0 | N/A | NOT_MEASURED |
| multiround_behavior_push_pull | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_dictator | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_ultimatum_proposer | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_ultimatum_responder | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_trust_investor | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_trust_banker | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_public_goods | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_bomb | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_guessing | prior | 0 | N/A | NOT_MEASURED |
| acrossgame_behavior_push_pull | prior | 0 | N/A | NOT_MEASURED |
| strategic_gameplay_guessing | prior | 0 | N/A | NOT_MEASURED |

Transcript tail (adapter output; official evaluator never reached):
```text
manager-v1 acrossgame_behavior_ultimatum_responder NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
manager-v1 acrossgame_behavior_trust_investor NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
manager-v1 acrossgame_behavior_trust_banker NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
manager-v1 acrossgame_behavior_public_goods NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
manager-v1 acrossgame_behavior_bomb NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
manager-v1 acrossgame_behavior_guessing NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
manager-v1 acrossgame_behavior_push_pull NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
manager-v1 strategic_gameplay_guessing NOT_MEASURED Dataset unavailable; Manager health unavailable: URLError
```
