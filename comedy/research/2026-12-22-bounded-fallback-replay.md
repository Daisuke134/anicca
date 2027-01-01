# Bounded fallback replay: role-first versus unified-first
2026-12-22 JST | PARTIAL / NO PROMOTION

Hypothesis: after trusted authorization of a fictional creative turn, role-first + at most one recovery may reduce waiting versus unified-first + recovery. Reuse existing native development outputs instead of another self-authored corpus. 144 rows / 36 exact id+split+input SHA groups; four general groups excluded; 24 comedy ON, 8 fresh OFF paired to ON subset. Trigger empty normalized text or repeated では prefix only, never use reference NLL for selecting. Historical per-decode seconds summed, nearest-rank p95, no actual sequential inference. 1s illustrative, no SLA.

| Policy | retries | flags remaining | mean seconds | p95 seconds | unflagged within 1s | selected reference NLL |
|---|---:|---:|---:|---:|---:|---:|
| base | 0 | 0 | 0.323 | 0.494 | 24/24 | 3.145 |
| balanced | 0 | 10 | 0.390 | 0.878 | 14/24 | 2.734 |
| role | 0 | 1 | 0.354 | 0.674 | 23/24 | 2.613 |
| balanced_then_base | 10 | 0 | 0.516 | 1.159 | 21/24 | 2.932 |
| balanced_then_role | 10 | 1 | 0.524 | 1.181 | 20/24 | 2.699 |
| role_then_base | 1 | 0 | 0.368 | 0.674 | 24/24 | 2.627 |

Role+Base vs unified+Base: 1 vs 10 retries, .368 vs .516 summed mean (~28.7% lower), .674 vs 1.159 p95, 24/24 vs 21/24 within illustrative 1s unflagged. Base alone .323s and unflagged 24/24, so the role route is not proven superior. FRESH-B01 fails both role and unified (ON/OFF same family); Base's fluent noncomic explanation in earlier evidence is not meaningful recovery. Fresh ON/OFF role+Base 8/8 each vs unified+Base 7/8 each. No independent labels, no new native inference or training. Costs and switch, load, detection, network, TTS, interruption not measured. No promotion.

Candidate skill S0/S1/S3/S4: trusted phase/explicit role; generate one beat; recover only real contextual failure, at most once with same role/context while authorized and budget remains; never retry after stop or genuine danger, yield to partner. Preserve purposeful repetitions, exact anchors and raw outputs; generic fluent fallback is not necessarily good. Next native matched-budget sequential trial, unseen scenario families, independent role/funniness ratings, real p50/p95, cancel/stop/safety/voice and fixed stage. No active Skill or protected script change. Capture authorized rehearsal/chat learning immediately as candidate. Publish OFF. Model/data cards and external rights not newly approved.

External motivation: https://arxiv.org/abs/1904.09751 (2019-04-22); https://arxiv.org/abs/2612.21459 (2026-12-14); https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT does not transfer to data). No external dataset ingested.

Reproduce from comedy/research: node 2026-12-22-bounded-fallback-replay/audit.cjs path/to/pinned/public-outputs.jsonl. See receipt for exact ref. V8 analyze executed, standalone CLI not run. Research site source inspected; no publication.
