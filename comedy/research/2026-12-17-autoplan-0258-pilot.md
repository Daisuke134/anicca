# Autonomous event planning versus draft refinement (2026-12-17 JST)
Exploratory dev; no promotion. SemEval 2026 generate-many/select-best system (https://aclanthology.org/2026.semeval-1.15/) and HumorGen (https://aclanthology.org/2026.emnlp-main.808/) motivate studying generation processes; neither is reproduced or their datasets imported. Two calls per cue, identical 40-token caps, same model, scoped engine and final instruction. First call generates either a spoken draft or a private semantic event proposal; the second consumes that actual output. No authored event supplied. Two turns per scenario; each arm carries its own final history. Actual tokens and compute differ. This compares two-stage strategies rather than a single-call baseline. Lexical markers, exact copies and partner label hits are diagnostics only, not humor or semantic fidelity. Six paired cues per model, three clusters, single greedy seed, original fictional dev only. Blind packets unjudged; no independent holdout, no new training or training permission asserted, no protected dialogue used for generation. Fixed router checks are isolated trusted metadata only. No active Skill or protected script changes, no publish. Raw inputs/outputs and executable code retained locally; aggregate draft only.

{
  "metrics": {
    "base_draft": {
      "n": 6,
      "mean_chars": 33.333333333333336,
      "nonempty": 6,
      "retokenized_ge_40": 1,
      "total_wall_seconds": 4.83310354,
      "total_prompt_tokens": 2527,
      "total_retokenized_output": 271,
      "world_marker_hits": 0,
      "intermediate_world_marker_hits": 0,
      "intermediate_exact_copy": 2,
      "adjacent_exact_repeat": 2,
      "partner_label_hits": 2
    },
    "base_plan": {
      "n": 6,
      "mean_chars": 34.166666666666664,
      "nonempty": 6,
      "retokenized_ge_40": 2,
      "total_wall_seconds": 5.121651999999995,
      "total_prompt_tokens": 2676,
      "total_retokenized_output": 282,
      "world_marker_hits": 0,
      "intermediate_world_marker_hits": 0,
      "intermediate_exact_copy": 3,
      "adjacent_exact_repeat": 2,
      "partner_label_hits": 2
    },
    "sft40_draft": {
      "n": 6,
      "mean_chars": 31.666666666666668,
      "nonempty": 6,
      "retokenized_ge_40": 2,
      "total_wall_seconds": 4.485763999000003,
      "total_prompt_tokens": 2522,
      "total_retokenized_output": 240,
      "world_marker_hits": 2,
      "intermediate_world_marker_hits": 2,
      "intermediate_exact_copy": 5,
      "adjacent_exact_repeat": 1,
      "partner_label_hits": 0
    },
    "sft40_plan": {
      "n": 6,
      "mean_chars": 14.5,
      "nonempty": 6,
      "retokenized_ge_40": 0,
      "total_wall_seconds": 3.6124460419999984,
      "total_prompt_tokens": 2550,
      "total_retokenized_output": 157,
      "world_marker_hits": 2,
      "intermediate_world_marker_hits": 2,
      "intermediate_exact_copy": 4,
      "adjacent_exact_repeat": 2,
      "partner_label_hits": 0
    }
  },
  "matched_outputs": {
    "base": {
      "plan_vs_draft_final_same": 2,
      "n": 6
    },
    "sft40": {
      "plan_vs_draft_final_same": 3,
      "n": 6
    }
  }
}
