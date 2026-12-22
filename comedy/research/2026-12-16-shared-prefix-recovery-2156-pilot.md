# Shared-prefix recovery from self-generated trajectories (2026-12-16)
Exploratory dev, no promotion. Motivated by on-policy expert corrections (Lauffer et al., ICML 2026, https://proceedings.mlr.press/v306/lauffer26a.html), which studied software engineering, not comedy. This is NOT a reproduction or new training: compare a minimal recovery instruction against a scoped role/causal engine prompt using identical self-generated first-turn history within each weight condition. 3 new fictional families, 2 subsequent fixed partner turns, 2 weight conditions (Qwen2.5-0.5B-Instruct, same model with verified existing 40-step trajectory adapter). Six shared prefixes and 24 continuations. Greedy seed 42, 40-token limit; first-turn prefix is generated once, arms share it and then own their histories. Some prefixes are off-role or repetitive, but no independently adjudicated failure labels; do not condition the denominator on a post-hoc failure definition. Exact equality is diagnostic, not humor. Three post-hoc assistant-authored correction drafts stored locally, not expert labels, not independent eval, not learning data. No external corpus, protected dialogue, new training or publication. Model card https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct . The source of the prior adapter is internal; no new training/release rights clearance. Candidate uses only fictional active duo; stage anchors, partner ownership, real/uncertain emergency safety override. Teacher feedback motivates causal escalation and peak closure; Kaneko feedback motivates phone role clarity. Local reproducibility artifacts include all raw outputs, frozen inputs, code, logs, correction drafts, blind packet and keys. Public repository receives aggregate evidence only; research site publish OFF. No independent humor, audio, audience, or holdout outcomes.

{
  "metrics": {
    "base_control": {
      "n": 6,
      "mean_chars": 50.666666666666664,
      "nonempty": 6,
      "retokenized_ge_40": 4,
      "wall_seconds": 2.891749501000004,
      "median_seconds": 0.5600423540000006,
      "repeat_shared_prefix": 4,
      "repeat_continuation": 3
    },
    "base_repair": {
      "n": 6,
      "mean_chars": 50.666666666666664,
      "nonempty": 6,
      "retokenized_ge_40": 4,
      "wall_seconds": 3.0275923339999986,
      "median_seconds": 0.5787131454999996,
      "repeat_shared_prefix": 4,
      "repeat_continuation": 3
    },
    "sft40_control": {
      "n": 6,
      "mean_chars": 29.833333333333332,
      "nonempty": 6,
      "retokenized_ge_40": 2,
      "wall_seconds": 2.3490990419999953,
      "median_seconds": 0.3201559584999991,
      "repeat_shared_prefix": 0,
      "repeat_continuation": 1
    },
    "sft40_repair": {
      "n": 6,
      "mean_chars": 33.333333333333336,
      "nonempty": 6,
      "retokenized_ge_40": 2,
      "wall_seconds": 2.575342000000001,
      "median_seconds": 0.3818530625000003,
      "repeat_shared_prefix": 0,
      "repeat_continuation": 1
    }
  },
  "matched_outputs": {
    "base": {
      "same_turns": 6,
      "n": 6,
      "same_trajectories": 3,
      "trajectories": 3
    },
    "sft40": {
      "same_turns": 3,
      "n": 6,
      "same_trajectories": 1,
      "trajectories": 3
    }
  }
}
