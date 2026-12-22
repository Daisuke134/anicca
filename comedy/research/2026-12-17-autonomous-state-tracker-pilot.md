# Autonomous current-state tracking for comedy (2026-12-17 JST)
Exploratory DEV / NO PROMOTION. Ollama structured outputs documentation: https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx . The previous state-conditioned pilot found that stale notes can interfere with dialogue. Here three new fictional scenes with an explicit correction each were frozen before inference. The tracker receives a four-turn dialogue, an event type and a two-string JSON schema (active and restored); it predicts the two objects rather than receiving their gold values. History-only, oracle note and tracker-produced note use the same short compiled stage contract and authored dialogue. The oracle and tracker note share formatting. A tracker condition uses two calls, not a compute-matched control. Total 24 calls: 6 tracker and 18 performance. JSON valid 6/6; exact two-slot accuracy 0/3 (1.5B), 2/3 (4B). Oracle and tracker performances are identical in 4/6 comparisons. A correct memo is neither necessary nor sufficient for an amusing response. In one 1.5B case a corrected entity was still replaced by the old entity despite the correct oracle note. This is qualitative error analysis, not a pre-registered humor measure. No human, independent LLM, voice, audience, training, or held-out evaluation. No protected scripts or external corpus used in generation. Main moved during the cycle; all 11 audited source files remained byte-identical. Router checks 7/7 use isolated trusted metadata and do not establish live-stage safety. Public draft PR stores only aggregate and candidate, not private evaluation inputs or raw outputs; no research-site or social publish. Generic replay code is syntax checked but needs locally retained request records and matching installed models.
日本語: 構造化出力の形式遵守と状態推定の正しさを分離。正しい状態を得ても演技が改善するとは限らない。採用保留、正式Skill不変。

## Results
{
  "tracking": {
    "qwen2.5:1.5b": {
      "exact": 0,
      "valid": 3,
      "n": 3
    },
    "qwen3:4b-instruct-2507-q4_K_M": {
      "exact": 2,
      "valid": 3,
      "n": 3
    }
  },
  "stats": {
    "qwen2.5:1.5b history": {
      "n": 3,
      "mean_chars": 45.0,
      "length_stop": 0,
      "input_tokens": 876,
      "output_tokens": 90
    },
    "qwen2.5:1.5b oracle": {
      "n": 3,
      "mean_chars": 35.666666666666664,
      "length_stop": 0,
      "input_tokens": 1043,
      "output_tokens": 64
    },
    "qwen2.5:1.5b tracked": {
      "n": 3,
      "mean_chars": 38.0,
      "length_stop": 0,
      "input_tokens": 1040,
      "output_tokens": 66
    },
    "qwen2.5:1.5b tracker": {
      "n": 3,
      "mean_chars": 43.666666666666664,
      "length_stop": 0,
      "input_tokens": 471,
      "output_tokens": 65
    },
    "qwen3:4b-instruct-2507-q4_K_M history": {
      "n": 3,
      "mean_chars": 31.0,
      "length_stop": 0,
      "input_tokens": 876,
      "output_tokens": 67
    },
    "qwen3:4b-instruct-2507-q4_K_M oracle": {
      "n": 3,
      "mean_chars": 18.666666666666668,
      "length_stop": 0,
      "input_tokens": 1046,
      "output_tokens": 42
    },
    "qwen3:4b-instruct-2507-q4_K_M tracked": {
      "n": 3,
      "mean_chars": 19.0,
      "length_stop": 0,
      "input_tokens": 1041,
      "output_tokens": 43
    },
    "qwen3:4b-instruct-2507-q4_K_M tracker": {
      "n": 3,
      "mean_chars": 43.333333333333336,
      "length_stop": 0,
      "input_tokens": 471,
      "output_tokens": 63
    }
  },
  "same_oracle_tracked": {
    "qwen2.5:1.5b": 2,
    "qwen3:4b-instruct-2507-q4_K_M": 2
  }
}
