# Consecutive-user message framing pilot (2026-12-15 JST)

Status: executed exploratory development experiment; promotion rejected. This is not a humor evaluation or a training run.

## Hypothesis
Previous local Qwen3-4B-Instruct-2507 experiments repeatedly produced invented memories, narration and weak causal progression. The prior harness sent setting and initial partner speech as consecutive user messages. Test whether merging those into one user message (same text separated by newline) improves generation, without adding another abstract comedy instruction. This tests input framing, not a proven chat-template defect. Qwen official model card: https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 (Apache-2.0 weights; output data rights separately gated).

## Method
Four newly authored fictional scenario families, two own-history turns per arm, randomized arm/scenario execution order (seed 61). Same short research system prompt, model digest, temperature 0, seed 42, context 8192, cap 96, Ollama 0.18.3. Consecutive user messages versus merged setting+first speech; subsequent user speech and own previous generated answer used normally. Same known deterministic stage router on five fixed cases per arm, not model calls. The full canonical Skill was read and hashed, not used verbatim in this isolated ablation. Ten source documents (including Kaneko, Dec 6 teacher and postshow, Nov 22 retry) read from pinned main and re-read unchanged. Main research site entry path read back; no site changes. 31 accessible earlier freeze files searched for exact prompt string overlap, zero matches; semantic overlap and training-corpus contamination not excluded. New cases are exploratory dev only.

## Results
| Metric | Separate | Merged |
|---|---:|---:|
| Native model calls | 8 | 8 |
| Strict T2 causal progression | 0/4 | 0/4 |
| Length cap | 2/8 | 2/8 |
| Mean characters | 92.625 | 82.0 |
| Prompt tokens | 1237 | 1237 |
| Generated tokens | 519 | 480 |
| Wall time seconds (sum) | 22.471729 | 14.545992 |
| Known router exact | 5/5 | 5/5 |

Strict T2 is an unblinded researcher-LLM structural reading: enacted first-turn action, response to latest goal, concrete causal new outcome and consistent role all required. No independent judge, human preference, humor, audio or audience data. Partial premise realization occurred (map folding), but the following turn did not clearly derive a new concrete outcome from prior action and answer the latest goal. Other failure modes include invented past, truncation, misreading request, and narration. Equal total prompt counts are not proof identical rendered template or token sequence. Time not controlled for caching/load. No promotion or change to official Skill. No new paid compute.

## Data and reproducibility
Original synthetic dev prompts, internal only; no third-party material imported for this experiment. No clearance for redistribution/training claimed. All 16 generated outputs, ten router outputs, original inputs, run code and exit status, per-case failure review and hashes retained in local isolated experiment directory. Public draft contains aggregate evidence only; private raw records and protected scripts are excluded. See companion summary JSON for hashes, exact model digest, options, source hashes, site path, and metrics. No checkpoint, SFT, DPO or RL executed. Independent holdout not established. Publication/auto-reply disabled. Next: move role/scene framing into a real training-data preparation experiment; compare no-Skill/full-Skill and response-only SFT only after rights and quality eligibility. Do not endlessly optimize formatting against exploratory cases.

## Generalizable candidate
Trusted fictional duo only, S0 before generation, retain partner goal and actual history, no new invented facts treated as established. Normalize scene setup and first utterance at the transport layer without changing stage cue/ownership. Compare both framings with frozen model and disjoint scenarios. Do not use this candidate as default on negative result. Preserve real/uncertain danger handling, phone-side role for selected script, peak closure, protected scripts. Record authorized chat/rehearsal lessons immediately in GitHub evidence, not only in chat; no raw private material in public PR.
