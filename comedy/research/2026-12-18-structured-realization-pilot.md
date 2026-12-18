# Consequence-first structured realization pilot (2026-12-18 JST)
## Hypothesis
Separating text planning from surface realization is grounded in Moryossef et al. NAACL 2019 https://aclanthology.org/N19-1236/ and Puduppully et al. TACL 2021 https://aclanthology.org/2021.tacl-1.31/. Here we test whether presenting the identical consequence first in an explicit field improves fidelity, not a reproduction of either paper.
## Method
Four original synthetic DEV scenes, two seeds, three arms, 24 native calls. All have identical authored plan semantics and note; plain prose, prose with preservation instruction, consequence-first structured fields with same instruction. No extra planner calls. Before generation froze inputs and rubric; arm-masked shuffled outputs scored by single researcher before unmasking. Exact overlaps 0/36 against 100 prior freeze files, not semantic disjointness or independent holdout.
## Results
| Arm | Full core /8 | Strict causal /8 | Partial-or-better /8 |
|---|---:|---:|---:|
|plain|0|8|8|
|preserve|0|7|7|
|structured|0|5|7|

Paired comparisons: {'structured_vs_preserve': {'full': {'improved': 0, 'worse': 0, 'same': 8}, 'grade': {'improved': 0, 'worse': 2, 'same': 6}}, 'structured_vs_plain': {'full': {'improved': 0, 'worse': 0, 'same': 8}, 'grade': {'improved': 0, 'worse': 3, 'same': 5}}, 'preserve_vs_plain': {'full': {'improved': 0, 'worse': 0, 'same': 8}, 'grade': {'improved': 0, 'worse': 1, 'same': 7}}}. Strict causal grade includes a concrete new in-world action even if its downstream effect is omitted. Full requires explicit intended target/action/consequence without contradictions. No human funniness or audience measurement; plan quality not established. No promotion without independent replication.
## Reproducibility and rights
Main 38da50a887901987f6a4abeba3b8e14c6e31ac93; source byte hash readback 15/15; fixed trusted metadata router 7/7. Wall-time sum 29.278s. Additional paid compute $0. Freeze and raw outputs local only; replay syntax checked, independent replay not done. Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT does not transfer to source data; https://arxiv.org/abs/2511.09133 distinguishes six humor axes; https://github.com/ReubenNarad/Humor-Bench uses third-party materials; https://nextml.github.io/caption-contest-data/ prohibits commercial use. No third-party data ingested. No protected script, canonical Skill, main, model training, live voice, site or external publication. Draft PR only.
