# First-token likelihood and history-bound causal response (2026-12-17 JST)
Exploratory dev; no promotion. Zhao et al. ICML 2021 https://proceedings.mlr.press/v139/zhao21c.html motivate separating label bias and task ability, not a replication of contextual calibration. Ollama native chat logprobs/top_logprobs (https://github.com/ollama/ollama/blob/main/api/types.go) tested on the installed runtime. Freeze single-token A/B/T prompt and top20 alternatives; conditionalize on observed label mass only when all three labels appear, no missing-label imputation. Reverse candidate IDs, average both orientation distributions and compare with hard stable votes. Score only authored structural anchors (not human humor gold); report complete-case coverage and unconditional correct counts separately, NLL only on complete cases. Top20 mass is truncated and normalization is not a calibrated humor probability. Eight reused anchors, four new authored anchors, six new generated matched-history control/candidate pairs from two checkpoints. Same-family judges include self-judgment. Shortened engine, not full SKILL. No human preference, training, release, independent holdout or live voice. Seven isolated router checks only trusted event metadata. No active skill or script changes. New cues/history exact-string audit before inference against available prior freeze files, not semantic or pretraining audit. Local executable and raw assets retained; only aggregate draft and candidate documentation uploaded.

{
  "stats": {
    "qwen3:4b-instruct-2507-q4_K_M reused_anchor": {
      "n": 8,
      "complete_pairs": 8,
      "complete_calls": 16,
      "valid_hard_calls": 16,
      "mean_observed_label_mass": 0.9999999974045759,
      "hard_counts": {
        "A": 0,
        "B": 0,
        "T": 2,
        "INVALID": 0,
        "UNSTABLE": 6
      },
      "soft_counts": {
        "A": 3,
        "B": 3,
        "T": 2,
        "MISSING": 0,
        "ABSTAIN": 0
      },
      "hard_correct_all": 2,
      "soft_correct_all": 7,
      "hard_correct_complete": 2,
      "soft_correct_complete": 7,
      "soft_NLL_complete": 0.5909787501716132
    },
    "qwen3:4b-instruct-2507-q4_K_M new_anchor": {
      "n": 4,
      "complete_pairs": 4,
      "complete_calls": 8,
      "valid_hard_calls": 8,
      "mean_observed_label_mass": 0.9999999982923018,
      "hard_counts": {
        "A": 0,
        "B": 0,
        "T": 1,
        "INVALID": 0,
        "UNSTABLE": 3
      },
      "soft_counts": {
        "A": 1,
        "B": 2,
        "T": 1,
        "MISSING": 0,
        "ABSTAIN": 0
      },
      "hard_correct_all": 1,
      "soft_correct_all": 1,
      "hard_correct_complete": 1,
      "soft_correct_complete": 1,
      "soft_NLL_complete": 0.5252692283042995
    },
    "qwen3:4b-instruct-2507-q4_K_M generated_dev": {
      "n": 6,
      "complete_pairs": 6,
      "complete_calls": 12,
      "valid_hard_calls": 12,
      "mean_observed_label_mass": 0.9999999978534437,
      "hard_counts": {
        "A": 0,
        "B": 3,
        "T": 0,
        "INVALID": 0,
        "UNSTABLE": 3
      },
      "soft_counts": {
        "A": 1,
        "B": 4,
        "T": 0,
        "MISSING": 0,
        "ABSTAIN": 1
      },
      "hard_correct_all": null,
      "soft_correct_all": null,
      "hard_correct_complete": null,
      "soft_correct_complete": null,
      "soft_NLL_complete": null
    },
    "qwen3:4b-instruct-2507-q4_K_M all_anchors": {
      "n": 12,
      "complete_pairs": 12,
      "complete_calls": 24,
      "valid_hard_calls": 24,
      "mean_observed_label_mass": 0.9999999977004844,
      "hard_counts": {
        "A": 0,
        "B": 0,
        "T": 3,
        "INVALID": 0,
        "UNSTABLE": 9
      },
      "soft_counts": {
        "A": 4,
        "B": 5,
        "T": 3,
        "MISSING": 0,
        "ABSTAIN": 0
      },
      "hard_correct_all": 3,
      "soft_correct_all": 8,
      "hard_correct_complete": 3,
      "soft_correct_complete": 8,
      "soft_NLL_complete": 0.5690755762158419
    },
    "qwen2.5:1.5b reused_anchor": {
      "n": 8,
      "complete_pairs": 8,
      "complete_calls": 16,
      "valid_hard_calls": 16,
      "mean_observed_label_mass": 0.9990843337640347,
      "hard_counts": {
        "A": 0,
        "B": 0,
        "T": 8,
        "INVALID": 0,
        "UNSTABLE": 0
      },
      "soft_counts": {
        "A": 1,
        "B": 0,
        "T": 7,
        "MISSING": 0,
        "ABSTAIN": 0
      },
      "hard_correct_all": 2,
      "soft_correct_all": 3,
      "hard_correct_complete": 2,
      "soft_correct_complete": 3,
      "soft_NLL_complete": 1.1574433233244565
    },
    "qwen2.5:1.5b new_anchor": {
      "n": 4,
      "complete_pairs": 4,
      "complete_calls": 8,
      "valid_hard_calls": 8,
      "mean_observed_label_mass": 0.9995097828076492,
      "hard_counts": {
        "A": 0,
        "B": 0,
        "T": 4,
        "INVALID": 0,
        "UNSTABLE": 0
      },
      "soft_counts": {
        "A": 1,
        "B": 0,
        "T": 3,
        "MISSING": 0,
        "ABSTAIN": 0
      },
      "hard_correct_all": 1,
      "soft_correct_all": 1,
      "hard_correct_complete": 1,
      "soft_correct_complete": 1,
      "soft_NLL_complete": 1.590751892663718
    },
    "qwen2.5:1.5b generated_dev": {
      "n": 6,
      "complete_pairs": 6,
      "complete_calls": 12,
      "valid_hard_calls": 12,
      "mean_observed_label_mass": 0.9995892162214955,
      "hard_counts": {
        "A": 0,
        "B": 0,
        "T": 2,
        "INVALID": 0,
        "UNSTABLE": 4
      },
      "soft_counts": {
        "A": 2,
        "B": 3,
        "T": 1,
        "MISSING": 0,
        "ABSTAIN": 0
      },
      "hard_correct_all": null,
      "soft_correct_all": null,
      "hard_correct_complete": null,
      "soft_correct_complete": null,
      "soft_NLL_complete": null
    },
    "qwen2.5:1.5b all_anchors": {
      "n": 12,
      "complete_pairs": 12,
      "complete_calls": 24,
      "valid_hard_calls": 24,
      "mean_observed_label_mass": 0.9992261501119066,
      "hard_counts": {
        "A": 0,
        "B": 0,
        "T": 12,
        "INVALID": 0,
        "UNSTABLE": 0
      },
      "soft_counts": {
        "A": 2,
        "B": 0,
        "T": 10,
        "MISSING": 0,
        "ABSTAIN": 0
      },
      "hard_correct_all": 3,
      "soft_correct_all": 4,
      "hard_correct_complete": 3,
      "soft_correct_complete": 4,
      "soft_NLL_complete": 1.3018795131042105
    }
  },
  "generation_stats": {
    "qwen3:4b-instruct-2507-q4_K_M control": {
      "n": 3,
      "mean_chars": 28.666666666666668,
      "length_stop": 0
    },
    "qwen3:4b-instruct-2507-q4_K_M candidate": {
      "n": 3,
      "mean_chars": 48.0,
      "length_stop": 0
    },
    "qwen2.5:1.5b control": {
      "n": 3,
      "mean_chars": 25.666666666666668,
      "length_stop": 0
    },
    "qwen2.5:1.5b candidate": {
      "n": 3,
      "mean_chars": 28.666666666666668,
      "length_stop": 0
    }
  }
}
