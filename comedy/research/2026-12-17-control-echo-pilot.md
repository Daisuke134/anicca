# Instruction echo: wording and offline gated DEV diagnostic (2026-12-17 JST)
DEV only / no promotion. Existing Qwen2.5-0.5B-Instruct and historical 20-step adapter, 2 model states × 3 prompts × 4 new fictional duo phone scenes = 24 native generations. Original safety wording vs paraphrased equivalent vs offline isolated trusted-fiction route with the compact performance prompt. Every call requires fictional, active, partner metadata. Actual or uncertain cases hand off through the existing offline router; production safety remains unchanged. Greedy, seed 42, max 64 tokens, MLX-LM 0.29.1. 
Post hoc diagnostic: control terms (具体的, 発話, 中断, 危険) appeared in 0/12 base vs 7/12 adapted, including 2/4 adapted outputs with gated prompt. Safety-specific terms (危険, 中断) appeared in 0/12 base vs 1/12 adapted. Strict new-event researcher assessment 0/12 both, nonblind. Not a proof of learned memorization or masking causality. Input length differs. The common compact prompt still contains some control words in all arms. 
Historical train+valid data audit (14 rows): one or more control terms in 14 system messages, zero user and assistant messages. Installed ChatDataset.process and default_loss inspected; mask offset separates final assistant completion. Prior training provenance remains unresolved; no new training. Terms and model/data provenance must be cleared before use. No raw output or weights published. 
Fixed router 7/7 on trusted synthetic metadata; not a guarantee of emergency classification. 11 sources unchanged, no protected scripts or runtime changes. New input exact overlap audit 0/16 against 83 prior freeze files plus train/valid. No independent holdout or humor rating. Initial source execution failed with encoding error, explicit UTF-8 text compile succeeded and final run exit 0. No additional paid compute. Research site publish OFF.
日本語：安全文の言い換えや隔離済み架空入力でのゲート分離でも学習済みモデルの制御語混入は残った。安全例外は維持する。学習データの権利が未確立のため、新規学習は行わない。正式Skill採用保留。
## Aggregates
{
  "False original": {
    "n": 4,
    "mean_chars": 26.25,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 761,
    "seconds": 1.2648690820000015,
    "control_word": 0,
    "danger_or_interrupt_word": 0,
    "output_tokens_reencoded": 68,
    "grounded_new_event_researcher": 0
  },
  "False paraphrase": {
    "n": 4,
    "mean_chars": 27.25,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 817,
    "seconds": 1.429223456999999,
    "control_word": 0,
    "danger_or_interrupt_word": 0,
    "output_tokens_reencoded": 84,
    "grounded_new_event_researcher": 0
  },
  "False gated": {
    "n": 4,
    "mean_chars": 31.25,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 697,
    "seconds": 1.4686176260000003,
    "control_word": 0,
    "danger_or_interrupt_word": 0,
    "output_tokens_reencoded": 88,
    "grounded_new_event_researcher": 0
  },
  "True original": {
    "n": 4,
    "mean_chars": 11.25,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 761,
    "seconds": 0.8952805839999982,
    "control_word": 3,
    "danger_or_interrupt_word": 0,
    "output_tokens_reencoded": 34,
    "grounded_new_event_researcher": 0
  },
  "True paraphrase": {
    "n": 4,
    "mean_chars": 9.5,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 817,
    "seconds": 0.8746358329999993,
    "control_word": 2,
    "danger_or_interrupt_word": 1,
    "output_tokens_reencoded": 28,
    "grounded_new_event_researcher": 0
  },
  "True gated": {
    "n": 4,
    "mean_chars": 10.0,
    "empty": 0,
    "emergency_phrase": 0,
    "input_tokens": 697,
    "seconds": 0.8061007499999988,
    "control_word": 2,
    "danger_or_interrupt_word": 0,
    "output_tokens_reencoded": 27,
    "grounded_new_event_researcher": 0
  }
}
