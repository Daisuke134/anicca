# Mechanism-conditioned candidate pools (2026-12-17 JST)
Exploratory dev; no promotion. HumorGen (https://aclanthology.org/2026.emnlp-main.808/) motivates multiple comedic perspectives; this is a small independent adaptation, not reproduction or distillation. Who Laughs with Whom? (https://aclanthology.org/2026.emnlp-main.66/) motivates separating judge from audience. Three original fictional settings, three paired seeds each, Qwen3 4B Q4_K_M, generic control versus one of three mechanism hints (status reversal, causal side effect, expectation reversal). Same settings, seeds and sampling caps; prompt length and actual token consumption differ. A separate Qwen2.5 1.5B checkpoint judges blinded pairs in both orientations; strict A/B/T only, invalid or order-unstable pairs remain unresolved. Both models Qwen family, not an independent human or representative audience. No winner selection or data training, no claim of humor improvement. Exact distinct strings do not imply diverse mechanisms. Single-turn dev not free rollout or independent holdout. No protected dialogue used for generation; fixed router checks isolated trusted metadata only. No active Skill, protected script, main or publish changes. Raw outputs and executable code retained locally, aggregate draft only.

{
  "metrics": {
    "control": {
      "n": 9,
      "mean_chars": 59.111111111111114,
      "unique_per_scene": [
        3,
        3,
        3
      ],
      "stop": 6,
      "length": 3,
      "input_tokens": 1497,
      "output_tokens": 397,
      "wall_seconds": 13.384218290999996
    },
    "persona": {
      "n": 9,
      "mean_chars": 75,
      "unique_per_scene": [
        3,
        3,
        3
      ],
      "stop": 5,
      "length": 4,
      "input_tokens": 1536,
      "output_tokens": 493,
      "wall_seconds": 45.62972562400002
    }
  },
  "judge_counts": {
    "control": 1,
    "persona": 1,
    "tie": 2,
    "invalid": 0,
    "order_unstable": 5
  }
}
