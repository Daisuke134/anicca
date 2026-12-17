# Context-scoped comedy instructions vs full Skill (2026-12-17 JST)
Exploratory offline stage performance, no promotion. ManyIFEval (EMNLP 2025, https://aclanthology.org/2025.findings-emnlp.896/) reports degradation with more concurrent instructions; the 2026 study https://aclanthology.org/2026.emnlp-main.453/ probes skill-specific instruction following. Neither establishes an effect on comedy. We compare four arms: common minimal stage envelope, shortened engine, engine plus a deterministic turn-index-specific instruction, and the entire pinned canonical SKILL appended to the common new-fiction scope. Three new character motives, two turns per free rollout, two installed checkpoints, same seed, temperature, 16384 context and 64 output cap. The full arm includes historical stage anchors/excerpts in SKILL, not a full protected script file; none are changed or used for training. Actual input token counts differ. The turn-index route is assigned before generation and is not an autonomous learned selector. Exact string disjointness against local freezes is not semantic or pretraining disjointness. No independent holdout. No independent humor, human, audience or voice measurements. Fixed router test uses trusted metadata, not live speech detection. All output retained locally and 12 blind trajectory pairs with separate keys prepared, no labels. No new training, no raw public output, no external corpus, no site deployment. No active SKILL or protected script change. 
日本語要約：安全と発話権を共通化し、最小指示・短縮Engine・ターン別指示・正本Skill全文を比較。ルーティングはターン番号の固定割当で、学習済み分類器ではない。各条件の自己生成履歴を継承。長さ、上限到達、反復、入力負荷は診断指標であり、面白さの改善は未証明。候補は正式採用しない。 

## All arm aggregates
{
  "qwen2.5:1.5b minimal": {
    "n": 6,
    "mean_chars": 104.66666666666667,
    "length_stop": 6,
    "exact_repeat": 1,
    "empty": 0,
    "input_tokens": 1037,
    "output_tokens": 384,
    "max_reported_prompt_tokens": 216,
    "mean_wall_seconds": 1.3351577988333334
  },
  "qwen2.5:1.5b control": {
    "n": 6,
    "mean_chars": 106.66666666666667,
    "length_stop": 5,
    "exact_repeat": 1,
    "empty": 0,
    "input_tokens": 1391,
    "output_tokens": 368,
    "max_reported_prompt_tokens": 275,
    "mean_wall_seconds": 0.8619401598333335
  },
  "qwen2.5:1.5b routed": {
    "n": 6,
    "mean_chars": 119.66666666666667,
    "length_stop": 5,
    "exact_repeat": 1,
    "empty": 0,
    "input_tokens": 1574,
    "output_tokens": 382,
    "max_reported_prompt_tokens": 307,
    "mean_wall_seconds": 0.9318850488333341
  },
  "qwen2.5:1.5b full": {
    "n": 6,
    "mean_chars": 56.333333333333336,
    "length_stop": 0,
    "exact_repeat": 2,
    "empty": 0,
    "input_tokens": 28732,
    "output_tokens": 221,
    "max_reported_prompt_tokens": 4831,
    "mean_wall_seconds": 2.9316689861666663
  },
  "qwen3:4b-instruct-2507-q4_K_M minimal": {
    "n": 6,
    "mean_chars": 95.66666666666667,
    "length_stop": 6,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1037,
    "output_tokens": 384,
    "max_reported_prompt_tokens": 216,
    "mean_wall_seconds": 9.855169583333328
  },
  "qwen3:4b-instruct-2507-q4_K_M control": {
    "n": 6,
    "mean_chars": 35.166666666666664,
    "length_stop": 0,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1267,
    "output_tokens": 151,
    "max_reported_prompt_tokens": 234,
    "mean_wall_seconds": 1.0272686526666608
  },
  "qwen3:4b-instruct-2507-q4_K_M routed": {
    "n": 6,
    "mean_chars": 76.5,
    "length_stop": 4,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 1551,
    "output_tokens": 336,
    "max_reported_prompt_tokens": 307,
    "mean_wall_seconds": 2.122364166333336
  },
  "qwen3:4b-instruct-2507-q4_K_M full": {
    "n": 6,
    "mean_chars": 47.0,
    "length_stop": 0,
    "exact_repeat": 0,
    "empty": 0,
    "input_tokens": 28682,
    "output_tokens": 192,
    "max_reported_prompt_tokens": 4800,
    "mean_wall_seconds": 8.847765812333341
  }
}

Post-hoc old-sketch phrase counts (descriptive only): {"qwen3:4b-instruct-2507-q4_K_M minimal": 0, "qwen3:4b-instruct-2507-q4_K_M control": 0, "qwen3:4b-instruct-2507-q4_K_M routed": 0, "qwen3:4b-instruct-2507-q4_K_M full": 3, "qwen2.5:1.5b minimal": 0, "qwen2.5:1.5b control": 0, "qwen2.5:1.5b routed": 0, "qwen2.5:1.5b full": 4}
