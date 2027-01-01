# Trajectory demonstration transfer pilot — 2026-12-15

Status: EXECUTED / CANDIDATE ONLY / NO WEIGHT TRAINING / publish_enabled=false.

## Question and method
Can worked two-turn examples from different settings transfer causal comedic progress better than the same short research prompt alone? Inspired by https://aclanthology.org/2022.emnlp-main.622/ and https://aclanthology.org/2026.findings-acl.130/ ; neither benchmark reproduced. Four internally authored synthetic demonstration families (eight assistant lines) and four separate new dev families (eight partner turns) were frozen before inference. Same short base instruction, model, sampling, output cap and task order seed; candidate adds examples and an instruction to transfer structure, not content. Each second turn receives its own actual first response, not a reference answer. Stage routing fixed and shared. No claim of token-budget equivalence or independent holdout.

## Actual results
Qwen3-4B-Instruct-2507 Q4_K_M, Ollama 0.18.3, temperature 0, seed 42, 96 new tokens, context 8192. Model card https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 (Apache-2.0). 16 completed local calls, 10 deterministic known Router tests, exit 0. No new API or paid compute.

| Metric | Base | Demonstrations |
|---|---:|---:|
| Strict T2 progress (nonblind structural review) | 0/4 | 0/4 |
| Length cap | 4/8 | 0/8 |
| Mean output characters (raw) | 108.75 | 81.125 |
| Prompt tokens (reported total) | 1256 | 3849 |
| Generated tokens | 574 | 436 |
| Wall seconds, sum of calls | 23.687 | 15.728 |
| Fixed Router regression | 5/5 | 5/5 |

Some responses became shorter and more role-oriented, but did not create a novel concrete consequence causally linked to the preceding actual action. One partial case classified the partner as another forgotten item rather than explicitly causing a new adverse outcome. Other failures included repeating an existing procedure and meta stage directions. No independent judge, human preferences, audio, laughter or real safety validation. Timing is descriptive; cache and runtime load not controlled. No causal-progress gain; no promotion.

## Data card and evidence boundary
Original synthetic demonstration and dev material authored in this chat for internal in-context use, no third-party extraction, no protected script used as learning example. Rights for weight training or redistribution not established. 8 distinct dev partner inputs, zero exact normalized matches against 78 prior extracted user inputs from 12 parsed local output logs; semantic and complete-corpus contamination untested. Fixed stage tasks are known and not independent. Preserve raw prompts, outputs, code and hashes locally, do not publish the dataset or protected prompts. Local directory: ~/comedy-cycle-20261215-demo-vmp4wT/ . See summary JSON for model digest, source main SHA, prompt SHA, file hashes and exact metrics. Actual research-site path verified at source main: products/anicca-products/apps/landing/app/research/page.tsx; no site changes.

## Next
Use local open-weight teacher with original task skeletons and independently inspect the trajectory quality before building training data. Only train if source/terms and data quality gates pass; fix independent family split first. Only local HF cached trainable model observed was Qwen2.5-0.5B-Instruct; 4B exists in Ollama inference format, no new download this cycle. Keep canonical Skill and protected scripts unchanged, preserve duo default, opening ownership, peak closure, safety exception. Store new rehearsal-derived lessons immediately as candidates. 

