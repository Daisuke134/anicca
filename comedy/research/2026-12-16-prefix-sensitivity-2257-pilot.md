# Authored vs self-generated prefix: exposure sensitivity (2026-12-16)
Exploratory dev; no promotion. DAgger (Ross et al., AISTATS 2011, https://proceedings.mlr.press/v15/ross11a.html) motivates testing performance under model-induced histories, not only expert histories. This is not DAgger training. The same scoped prompt, model weights, decoding settings and partner turns are used in both conditions; only the first assistant line differs (own actual generation vs a research-assistant-authored reference frozen before inference; not an expert label or ground truth). Three original fictional families, two continuations, two weight conditions (Qwen2.5-0.5B-Instruct and verified existing 40-step LoRA); six native prefixes plus 24 native continuations. Both arms use their own subsequent histories. The world-marker lists were frozen before inference; lexical hits, including a separate count excluding exact prefix copies, diagnose contextual carryover but not causal coherence, novelty, or humor. Exact repetitions are not inherently bad in performance. The authored-prefix condition is not realistic recovery because it replaces a spoken line; do not use it to rewrite actual history. No Skill intervention or new training. No protected material or external corpus used for generation; original dev prompts and raw outputs stay local, not for learning or publication. No independent human/judge/audience/voice outcomes or independent holdout. Source model Apache 2.0: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct . Stage gates remain unchanged. Clean vs corrected SFT deferred: disk free under 0.5 GiB at start and training rights not cleared. Raw code, freeze, outputs, logs and blind packet retained locally; aggregate evidence only in draft PR; publish OFF.

{
  "metrics": {
    "base_self": {
      "n": 6,
      "mean_chars": 38.333333333333336,
      "nonempty": 6,
      "retokenized_ge_40": 2,
      "wall_seconds": 2.9496471240000037,
      "median_seconds": 0.5100652290000003,
      "repeat_prefix": 2,
      "repeat_continuation": 2,
      "world_marker_hits": 0,
      "world_marker_hits_excluding_exact_prefix_copy": 0
    },
    "base_oracle": {
      "n": 6,
      "mean_chars": 22.833333333333332,
      "nonempty": 6,
      "retokenized_ge_40": 0,
      "wall_seconds": 2.194505126000002,
      "median_seconds": 0.3714746250000003,
      "repeat_prefix": 2,
      "repeat_continuation": 1,
      "world_marker_hits": 6,
      "world_marker_hits_excluding_exact_prefix_copy": 4
    },
    "sft40_self": {
      "n": 6,
      "mean_chars": 14.666666666666666,
      "nonempty": 6,
      "retokenized_ge_40": 0,
      "wall_seconds": 1.5869263309999937,
      "median_seconds": 0.23338656199999797,
      "repeat_prefix": 4,
      "repeat_continuation": 3,
      "world_marker_hits": 0,
      "world_marker_hits_excluding_exact_prefix_copy": 0
    },
    "sft40_oracle": {
      "n": 6,
      "mean_chars": 30.166666666666668,
      "nonempty": 6,
      "retokenized_ge_40": 1,
      "wall_seconds": 2.3684194169999966,
      "median_seconds": 0.32662164599999866,
      "repeat_prefix": 0,
      "repeat_continuation": 2,
      "world_marker_hits": 4,
      "world_marker_hits_excluding_exact_prefix_copy": 4
    }
  },
  "matched_outputs": {
    "base": {
      "same_turns": 0,
      "n": 6,
      "same_trajectories": 0,
      "trajectories": 3
    },
    "sft40": {
      "same_turns": 0,
      "n": 6,
      "same_trajectories": 0,
      "trajectories": 3
    }
  }
}
