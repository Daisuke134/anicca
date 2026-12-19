# ManagerBench v2 / Manager M4 Training Data — Data Card

Status: **Verified license & provenance inventory for the R-20 open release** (source licenses verified on publisher pages on 2026-12-12 and 2026-12-17).

## Permissive trainable sources (Commercial & MIT-weight compatible)

| Source | Use | License | Source page |
|---|---|---|---|
| Twin-2K-500 (Toubia et al. 2025) | Digital-twin fidelity, variance-ratio check, training | CC BY 4.0 | https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500 |
| Psych-101 (Binz et al.) | Human choice prediction, Stage-1 choice-masked SFT | Apache-2.0 | https://huggingface.co/datasets/marcelbinz/Psych-101 |
| MaMe-Re (CyberAgent AI Lab) | Humor scores, context & descriptions only (no manga images/dialogue) | CC BY 4.0 | https://github.com/CyberAgentAILab/mame-re |
| Base Labs `nibbling-environments` | Open RL task environments & grader-audit patterns | Apache-2.0 | https://huggingface.co/datasets/baselabs/nibbling-environments |
| MultiChallenge (`multichallenge-2603`) | Multi-turn instruction & context retention | CC BY 4.0 | https://huggingface.co/datasets/scale-ai/multichallenge |

## Strictly eval-only sources (NEVER used in commercial training weights)

- `BehaviorBench` (CC BY-NC-ND 4.0) — benchmark evaluation only.
- `SimBench` (CC BY-NC-SA 4.0) — benchmark evaluation only.
- `baselabs/nibbling` model weights (`baseten-non-commercial-research`) — methodology/recipe reference only; weights are never embedded in Anicca commercial checkpoints.

## Private & sealed records (not released row-level)

- Consented Anicca production decision records (`is_synthetic=False`, R-10) and the sealed L4 ManagerBench holdout (`n >= 1,000`, R-19) are never published row-level because they contain personal behavioral state or must remain unseen to prevent contamination.
- Only aggregate metrics, Wilson 95% confidence intervals, SHA-256 hash commitments (`sealed_bench.py`), and the MIT-licensed public split (`benchmarks/managerbench/v2/cases.jsonl`) are published.

## Collection, consent, privacy and synthetic separation

- Public datasets are used strictly within their verified licenses with attribution.
- First-party production records are collected only under explicit research consent, keyed by SHA-256 pseudonymous hashes (zero raw PII in decision journals and SQLite graphs), honor immediate consent withdrawal/deletion, and are strictly separated from synthetic rollouts (`is_synthetic=False` required for all R-10/R-11/R-16/R-19 promotion gates).
