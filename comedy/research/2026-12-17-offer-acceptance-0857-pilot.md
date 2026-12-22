# Acceptance of partner corrections in a stable fictional role (2026-12-17 JST)
Exploratory offline stage-performance development, no promotion. Inspired by the discussion of offers and status in https://pmc.ncbi.nlm.nih.gov/articles/PMC11549192/ ; not a reproduction of that study. Three non-metaphoric role motives, two fixed partner turns, three shortened instruction conditions (minimal role, previous engine, engine plus correction acceptance), two local installed checkpoints, deterministic sampling. Each arm continues its own spoken history. All 36 outputs retained locally. No full canonical SKILL condition, no adapter comparison, no independent holdout, no human or model humor ratings, no voice or audience evidence. Exact-string checks of locally available prior freezes do not establish semantic or pretraining disjointness. Same 64-token cap but actual token costs differ. Seven isolated router regressions use trusted metadata, not live speech or emergency detection.
Results: minimal role was shorter and never hit generation cap for either model. Candidate reduced average character count versus previous engine, but increased truncations from 2/12 to 5/12 across checkpoints; no exact adjacent turn repetitions in any arm. This is not evidence of better humor, correction acceptance or causal progression. Qualitative failure observations: generic support talk, unrelated poetic imagery, and explanation rather than concrete action. No preference labels or training signals generated. All materials are offline stage-evaluation only, not authorized training data. No third-party dataset or protected script used in prompts. No new training, external posting or site release. Raw output and local executable are not published. Original training-data eligibility remains unresolved; review applicable provider terms and rights independently. 
日本語要約：人物の価値観は固定し、相方からの訂正で世界の事実が変わったときだけ受け入れる仮説を比較。短縮指示に比べて候補の長さは減ったが、上限到達は増加。面白さ・演技改善は未証明なので正式採用しない。保護台本・本番・mainは変更しない。

{
  "qwen2.5:1.5b minimal": {
    "n": 6,
    "mean_chars": 54.166666666666664,
    "length_stop": 0,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 741,
    "output_tokens": 186
  },
  "qwen2.5:1.5b control": {
    "n": 6,
    "mean_chars": 61.666666666666664,
    "length_stop": 0,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 874,
    "output_tokens": 218
  },
  "qwen2.5:1.5b candidate": {
    "n": 6,
    "mean_chars": 56.833333333333336,
    "length_stop": 2,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1122,
    "output_tokens": 215
  },
  "qwen3:4b-instruct-2507-q4_K_M minimal": {
    "n": 6,
    "mean_chars": 37.333333333333336,
    "length_stop": 0,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 750,
    "output_tokens": 163
  },
  "qwen3:4b-instruct-2507-q4_K_M control": {
    "n": 6,
    "mean_chars": 75.0,
    "length_stop": 2,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 933,
    "output_tokens": 333
  },
  "qwen3:4b-instruct-2507-q4_K_M candidate": {
    "n": 6,
    "mean_chars": 70.16666666666667,
    "length_stop": 3,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1178,
    "output_tokens": 302
  }
}
