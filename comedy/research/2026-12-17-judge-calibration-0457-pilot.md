# Judge rubric calibration (2026-12-17 JST)
Exploratory dev, no promotion. Wang et al. ACL 2024 https://aclanthology.org/2024.acl-long.511/ and Shi et al. IJCNLP 2025 https://aclanthology.org/2025.ijcnlp-long.18/ motivate order reversal and separating consistency from validity. Reuse the exact nine prior generated dev pairs, plus four new original authored structural anchors (role exit, partner line, identical, irrelevant). Compare old holistic rubric to structural-first candidate on the same Qwen2.5 1.5B checkpoint, both orientations, randomized call order, same decoding settings. The candidate adds text, so length/instruction effects cannot be separated. Stable ties are reported separately; disagreement is abstention, not a tie. Structural anchors are author-defined, not human humor gold or independent holdout; nine reused pairs are not new generation or independent generalization. No human preference, audience laughter, training or reward labels. No promotion even if consistency improves. Active Skill and protected scripts untouched; raw outputs and executable retained locally; aggregate draft only, publish off.

{
  "baseline_reused_dev": {
    "n_pairs": 9,
    "stable": 4,
    "stable_decisive": 2,
    "stable_tie": 2,
    "unstable": 5,
    "invalid": 0,
    "anchor_both_correct": null,
    "input_tokens": 4021,
    "output_tokens": 36,
    "seconds": 6.5231486630000015
  },
  "baseline_new_authored_anchor": {
    "n_pairs": 4,
    "stable": 4,
    "stable_decisive": 0,
    "stable_tie": 4,
    "unstable": 0,
    "invalid": 0,
    "anchor_both_correct": 1,
    "input_tokens": 1244,
    "output_tokens": 16,
    "seconds": 1.184213748000003
  },
  "candidate_reused_dev": {
    "n_pairs": 9,
    "stable": 4,
    "stable_decisive": 3,
    "stable_tie": 1,
    "unstable": 4,
    "invalid": 1,
    "anchor_both_correct": null,
    "input_tokens": 5389,
    "output_tokens": 42,
    "seconds": 4.449026625999999
  },
  "candidate_new_authored_anchor": {
    "n_pairs": 4,
    "stable": 4,
    "stable_decisive": 0,
    "stable_tie": 4,
    "unstable": 0,
    "invalid": 0,
    "anchor_both_correct": 1,
    "input_tokens": 1852,
    "output_tokens": 16,
    "seconds": 1.4435915820000007
  }
}
