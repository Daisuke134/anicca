# Factorial style exposure — 2026-12-21
PARTIAL / NO PROMOTION. No new model inference or training. Previous #10178 was a small paraphrase intervention; it could change the semantic operation as well as style. This run creates a more controlled training candidate and repairs four target cores (T02/T10/T30/T32). Repairs are author judgments, not human labels. Source data blob b475f918bd5a91427e146dc102908266b07af065; Skill main blob 2241937f20c334db8f95f79a0e1c80dc5817742f. Main verified f50334aa741778464ae810ff996beb43624c8058 before writes. 

## Experiment actually run
JavaScript build() executed in the current runtime. Same 12 training contexts and same 48 row order in each arm, each context repeated four times; control has fixed role-correlated style, factorial arm has all four combinations of optional 「では、」 and terminal period/exclamation. The normalized core is identical within every paired row. This is a stronger intervention on two observed features, not a guarantee of naturalness, equal token counts, semantic equivalence of pragmatic register, or humor. Repeated controls intentionally have fewer distinct surface strings; novelty/repetition exposure is part of the intervention. No independent model calls, no fixed stage tests, no independent holdout, no human or LLM judge. Do not use training rows to estimate generalization. Full data and reproducible code below.

```json
{
  "metrics": {
    "old_original": {
      "boke": {
        "10": 5,
        "11": 0,
        "00": 1,
        "01": 0
      },
      "tsukkomi": {
        "10": 0,
        "11": 0,
        "00": 0,
        "01": 6
      }
    },
    "old_style_matched": {
      "boke": {
        "10": 2,
        "11": 1,
        "00": 1,
        "01": 2
      },
      "tsukkomi": {
        "10": 2,
        "11": 1,
        "00": 1,
        "01": 2
      }
    },
    "control": {
      "n": 48,
      "unique_targets": 12,
      "joint": {
        "boke": {
          "10": 24,
          "11": 0,
          "00": 0,
          "01": 0
        },
        "tsukkomi": {
          "10": 0,
          "11": 0,
          "00": 0,
          "01": 24
        }
      },
      "target_char_total": 1024,
      "majority_role_accuracy": 1
    },
    "factorial": {
      "n": 48,
      "unique_targets": 48,
      "joint": {
        "boke": {
          "10": 6,
          "11": 6,
          "00": 6,
          "01": 6
        },
        "tsukkomi": {
          "10": 6,
          "11": 6,
          "00": 6,
          "01": 6
        }
      },
      "target_char_total": 1024,
      "majority_role_accuracy": 0.5
    }
  },
  "checks": {
    "same_order": true,
    "same_core": true,
    "factorial_per_context": true,
    "all_train_only": true
  }
}
```

## New external comparator (2026-12-21 read)
https://huggingface.co/sinchir0/ogiri-qwen3.5-9b-proc : Japanese Qwen3.5-9B SFT + DPO adapter, reports 7,251 SFT examples and 230 human-preference pairs; 33 validation pairs 61–67%, no demonstrated DPO superiority. Research-only caution, license other, source content rights unresolved, not deployed by HF inference providers. BLOCKED for Anicca training/commercial evaluation pending rights and runtime; no weights downloaded. Useful design comparison only: cognitive mechanism decomposition and matched SFT vs DPO. https://arxiv.org/abs/2604.09629 reports no DPO/O-GRPO advantage over SFT; https://aclanthology.org/2026.aacl-long.132/ corrective feedback for small models. Oogiri-Master builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT code only; https://arxiv.org/abs/2511.09133 six-axis evaluation; https://github.com/ReubenNarad/Humor-Bench and https://nextml.github.io/caption-contest-data/ upstream data commercial restriction. No third-party content acquisition. 

## Next
Pin exact Qwen2.5-1.5B model/checkpoint and tokenizer; audit token counts and naturalness before SFT; equalize target-token exposure or report it explicitly; hold out at least 20 new episode families independently, preserve previous dev and fixed stage tests. Three seeds, compare base/control/factorial, identical decoding and old/new full Skill; actual independent role fidelity, validity, funniness, diversity and partner ownership, stop/safety gates. Audio, audience laughter, personal preference and intervention effects separate. No promotion on surface features. Main Skill/AGENTS and protected scripts untouched. Desktop Commander online but command rejected monthly cap, no reconnect or retry. Local environment torch present but no Transformers/tokenizers/MLX/model cache, HF DNS fails. No new paid compute, production change or publish. Research landing source products/anicca-products/apps/landing/app/research/page.tsx blob 33496650c63690bec7c86be5f183f2fe065e3f3e read; publication OFF. 12/06 teacher and 12/20 feedback read; search for new 12/21 feedback returned no matches (not exhaustive). 
