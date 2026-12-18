# Equal-call-budget pairwise versus listwise comedy selector / DEV (2026-12-18 JST)
## Evidence and hypothesis
Wang et al. ACL 2024 https://aclanthology.org/2024.acl-long.511/ and Tang et al. Findings EMNLP October 2026 https://aclanthology.org/2026.findings-emnlp.1949/ document order bias even in pairwise judging; FairJudge ICML July 2026 https://proceedings.mlr.press/v306/yang26n.html studies training judges for calibration. This is an original diagnostic, not a replication or human calibration. Qwen3-4B-Instruct-2507 model card Apache-2.0 https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ; Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder says code license does not transfer to data. No external corpus fetched.
## Method
Two deliberately selected prior strict-positive DEV pools, two new original fictional settings with four real Qwen3 samples each. No independent holdout. Same frozen pools, judge, action-consequence rubric and 12 calls per arm per pool. Listwise balanced 12 even permutations, pairwise all six unordered pairs both directions. Forced choice, map slots to stable identity; select by vote count, tie-break earliest original candidate. Reverse consistency compares opposite order within each method, not the same cognitive task. Fresh labels single researcher diagnostic after generation and before seeing fresh selector results; reused labels fixed. No audience or independent humor labels.
| Split | Method | Valid | Reverse consistency | Strict selected | Loose selected | Tied top |
|---|---|---:|---:|---:|---:|---:|
|reused_dev|listwise|24/24|4/12|2/2|2/2|0/2|
|reused_dev|pairwise|24/24|6/12|1/2|1/2|1/2|
|fresh_dev|listwise|24/24|3/12|0/2|1/2|0/2|
|fresh_dev|pairwise|24/24|0/12|0/2|1/2|2/2|
|all|listwise|48/48|7/24|2/4|3/4|0/4|
|all|pairwise|48/48|6/24|1/4|2/4|3/4|

First strict 0/4; oracle strict 2/4. Pairwise stable fully decided triads 1, cycles 0; incomplete triads excluded, not proof of transitivity. New generations 8; judge calls 96; fixed trusted-metadata router 7/7. 11 main sources read and verified unchanged, including teacher/Kaneko and research site path. Exact overlap 0/10 against 90 prior freeze files. Same judge and generator; equal calls not equal tokens; no new learning or publication. No protected script edits. See summary for per-pool votes, costs and artifact hashes. Raw outputs kept locally, not published. Replay uses authorized repo, cached Ollama version, prior pools and router. Syntax checked, not independently rerun. Candidate only.
