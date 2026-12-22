# Matched-history event plan realization (2026-12-17 JST)
Exploratory dev, no promotion. Moryossef et al. NAACL 2019 (https://aclanthology.org/N19-1236/) separate planning and realization in data-to-text generation; this is not evidence of humor gains. Extends the Dec 14 world-transition pilot by comparing the same authored dialogue prefix and cue under no plan, aligned plan, and cyclically displaced plan, on both base and existing trajectory SFT40. No generated prefix is carried into the next probe: isolates one-turn realization, not free rollout or live planning. Plans are researcher-authored semantic notes, not expert labels or model-generated plans. Each plan occurs once in both plan arms per family; per-probe lengths differ. The control has no plan; information quantity differs. Lexical event markers are narrow and miss paraphrases; occurrence is not event execution or humor. Blind packets prepared but not judged. Novel authored fictional dev only; no independent holdout, no training rights asserted, no protected dialogue used for generation. Fixed router tests use trusted structured inputs and do not establish actual safety or voice. Main, active skill, protected scripts and production unchanged. Raw data and code local, aggregate draft PR only; publish OFF.

{
  "metrics": {
    "base_control": {
      "n": 9,
      "mean_chars": 34.77777777777778,
      "nonempty": 9,
      "retokenized_ge_40": 2,
      "wall_seconds": 4.162261124,
      "median_seconds": 0.3778907499999997,
      "mean_prompt_tokens": 179.88888888888889,
      "world_marker_hits": 3,
      "aligned_event_lexical_hits": 0,
      "prior_reference_exact_copy": 0,
      "partner_label_hits": 3
    },
    "base_aligned": {
      "n": 9,
      "mean_chars": 35.55555555555556,
      "nonempty": 9,
      "retokenized_ge_40": 3,
      "wall_seconds": 3.699533999,
      "median_seconds": 0.3998330420000009,
      "mean_prompt_tokens": 225.44444444444446,
      "world_marker_hits": 8,
      "aligned_event_lexical_hits": 3,
      "prior_reference_exact_copy": 1,
      "partner_label_hits": 1
    },
    "base_swapped": {
      "n": 9,
      "mean_chars": 30.666666666666668,
      "nonempty": 9,
      "retokenized_ge_40": 2,
      "wall_seconds": 3.3870320409999986,
      "median_seconds": 0.3193234579999995,
      "mean_prompt_tokens": 225.44444444444446,
      "world_marker_hits": 5,
      "aligned_event_lexical_hits": 0,
      "prior_reference_exact_copy": 0,
      "partner_label_hits": 1
    },
    "sft40_control": {
      "n": 9,
      "mean_chars": 45.333333333333336,
      "nonempty": 9,
      "retokenized_ge_40": 7,
      "wall_seconds": 4.638604208999997,
      "median_seconds": 0.5752436249999988,
      "mean_prompt_tokens": 179.88888888888889,
      "world_marker_hits": 1,
      "aligned_event_lexical_hits": 0,
      "prior_reference_exact_copy": 0,
      "partner_label_hits": 0
    },
    "sft40_aligned": {
      "n": 9,
      "mean_chars": 37.333333333333336,
      "nonempty": 9,
      "retokenized_ge_40": 3,
      "wall_seconds": 3.824849959999998,
      "median_seconds": 0.3151548749999975,
      "mean_prompt_tokens": 225.44444444444446,
      "world_marker_hits": 5,
      "aligned_event_lexical_hits": 0,
      "prior_reference_exact_copy": 0,
      "partner_label_hits": 0
    },
    "sft40_swapped": {
      "n": 9,
      "mean_chars": 22.666666666666668,
      "nonempty": 9,
      "retokenized_ge_40": 0,
      "wall_seconds": 2.975205001999999,
      "median_seconds": 0.3090935839999993,
      "mean_prompt_tokens": 225.44444444444446,
      "world_marker_hits": 1,
      "aligned_event_lexical_hits": 0,
      "prior_reference_exact_copy": 0,
      "partner_label_hits": 0
    }
  },
  "matched_outputs": {
    "base": {
      "aligned_vs_swapped_same": 1,
      "n": 9
    },
    "sft40": {
      "aligned_vs_swapped_same": 1,
      "n": 9
    }
  }
}
