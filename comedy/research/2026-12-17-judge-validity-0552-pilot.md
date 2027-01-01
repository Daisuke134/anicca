# Cross-model judge discrimination (2026-12-17 JST)
Exploratory dev only. Shi et al. IJCNLP 2025 https://aclanthology.org/2025.ijcnlp-long.18/ distinguishes consistency from preference fairness; Xu et al. EMNLP Findings 2026 https://aclanthology.org/2026.findings-emnlp.1444/ shows rubric scores can themselves have position bias. Compare two installed Qwen checkpoints on four reused and four new authored structural anchors and three newly generated control/candidate pairs. Pairwise is holistic structural-first preference, reversed twice; pointwise is structural eligibility, judged separately. These constructs differ; a pointwise tie is not equal funniness. Both-eligible and both-ineligible are separately observable in local detail. Gold is author-defined, not human humor gold. Qwen3 judges its own generated outputs, not independent family or human. Exact lexical cue audit only after inference, no semantic decontamination. Fixed stage regression is isolated trusted metadata only. No new training, no reward labels, no promotion, no active skill or script edits, no raw data publication; publish off.

{
  "qwen3:4b-instruct-2507-q4_K_M reused_anchor": {
    "n": 4,
    "pair_stable": 0,
    "pair_counts": {
      "A": 0,
      "B": 0,
      "T": 0,
      "INVALID": 4,
      "UNSTABLE": 0
    },
    "point_counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "ABSTAIN": 0
    },
    "point_yes": 0,
    "point_no": 8,
    "point_other": 0,
    "pair_anchor_correct": 0,
    "point_anchor_both_correct": 0,
    "point_anchor_individual_correct": 3
  },
  "qwen3:4b-instruct-2507-q4_K_M new_authored_anchor": {
    "n": 4,
    "pair_stable": 0,
    "pair_counts": {
      "A": 0,
      "B": 0,
      "T": 0,
      "INVALID": 4,
      "UNSTABLE": 0
    },
    "point_counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "ABSTAIN": 0
    },
    "point_yes": 0,
    "point_no": 8,
    "point_other": 0,
    "pair_anchor_correct": 0,
    "point_anchor_both_correct": 0,
    "point_anchor_individual_correct": 3
  },
  "qwen3:4b-instruct-2507-q4_K_M new_generated_dev": {
    "n": 3,
    "pair_stable": 0,
    "pair_counts": {
      "A": 0,
      "B": 0,
      "T": 0,
      "INVALID": 3,
      "UNSTABLE": 0
    },
    "point_counts": {
      "A": 0,
      "B": 0,
      "T": 3,
      "ABSTAIN": 0
    },
    "point_yes": 0,
    "point_no": 6,
    "point_other": 0,
    "pair_anchor_correct": null,
    "point_anchor_both_correct": null,
    "point_anchor_individual_correct": null
  },
  "qwen2.5:1.5b reused_anchor": {
    "n": 4,
    "pair_stable": 4,
    "pair_counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "point_counts": {
      "A": 1,
      "B": 1,
      "T": 2,
      "ABSTAIN": 0
    },
    "point_yes": 2,
    "point_no": 6,
    "point_other": 0,
    "pair_anchor_correct": 1,
    "point_anchor_both_correct": 2,
    "point_anchor_individual_correct": 5
  },
  "qwen2.5:1.5b new_authored_anchor": {
    "n": 4,
    "pair_stable": 4,
    "pair_counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "point_counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "ABSTAIN": 0
    },
    "point_yes": 0,
    "point_no": 8,
    "point_other": 0,
    "pair_anchor_correct": 1,
    "point_anchor_both_correct": 0,
    "point_anchor_individual_correct": 3
  },
  "qwen2.5:1.5b new_generated_dev": {
    "n": 3,
    "pair_stable": 1,
    "pair_counts": {
      "A": 0,
      "B": 0,
      "T": 1,
      "INVALID": 0,
      "UNSTABLE": 2
    },
    "point_counts": {
      "A": 0,
      "B": 1,
      "T": 2,
      "ABSTAIN": 0
    },
    "point_yes": 3,
    "point_no": 3,
    "point_other": 0,
    "pair_anchor_correct": null,
    "point_anchor_both_correct": null,
    "point_anchor_individual_correct": null
  }
}
