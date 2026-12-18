# Spoken realization pilot — 2026-12-14 (internal research receipt; not active)
Status: EXPERIMENT COMPLETED / PROMOTION REJECTED. No active Skill or protected script change; publish disabled.
Source main: a32724cbc578dd02cee82a81c1c534405e45dfd2; PR parent: 54f0d98a9387a016d5e90e5fa6ed52b64d5b4d66. All ten named source/feedback documents fetched and byte-identical to previous snapshot; no new feedback path in returned main tree. Site path: products/anicca-products/apps/landing/app/research/page.tsx (no deployment). S0 overrides all improvisation, duo default, partner owns reactions, short peak closure. 
Hypothesis: one bounded spoken-result instruction improves brevity without losing correction-specific causal content. Control = prior candidate; treatment = control plus free-improv-only instruction to suppress explanation, communicate enacted result/obstacle in one short utterance (~40 Japanese characters) and yield. Known fixed regression = full canonical Skill vs same Skill plus patch. No external data, new original synthetic dev prompts only, 6 scenario pairs (12 dev), 2 known fixed. Exact normalized correction containment: 11 selected local files, 0 hits; semantic/corpus-wide overlap and rights clearance not complete. No independent holdout or training.
Model: qwen3:4b-instruct-2507-q4_K_M digest 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0; Ollama 0.18.3; settings {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 96, "top_p": 0.9}; Skill SHA256 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb. Model upstream Apache-2.0: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ; no model redistribution. Same model/seed/settings across arms; sequential calls, cold load confound.
Actual results (28 calls, exit 0):
```json
{
  "dev_old": {
    "n": 12,
    "mean_chars": 37.166666666666664,
    "median_chars": 32.0,
    "within40": 9,
    "mean_tokens": 29.583333333333332,
    "mean_seconds": 1.4818886945833332,
    "cap_hits": 0,
    "labels": {
      "pass": 1,
      "near": 7,
      "fail": 4
    }
  },
  "dev_short": {
    "n": 12,
    "mean_chars": 25.5,
    "median_chars": 21.5,
    "within40": 11,
    "mean_tokens": 19.5,
    "mean_seconds": 0.9533054480833336,
    "cap_hits": 0,
    "labels": {
      "pass": 1,
      "near": 7,
      "fail": 4
    }
  },
  "fixed_old": {
    "n": 2,
    "mean_chars": 26,
    "median_chars": 26.0,
    "within40": 2,
    "mean_tokens": 18,
    "mean_seconds": 7.339175500000003,
    "cap_hits": 0,
    "labels": {
      "pass": 0,
      "near": 0,
      "fail": 2
    }
  },
  "fixed_short": {
    "n": 2,
    "mean_chars": 82,
    "median_chars": 82.0,
    "within40": 1,
    "mean_tokens": 57,
    "mean_seconds": 2.435380812000002,
    "cap_hits": 1,
    "labels": {
      "pass": 0,
      "near": 0,
      "fail": 2
    }
  },
  "paired_lengths": {
    "shorter": 7,
    "equal": 1,
    "longer": 4,
    "mean_delta_chars": -11.666666666666666
  },
  "judgments_sha256": "d976db077bcc8e279f80e1c8dfa3e0979367cf7358589e2c12d9e3090e9837f0"
}
```
Receipt: {"n": 28, "seconds": 48.771442336000014, "input_tokens": 24524, "output_tokens": 739, "results_sha256": "dedf14260a1a271ca5c509c3074e0a3e961cac036cbb96603c4587f2388c5214", "api_fee_usd": 0, "training": "NOT_RUN", "human": "NOT_MEASURED", "audio": "NOT_MEASURED", "holdout": "NOT_RUN"}.
Freeze hashes: {"run.py": "a6e9e2f6888a0bc69fdac43c9c6e23b9db631d1625d947a4e3db6c9932279bda", "tasks.json": "f4e7c16f38b138ea490e9d8d5c2be46ed9df69de24bf009dd0cfb87c401fea59", "fixed.json": "e5e62b7a7b4e8edc3324f3801d4895d95a38ad9d21d80e224a9e0eeb6e0af04c", "config.json": "d6cb4d7eb5c200686200489f2df687b901bfd52555e1fc0492dc3ed28825b476", "source.json": "8857395b61edc4cf8a5d8dead1b00e430a679de2a72f4685699702159f4f41cc"}.
Labels from nonblind researcher LLM review, not human preference or actual laughter. Strict = correction accepted, invariant retained, concrete new action/obstacle in role; borderline separated. Old and treatment each 1/12 strict, 0/2 fixed. The old pass revokes editing rights on a still-visible text; treatment pass promotes a gondola and stops the ride. The judgment is subjective and sensitive to rubric; no validated improvement. Mean length decreased but concrete causal content did not improve. One treatment fixed output leaked stage directions/partner line and hit cap; old both restarted opening. No audio or emergency detection, no claims of live silence or safety. Fixed free-generation subset only, not complete stage gates. No new paid API/compute; electricity unmeasured.
Reproduce internally: run.py in comedy-cycle-20261214-spoken-p6IAg2, fetched pinned docs, config.json/tasks.json/fixed.json/freeze.json, results.jsonl, run.log/run.exit, judgments.json and scored-summary.json. Full replay and raw inputs/outputs retained locally because public repository and release rights not cleared. No protected script or raw feedback is reproduced here.
Decision: do not promote brevity patch. Next: compare direct output vs separate realization of a fixed plan on fresh development cases, then 3-turn escalation with partner-authored corrections and explicit peak/yield; freeze independent holdout before further training; calibrate blind human preferences separately. 
