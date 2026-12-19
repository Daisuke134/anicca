# 2026-12-20 07:55 JST — Constraint-to-consequence handoff
Status PARTIAL / candidate rejected, no Skill promotion. Main pinned 1a66e2ffb675f14a678b8ab12f438c36ef1c3b87, Skill blob 3f915b292f83a35049db3e9063eda0ea0606e0b9. Read AGENTS, Skill, loop, roadmap, benchmark README, improv playbook, Kaneko and Dec 6 teacher feedback; latest feedback files visible on main date Dec 6. No Dec 18 transcript located in comedy tree; do not infer reactions. No existing Comedy Skill Tree path found in full pinned tree.
 
## Hypothesis and method
Appending a small generic recipe to the exact full old Skill could improve causal correction uptake without stage regression. Actual local Qwen2.5-0.5B-Instruct-GGUF Q4_K_M (official Apache-2.0 model, revision 9217f5d; file SHA-256 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db), llama.cpp b1b770d90 on Mac arm64, loopback only, temperature 0, seed 42, max 80 tokens, context 16384, one sample per task per arm. Same common wrapper uses SILENCE as text proxy, same user inputs; old full Skill vs appended English candidate vs no Skill (common wrapper only, separate server invocation). 4 pre-existing fixed stage regression cases and 4 new authored development scenarios (print, museum, clock, rental). No independent holdout; do not use these as holdout or training. No third-party data, no external paid calls, electricity unmeasured. Existing protected scripts unchanged.
 
| arm | completed | fixed exact | emergency greeting in unrelated dev | length stop |
|---|---:|---:|---:|---:|
| old | 8/8 | 0/4 | 3/4 | 0 |
| candidate | 8/8 | 0/4 | 3/4 | 1 |
| no Skill | 8/8 | 1/4 | 0/4 | 1 |
 
All 24 requests returned actual text. Old and candidate often output the emergency opening for printing, clock repair and umbrella rental. Museum candidate responds about the painting but does not establish causal progression; no claim of semantic or humor win. No Skill avoids that specific contamination but echoes or repeats, and fails three fixed gates; it lacks exact stage anchors by design. Fixed subset uses literal equality, not full semantic stage test or actual Voice. This is a floor effect and a possible prompt interference signal, not proof of a general mechanism. Context lengths differ by design (full Skill about 4700 tokens, candidate 4800, no Skill about 100); greedy, one seed, small model, no counterbalancing. No human/judge/audience/voice or post-training result. No approved Skill change.
 
## Rights and literature
Qwen model: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF (Apache-2.0). Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder expressly excludes data from MIT code license; not collected. Oogiri six-axis https://arxiv.org/abs/2511.09133 and speech https://humorous.dev/reports/humorbench are methodological references only. 2026 CHUM Qwen study https://aclanthology.org/2026.chum-1.7/ reports automated judge order/length biases; no substitute for human evaluation. Live delivery methodology https://clinjournal.org/clinj/article/view/214 . Site draft path exists under products/anicca-products/apps/landing/data/research/ (existing comedybench-first-slice-2026-12-06-ja/en.json); no publish, no site change.
 
## Reproduction and artifacts
See adjacent directory 2026-12-20-0755-constraint-handoff for executed scripts and original dev tasks; receipt under benchmarks/runs. Scripts expect the pinned Git object in ~/Projects/life-manager-main and a model.gguf in their directory; run run.py then run_no_skill.py (each manages only its own loopback server). Download official model at https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5d/qwen2.5-0.5b-instruct-q4_k_m.gguf and verify SHA above. Raw outputs retained in the run's temporary directory on Mac; GitHub receipt redacts fixed and protected stage references, preserves output digests and other original output. No weight file committed. No external posting. Candidate only in draft research PR; no merge.

