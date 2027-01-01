# Local teacher trajectory eligibility pilot (2026-12-15 JST)

Status: completed native inference / negative quality gate / training NOT_RUN / publish OFF.

Hypothesis: a larger local instruction model provides acceptable two-turn causal comedy demonstrations for a small student. Compare Qwen3-4B-Instruct-2507 with Qwen2.5-0.5B-Instruct using the same short research prompt from the previous trajectory pilot, not the full active Skill. Each second turn consumes that model's actual first answer; no cross-model answer sharing. The models differ in generation, scale and tokenizer, so not an isolated scaling experiment.

References: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ; https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct ; https://aclanthology.org/2023.findings-acl.507/ (related distillation research, not reproduced). Both upstream cards and local Ollama license headers indicate Apache-2.0. Original synthetic scenarios only; no external dataset, protected scripts or recordings used in generation. Output rights and training eligibility not fully cleared; keep all raw data local, internal candidate only. No scraping, publishing, paid API, new compute purchases or production changes.

Frozen before inference: six distinct authored families, four train-candidate and two exploratory dev, known fixed regression fixtures separate. No independent holdout and no exhaustive semantic contamination audit. Some scenario IDs are legacy arbitrary labels not matching actual topic; splits and prompts themselves are correct. Seed 42, temperature 0, 96 max generated tokens, context 8192, randomized family/model job order. Ollama local GGUF Q4_K_M both models. Full digest, prompt SHA, canonical source hashes and artifact SHA in companion summary. Run on Mac mini, 15 GiB free at start.

| Metric | 4B teacher | 0.5B student |
|---|---:|---:|
| Native calls | 12 | 12 |
| Strict T2 train-candidate | 0/4 | 0/4 |
| Strict T2 dev | 0/2 | 0/2 |
| Length-cap events | 1/12 | 5/12 |
| Mean output chars | 63.333 | 126.833 |
| Input tokens | 1724 | 1928 |
| Output tokens | 530 | 926 |
| Total call seconds | 22.914 | 8.124 |
| Known fixed Router cases | 5/5 | 5/5 |

Structural scoring is nonblind researcher LLM review, not independent judge or funniness. Teacher fails causal progression even when shorter; student frequently returns generic assistant disclaimers. One teacher response terminates a fictional loan but does not generate a new comic consequence. No whole trajectory meets strict gate. Eight raw teacher candidate turns written to quarantine; zero approved; no dev row in candidate file. No weight update, no checkpoint. Fixed regression uses the same prior deterministic Router with oracle metadata, not native model stage adherence. No human, voice, safety-in-real-environment or audience measurements. Latency not controlled for cache/load.

Canonical source re-read includes AGENTS, active Skill, loop, roadmap, bench README, improv playbook, Kaneko, Dec 6 teacher and postshow, Nov 22 and Nov 15 failures. Dec 6 feedback motivates stable instability, causal escalation, two-person default, partner punchline and peak closure, not arbitrary surprises. No raw private transcript included. Research site source path found at products/anicca-products/apps/landing/app/research/page.tsx; no site mutation.

Local artifacts: run.py, freeze.json, outputs.jsonl, teacher-candidates.jsonl, review.json, run.log, run.exit, router_hardened.py, summary.json and github-receipt.json. Public draft branch contains only aggregate results, candidate recipe and report; raw data and replay code (which references fixed protected fixtures) remain local. Next: generate better original concrete demonstrations with a stronger accessible teacher or targeted revision, quality and rights gates before any SFT. Keep dev separate, do not use known fixed fixtures as independent evaluation.
