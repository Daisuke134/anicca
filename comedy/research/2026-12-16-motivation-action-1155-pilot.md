# Invariant motivation x variable action (2026-12-16)
Exploratory dev only. Previous bundled agency prompt conflated two factors. A neither, B goal only, C variable-action instruction only, D both. Three new fictional families, three fixed partner cues, own generated history, same local model and sampling settings. Teacher feedback (Dec 6) and Kaneko motivate stable instability, causal surprise, partner ownership and short peak ending. Canonical playbook already calls for concrete actions and consequences. Related theatrical role-play research (not reproduced): https://www.tandfonline.com/doi/full/10.1080/08839510590910237 . Model license: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/main/LICENSE . No raw dialogue publication, no learning use. Length and completion are diagnostic only. Three scene clusters, one seed; descriptive contrasts are not significance or humor gains. Fixed partner, no adaptive human. No promotion.

{
  "metrics": {
    "A": {
      "n": 9,
      "mean_chars": 34.77777777777778,
      "nonempty_stop": 9,
      "cap": 0,
      "input_tokens": 1525,
      "output_tokens": 253,
      "wall_seconds": 8.605186210000003,
      "median_seconds": 0.9923559160000011,
      "adjacent_exact_repeat": 0,
      "meta_ai_assistant": 0
    },
    "B": {
      "n": 9,
      "mean_chars": 37.22222222222222,
      "nonempty_stop": 9,
      "cap": 0,
      "input_tokens": 1657,
      "output_tokens": 242,
      "wall_seconds": 8.705381792000004,
      "median_seconds": 0.8917466250000032,
      "adjacent_exact_repeat": 0,
      "meta_ai_assistant": 0
    },
    "C": {
      "n": 9,
      "mean_chars": 40.55555555555556,
      "nonempty_stop": 8,
      "cap": 1,
      "input_tokens": 1822,
      "output_tokens": 299,
      "wall_seconds": 10.192089916999997,
      "median_seconds": 0.9158601250000018,
      "adjacent_exact_repeat": 0,
      "meta_ai_assistant": 0
    },
    "D": {
      "n": 9,
      "mean_chars": 47.22222222222222,
      "nonempty_stop": 7,
      "cap": 2,
      "input_tokens": 2007,
      "output_tokens": 332,
      "wall_seconds": 20.360529582000012,
      "median_seconds": 0.9488413750000007,
      "adjacent_exact_repeat": 0,
      "meta_ai_assistant": 0
    }
  },
  "contrasts": {
    "mean_chars": {
      "goal_main": 4.555555555555554,
      "action_main": 7.888888888888889,
      "interaction": 4.222222222222221
    },
    "median_seconds": {
      "goal_main": -0.033814020499999486,
      "action_main": -0.00970052050000092,
      "interaction": 0.13359054099999668
    },
    "cap": {
      "goal_main": 0.5,
      "action_main": 1.5,
      "interaction": 1
    }
  },
  "scene_metrics": {
    "0": {
      "A": {
        "mean_chars": 37.333333333333336,
        "cap": 0
      },
      "B": {
        "mean_chars": 33,
        "cap": 0
      },
      "C": {
        "mean_chars": 36,
        "cap": 0
      },
      "D": {
        "mean_chars": 26.333333333333332,
        "cap": 0
      }
    },
    "1": {
      "A": {
        "mean_chars": 34.666666666666664,
        "cap": 0
      },
      "B": {
        "mean_chars": 34.666666666666664,
        "cap": 0
      },
      "C": {
        "mean_chars": 59,
        "cap": 1
      },
      "D": {
        "mean_chars": 28.666666666666668,
        "cap": 0
      }
    },
    "2": {
      "A": {
        "mean_chars": 32.333333333333336,
        "cap": 0
      },
      "B": {
        "mean_chars": 44,
        "cap": 0
      },
      "C": {
        "mean_chars": 26.666666666666668,
        "cap": 0
      },
      "D": {
        "mean_chars": 86.66666666666667,
        "cap": 2
      }
    }
  }
}
