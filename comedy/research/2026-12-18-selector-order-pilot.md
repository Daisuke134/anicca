# Order-swap selector audit / DEV (2026-12-18 JST)
## Evidence and hypothesis
Position bias is documented in Shi et al. IJCNLP-AACL 2025 https://aclanthology.org/2025.ijcnlp-long.18/ and rubric permutation in Xu et al. Findings EMNLP 2026 https://aclanthology.org/2026.findings-emnlp.1444/. Human humor preference heterogeneity: Murakami et al. EMNLP Oct 2026 https://aclanthology.org/2026.emnlp-main.66/. These motivate a diagnostic, not a replication or human calibration. Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder says code MIT does not transfer to data; no external data fetched.
## Method
Reused eight frozen previous DEV candidate pools; added four original fictional scenes with 16 actual Qwen3-4B samples (four fixed seeds). Both old listwise judge and candidate action-then-consequence rubric score identical pools in matched forward/reverse order, two calls per arm. Fixed same judge/options; map output numbers back to candidate identity. Agreement gate selects agreed candidate, otherwise first sampled candidate. Split reused vs fresh, report position consistency separately from strict nonblind researcher semantic diagnostic and borderline sensitivity. No audience or independent humor labels. 
| split | selector | valid calls | agreement | first strict | forward strict | reverse strict | gated strict | oracle strict | gated incl borderline |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|reused_dev|old|16/16|1/8|0/8|1/8|1/8|0/8|2/8|1/8|
|reused_dev|candidate|16/16|2/8|0/8|1/8|1/8|1/8|2/8|3/8|
|fresh_dev|old|8/8|0/4|0/4|0/4|0/4|0/4|0/4|2/4|
|fresh_dev|candidate|8/8|1/4|0/4|0/4|0/4|0/4|0/4|2/4|

New generations 16, actual judge calls 48, elapsed sum generator 23.34s, selector 28.44s; fixed trusted-metadata router 7/7. 11 main sources read and verified unchanged, including current teacher/Kaneko feedback and research page. Exact overlap 0/20 new strings against 89 accessible prior freeze files. No independent holdout, new training or publishing. No protected script edits. 
Fresh pool has no clear strict pass according to the single researcher's diagnostic; do not interpret position agreement as correctness. Reused labels unchanged. Human humor validation remains necessary. Candidate recipe only; no promotion. Raw outputs locally retained. Replay requires authorized repository, cached Ollama versions, prior local pools and router; syntax checked, not independently rerun.
