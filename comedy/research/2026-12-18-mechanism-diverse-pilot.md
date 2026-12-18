# Mechanism-diverse generation / equal sample budget DEV (2026-12-18 JST)
## Motivation
HumorGen EMNLP 2026 https://aclanthology.org/2026.emnlp-main.808/ explores diverse cognitive personas; HOMER ICLR 2026 https://proceedings.iclr.cc/paper_files/paper/2026/hash/cb7baa005c239c1c7c4098c2a9e00450-Abstract-Conference.html uses script opposition and imagination trees. This is an adapted pilot, not a reproduction. Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT excludes upstream data; AAAI-26 six-axis analysis https://doi.org/10.1609/aaai.v40i39.40567 separates humor dimensions; Humor-Bench https://github.com/ReubenNarad/Humor-Bench contains third-party captions, including upstream https://nextml.github.io/caption-contest-data/ which forbids commercial use. No external dataset acquisition or training.
## Design
Three new fictional DEV settings (elevator borders, dish warranty, laundry election). Four identical-seed ordinary samples vs four mechanism-conditioned samples (objective conflict, role obligation, institutional procedure, physical/institution mapping). Same model and decoding, no selector. Primary strict candidate availability at scene level; secondary output-level strict and partial. Strict = concrete response + new causal consequence + no unmotivated contradiction. Single researcher judged shuffled IDs before reading condition key. Not independent or human funniness evaluation.
| Arm | Strict outputs | Partial only | Strict available scenes |
|---|---:|---:|---:|
|old|1/12|4/12|1/3|
|diverse|0/12|7/12|0/3|

Paired ordinal {'improved': 4, 'worse': 2, 'same': 6}. Candidate availability did not improve; no promotion. Native 24 calls; no new training or additional paid compute. Fixed router 7/7; main source 11/11 matched. Exact input overlap 0/15 across 92 previous freezes. Mechanism and seed are confounded; no individual mechanism claim. Raw output local; draft aggregate and code only; no site publication, script modification or model weights. Replay syntax checked and dependent on prior local assets; independent replay not completed.
