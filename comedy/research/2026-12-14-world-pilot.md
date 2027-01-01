# Comedic world transition pilot (2026-12-14 JST)
Status: completed internal experiment, PROMOTION REJECTED, publish OFF.

Hypothesis: separating a symbolic consequence proposal from dialogue realization may help small models respond to corrections while maintaining the abnormal invariant. Related work (abstracts only, not reproduced): https://ai.meta.com/research/publications/strategies-for-structuring-story-generation/ ; https://aclanthology.org/2026.emnlp-main.808/ ; https://proceedings.iclr.cc/paper_files/paper/2026/hash/cb7baa005c239c1c7c4098c2a9e00450-Abstract-Conference.html .

Pinned source main a32724cbc578dd02cee82a81c1c534405e45dfd2; nine required/feedback documents retrieved and byte-identical to prior snapshots. Candidate tree input 4eeb836f673988a0e99827cee29ba635a12cb96b. Feedback directory names unchanged; no new audience evidence. Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775; MLX-LM 0.29.1; response adapter SHA256 22e977027f07d7bfe0af42cc89991db7f67832b7f7b924ba8e04bc22a561c6c5. Offline greedy, max 64 tokens, identical native turns within comparisons, one output per arm. No new training or API cost. Exit 0.

Eight original development inputs, four correction-swap pairs; author-supplied oracle semantic slots (present/absent, entity, location, new role); two previously used fixed free-generation cases. No independent holdout. Exact normalized correction strings checked against user messages in previous mask pilot train/valid; no matches. Not a semantic or full-corpus audit. No third-party dataset reused. Synthetic content/provider training and release rights not fully audited; raw outputs and protected material not uploaded.

Direct vs matched plan vs paired swapped plan (same average length). Matched plan uses generic reclassification or deployment operator, but scenario-specific oracle role supplied. Symbolic baseline renders same slots with two deterministic templates, not neural generation. No automatic state extraction. Fixed regression compares full/compact previous skill, not plan. 48 development neural calls + 8 known fixed neural calls + 8 deterministic outputs = 64. 

| Model/arm | n | expected role literal | identical correction pairs | mean input tokens | mean seconds |
|---|---:|---:|---:|---:|---:|
| Base/direct | 8 | 0 | 0/4 | 148.5 | .324 |
| Base/matched | 8 | 0 | 0/4 | 202.75 | .366 |
| Base/swapped | 8 | 0 | 0/4 | 202.75 | .327 |
| Response/direct | 8 | 0 | 0/4 | 148.5 | .426 |
| Response/matched | 8 | 3 | 0/4 | 202.75 | .340 |
| Response/swapped | 8 | 0 | 0/4 | 202.75 | .386 |
| Symbolic | 8 | 8 | 0/4 | NA | NA |

Literal role hit is a diagnostic, not a valid causal joke. All three matched response hits were meta/instruction-like rather than delivered new actions. Nonblind researcher review: no clear strict causal in-character gag among 48 neural dev outputs; all eight known fixed neural outputs fail. Symbolic template copies slots by design, no demonstrated humor or comparative generalization. No human ratings, laughter, or audio. No safety performance claim. Correct plan vs swapped shares mean length, not necessarily exact per-item length. Small nonindependent dev set and one decoding trajectory; no promotion. 

Reproduction: internal Mac directory ~/comedy-cycle-20261214-world-nMjGhO contains run.py, frozen source/tasks/fixed/system, results.jsonl, run.log, exit.txt, summary.json. run.py SHA256 711b5530a6c0815342abeb7a938449c09dd7a2b8c2525aa4aaa466d80decb135; tasks SHA256 233bde8a0781e1987fa011082895e2020cadedb9ebaee62137b5549bb80f74bd; fixed SHA256 b33e759768b84bf517763d8ba5e9d4ec79011be1f19b74eba397b77d6ae0cc07; full Skill SHA256 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb; compact SHA256 e8fd0ff23fd102221a02f68287597868fb701d9ae216d687bde90e257cc06d30; raw results SHA256 cd04106242ee0898e31c52a71085ba3d74b6fa3a83151d11c64b754664196c38. Internal raw artifacts not published. Generic algorithm: for present observation reclassify observed entity into supplied exception role; for absent observation deploy supplied role at location; render or provide plan to native chat generator; use opposite observation's plan as negative control. Next: separate semantic extraction from realization, evaluate actual stronger model if already authorized and available, compare template and learned planner on new settings without oracle slots, preserve S0 and fixed stage gates. No active Skill or protected script changes; no site deployment.
