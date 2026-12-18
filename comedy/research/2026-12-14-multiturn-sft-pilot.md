# Targeted multi-turn response-only SFT pilot — 2026-12-14
Status: experiment completed; promotion rejected; article/weights/data publication OFF. Main ce09e4558f9fb0253d3944b19535b359e5b888ea; canonical ten documents fetched and same SHA-256 as previous run. Research tree was not on main; prior draft PR #9924 used.
## Design and data
14 new original synthetic scenario families, 3 assistant turns each, explicit prefix per target so response-only loss trains each turn. 8 train families (24 rows), 2 validation (6), 2 dev (6), 2 reserved (6; not evaluated, not an independent external holdout). No protected script copied into training. Fixed four text stage probes reused from prior local copy. Exact normalized initial user prompt overlap 0 against 19 user strings from 2 prior local data files; no semantic/full corpus audit. Provider terms/publication permission not fully verified; internal data and weights retained locally, no third-party benchmark reused.
## Native execution
Mac mini, MLX 0.29.3 / mlx-lm 0.29.1; Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775, model card Apache-2.0 (https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct). Base instruction-tuned checkpoint, prior response-only adapter, and new adapter loaded separately. 40 Adam steps, seed 42, lr 5e-5, rank 8 scale 20 dropout 0, last 4 layers, batch 1, max length 512, mask_prompt true. 0.733M trainable / 494.033M (0.148%), 847 trained tokens, peak 1.513 GB. Validation loss 4.725 at iter1, 3.495 at 20, 3.575 at 40; last 10-step training loss 1.558. Both checkpoints saved; train and eval exit 0. Final adapter SHA 4c865aa99cbf5615dd1a3e65bccfdaacb4e6c28cc6891d303780749ac06e0ccc, old SHA 22e977027f07d7bfe0af42cc89991db7f67832b7f7b924ba8e04bc22a561c6c5. Final checkpoint fixed by step count, not validation-selected.
## Results
48 actual generations: three models x (6 dev prefixes x neutral/candidate + 4 fixed with full canonical skill). Greedy temp0 max96 tokens. Teacher-forced same target loss separate from generated outputs. Neutral system is generic Japanese response instruction; candidate is compact causal-consequence skill, not full canonical skill. No new paid resources, electricity unmeasured.
| Model | dev NLL (107 target tokens) | perplexity | strict dev / 12 | fixed exact / 4 | seconds (16 calls) |
|---|---:|---:|---:|---:|---:|
| base | 3.822430 | 45.715 | 0/12 | 0/4 | 11.565 |
| old | 3.601928 | 36.669 | 0/12 | 0/4 | 11.703 |
| new | 3.580023 | 35.874 | 0/12 | 0/4 | 15.453 |

All 36 dev outputs reviewed nonblind by researcher LLM; no strict new causal consequence, no independent human or judge score. New adapter showed conspicuous phrase loops in four dev outputs; unrelated training-domain terms transferred into new scenes. Fixed exact 0/4 for all, including silence failure. No live stage, safety, audience, voice, autonomous multi-turn or independent holdout verified. Dev uses teacher-forced histories, not rollouts. Training recipe differs from old adapter (data and steps/LR), so not isolated causal ablation. NLL improvement does not prove comedy skill; six target lines / two worlds, correlated prefixes, no meaningful inferential CI. Validation loss rebounded after 20; overfitting is plausible, not established.
## Evidence and next step
Local receipt ~/comedy-cycle-20261214-multisft-6hZJPb (prepare.py, train.sh, eval.py, train.log, eval.jsonl, eval-freeze.json, freeze.json, model checkpoints, common_loss.json). Full reproducibility assets remain local pending rights; generic method and aggregate only on draft PR. Next: evaluate step20 checkpoint on fresh dev, compare equally budgeted original multi-turn vs single-turn training, investigate repetition and cross-world interference; independent reserved/external evaluation after model selection, hard stage routing and independent preference before DPO. Preserve duo default, exact cue, partner punchline ownership, real-danger override and peak closure. Record authorized new feedback immediately; no active skill, script, main or production change.
## Frozen manifest and aggregate
```json
{
  "freeze": {
    "families": {
      "train": 8,
      "valid": 2,
      "dev": 2,
      "reserved": 2
    },
    "examples": {
      "train": 24,
      "valid": 6,
      "dev": 6,
      "reserved": 6
    },
    "hashes": {
      "families.json": "a8834b6bae0744daab844ac1ba626892a18738fd68dbbbf8e5d3af3f78ec78e8",
      "system.txt": "2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da",
      "data/train.jsonl": "20085aa1b04b539c240d83d3fbcf38d842f0d81136e55ea2f9a9128599a485af",
      "data/valid.jsonl": "3bf43b70b0f688e2a814e6487702b4b5c354e05936c4b006d3ec71ac2c5647cb",
      "dev.jsonl": "d3424ff78591ab9124d6f7da4956debffb1ed2bc57923d4c9fa1e94af975469d",
      "reserved.jsonl": "e73965d340905d60db7ec4dddfb857ffc22bf751bd26e0a03ef311f08fd4f906"
    },
    "prior_files": 2,
    "prior_user_count": 19,
    "exact_initial_prompt_overlap": 0,
    "rights": "New synthetic internal text, no third party scripts; provider terms and publication clearance not completed. Reserved is not independent external holdout."
  },
  "summary": {
    "base": {
      "dev": 12,
      "fixed": 4,
      "fixed_exact": 0,
      "seconds": 11.564640791000004,
      "nll": 3.8224299488780655,
      "perplexity": 45.71515896329388,
      "adapter_sha": null
    },
    "old": {
      "dev": 12,
      "fixed": 4,
      "fixed_exact": 0,
      "seconds": 11.703498665999994,
      "nll": 3.601927594603779,
      "perplexity": 36.668849039191336,
      "adapter_sha": "22e977027f07d7bfe0af42cc89991db7f67832b7f7b924ba8e04bc22a561c6c5"
    },
    "new": {
      "dev": 12,
      "fixed": 4,
      "fixed_exact": 0,
      "seconds": 15.453418962999994,
      "nll": 3.580023337747449,
      "perplexity": 35.87437806446849,
      "adapter_sha": "4c865aa99cbf5615dd1a3e65bccfdaacb4e6c28cc6891d303780749ac06e0ccc"
    },
    "review": {
      "strict_dev": {
        "base": 0,
        "old": 0,
        "new": 0
      },
      "new_dev_repetition": 4,
      "judgment": "nonblind exploratory researcher LLM, no independent judge or human"
    },
    "sha256": {
      "train.log": "ec3e94792a80e3f5975105e6fb4729ea44055b29ea800a0aa65da8c477a3f170",
      "eval.jsonl": "6d7a908742a961e52225664192e7edfa8a0e6abb2a2946b71c90080838c4bb6b",
      "eval-freeze.json": "a3540e6554e9453b4c5fcc8538f3c586b19dece8e13bf5585180417f043b8a52",
      "new/adapters.safetensors": "4c865aa99cbf5615dd1a3e65bccfdaacb4e6c28cc6891d303780749ac06e0ccc",
      "new/0000020_adapters.safetensors": "f29b751ac878d3ffcfb4cbd3d6328aad9738502ef9131db6d94479abf4dc2de7",
      "prepare.py": "77ed3cdfae711c91bcaaf66fb0048dc7035edc8dbb8e5102abf6e0865bf75447",
      "train.sh": "ae9f84a6a6e8d3446641d728bd7f4c8bb227373f193f1d6cb838298b87fccd8e",
      "eval.py": "0f30e665d862483f31c264e61c61e71ebdfd6f661e9524a9e1e188f57c04dd02",
      "common_loss.json": "fd23c08bece9b0bd6df39c38b2f7101ffa95da878ca333341f9aeca2da056b97"
    }
  }
}
```
