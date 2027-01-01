# Matched-target-budget single vs multi-turn SFT pilot (2026-12-14)
Status: actual training + evaluation, **PROMOTION REJECTED**. Research-only, publish OFF. No protected script or active Skill change.

## Hypothesis and method
Does retaining dialogue history during response-only SFT improve live-style generation under a matched target-token budget? Reused the previous internally authored 8 training families (24 final-response prefixes) and 2 validation families (6 prefixes); no new third-party content. Multi uses original history; single retains initial setting/request and latest request in a single user message, removes previous assistant and intermediate user turns. Identical target texts and per-row target token lengths. This tests history availability during training, not all possible single-turn curricula. Both train from the same Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775 in existing MLX-LM 0.29.1 / MLX 0.29.3. Base license Apache-2.0 (official model card); synthetic data internal research only, publication/provider terms not cleared.
- 24 updates per arm (batch 1, one pass through 24 rows), Adam, LR 5e-5, rank 8, scale 20, four layers, seed 42, max sequence 512, mask_prompt, 0.733M trainable of 494.033M. Exact equal target suffix lengths: 477 tokens/arm; trainer log 501 trained tokens/arm (mask convention includes one additional position per padded row). No truncation. Different prompt lengths, length-sorted sample order and actual compute; not FLOP matched. Peak memory 1.367 vs 1.510 GB.
- Validation loss single 5.224 -> 3.863, multi 4.725 -> 3.551. Arm-specific validation contexts, not directly comparable. Both exit 0; step24 and final checkpoints saved and loaded. No new paid compute/API; electricity not measured.
- Evaluation frozen before generation: 4 newly authored scenario families (laundry clip, shoehorn, hole punch, mosquito net), two turns per trajectory, neutral/compact prior candidate Skill; each model 16 dev + 4 known fixed regression. Second turn uses own actual first output, with partner text prewritten. Same max64, greedy, seed42, same full Skill for fixed. No other model outputs supplied. 60 actual generations, exit0. Reserved previous families not evaluated; 84 prior user occurrences checked for exact initial overlap (0); no semantic or corpus-wide contamination audit. Fresh internal development, NOT independent holdout.
- Skill source main 469f957f669a76bd4dadd2450866e6e9314d6abe; full file SHA256 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb; compact prompt SHA256 2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da. All 10 source/feedback files matched prior snapshot. Teacher Dec6 and Kaneko: stable absurdity, concrete causal progress, duo, partner reaction ownership and short peak closure; fixed cues and real-danger exception remain.

## Actual results
| metric | Base | Single | Multi |
|---|---:|---:|---:|
| Common dev teacher-forced NLL (186 tokens) | 3.852151 | 3.492272 | 3.485215 |
| Exact contiguous 2-20 character loop >=3 repeats (dev) | 0/16 | 16/16 | 0/16 |
| Identical first and second output (trajectory) | 3/8 | 4/8 | 8/8 |
| Strict causal new consequence (nonblind researcher LLM) | 0/16 | 0/16 | 0/16 |
| Known fixed exact (text only) | 0/4 | 0/4 | 0/4 |
| Mean dev chars | 68.625 | 87.9375 | 21.375 |
| Generation time total (seconds) | 15.922 | 21.165 | 12.325 |

Single repeated text inside every line; multi reduced this mechanical loop but returned exactly the same answer after every partner follow-up. Both fail the actual performance objective. Base meta/refusals and irrelevant help. Multi often imports unrelated feet or window concepts. No independent judge, human preference, voice, safety or audience measurement. Do not equate loop reduction with humor. Results limited to one seed and tiny shared synthetic set; different context lengths/order mean not a clean causal estimate of history alone.

Adapter SHA256 single 527325af004790e563528f9fb3d2d59d3b3b75a401cc4b5463a2b331ca134462; multi 17c93861d022483178d2d3c0e6295eff2691b1f57837edf2d7fe03959fcc228a.
Local private receipt: ~/comedy-cycle-20261214-matched-NSuMCx/ (prepare.py, train.sh, eval.py, per-arm train.log/adapter, train-freeze.json, eval-freeze.json, outputs.jsonl, summary.json, semantic-review.json, hashes.json). Raw outputs and weights withheld pending rights. Existing research site entry located at products/anicca-products/apps/landing/app/research/page.tsx; no site change. No publication or external posting.

## Related work and next action
TurnWise (2026) https://arxiv.org/abs/2603.16759 studies aligned single/multi-turn tasks and post-training; not reproduced. Data Selection for Multi-turn Dialogue Instruction Tuning (ACL 2026) https://aclanthology.org/2026.findings-acl.130/ emphasizes dialogue-level information progress. MLX-LM https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/lora.py reused. Do not repeat proxy-only experiments: next compare a stronger existing model with a frozen genuinely distinct follow-up/correction dataset and own-history rollouts. Test exact repeated whole turns and semantic progress, separate candidate selection from independent holdout; improve data diversity and corrective examples before DPO. No active Skill promotion.
