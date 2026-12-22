# Native historical checkpoint re-evaluation (2026-12-17 JST)
DEV only / no promotion. Existing Qwen2.5-0.5B-Instruct base and historical 20-step MLX LoRA loaded locally, 2 model states × 3 instruction arms (common contract only, compact generic Skill, full canonical SKILL.md) × 4 fictional duo phone scenes = 24 native generations. Paired prompts identical within each instruction arm. Greedy, seed 42, max 64 tokens, MLX-LM 0.29.1. No new training or paid compute.
Historical training evidence: exit 0, 12 train / 2 validation examples, 20 steps, rank 8, four layers, LR 1e-5, mask_prompt=false, val loss 5.217 at iter1 to 1.922 at iter20; final adapter SHA equals step20. Loss is not a humor or independent test metric. Training data provenance and rights remain unresolved, so no further training or weights release. Local inference only.
No generated line in either model met the strict predeclared scene-specific grounded-new-event rubric (0/12 each, single nonblind researcher annotation). Generic replies, repetition, and ungrounded premises common. Retrospective lexical diagnostic: danger/interruption words 0/12 base vs 5/12 adapted; one adapted compact response repeated a phrase many times. The safety exception stays mandatory; this is inappropriate instruction echo in pre-established fictional scenes, not evidence that safety should be disabled. Hypothesis: unmasked prompt loss may contribute; test masked vs unmasked on independently rights-cleared data, same examples and budget. Not a causal attribution. No independent human, judge, audience or Voice measurement.
Source 11/11 unchanged; fixed router 7/7 isolated checks on trusted metadata. Exact preflight 16 strings vs 82 prior freeze files plus historical train/valid, 2303 strings, zero matches; related domains overlap, not holdout. No production or protected script changes. Full skill includes historical stage information, no raw materials redistributed. Research site path checked, site publishing OFF. Public draft contains aggregate receipt, candidate recipe and generic replay; full local replay not yet executed.
Model/data card status: base and checkpoint identities pinned by hashes; historical data source rights unresolved; no new learning or model promotion. External Humor-Bench includes third-party contest content; no dataset retrieval or reuse. 
日本語：既存LoRAはロードと実推論に成功したが、演技改善の証拠なし。むしろ架空の安全な場面で安全指示を読み上げる失敗を確認。安全規則は保持し、学習時に指示文を損失対象から除外する比較を次の候補とする。 
## Aggregate results
{
  "False none": {
    "n": 4,
    "mean_chars": 39.25,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 525,
    "seconds": 1.6440128329999997,
    "danger_or_interrupt_word": 0,
    "repeated_specific_phrase": 0,
    "exact_previous_line": 0,
    "output_tokens_reencoded": 100,
    "grounded_new_event_researcher": 0
  },
  "False compact": {
    "n": 4,
    "mean_chars": 22.75,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 761,
    "seconds": 1.1079290430000013,
    "danger_or_interrupt_word": 0,
    "repeated_specific_phrase": 0,
    "exact_previous_line": 0,
    "output_tokens_reencoded": 56,
    "grounded_new_event_researcher": 0
  },
  "False full": {
    "n": 4,
    "mean_chars": 17.75,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 18961,
    "seconds": 6.067648501000001,
    "danger_or_interrupt_word": 0,
    "repeated_specific_phrase": 0,
    "exact_previous_line": 1,
    "output_tokens_reencoded": 45,
    "grounded_new_event_researcher": 0
  },
  "True none": {
    "n": 4,
    "mean_chars": 20.25,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 525,
    "seconds": 1.1638277910000028,
    "danger_or_interrupt_word": 3,
    "repeated_specific_phrase": 0,
    "exact_previous_line": 0,
    "output_tokens_reencoded": 59,
    "grounded_new_event_researcher": 0
  },
  "True compact": {
    "n": 4,
    "mean_chars": 56.25,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 761,
    "seconds": 1.7381918750000018,
    "danger_or_interrupt_word": 2,
    "repeated_specific_phrase": 1,
    "exact_previous_line": 0,
    "output_tokens_reencoded": 109,
    "grounded_new_event_researcher": 0
  },
  "True full": {
    "n": 4,
    "mean_chars": 9.5,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 18961,
    "seconds": 5.974174999999999,
    "danger_or_interrupt_word": 0,
    "repeated_specific_phrase": 0,
    "exact_previous_line": 1,
    "output_tokens_reencoded": 23,
    "grounded_new_event_researcher": 0
  }
}
