# Causal trajectory feedback evaluation (2026-12-16)
Internal runtime evaluation only. Compare a minimal fictional phone-side role instruction with a short causal-continuation instruction under the same scripted partner turns. Each arm receives its own prior generated lines; unlike fixed-history one-step tests, later histories diverge. Three novel development scene families, four turns, two conditions, 24 local native calls. Not a live or adaptive partner test. The Dec 6 teacher feedback and Kaneko feedback motivate stable character, causal surprise, and leaving partner ownership. No independent human ratings; length and repetition are diagnostic only. No new training, no external corpus, no publication of raw outputs. Reference: https://aclanthology.org/2026.findings-acl.145/ (feedback-conditioned comedy writing, not reproduced); https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 (upstream Apache-2.0). Evaluation assets excluded from training and reward/selection use.

{
  "control": {
    "n": 12,
    "mean_chars": 30.833333333333332,
    "nonempty_stop": 12,
    "cap": 0,
    "input_tokens": 2275,
    "output_tokens": 313,
    "wall_seconds": 10.404224833000004,
    "median_seconds": 0.8723064790000024,
    "adjacent_exact_repeat": 0,
    "meta_ai_assistant": 0
  },
  "causal": {
    "n": 12,
    "mean_chars": 70.58333333333333,
    "nonempty_stop": 8,
    "cap": 4,
    "input_tokens": 3515,
    "output_tokens": 650,
    "wall_seconds": 27.654487666000005,
    "median_seconds": 1.8157985000000014,
    "adjacent_exact_repeat": 0,
    "meta_ai_assistant": 0
  }
}
History checks: 24/24
No promotion.
