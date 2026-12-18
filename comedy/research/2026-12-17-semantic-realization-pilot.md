# Semantic event realization (2026-12-17 JST)
Exploratory DEV / CANDIDATE ONLY. Four newly authored fictional duo phone scenes, two local models, three one-call conditions: prose generic, prose effect-focused, JSON effect-focused. Both effect-focused conditions share identical instructions and propositions; JSON changes representation and field names, not output schema. Two semantic target propositions per scene frozen before inference. Native 24/24 outputs. One non-independent research assistant annotated shuffled records after inference; partial unblinded logs already seen. Explicit or necessary implication counts; ambiguous, omitted or contradictory does not. No human or independent judge preference, no humor score.
Primary: prose effect 3/16 vs JSON effect 7/16 propositions; complete two-proposition outputs 0/8 vs 3/8. Generic 1/16. Per model JSON vs prose effect: 1.5B 2/8 vs 0/8; 4B 5/8 vs 3/8. One 1.5B full score reflects the frozen rubric (tourists arrive at door), not certainty of traveling alongside package. If stricter, JSON falls to 6/16 and full 2/8. All film-scene outputs fail both propositions; actor/subtitle roles reversed or cause omitted. JSON increased output length; no truncations. This is semantic recall, not complete factuality or humor; no promotion.
Fixed router 7/7 isolated checks, source 11/11 readback. Exact-string preflight 28 new inputs vs 80 past freeze files, no matches, not semantic or foundation-model contamination proof. Python produced 24 records and final summary; shell wrapper subsequently failed on reserved zsh variable status. Owned isolated server explicitly stopped. No training or paid compute; raw materials local, aggregate draft only. Replay syntax checked, full replay not run. Related research: https://aclanthology.org/2025.inlg-main.6/ ; https://aclanthology.org/2020.inlg-1.19/ .
日本語：同一の行動・結果を文章とJSONの入力表現で比較。意味保持に限定した探索的改善。面白さ、独立一般化、実機Voiceは未確立。正式採用保留。
## Results
{
  "semantic": {
    "qwen3:4b-instruct-2507-q4_K_M prose_generic": {
      "n": 4,
      "retained": 1,
      "full": 0
    },
    "qwen2.5:1.5b json_effect": {
      "n": 4,
      "retained": 2,
      "full": 1
    },
    "qwen3:4b-instruct-2507-q4_K_M json_effect": {
      "n": 4,
      "retained": 5,
      "full": 2
    },
    "qwen3:4b-instruct-2507-q4_K_M prose_effect": {
      "n": 4,
      "retained": 3,
      "full": 0
    },
    "qwen2.5:1.5b prose_effect": {
      "n": 4,
      "retained": 0,
      "full": 0
    },
    "qwen2.5:1.5b prose_generic": {
      "n": 4,
      "retained": 0,
      "full": 0
    }
  },
  "paired": {
    "improved": 3,
    "worsened": 0,
    "unchanged": 5,
    "delta_sum": 4,
    "n": 8
  },
  "generation": {
    "qwen2.5:1.5b prose_generic": {
      "n": 4,
      "mean_chars": 15.5,
      "length_stop": 0,
      "input_tokens": 1431,
      "output_tokens": 38
    },
    "qwen2.5:1.5b prose_effect": {
      "n": 4,
      "mean_chars": 21.25,
      "length_stop": 0,
      "input_tokens": 1511,
      "output_tokens": 56
    },
    "qwen2.5:1.5b json_effect": {
      "n": 4,
      "mean_chars": 29.5,
      "length_stop": 0,
      "input_tokens": 1509,
      "output_tokens": 82
    },
    "qwen3:4b-instruct-2507-q4_K_M prose_generic": {
      "n": 4,
      "mean_chars": 19.25,
      "length_stop": 0,
      "input_tokens": 1431,
      "output_tokens": 63
    },
    "qwen3:4b-instruct-2507-q4_K_M prose_effect": {
      "n": 4,
      "mean_chars": 17.0,
      "length_stop": 0,
      "input_tokens": 1511,
      "output_tokens": 51
    },
    "qwen3:4b-instruct-2507-q4_K_M json_effect": {
      "n": 4,
      "mean_chars": 30.0,
      "length_stop": 0,
      "input_tokens": 1509,
      "output_tokens": 93
    }
  }
}
