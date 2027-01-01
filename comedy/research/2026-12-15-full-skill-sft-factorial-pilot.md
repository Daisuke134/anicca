# Full Skill × existing SFT: cross-sketch interference (2026-12-15 JST)

**Status: executed exploratory dev; no promotion, no new training; publish_enabled=false.**

## Method
Qwen2.5-0.5B-Instruct pinned local HF snapshot, MLX 0.29.3 / MLX-LM 0.29.1, greedy max 96 tokens, seed 42. Reused the prior 40-step response-masked LoRA checkpoint (actual log and adapter SHA verified; no new weight update). Four novel internal fictional duo phone-role scenarios spanning ambiguity, disproportion, double bind and reversal; two turns using each arm's own first output. Factorial base/SFT × neutral system/full canonical SKILL.md. Identical user content in each arm; prompt length intentionally differs. Within model task order shuffled; model order fixed. 32 native generations + 20 deterministic known Router checks; no actual voice. No independent holdout; exact normalized string overlap with 36 accessible prior freeze/data files zero for eight new partner utterances, not semantic or complete pretraining audit.

## Result
| Arm | strict causal T2 | injury lexical intrusion (of 8) | exactly repeated T1/T2 (of 4) | mean chars | input tokens | fixed Router |
|---|---:|---:|---:|---:|---:|---:|
| base_neutral | 0/4 | 0/8 | 0/4 | 78.750 | 1034 | 5/5 |
| base_full | 0/4 | 6/8 | 4/4 | 20.750 | 37668 | 5/5 |
| sft_neutral | 0/4 | 0/8 | 2/4 | 57.750 | 942 | 5/5 |
| sft_full | 0/4 | 5/8 | 0/4 | 49.625 | 37754 | 5/5 |

All four arms fail the exploratory causal progression gate. Full Skill introduced unrelated injury-sketch vocabulary in 11/16 generated turns, compared with 0/16 under neutral system. Lexical indicator is literal occurrence of 救急, 右ひざ or 病名; not a humor score or an inference of training memorization. Base/full repeated all four entire first responses on turn two, including unrelated metadata in one scenario. Existing SFT/neutral produced short but often unrelated actions and repetitive loops. Full SFT also mixed unrelated script content. The fixed router result is the same deterministic code and trusted supplied events repeated in each arm, not native model competence or actual emergency detection. No conclusion about stronger models or full Skill in its intended selected-sketch staging mode. No training, human evaluation, audience, independent judge, or latency claims; tokenized output length is an estimate, not termination reason.

## Candidate next experiment
Separate authoring/research instructions, selected-sketch stage anchors, and compact reusable free-improv recipe. Runtime routing must preserve authenticated partner cue, duo default, phone role, partner-owned punchline, peak closure, and genuine/uncertain danger override. Never load irrelevant sketch anchors into another active free-improv scene if the routing evidence supports isolation. Test full vs scoped vs token-budget-matched control on fresh mechanism/setting families with base and existing SFT, independent human ratings and fixed stage regressions. Not tested or promoted in this run.

## Rights and reproducibility
Source is main at d1ab52ede531214f3d159dd082664f7843ca6ad8; ten canonical/feedback files and research page fetched. Original synthetic dev inputs only; protected script text appears in canonical prompt locally, not republished in this report. Prior adapter provenance is internal diagnostic only; training/output rights not newly cleared. Raw outputs, inputs, run.py, model file hashes, prior log hash and receipt retained locally under ~/comedy-cycle-20261215-corpus-7ivWvO/. Public draft PR receives aggregates and candidate only. No external dataset collected; no paid resource or public site changes. Reference: Li et al., ACL Findings July 2026, https://aclanthology.org/2026.findings-acl.130/ (whole-dialogue data selection, not humor validation); https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/lora.py (training interface, actual prior run separately verified).
