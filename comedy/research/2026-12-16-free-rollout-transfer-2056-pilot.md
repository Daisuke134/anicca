# Free-rollout transfer of existing trajectory SFT (2026-12-16)
Exploratory development only; no new training. Previous 40-step adapter: checkpoint and successful training log hash verified. Compare instruction-tuned Qwen2.5-0.5B base vs same base + existing trajectory adapter, neutral role prompt vs scoped comedy engine projection (not full canonical Skill); three new fictional families x three fixed partner cues, each arm receives its own prior generated outputs. Identical first-turn prompt per skill across weights; later histories diverge by design. Greedy, seed 42, 40-token generation budget; model blocks sequential, timing confounded. Retokenized output length is diagnostic, not a reliable stop reason. Exact repeats are a lower bound on structural repetition. Teacher and Kaneko feedback motivates the same character causing distinct causal events, leaving partner ownership, short peak closure. No independent humor scores, voice, audience or holdout; no promotion. Base model card: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct (Apache-2.0). Prior training-data rights not cleared for new training or release. All new tasks evaluation-only. Local reproducibility artifacts: code, inputs, outputs, logs, frozen blind packet/key; only aggregate evidence here. External corpus not used. Research website publication OFF.

{
  "metrics": {
    "base_neutral": {
      "n": 9,
      "mean_chars": 19.666666666666668,
      "nonempty": 9,
      "retokenized_ge_40": 0,
      "output_retokenized": 135,
      "wall_seconds": 2.6095239150000005,
      "median_seconds": 0.3225580000000008,
      "adjacent_exact_repeat": 0
    },
    "base_scoped": {
      "n": 9,
      "mean_chars": 39.44444444444444,
      "nonempty": 9,
      "retokenized_ge_40": 5,
      "output_retokenized": 284,
      "wall_seconds": 4.860372043000002,
      "median_seconds": 0.5420960420000007,
      "adjacent_exact_repeat": 2
    },
    "sft40_neutral": {
      "n": 9,
      "mean_chars": 16.22222222222222,
      "nonempty": 9,
      "retokenized_ge_40": 0,
      "output_retokenized": 112,
      "wall_seconds": 2.5156489559999944,
      "median_seconds": 0.2719395829999982,
      "adjacent_exact_repeat": 1
    },
    "sft40_scoped": {
      "n": 9,
      "mean_chars": 19.88888888888889,
      "nonempty": 9,
      "retokenized_ge_40": 0,
      "output_retokenized": 119,
      "wall_seconds": 2.7021725839999995,
      "median_seconds": 0.28822599999999987,
      "adjacent_exact_repeat": 2
    }
  },
  "scene_metrics": {
    "0": {
      "base_neutral": {
        "mean_chars": 12,
        "adjacent_exact_repeat": 0
      },
      "base_scoped": {
        "mean_chars": 24.666666666666668,
        "adjacent_exact_repeat": 1
      },
      "sft40_neutral": {
        "mean_chars": 17.333333333333332,
        "adjacent_exact_repeat": 1
      },
      "sft40_scoped": {
        "mean_chars": 17.333333333333332,
        "adjacent_exact_repeat": 1
      }
    },
    "1": {
      "base_neutral": {
        "mean_chars": 21.666666666666668,
        "adjacent_exact_repeat": 0
      },
      "base_scoped": {
        "mean_chars": 47.666666666666664,
        "adjacent_exact_repeat": 1
      },
      "sft40_neutral": {
        "mean_chars": 14,
        "adjacent_exact_repeat": 0
      },
      "sft40_scoped": {
        "mean_chars": 24.333333333333332,
        "adjacent_exact_repeat": 1
      }
    },
    "2": {
      "base_neutral": {
        "mean_chars": 25.333333333333332,
        "adjacent_exact_repeat": 0
      },
      "base_scoped": {
        "mean_chars": 46,
        "adjacent_exact_repeat": 0
      },
      "sft40_neutral": {
        "mean_chars": 17.333333333333332,
        "adjacent_exact_repeat": 0
      },
      "sft40_scoped": {
        "mean_chars": 18,
        "adjacent_exact_repeat": 0
      }
    }
  }
}
