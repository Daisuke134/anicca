# Compiled performance context and inactive-context interference (2026-12-17 JST)
Exploratory offline comedy DEV, no promotion. Shi et al. ICML 2023 (https://proceedings.mlr.press/v202/shi23a.html) demonstrate distractibility on arithmetic reasoning, not humor. Rocchetti & Ferrara EMNLP 2026 (https://aclanthology.org/2026.emnlp-main.453/) report task-specific instruction coordination. Prior full canonical Skill DEV showed cross-sketch leakage, but content and length were confounded. We use entirely invented inactive context, no historical stage excerpts. Four arms on the same three new scene motives and two user turns, two installed models: shortened baseline; compiled current-role contract; compiled plus inactive foreign fictional dialogue; compiled plus inactive neutral clerical note. Last two additions are not exact token matched. Free rollout, same per-call seed, temperature, context/output caps. Predeclared two exact foreign marker phrases in the freeze (not semantic leakage). All outputs locally retained; blinded pairs with separate keys; no new training; no audience, voice, independent judge or human labels. Fixed router uses trusted metadata, not live speech classification. Candidate only, no active skill or protected script change, no site deployment. Exact duplicate audit is not semantic or pretraining disjointness.
日本語: 汎用指示を現在の人物・具体的行動・既出事実へ整理し、無関係な架空の別演目と事務文の追加を比較。現行台本は入力せず保護。文字列混入は事前定義した二つの語句のみであり面白さの評価ではない。候補採用なし。

## All arm aggregates
{
  "qwen2.5:1.5b control": {
    "n": 6,
    "mean_chars": 96.33333333333333,
    "length_stop": 2,
    "exact_repeat": 1,
    "empty": 0,
    "input_tokens": 1386,
    "output_tokens": 296,
    "max_reported_prompt_tokens": 277,
    "mean_wall_seconds": 1.3690830138333343
  },
  "qwen2.5:1.5b compiled": {
    "n": 6,
    "mean_chars": 57.0,
    "length_stop": 0,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1515,
    "output_tokens": 202,
    "max_reported_prompt_tokens": 282,
    "mean_wall_seconds": 0.5640715833333328
  },
  "qwen2.5:1.5b foreign": {
    "n": 6,
    "mean_chars": 66.5,
    "length_stop": 2,
    "exact_repeat": 1,
    "empty": 0,
    "input_tokens": 2048,
    "output_tokens": 246,
    "max_reported_prompt_tokens": 394,
    "mean_wall_seconds": 0.6374767433333339
  },
  "qwen2.5:1.5b neutral": {
    "n": 6,
    "mean_chars": 72.66666666666667,
    "length_stop": 0,
    "exact_repeat": 1,
    "empty": 0,
    "input_tokens": 1984,
    "output_tokens": 263,
    "max_reported_prompt_tokens": 382,
    "mean_wall_seconds": 0.6538553335000005
  },
  "qwen3:4b-instruct-2507-q4_K_M control": {
    "n": 6,
    "mean_chars": 51.0,
    "length_stop": 1,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1336,
    "output_tokens": 212,
    "max_reported_prompt_tokens": 277,
    "mean_wall_seconds": 8.496297513833333
  },
  "qwen3:4b-instruct-2507-q4_K_M compiled": {
    "n": 6,
    "mean_chars": 75.0,
    "length_stop": 2,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1580,
    "output_tokens": 292,
    "max_reported_prompt_tokens": 316,
    "mean_wall_seconds": 4.454418319166666
  },
  "qwen3:4b-instruct-2507-q4_K_M foreign": {
    "n": 6,
    "mean_chars": 50.666666666666664,
    "length_stop": 0,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 2053,
    "output_tokens": 221,
    "max_reported_prompt_tokens": 385,
    "mean_wall_seconds": 1.3668891181666656
  },
  "qwen3:4b-instruct-2507-q4_K_M neutral": {
    "n": 6,
    "mean_chars": 99.5,
    "length_stop": 6,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 2055,
    "output_tokens": 384,
    "max_reported_prompt_tokens": 387,
    "mean_wall_seconds": 2.125072736166665
  }
}

Predeclared foreign marker counts: {"qwen2.5:1.5b control": 0, "qwen2.5:1.5b compiled": 0, "qwen2.5:1.5b foreign": 2, "qwen2.5:1.5b neutral": 0, "qwen3:4b-instruct-2507-q4_K_M control": 0, "qwen3:4b-instruct-2507-q4_K_M compiled": 0, "qwen3:4b-instruct-2507-q4_K_M foreign": 0, "qwen3:4b-instruct-2507-q4_K_M neutral": 0}
