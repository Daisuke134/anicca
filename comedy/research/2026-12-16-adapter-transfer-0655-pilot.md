# Existing response-masked trajectory SFT transfer (2026-12-16)
Internal dev evaluation only. Reuse the 40-step adapter from Dec 14, check its log exit and checkpoint SHA, no new training. Qwen2.5-0.5B-Instruct same revision and greedy decode; base vs adapter, each with neutral/scoped performance instructions. Four new fictional scenario families, two fixed-history branches each. Single original authored target per case, token-weighted reference NLL; this is neither a preference label nor evidence of humor. Exact prior text audit only, not semantic decontamination; independent holdout not established. The 12/06 feedback motivates causal progression and partner ownership, Kaneko motivates phone-side role and clarity. No protected script or third-party text used in generation. Isolated router tests are not live stage integration. No new SFT/DPO, human or judge ratings, audience or voice. Raw inputs, reference targets, generations and code stay local pending training/publication clearance. Reference: https://aclanthology.org/2026.emnlp-main.808/ (HumorGen, theory-guided SFT; not reproduced); https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct (upstream Apache-2.0).

{
  "base_neutral": {
    "n": 8,
    "reference_nll": 3.7837733289469844,
    "reference_tokens": 161,
    "mean_chars": 48.875,
    "nonempty": 8,
    "explicit_assistant_meta": 1,
    "seconds": 3.392684541000002,
    "cross_request_same": 0
  },
  "base_scoped": {
    "n": 8,
    "reference_nll": 3.7915372715233278,
    "reference_tokens": 161,
    "mean_chars": 42.875,
    "nonempty": 8,
    "explicit_assistant_meta": 1,
    "seconds": 3.1454511259999993,
    "cross_request_same": 0
  },
  "sft40_neutral": {
    "n": 8,
    "reference_nll": 3.8214285758711535,
    "reference_tokens": 161,
    "mean_chars": 12.625,
    "nonempty": 8,
    "explicit_assistant_meta": 0,
    "seconds": 1.795683041000002,
    "cross_request_same": 0
  },
  "sft40_scoped": {
    "n": 8,
    "reference_nll": 3.8002718042883075,
    "reference_tokens": 161,
    "mean_chars": 18.125,
    "nonempty": 8,
    "explicit_assistant_meta": 0,
    "seconds": 2.2536291230000014,
    "cross_request_same": 1
  }
}
16 new model comparison pairs; pooled 64, no ratings. No promotion.
