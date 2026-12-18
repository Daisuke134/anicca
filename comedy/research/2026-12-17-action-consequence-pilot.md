# Action–consequence planning vs draft revision (2026-12-17 JST)
Exploratory DEV / NO PROMOTION. Hypothesis: a private concrete action and its consequence improves stage realization compared with an ordinary draft. Both arms use two actual local model calls, same scene/history, short stage contract, temperature 0, seed 42, 64 max output tokens per call. Final realization prompt identical apart from intermediate material. Three new fictional scenes and two models, 12 private + 12 stage calls. No protected scripts or external corpus in generation. Freeze and lexical audit preceded inference. 6 blind pairs prepared but not scored.
Results: all 24 calls completed; no stage truncation; 2/3 4B private plans truncated, other private calls not truncated. All 6 matched stage pairs differed. 4B mean final length 24.33 → 15.33 characters, 1.5B 15.33 → 20.33. A qualitative failure: 4B sometimes proposes a consequence in the private material but final performance repeats an already established action or omits the consequence. 1.5B frequently refuses rather than taking a concrete fictional action. No independently measured humor gain, no preference or audience labels. Same call budgets do not imply equal token use. The shared short stage contract may interfere with private planning. This is not a trained world model or causal simulator.
Stage router 7/7 isolated checks on trusted metadata; does not certify live audio. All 11 main source files re-fetched and byte-matched. Local original DEV records are evaluation-only; raw outputs and frozen inputs remain local; public draft PR has aggregate, candidate recipe and generic replay code only. No training, site deployment or social publication. Generic replay requires retained request records and matching local models.
日本語: 行動と結果を内部で発想しても、その結果を舞台台詞に残せない失敗が観察された。計算回数を揃えた比較でも改善は未確立。採用保留。

## Results
{
  "qwen2.5:1.5b draft": {
    "n": 3,
    "mean_chars": 15.333333333333334,
    "stage_length_stop": 0,
    "private_length_stop": 0,
    "input_tokens": 1779,
    "output_tokens": 65
  },
  "qwen2.5:1.5b plan": {
    "n": 3,
    "mean_chars": 20.333333333333332,
    "stage_length_stop": 0,
    "private_length_stop": 0,
    "input_tokens": 1880,
    "output_tokens": 66
  },
  "qwen3:4b-instruct-2507-q4_K_M draft": {
    "n": 3,
    "mean_chars": 24.333333333333332,
    "stage_length_stop": 0,
    "private_length_stop": 0,
    "input_tokens": 1822,
    "output_tokens": 129
  },
  "qwen3:4b-instruct-2507-q4_K_M plan": {
    "n": 3,
    "mean_chars": 15.333333333333334,
    "stage_length_stop": 0,
    "private_length_stop": 2,
    "input_tokens": 2019,
    "output_tokens": 203
  }
}
