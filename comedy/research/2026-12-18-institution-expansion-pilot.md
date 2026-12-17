# Institutional world expansion / Generator-first DEV (2026-12-18 JST)
## Motivation
Following the previous selector studies, test a single short mechanism-oriented generation addition rather than another judge. Related methods: HumorGen EMNLP 2026 https://aclanthology.org/2026.emnlp-main.808/ (cognitive personas and data curation); GTVH-guided decomposition SemEval July 2026 https://aclanthology.org/2026.semeval-1.379/ (structured humor strategies). Neither reproduced here. AAAI-26 Oogiri six dimensions https://arxiv.org/abs/2511.09133 highlight human versus model humor evaluation; Humor-Bench https://github.com/ReubenNarad/Humor-Bench sources third-party captions; Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder explicitly excludes upstream data from code license. No third-party data collected or trained.
## Design
New fictional DEV settings (ferris wheel tenure, business card delegation, sock treaty, weather reservation). Frozen common stage constraints; no compact skill, previous compact skill, and compact skill plus institutional expansion. Same cached Qwen3-4B digest, decoding and two seeds for all arms, 24 native generations. Strict criterion frozen before generation: concrete response to cue + novel causally derived consequence without unmotivated contradiction; partial is only some criteria. Shuffled IDs hid arm and seed for researcher annotation; two index rationales corrected before key access, both annotation hashes saved. Not an independent judge, nor a human humor assessment.
| Arm | Strict | Partial only | Strict or partial |
|---|---:|---:|---:|
|none|0/8|5/8|5/8|
|old|0/8|5/8|5/8|
|candidate|1/8|2/8|3/8|

Candidate vs old ordinal paired: {'improved': 1, 'worse': 2, 'same': 5}. One strict success, lower loose pass count; no promotion. Fixed trusted-metadata router 7/7, 11 main files fetched and reverified, including teacher/Kaneko feedback and site path. Exact overlap 0/20 across 91 prior frozen files. No new training or paid compute. Raw outputs/labels local, aggregate and code draft only; no site/model publication, no protected script edits. Replay is actual executed generation code; local prerequisites required, syntax checked not independent rerun.
