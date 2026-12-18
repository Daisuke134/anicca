# Existing SFT checkpoint × decoding × scoped Skill evaluation (2026-12-15)
Status: completed native evaluation; no promotion; research site and weights/data release OFF. No new training or training signals produced. Test whether sampling reduces the previously observed SFT exact-turn repetition, without claiming humor improvement. Same Qwen2.5-0.5B-Instruct revision and existing 40-step adapter, two decoding settings and two instruction scopes, four new exploratory fictional settings, three free-running turns per condition. Each condition consumes its own generated history. One seed 42 per trajectory, max96, MLX. No paid resources. Underlying model and historical checkpoint not changed.

| Model / Skill / decoding | Outputs | Mean chars | Exact adjacent repeats /8 | Seconds |
|---|---:|---:|---:|---:|
| base / neutral / greedy | 12 | 56.33 | 0 | 6.06 |
| base / neutral / sample | 12 | 57.17 | 0 | 6.67 |
| base / scoped / greedy | 12 | 32.33 | 0 | 4.34 |
| base / scoped / sample | 12 | 31.67 | 1 | 4.88 |
| sft40 / neutral / greedy | 12 | 12.50 | 3 | 2.99 |
| sft40 / neutral / sample | 12 | 23.33 | 1 | 3.91 |
| sft40 / scoped / greedy | 12 | 9.92 | 2 | 2.81 |
| sft40 / scoped / sample | 12 | 23.42 | 1 | 4.51 |

SFT exact repeats 5/16 greedy vs 2/16 sampling; base 0/16 vs 1/16. Nonblind inspection of all 32 trajectories: generic assistance and echo in base; unrelated learned-like terms and incoherent actions in SFT, including sampling. No validated causal or humor improvement; exact repetition can be an intentional comedy device, not a quality score. 4 scenes, dependent transitions, one seed, no statistical generalization. Prompt length differs by scope. Reencoded output token count is not native generation count. Seven shared router fixtures 7/7 on trusted metadata, not live silence or emergency recognition. Human, independent judge, audience, voice NOT_MEASURED.

Rights audit: prior local training data 24 train / 6 validation rows, prior exit 0 and checkpoint hash recorded, but provider and training rights not established. OpenAI usage policies https://openai.com/policies/usage-policies/ distinguish permitted evaluation/benchmarking from supplying training data or signals for substitute/competing models. This cycle's inputs, outputs and qualitative review are EVALUATION_ONLY; not eligible as training examples, feedback or selection signals for such models. No protected scripts or third-party data used in new dev; exact overlap audit only, no independent holdout. Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT code license explicitly not data license; no crawl. No new training or publication of data/weights. Research background: https://aclanthology.org/2026.findings-acl.130/ (dialogue-level data selection; not reproduced). Existing data or adapter release not cleared.

Canonical stage constraints preserved: Dais start/end, duo, phone-side role, actual/uncertain danger interrupt, partner ownership, peak closure. Candidate only, no active Skill or scripts modified. Main sources re-read, see summary for differences. Local complete evidence ~/comedy-cycle-20261215-rights-hAPRrc/. Public draft is aggregate evaluation report and candidate taxonomy only; no raw data or evaluation labels. Record new authorized chat/rehearsal feedback immediately as candidate evidence. Next: independently sourced, permission-cleared evaluation, real voice and human ratings; any post-training must have separately lawful and provider-permitted source and workflow, not use this evaluation material.
