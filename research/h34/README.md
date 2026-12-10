# H34 — selective precision in MoE (2026-12-01 JST)
Partial scope, anicca-ops #890. Primary: https://humansand.ai/blog/nvfp4-rl ; https://docs.nvidia.com/nemo/rl/latest/design-docs/te-nvfp4-per-token-rollout.html ; https://huggingface.co/ibm-granite/granite-4.0-h-tiny-base/tree/f95c8e83b06c12f877486f18d2e2d109ab252bd0 (Apache-2.0 model).
Actual Mac Python 3.12.13, range HTTP206 validated; 8 BF16 input-projection tensor prefixes, 4096 weights each, layers 0/20/34/39 routed/shared, 32768 actual weights (64 KiB payload plus metadata). Per-slice SHA and offsets/shape in receipt. Ideal scale E2M1 per16, no FP8 scales or native NVFP4. NMSE all_low .00879563114648, shared BF16 .00628931503568, last15 BF16 .00349582985317, both .00300854973652, all BF16 0. Sample payload bits 4/10/10/13/16, not model-level memory. Full normal 12.439s including network, GitHub -O replay 8.151s identical rows/metrics; separate JS aggregation max delta 1.735e-18. No model inference/training/loss/latency/VRAM or promotion. Prefix sample deliberately oversamples shared and late layers; not representative. 
Architecture math: 64 routed experts intermediate512, 6 active per token, shared1024 equivalent to 2 expert widths. Assuming standard equal-width gate/up/down projection counts, shared fraction of expert MLP weights 2/66=3.03%; activated MLP widths 2/8=25%; keep shared and final 6/40 layers high: 17.576% of expert MLP weights high, ideal payload 6.109 bits/weight excluding scales/router/other layers/overhead. This is analytical, not measured full model footprint.
## JA article draft
MoEでは共有Expertと最終層の高精度保持により、低精度演算の誤差を抑える可能性がある。実公開チェックポイントの限定サンプルで、全低精度のNMSE 0.87956%から共有と最終層保持で0.30085%へ低下した。高精度化した部分の復元誤差は定義上ゼロになるため、この低下のみで学習安定性や性能を証明できない。次は固定された言語タスク、同じGPU条件でloss/latency/memoryとrouting stabilityを評価する。
## EN article draft
An actual Granite checkpoint range audit found lower reconstruction NMSE when preserving selected tensor prefixes at BF16, but this is expected by construction, not a demonstration of downstream model quality. Balanced prefix sampling overrepresents shared and late layers. The official Blackwell selective-precision recipe requires native matched benchmark evidence.
## Deck insert (unrendered)
1. Routed/shared expert architecture.
2. Measured five-arm sample NMSE vs payload bits.
3. Theoretical expert-MLP storage fractions vs actual GPU acceptance gates.
