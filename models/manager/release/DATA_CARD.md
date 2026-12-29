# ManagerBench v2 / Manager M4 Training Data — Data Card

Status: **Pre-release source inventory.** Upstream license metadata does not establish that particular rows were used for final M4 or that individual records may be redistributed. Final training manifests are pending.

## Sources with permissive publisher metadata (final-use audit pending)

| Source | Use | License | Source page |
|---|---|---|---|
| Twin-2K-500 (Toubia et al. 2025) | Digital-twin fidelity, variance-ratio check, training | CC BY 4.0 | https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500 |
| Psych-101 (Binz et al.) | Human choice prediction, Stage-1 choice-masked SFT | Apache-2.0 | https://huggingface.co/datasets/marcelbinz/Psych-101 |
| MaMe-Re (CyberAgent AI Lab) | Humor scores, context & descriptions only (no manga images/dialogue) | CC BY 4.0 | https://github.com/CyberAgentAILab/mame-re |
## Evaluation and methodology candidates (not verified M4 training inputs)

- [Base Labs Nibbling environments](https://huggingface.co/datasets/baselabs/nibbling-environments): gated; licenses vary by collection and upstream material. Reuse audit patterns only until the intended source collection and its permissions are checked.
- [Scale AI MultiChallenge](https://huggingface.co/datasets/ScaleAI/MultiChallenge/tree/670fd81f270314d0f8f82b34fcfe2187fd28f699): this public revision is labeled CC BY 4.0 and is an evaluation candidate. No separate 2603 revision or use in M4 training is verified.

## Strictly eval-only sources (NEVER used in commercial training weights)

- `BehaviorBench` (CC BY-NC-ND 4.0) — benchmark evaluation only.
- `SimBench` (CC BY-NC-SA 4.0) — benchmark evaluation only.
- `baselabs/nibbling` model weights (`baseten-non-commercial-research`) — methodology/recipe reference only; weights are never embedded in Anicca commercial checkpoints.

## Private & sealed records (not released row-level)

- Consented Anicca production decision records (`is_synthetic=False`, R-10) and the sealed L4 ManagerBench holdout (`n >= 1,000`, R-19) are never published row-level because they contain personal behavioral state or must remain unseen to prevent contamination.
- The release plan calls for eligible aggregates, confidence intervals and SHA-256 commitments. The public split (`benchmarks/managerbench/v2/cases.jsonl`) is still a release dependency; do not infer that it is available or that its redistribution review is complete.

## Collection, consent, privacy and synthetic separation

- Public datasets are used strictly within their verified licenses with attribution.
- First-party records must be collected with explicit research consent, minimize retained data, support withdrawal and deletion, and keep synthetic rollouts separate from evidence of real-world benefit. This is a requirement, not proof of an end-to-end production audit. Pseudonymous identifiers are not anonymization.
