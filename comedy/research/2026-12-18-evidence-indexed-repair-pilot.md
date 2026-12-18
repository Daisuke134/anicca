# Evidence-indexed pending-event repair (2026-12-18 JST)
## Motivation and sources
State Integrity Collapse (EMNLP 2026, https://aclanthology.org/2026.emnlp-main.583/) separates recall from operational compliance. ReacTOD (2026-05-18, https://arxiv.org/abs/2605.19077) uses bounded state updates and validation. This experiment is not a reproduction. Oogiri Builder code MIT does not transfer to the data (https://github.com/CyberAgentAILab/oogiri-dataset-builder); six-axis Oogiri evaluation https://arxiv.org/abs/2511.09133; Humor-Bench https://github.com/ReubenNarad/Humor-Bench; upstream New Yorker data forbids commercial use https://nextml.github.io/caption-contest-data/. No external data fetched for training/evaluation.
## Method
Recovered prior local evidence run: 40 generation calls, four extraction calls, zero accepted; previous annotations and PR receipt absent. Current run: four scenes (two reused development, two new development), old Compact / instruction-only / oracle note / baseline extracted note / candidate extracted note, two seeds; 40 native generations and eight extractor calls. Candidate replaces free-text evidence quotation with a schema-constrained selection of prior AI turn IDs, attaches exact source text in code and uses a status enum. Latest partner request is not evidence of a prior AI action. The reference task concerns prior commitments, not all possible current customer questions. The baseline rejects invalid IDs/quotes and falls back to instruction-only. Candidate structure acceptance is not semantic validation.
## Results
Extractor metrics: {'baseline': {'n': 4, 'structural': 0, 'correct_turn': 0, 'correct_status': None, 'joint_turn_status': None, 'semantic_complete_manual': 0}, 'candidate': {'n': 4, 'structural': 4, 'correct_turn': 3, 'correct_status': 3, 'joint_turn_status': 2, 'semantic_complete_manual': 1}}. Candidate selects a wrong previous event in one scene; status wrong in one; one correct ID/status only repeats the action rather than deriving residual obligation. Manual full semantic correctness one of four (resolved control). 
| Arm | Strict /8 | Partial-or-better /8 | Fresh strict /4 |
|---|---:|---:|---:|
|old|0|8|0|
|instruction|0|7|0|
|oracle|2|8|0|
|baseline_auto|0|7|0|
|candidate_auto|0|7|0|

Paired ordinal {'candidate_auto_vs_baseline_auto': {'improved': 1, 'worse': 1, 'same': 6}, 'candidate_auto_vs_old': {'improved': 0, 'worse': 1, 'same': 7}, 'oracle_vs_old': {'improved': 2, 'worse': 0, 'same': 6}}. Oracle has two strict successes, both reused DEV, none fresh. Candidate fails to preserve repair completion in one fresh output. No independent evaluation, no new training, no promotion. All conditions same model and seeds; token counts differ. Prior run had no finalized grading or GitHub receipt; do not represent it as an integrated result.
## Reproducibility
Source 15/15 re-read exact, fixed metadata router 7/7, fresh exact overlap 0/16, 97 prior freeze files (includes reused dev). Main 38da50a887901987f6a4abeba3b8e14c6e31ac93; original Skill SHA in summary. Model/runtime exact in summary. Total generation 33.769s, extraction 18.998s; no additional paid compute. Local freeze and outputs, annotations and run log retained; replay syntax checked, not independently rerun. Research page path verified in main. Public draft aggregate/code only; no protected script changes, no production or site publication, no raw dataset or model release.
