# Abstract rule vs concrete demonstration (2026-12-17 JST)
Exploratory dev, no promotion. Fu et al. EMNLP 2026 (https://aclanthology.org/2026.emnlp-main.1722/) compare rules vs examples across five non-comedy tasks; Min et al. EMNLP 2022 (https://aclanthology.org/2022.emnlp-main.759/) study demonstration format. Neither establishes comedy efficacy. Test whether removing example-specific nouns while describing the event transition sequence reduces intrusion and preserves character binding. Three new fictional scenario families, two existing Qwen2.5-0.5B weight conditions, three arms (scoped control, concrete demonstration, abstract procedural description). Each arm rolls forward its own outputs. Same greedy generation budget, one seed; prompt lengths and information differ, so this is a practical ablation, not an isolated causal effect of abstraction. No exact overlap detected in readable local artifacts; not an independent holdout or semantic deduplication. Lexical diagnostics are not causal quality or humor. No independent judge/human/audience/voice measurements or new training. Existing adapter for internal evaluation only; training rights unresolved and disk constrained. New fictional authored evaluation material; no external corpus or protected dialogue used for generation. Raw outputs, code and blind packet remain local; aggregate only in draft PR. Publish OFF. Fixed router checks isolated and not evidence of live safety. No change to active skill or protected scripts.

{
  "metrics": {
    "base_control": {
      "n": 9,
      "mean_chars": 54.111111111111114,
      "nonempty": 9,
      "retokenized_ge_40": 7,
      "wall_seconds": 4.905457126,
      "median_seconds": 0.5606929999999988,
      "mean_prompt_tokens": 209.88888888888889,
      "adjacent_exact_repeat": 0,
      "world_marker_hits": 1,
      "demo_marker_intrusion": 0
    },
    "base_concrete": {
      "n": 9,
      "mean_chars": 32,
      "nonempty": 9,
      "retokenized_ge_40": 1,
      "wall_seconds": 3.5191254580000013,
      "median_seconds": 0.3625579170000002,
      "mean_prompt_tokens": 333.44444444444446,
      "adjacent_exact_repeat": 0,
      "world_marker_hits": 1,
      "demo_marker_intrusion": 0
    },
    "base_abstract": {
      "n": 9,
      "mean_chars": 53.333333333333336,
      "nonempty": 9,
      "retokenized_ge_40": 4,
      "wall_seconds": 5.1479175830000035,
      "median_seconds": 0.5706135410000002,
      "mean_prompt_tokens": 313.77777777777777,
      "adjacent_exact_repeat": 0,
      "world_marker_hits": 2,
      "demo_marker_intrusion": 0
    },
    "sft40_control": {
      "n": 9,
      "mean_chars": 18.444444444444443,
      "nonempty": 9,
      "retokenized_ge_40": 1,
      "wall_seconds": 2.847909210000001,
      "median_seconds": 0.2752079579999993,
      "mean_prompt_tokens": 188.11111111111111,
      "adjacent_exact_repeat": 4,
      "world_marker_hits": 0,
      "demo_marker_intrusion": 0
    },
    "sft40_concrete": {
      "n": 9,
      "mean_chars": 30.88888888888889,
      "nonempty": 9,
      "retokenized_ge_40": 2,
      "wall_seconds": 3.7728119170000056,
      "median_seconds": 0.38083545900000004,
      "mean_prompt_tokens": 329.3333333333333,
      "adjacent_exact_repeat": 2,
      "world_marker_hits": 3,
      "demo_marker_intrusion": 0
    },
    "sft40_abstract": {
      "n": 9,
      "mean_chars": 29.333333333333332,
      "nonempty": 9,
      "retokenized_ge_40": 3,
      "wall_seconds": 4.577988292000001,
      "median_seconds": 0.5924882079999989,
      "mean_prompt_tokens": 304.1111111111111,
      "adjacent_exact_repeat": 2,
      "world_marker_hits": 0,
      "demo_marker_intrusion": 0
    }
  },
  "matched_outputs": {
    "base": {
      "concrete_vs_abstract_same": 0,
      "n": 9
    },
    "sft40": {
      "concrete_vs_abstract_same": 0,
      "n": 9
    }
  }
}
