# Action–consequence compression (2026-12-16)
Internal exploratory evaluation. Compare the preceding causal-continuation instruction with an additional instruction to omit causal explanations and recap, reporting the action and unexpected consequence in one short sentence. Three new fictional development families, four turns, two conditions; fixed partner turns, own generated history. This tests a short addendum, not the full canonical Skill. The Dec 6 teacher and Kaneko feedback motivate stable instability, concise turns and partner ownership. Character consistency and funniness need independent ratings; length/stopping are diagnostic only. No new training, external corpus or publication of raw text. The upstream model card and license: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ; evaluation-only assets excluded from model training, reward and selection use.

{
  "control": {
    "n": 12,
    "mean_chars": 46.25,
    "nonempty_stop": 12,
    "cap": 0,
    "input_tokens": 3121,
    "output_tokens": 409,
    "wall_seconds": 13.108601169000003,
    "median_seconds": 0.937967188,
    "adjacent_exact_repeat": 0,
    "meta_ai_assistant": 0
  },
  "causal": {
    "n": 12,
    "mean_chars": 58.666666666666664,
    "nonempty_stop": 11,
    "cap": 1,
    "input_tokens": 3774,
    "output_tokens": 547,
    "wall_seconds": 25.832310916000004,
    "median_seconds": 1.391484396,
    "adjacent_exact_repeat": 0,
    "meta_ai_assistant": 0
  }
}
History checks: 24/24
No promotion.
