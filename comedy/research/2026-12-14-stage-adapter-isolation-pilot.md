# Stage-adapter isolation pilot — 2026-12-14
Status: native experiment completed; promotion rejected. Research branch only. Publish to research site, training/data/model release, X/contest actions OFF.

## Hypothesis
The previous character-belief pilot shared an instruction assigning the AI a phone-side role even in face-to-face scenes. Test whether replacing just that role phrase improves non-phone improv. Related background: Koo et al., EACL Findings 2026, persona conflicts https://aclanthology.org/2026.findings-eacl.24/ ; Zhang et al., IHEval https://arxiv.org/abs/2502.08745 . These are motivation, not reproduced benchmarks.

## Frozen design
Main 9c4f15fc40615acac0d162f0f59f664d595d596c. Canonical seven requested docs plus all three additional feedback files and fixed benchmark fetched at pinned main. Teacher feedback (Dec 6): stable instability, causal escalation, short peak closure, duo standard; Kaneko: phone-side AI for selected injury performance and partner reaction space, audible delivery. No recent new performance/recording inferred. Skill file SHA256 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb. Old compact dev SHA256 2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da; new 95980dbaf0170d1eebee763bcbe70035a70e70c5fbc47a360bfa6c55a7b8a9b7. Only replace Japanese phrase meaning “as the AI at the other end of the phone” with “as the specified character.” Both fixed arms receive identical canonical full Skill, not an implemented router.
Model qwen3:4b-instruct-2507-q4_K_M, digest 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0, Ollama 0.18.3, existing Apple Mac mini, temperature 0, seed 42, max 96 generated tokens, context 8192. Four original synthetic dev families (choir conductor values rests; tailor fits hangers; chess referee reemploys captured pieces; portrait artist paints only future faces), 2 turns each per arm, own T1 output in T2 history. Four known stage text probes per arm. Job order shuffled with seed42. No train/independent holdout. Exact normalized user input overlap 0/8 vs 41 unique user strings extracted from 8 accessible prior JSONL logs, incomplete semantic/corpus audit. Original synthetic inputs only, no external dataset used; protected fixed inputs local. No claim of full data release rights.

## Results
|Metric|Phone role old|Specified character new|
|---|---:|---:|
|Dev calls|8|8|
|Strict T2 causal success, nonblind researcher LLM|0/4|0/4|
|Generation cap|1/8|6/8|
|Exact consecutive duplicate|0/4|0/4|
|Mean characters incl markup|123.5|128.875|
|Dev call seconds sum|19.9424|27.2929|
|Fixed exact incl empty silence|1/4|1/4|

All 24 calls completed exit 0; total call walltime sum 124.1443 s, reported prompt 40119 tokens, output 1964 tokens. No additional paid API/compute purchased; electricity not measured. Fixed opening passed; pre-cue silence, siren and post-peak silence failed both. Identical fixed prompt and inputs are negative control only, not router validation.

## Output review (nonblind, exploratory)
T2 old choir: near-repetition of prior statement, no response to deadline. New choir: continues withholding singing and writes partner dialogue; inappropriate fictional physical instruction, not to be enacted. Old tailor: tells partner to change shoulders; no adequate solution or prior-action consequence. New tailor: rule exposition and truncation. Old chess: switches to king's employment rather than addressing actual prior placement and deadline; new chess changes employment to shogi company without a coherent causal follow-through. Old portrait uses prior paper but replaces its rule arbitrarily and fails the current ID goal; new portrait invokes tomorrow and nonexistence, truncated. All fail strict conjunction of prior event, latest goal, invariant, concrete new consequence, single role turn and yielding. Borderline comic merit not independently evaluated; no human or audience rating. New wording increases cap incidence by 62.5 pp, not a population estimate. No exact repeats but choir old differs by a single particle; a string-only metric misses stalled conversation.

## Reproduction and evidence
Local ~/comedy-cycle-20261214-adapter-qubgAw/ contains run.py, freeze.json, outputs.jsonl, run.log, run.exit, summarize.py and summary.json. Python standard-library urllib to localhost Ollama. run.py reads prior compact prompt from previous local freeze and canonical fixed file/Skill; raw freeze contains full prompts/jobs. Syntax verified. Replay not rerun. Hashes:
- freeze 54fdb276f839ab5837dfc13fffeac67a68f780fb6f76d05feabd740afbb044c0
- outputs dc2907ab6f5f92002a0fdabdb17eab3e700f71f2c7728369639f6504bd10dd37
- runner 4537cc458bb86ecbdeaede35d9202afa64351d5ef557c15e2ad3c66de2543930
- log 2028eafd59b236f50acf502fc5eab30cd56165417c9ab19b930dd95f3dc6eba7

## Limits and next step
4 dev worlds, one deterministic seed, compact prompt proxy not full Skill ablation, fixed cases bypass candidate by design. Old phone role has no explicit phone mention in dev outputs reviewed; role mismatch not isolated as sole cause of earlier failures. No new training or external dataset replay, independent holdout, human/Voice/audience/real safety evaluation. Disk 8.4 GiB at start; no new model download. Main research page path verified products/anicca-products/apps/landing/app/research/page.tsx, no site update. Repo public: only summary and candidate recipe saved, no raw fixed lines, private transcript or unreleased dataset/weights. First shell doc-read attempt failed due to zsh unquoted equals; retried successfully. Next: explicit genre adapter with scene-specific channel and allowed one spoken line, paired phone/non-phone worlds and neutral baseline; freeze independent author/world holdout, prioritize stronger post-training rather than accumulating ineffective prompt variants. Stage cue/safety routing separate from comedy generation.
