# Contrastive in-context demonstration evaluation (2026-12-16)
Internal product/runtime evaluation only. Research question: can one contrastive example of a character-driven event improve one-pass improvisation versus zero-shot or a format-only example? Four fictional dev families, two fixed-history branches each, randomized execution order, Qwen3-4B local greedy inference. Demonstration wording and input token counts differ; not a clean mechanism-only causal contrast. Neither lexical change nor length measures funniness. No independent human or judge ratings, no new training, no external corpus. The Dec 6 feedback motivates causal surprise and partner ownership, Kaneko motivates phone-side role and clarity. Fixed router tests are isolated, not live integration. Raw text and code remain local, publication off. All evaluation assets are explicitly excluded from training and preference/reward use; the prior data's provider terms and provenance remain unresolved. Reference: https://aclanthology.org/2026.emnlp-main.808/ (HumorGen; not reproduced); https://openai.com/policies/usage-policies/ (training-use restrictions).

{
  "zero": {
    "n": 8,
    "mean_chars": 22.625,
    "nonempty_stop": 8,
    "cap": 0,
    "input_tokens": 1203,
    "output_tokens": 144,
    "wall_seconds": 12.625408750000004,
    "median_seconds": 0.6983280414999999,
    "cross_request_same": 0
  },
  "format_example": {
    "n": 8,
    "mean_chars": 15.25,
    "nonempty_stop": 8,
    "cap": 0,
    "input_tokens": 1827,
    "output_tokens": 101,
    "wall_seconds": 4.784709876000001,
    "median_seconds": 0.6181574584999989,
    "cross_request_same": 0
  },
  "event_example": {
    "n": 8,
    "mean_chars": 19.25,
    "nonempty_stop": 8,
    "cap": 0,
    "input_tokens": 1883,
    "output_tokens": 117,
    "wall_seconds": 5.964865459,
    "median_seconds": 0.7110075,
    "cross_request_same": 0
  }
}
Exact equal counts: {"zero__format_example": 0, "zero__event_example": 0, "format_example__event_example": 2}
No promotion.
