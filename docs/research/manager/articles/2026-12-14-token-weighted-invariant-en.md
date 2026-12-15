# Token-weighted accumulation and explicit permutation consistency (2026-12-14 JST)
P24.01 / PARTIAL / DEVELOPMENT ONLY / NO PROMOTION.

Native MLX unequal target counts [1, 3]; weighted relative L2 error 0.00084321 vs equal microbatch 0.434908, full-batch reference. Two rank2 research LoRA arms, 4 Adam updates each, 16 pair microbatches total, 32 target tokens per arm; explicit symmetric KL lambda1 vs CE lambda0. Reused 8 development cases, NLL base 0.710519, CE 0.713604, invariant 0.719037, uniform 0.693147, personal 0.791485; semantic permutation gap base 0.976960, CE 0.970799, invariant 0.960940; invariant-CE NLL delta 0.005433, paired person bootstrap95 [-0.002953352184944233, 0.019689032036227943]; gap delta -0.009859, CI [-0.02004929631948471, -0.0033365653827786444]. Separate audit 16 pair events, 48 native forwards, probability error 7.45e-08, score error 2.77e-08. No independent or latest Manager claim, no promotion.

## Reproduce
Copy native.py at public commit 9a75c51c590c72a83ef2fca50e63069ef3db2a74 in files/eval/managerbench/p24_01_env/native_token_provenance/ as prior_native.py, verify SHA256 6e087c250aaba7f00b41abe842cac0eeffe717df9f98be2be60d64864225b681. Use cached source and base from that script. Run invariant.py then audit.py in mlx 0.32.4, mlx-lm 0.32.2. Read frozen protocol. Generated local logs/predictions and weights are private; receipt here is aggregate. The prior script defines the existing split and real-data prompts. No participant ID or raw answer is published.

## Interpretation
For token-average CE, sum each microbatch's active token CE and divide by all active tokens in the update, rather than average per-microbatch means. Diagnostic used real MLX native gradients and one label-only vs one full response mask. Numerical difference is not zero (mixed-precision/kernel differences plausible, not isolated). Custom native autodiff loop, not stock MLX trainer integration. Explicit permutation loss is symmetric KL between A/B distributions mapped to semantic choices; equal weighting across paired examples. Both arms frozen before Wave4 labels opened; same previously used development cases and no selection. Eight people/two questions, not external holdout, no full Manager training, no pretraining contamination proof, no optimizer replay. No causal intervention or deployment.

## Sources
- https://huggingface.co/blog/gradient_accumulation (2024-10-16)
- https://proceedings.neurips.cc/paper/2021/hash/5a66b9200f29ac3fa0ae244cc2a51b39-Abstract.html (R-Drop consistency analogy, not a reproduction)
- https://proceedings.iclr.cc/paper_files/paper/2024/hash/54dd9e0cff6d9214e20d97eb2a3bae49-Abstract-Conference.html (selection bias)
- https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500 (Toubia et al., CC BY 4.0)
- https://huggingface.co/mlx-community/gemma-2-2b-it (Gemma terms)

## Quiz
1. With 1 and 3 active targets, should both microbatches have equal weight for a token-average loss? No, weights 1/4 and 3/4.
2. Does semantic permutation invariance ensure correct probabilities? No.
3. Can reused test data certify model promotion? No, it is development.

## SU02/03 parallel measurement literature
The 2025 WARN-D measurement tutorial (https://pubmed.ncbi.nlm.nih.gov/41196735/, doi:10.1037/pas0001410) distinguishes between-person, within-person and person-specific reliability in intensive longitudinal data. Huang and Weng (2012), https://pubmed.ncbi.nlm.nih.gov/26814605/, derive distinct reliability estimates for aggregate and within-person-centered EMA scores. The author NAS page https://non-attachment.com/nonattachment-scale.html states that candidate momentary diary items are unvalidated and research/clinical use is free; Japanese commercial rights remain unknown. Proposed gate for voluntary nonattachment EMA: evaluate within/between-person factor structure and reliability separately, time/context measurement invariance, missingness and responsiveness, then independently evaluate causal benefit and autonomy. No scale items copied, no data collection, no validation or suffering-cessation claim.
