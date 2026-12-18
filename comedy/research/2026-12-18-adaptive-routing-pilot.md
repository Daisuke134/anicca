# Adaptive mechanism routing / matched-seed DEV (2026-12-18 JST)
## Motivation
HOMER ICLR 2026 https://arxiv.org/abs/2602.06423 separates conflicting scripts, imagination and realization. HumorGen EMNLP 2026 https://aclanthology.org/2026.emnlp-main.808/ uses multiple cognitive personas. This is an adapted pilot, not a reproduction. Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT excludes upstream data; AAAI-26 six-axis analysis https://doi.org/10.1609/aaai.v40i39.40567 separates humor dimensions; Humor-Bench https://github.com/ReubenNarad/Humor-Bench contains third-party captions, including upstream https://nextml.github.io/caption-contest-data/ which forbids commercial use. No external dataset acquisition or training.
## Design
Four new fictional DEV settings (museum queue credit, umbrella witness, stamp merger, thermometer tenure). Common instructions only, old compact, pre-assigned compatible mechanism, rotated mechanism. Two seeds (42,43) per arm per scene; same model and decoding, no selector. Routing manually fixed before generation, not an autonomous router. Rotated mechanism not necessarily incompatible. Primary strict = concrete reaction + new causal consequence + no unmotivated contradiction; secondary partial and scene availability. Single researcher judged shuffled IDs before reading condition key. Not independent or human funniness evaluation.
| Arm | Strict | Partial only | Strict available scenes |
|---|---:|---:|---:|
|none|0/8|4/8|0/4|
|old|3/8|4/8|2/4|
|routed|0/8|7/8|0/4|
|rotated|1/8|6/8|1/4|

Paired ordinal {'routed_vs_old': {'improved': 1, 'worse': 4, 'same': 3}, 'routed_vs_rotated': {'improved': 1, 'worse': 2, 'same': 5}, 'old_vs_none': {'improved': 5, 'worse': 1, 'same': 2}}. No promotion. Native 32 calls; no new training or additional paid compute. Fixed router 7/7; main source 14/14 matched plus September script pin/readback. Exact input overlap 0/20 across 93 previous freezes. One explicitly harmful suggestion in old compact arm rejected; not evidence of real emergency handling or general safety. Raw output local; draft aggregate and code only; no site publication, script modification or model weights. Replay syntax checked and dependent on prior local assets; independent replay not completed. Frozen dev JSON saves exact prompts for replay; do not use as train or holdout.
