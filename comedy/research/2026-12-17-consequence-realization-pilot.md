# Consequence-preserving realization (2026-12-17 JST)
Exploratory DEV / CANDIDATE ONLY. Four new fictional two-person phone scenes, two local open-weight models, three one-call conditions: direct (no plan, auxiliary), generic realization given fixed authored action/consequence, and explicit consequence-preserving realization given the identical plan. Temperature 0, seed 42, max 64 output tokens, 16384 context. Before inference freeze scene, plan, prompts, exact lexical anchor per scene, model digest, source hashes and lexical overlap audit. No protected or external corpus in prompts. Native 24/24 calls.
Primary diagnostic: literal consequence anchor retained 2/8 generic vs 5/8 explicit (1.5B 0/4 -> 1/4; 4B 2/4 -> 4/4). Three improved, zero worsened, five unchanged. Direct 0/8 is an auxiliary observation, not a retention test since the target is absent from its prompt. Explicit adds words and actual token cost. 1.5B explicit truncated one output; 4B none. Some explicit outputs preserve anchor but lose additional planned detail. Thus lexical retention is not causal completeness or funniness. No statistical generalization from four shared scenes and one seed; no human or judge scores. Eight unscored blinded pairs. Fixed router 7/7 isolated checks; eleven main source hashes rechecked. No training, site publish, or raw publication. Generic replay code requires locally retained exact requests; syntax checked, full replay not run. 
日本語：同一の事前作成済み行動・結果を与え、結果を台詞の中心にする指示の有無を比較。特定語句の保持は改善したが、意味的な結果の完全保持・面白さ・未知設定への転移は未確立。正式採用保留。
## Results
{
  "qwen2.5:1.5b direct": {
    "n": 4,
    "anchor_hits": 0,
    "mean_chars": 20.0,
    "length_stop": 0,
    "input_tokens": 1082,
    "output_tokens": 59
  },
  "qwen2.5:1.5b oracle_generic": {
    "n": 4,
    "anchor_hits": 0,
    "mean_chars": 27.0,
    "length_stop": 0,
    "input_tokens": 1350,
    "output_tokens": 69
  },
  "qwen2.5:1.5b oracle_effect": {
    "n": 4,
    "anchor_hits": 1,
    "mean_chars": 40.75,
    "length_stop": 1,
    "input_tokens": 1454,
    "output_tokens": 107
  },
  "qwen3:4b-instruct-2507-q4_K_M direct": {
    "n": 4,
    "anchor_hits": 0,
    "mean_chars": 23.75,
    "length_stop": 0,
    "input_tokens": 1082,
    "output_tokens": 77
  },
  "qwen3:4b-instruct-2507-q4_K_M oracle_generic": {
    "n": 4,
    "anchor_hits": 2,
    "mean_chars": 23.75,
    "length_stop": 0,
    "input_tokens": 1350,
    "output_tokens": 71
  },
  "qwen3:4b-instruct-2507-q4_K_M oracle_effect": {
    "n": 4,
    "anchor_hits": 4,
    "mean_chars": 25.25,
    "length_stop": 0,
    "input_tokens": 1454,
    "output_tokens": 77
  }
}
