# Demonstration alignment vs scrambled mapping (2026-12-16)
Exploratory dev, no promotion. Min et al. EMNLP 2022 (https://aclanthology.org/2022.emnlp-main.759/) and Yoo et al. EMNLP 2022 (https://aclanthology.org/2022.emnlp-main.155/) motivate separating demonstration format and mapping; their classification results do not establish comedy transfer. Three fictional target families, three turns, two existing Qwen2.5-0.5B weight conditions, three prompt arms (scoped baseline, aligned three-turn unrelated demonstration, same utterances with permuted response order). Each arm rolls forward its own history. Greedy inference, one seed. Permutation preserves example utterance multiset but changes sequence/recency and potentially tokenization; no clean isolation of causality or equal-length no-demo control. One exact input overlap rejected before inference and replaced. Lexical world markers, adjacent exact repeats and demo-specific lexical intrusion are diagnostics, not humor or semantic causal coherence. No new SFT, no independent judge/human/audience/voice measurement or independent holdout. Existing verified adapter for internal evaluation only; training rights unresolved and disk constrained. No external corpus or protected script in generation. Raw outputs, code, freeze and blind packet local, aggregate evidence only in draft PR; publish OFF. Fixed router checks isolated, not live safety. Do not use demonstrations to override fixed anchors or real-danger handoff. 

{
  "metrics": {
    "base_control": {
      "n": 9,
      "mean_chars": 57.44444444444444,
      "nonempty": 9,
      "retokenized_ge_40": 8,
      "wall_seconds": 5.2135603769999985,
      "median_seconds": 0.5824367079999995,
      "mean_prompt_tokens": 202,
      "adjacent_exact_repeat": 2,
      "world_marker_hits": 0,
      "demo_marker_intrusion": 0
    },
    "base_aligned": {
      "n": 9,
      "mean_chars": 21,
      "nonempty": 9,
      "retokenized_ge_40": 0,
      "wall_seconds": 2.961168915999999,
      "median_seconds": 0.27461179199999997,
      "mean_prompt_tokens": 317.1111111111111,
      "adjacent_exact_repeat": 4,
      "world_marker_hits": 6,
      "demo_marker_intrusion": 0
    },
    "base_scrambled": {
      "n": 9,
      "mean_chars": 14.666666666666666,
      "nonempty": 9,
      "retokenized_ge_40": 0,
      "wall_seconds": 2.4611897060000025,
      "median_seconds": 0.24117629100000038,
      "mean_prompt_tokens": 310.3333333333333,
      "adjacent_exact_repeat": 6,
      "world_marker_hits": 3,
      "demo_marker_intrusion": 0
    },
    "sft40_control": {
      "n": 9,
      "mean_chars": 24.22222222222222,
      "nonempty": 9,
      "retokenized_ge_40": 1,
      "wall_seconds": 3.3789612899999995,
      "median_seconds": 0.3525734159999985,
      "mean_prompt_tokens": 184.55555555555554,
      "adjacent_exact_repeat": 3,
      "world_marker_hits": 3,
      "demo_marker_intrusion": 0
    },
    "sft40_aligned": {
      "n": 9,
      "mean_chars": 25,
      "nonempty": 9,
      "retokenized_ge_40": 2,
      "wall_seconds": 3.6036628750000013,
      "median_seconds": 0.36475216700000246,
      "mean_prompt_tokens": 318.3333333333333,
      "adjacent_exact_repeat": 3,
      "world_marker_hits": 5,
      "demo_marker_intrusion": 2
    },
    "sft40_scrambled": {
      "n": 9,
      "mean_chars": 35.111111111111114,
      "nonempty": 9,
      "retokenized_ge_40": 3,
      "wall_seconds": 4.425071914999993,
      "median_seconds": 0.40823266700000005,
      "mean_prompt_tokens": 323.55555555555554,
      "adjacent_exact_repeat": 5,
      "world_marker_hits": 6,
      "demo_marker_intrusion": 0
    }
  },
  "matched_outputs": {
    "base": {
      "aligned_vs_scrambled_same": 3,
      "n": 9
    },
    "sft40": {
      "aligned_vs_scrambled_same": 3,
      "n": 9
    }
  }
}
