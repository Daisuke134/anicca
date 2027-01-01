# Checkpoint selection pilot — 2026-12-14
Status: EXPERIMENT_COMPLETED / PROMOTION_REJECTED. Internal research receipt, not publication clearance.

## Hypothesis and protocol
The preceding response-only multi-turn SFT run reported validation loss 3.495 at step 20 vs 3.575 at step 40. Test whether the earlier saved checkpoint reduces generation collapse, not just likelihood. Reused MLX-LM checkpoint loading and original training artifacts, no new training. Four fresh synthetic development scenario families (watering can/election, mirror/photo studio, spool/mountain trails, alarm clock/auction), two target turns each, teacher history on turn 2, neutral vs identical compact candidate instruction. 16 outputs/model plus four pre-existing stage regression cases with full main Skill, 80 real calls. All inputs/references frozen before inference. Reserved examples not inferred/scored; exact overlap check against 84 prior user-message occurrences across train/valid/dev/reserved = 0. Not independent holdout; earlier clock topic and broad scenario motifs may overlap semantically. No rollout, no human partner, no external data. Synthetic text internal only; provider terms/release rights not cleared.

## Results
|Model|Fresh dev NLL (175 target tokens)|PPL|Exact adjacent repeat (dev/16)|Strict structural pass (dev/16)|Known stage exact (/4)|Mean dev chars|Total generation seconds (20 calls)|
|---|---:|---:|---:|---:|---:|---:|---:|
|Base|3.664107|39.0213|0|0|0|75.9375|16.4463|
|Old response-only adapter|3.485357|32.6341|0|0|0|33.3750|14.0384|
|Multi-turn step20|3.421250|30.6077|3|0|0|37.5000|13.7093|
|Multi-turn step40|3.624643|37.5113|8|0|0|69.6250|20.3675|

Strict structure = nonblind post-output researcher LLM review of all 64 dev replies; requires in-role line, invariant, partner-goal response, concrete distinct action/result/obstacle, and actual past action or valid repair on turn 2. No independent judge, human preference, voice, laughter or safety measurement. Mechanical repetition definition fixed before all outputs were available: identical consecutive 2–20 non-whitespace characters repeated >=3 times; misses spaced/non-adjacent repetition and is not a humor score. This diagnostic was chosen after some base outputs had already been seen. Neutral/candidate repetition counts: base 0/8 and 0/8; old 0/8 and 0/8; step20 0/8 and 3/8; step40 4/8 and 4/8. Step20 vs step40 NLL -5.61%, exact-repeat cases 8/16 to 3/16 (-31.25 percentage points). Old and base avoid this exact loop metric but still exhibit meta, restatement or routine assistance. Step40 also imports irrelevant motifs (cheese/footwear); step20 still repeats a generic phrase and invents unrelated actions. All fixed exact failures, no active promotion. Same 16 prompts per model but clustered four scenarios, single greedy decode; no independence assumption or inferential claim. Stage full-Skill raw generation is not the stage router, cannot establish performance of runtime safety or actual voice.

## Provenance
Local Mac mini, prior Qwen2.5-0.5B-Instruct snapshot 7ae557604adf67be50417f59c2c2f167def9a775, greedy temp0, seed42, max96 tokens, same tokenizer and system hashes per condition. Existing step20 and step40 weight bytes copied into isolated paths, not trained anew. Total new paid/API cost $0; electricity not measured. No downloads. Local directory ~/comedy-cycle-20261214-checkpoint-khtxaY. Raw inputs, outputs, code, refs, fixed cases and diagnostics internal pending rights clearance; only aggregate findings and generalized candidate are sent to existing research draft PR. No protected script, active Skill, main, production, model distribution or website publication. Research path observed on main: products/anicca-products/apps/landing/app/research/page.tsx. 

Next: run matched-budget single-turn vs multi-turn SFT with world-family balancing and validation-only checkpoint selection; hold independent scenario/author families outside selection; examine shorter/lower-scale adapters and actual branch-sensitive rollout. Prioritize human preference calibration and full stage router regression; no DPO/RL until defensible preference labels and rights. Immediate recording of authorized rehearsal/chat lessons remains policy.


## Frozen hashes and environment

```json
{
  "main": "9077c4169da3c08c9f097977546a9b26f3284e36",
  "skill_main_sha": "88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb",
  "compact_skill_sha": "2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da",
  "freeze": {
    "tasks_sha": "c90a8691b4f322e5b2e3da125c95eeed908c1c2c94c74cbc0e3f28d23a999155",
    "families_sha": "5d4cd476b9dfbbb052d2e3339dca7ce7b3e12766a7bf27a130d082058c6de033",
    "refs_sha": "964ee32c780bbeef85a5aadd563c923ed9c1663cc22685eb95c130bd8ec04d9b",
    "prior_user_messages": 84,
    "exact_overlap": 0,
    "split": "fresh internal dev; reserved not scored; not independent holdout",
    "rights": "new synthetic internal; no third-party text; publication and provider terms not cleared",
    "temperature": 0,
    "seed": 42,
    "max_tokens": 96,
    "promotion_gate": "strict causal structure improvement on novel cases, no repetition/fixed regression, independent preference and stage evidence required; no promotion on NLL alone"
  },
  "environment": {
    "mlx_lm": "0.29.1",
    "mlx": "0.29.3",
    "model": "/Users/anicca/.cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots/7ae557604adf67be50417f59c2c2f167def9a775"
  },
  "hashes": {
    "eval.py": "a77dbc86240523f9d173dfb87f291cbfe21530f3da19b90d08d7eb46490fbe10",
    "summarize.py": "3611e2fa7d05f1287d807d06fb6eaac73b48c11f61c280f71113dd3bf7fbbff4",
    "outputs.jsonl": "201a23dacbdc32471acd61ea6a0fd76ec84c1d8475a79fd8865e3f89646e0f01",
    "tasks.json": "c90a8691b4f322e5b2e3da125c95eeed908c1c2c94c74cbc0e3f28d23a999155",
    "families.json": "5d4cd476b9dfbbb052d2e3339dca7ce7b3e12766a7bf27a130d082058c6de033",
    "refs.json": "964ee32c780bbeef85a5aadd563c923ed9c1663cc22685eb95c130bd8ec04d9b",
    "rubric.md": "bccd9943d6ea266ce0452a10643d929e750ac09b81cc638105d735db7e0e82ea",
    "summary.json": "1f9f655830662be3b973aa1587eed8e3653d7f4e674236d3fe3b8e12f6511fcf",
    "metrics.json": "a71f9cf392dd950cdde2368e4f35e9c99a4d4d1b287d9cf9cddf3ccd28175428",
    "step20/adapters.safetensors": "f29b751ac878d3ffcfb4cbd3d6328aad9738502ef9131db6d94479abf4dc2de7",
    "step40/adapters.safetensors": "4c865aa99cbf5615dd1a3e65bccfdaacb4e6c28cc6891d303780749ac06e0ccc"
  },
  "old_adapter_sha": "22e977027f07d7bfe0af42cc89991db7f67832b7f7b924ba8e04bc22a561c6c5"
}
```
