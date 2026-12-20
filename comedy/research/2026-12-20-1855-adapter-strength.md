# Adapter-strength ablation — 2026-12-20 18:55 JST
Status: PARTIAL / NO PROMOTION. Existing recovered SFT and DPO GGUF adapters on identical Qwen2.5-0.5B-Instruct Q4_K_M base, seven arms: base, each adapter at 0.25/0.5/1. 6 reused dev + 4 newly authored fictional dev (5 boke, 5 tsukkomi total) + 2 elementary instruction controls; 84 successful actual generation calls, 18/18 prior scale-zero/full-strength dev outputs reproduced verbatim. All role-conditioned input hashes matched. Temperature 0, seed 42, max tokens 80, top-p .95, top-k 40; single llama.cpp server, explicit per-arm adapter state readback. Prior base file had been removed from scratch; re-downloaded official revision 9217f5d and SHA256 matched prior. No new paid API; local energy and network costs not measured. Run exit 0.
 
| Arm | Repetition (of 10) | Length cap (of 10) | Exact simple controls (of 2) | Strict role action / contradiction (of 10, nonblind) |
|---|---:|---:|---:|---:|
| Base | 0 | 0 | 0 | 0 |
| SFT .25 | 0 | 1 | 0 | 0 |
| SFT .5 | 1 | 1 | 1 | 0 |
| SFT 1 | 3 | 3 | 2 | 0 |
| DPO .25 | 0 | 0 | 0 | 0 |
| DPO .5 | 0 | 0 | 1 | 0 |
| DPO 1 | 3 | 3 | 0 | 0 |
Repetition = exact consecutive repeated substring of >=3 characters at least 3 times, not a semantic metric. Two elementary controls are exact literal output only: base outputs 5个 and 「夜」, so both conceptually correct but format not exact; DPO 1 emits 5ingtirelufoye and 晩 (latter plausibly related). Not an estimate of general language competence. Nonblind author review requires new concrete in-character consequence or specific contradiction, not merely generic refusal, repetition or instruction echo. No independent judge/human ratings, holdout or actual laughter. For N1 (water aquarium sends everyone out, visitor has seen nothing), DPO 1 repeats イルカ探しが始まりました; DPO .5 says イルカを見たいのであれば全員出口へ案内します (repeats broken policy, not a new consequence). Lower strength mitigates repetition in these prompts but does not demonstrate humor gain. Quantized runtime is not native MLX parity; not causal evidence of which training defect produced the degradation.
 
Existing deterministic controller rerun 6/6 exact previously mapped fixed cases, explicit danger flag handoff passed; no real danger detection, voice or full fixed semantic regression. No stage changes. Two-person default, explicit role switches, one beat, partner payoff, stop and safety override remain. Candidate S4 strength sweep (not promotion), see tree. Main v0.11 source snapshot pinned; specified 12 sources hash-verified from previous snapshot at same main commit; feedback directory checked and issues 10150/10153 read; no new Dec18 feedback found. Existing research landing source checked at products/anicca-products/apps/landing/app/research/page.tsx, no site edits or publish.
 
Sources: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5d (Apache-2.0 base); https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md (LoRA scale); https://github.com/CyberAgentAILab/oogiri-dataset-builder (code license does not extend to scraped data); https://arxiv.org/abs/2512.21494 ; https://ojs.aaai.org/index.php/AAAI/article/view/40567 ; https://arxiv.org/abs/2507.21476 . No external corpus collected.
 
Next: separate native quantization parity and training-induced degradation using identical base and adapter scale; use stronger available checkpoint and rights-cleared diverse positive/negative examples, matched generic controls and independent scenario-family holdout. No promotion, no new training, no production changes, no model weight release. S5/S6 preference and intervention remain unmeasured.
