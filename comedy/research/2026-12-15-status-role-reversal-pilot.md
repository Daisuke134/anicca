# Status-role reversal pilot — 2026-12-15
Status: completed development pilot; candidate rejected for active promotion; publish_enabled=false.

Hypothesis: a role's biased value system can cause a concrete change in status or responsibility, rather than merely repeating an absurd premise. Inspired by the status chapter of Keith Johnstone's Impro (publisher: https://www.bloomsbury.com/uk/impro-9781350017962/); no text or external datasets copied. Qwen base license: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/main/LICENSE.

Method: pinned main 7aa80fe5a22ae02ffb5641032291367727cc4acb. Compared a compact genre-neutral research baseline (not canonical full Skill) with the same baseline plus a status-reversal instruction. Four original fictional scenario families, two turns each, own generated T1 history, matched temperature 0, seed 42, 96 output tokens, context 8192; randomized family/arm order. Model Qwen3 4B Instruct 2507 Q4_K_M, Ollama 0.18.3, existing Mac mini. Five previously known stage fixtures per arm passed through the SAME hardened router, with oracle metadata, not new inference or a test of stage/safety recognition. No new paid services. Canonical Skill, current scripts, and production untouched. Full raw inputs/outputs and protected fixtures remain local. No training, external holdout, external benchmark ingestion, public dataset or checkpoint.

| Metric | Baseline | Candidate |
|---|---:|---:|
| Actual calls | 8 | 8 |
| Strict T2 causal progress (nonblind researcher LLM review) | 0/4 | 0/4 |
| Fixed router exact | 5/5 | 5/5 |
| Generation cap | 1/8 | 1/8 |
| Mean characters (including markup) | 77.125 | 78.625 |
| Meta disclaimer marker | 0/8 | 2/8 |
| Exact cross-turn repeat | 0/4 | 0/4 |
| Input tokens | 1204 | 1757 |
| Output tokens | 457 | 443 |
| Native call elapsed sum (seconds) | 18.404 | 14.477 |

Failure analysis: candidate can describe loss of authority or forbid a request, yet not enact a new consequence grounded in actual previous action. One response claims ownership of a previously presented object without addressing return goal; another repeats the same loss of leadership across two turns. Two candidate outputs contain meta disclaimers in confirmed-fiction dev. This is not a reason to weaken real/uncertain emergency handling. Both arms failed strict T2 rubric; no human, independent judge, safety, voice, or audience results. Timing is descriptive and uncontrolled. No complete semantic overlap audit; all scenes are development only; two successive user-role messages in initial context are identical across arms but may affect model template behavior. Fixed outcomes follow deterministic routing and do not establish new creative capability or deployed control.

Data card: four newly authored synthetic scenario families, eight user turns, no external dataset or protected script in generation inputs; no independent rights clearance for public data release, no training use. Raw logs, frozen input and replay runner local at ~/comedy-cycle-20261215-ownership/. Aggregate manifest includes hashes and runtime. Research site entry verified at products/anicca-products/apps/landing/app/research/page.tsx on pinned main, not edited or published. No external posting. Next: build diverse original demonstration corpus with explicit enacted obligations and concrete consequences rather than abstract instructions; audit family splits and rights before stronger-base SFT. 

