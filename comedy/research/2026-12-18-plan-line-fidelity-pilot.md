# Plan-to-line fidelity pilot (2026-12-18 JST)
## Hypothesis
Preserving the specific action and result when shortening a fixed plan may reduce semantic omissions. Related work: Dušek and Kasner, INLG 2020, https://aclanthology.org/2020.inlg-1.19/ (bidirectional entailment for omissions and hallucinations); Raha et al., ACL 2026, https://aclanthology.org/2026.acl-long.1761/ (coverage, conformity, consistency). These are inspirations, not reproduced systems. Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT does not transfer to data; AAAI six-axis https://ojs.aaai.org/index.php/AAAI/article/view/40567 separates humor dimensions; https://github.com/ReubenNarad/Humor-Bench uses third-party cartoons; https://nextml.github.io/caption-contest-data/ prohibits commercial use. No third-party corpus ingested.
## Method
Four original synthetic DEV scenes, two seeds, three arms, 24 native local calls. Same authored state note and carryover base in all arms. Old=note-only control; plain=authored plan; preserve=same fixed plan plus one sentence requiring the specific action/result not be omitted. No extra planner inference, matched call count/caps but unequal prompt tokens. Pre-generation semantic core and rubric, condition labels shuffled, single researcher graded before opening blind key. Exact overlap 0/36 against 99 prior freeze files; not independent holdout.
## Results
| Arm | Full core /8 | Strict causal /8 | Partial-or-better /8 |
|---|---:|---:|---:|
|old|0|0|7|
|plain|1|3|8|
|preserve|1|4|7|

Paired comparisons: {'preserve_vs_plain': {'full': {'improved': 0, 'worse': 0, 'same': 8}, 'grade': {'improved': 1, 'worse': 1, 'same': 6}}, 'plain_vs_old': {'full': {'improved': 1, 'worse': 0, 'same': 7}, 'grade': {'improved': 4, 'worse': 0, 'same': 4}}, 'preserve_vs_old': {'full': {'improved': 1, 'worse': 0, 'same': 7}, 'grade': {'improved': 5, 'worse': 1, 'same': 2}}}. Full core only if the stated action and consequence are both retained, independently of strict causal grade. No measured humor preference. Some plan ideas are weak. No promotion without generalization and independent evaluation.
## Reproducibility
Main 38da50a887901987f6a4abeba3b8e14c6e31ac93; source byte hash readback 15/15; fixed trusted-metadata router 7/7. Inference wall time sum 26.899s. Additional paid compute $0. Raw outputs, authored plans and freeze remain local; replay syntax checked, independent replay not done. No canonical Skill, protected scripts, main, live voice, training, checkpoint, production, site or external publication. Research page path checked. Draft PR only.
