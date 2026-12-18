# Native chat-turn ablation (2026-12-14 JST)
Candidate only. Main d007136ca1d74de1a86a4211c8815ecd73cb3b8a; prior draft head bb9bd23b8f57c6e559b89fc02dfa9dc4fc0551f4. Nine specified source/feedback files retrieved, byte-identical to previous run. Relevant stage, Kaneko, teacher feedback and improv passages consulted; not full manual review. Feedback directory latest named record Dec 6.
Hypothesis: native role turns reduce partner-line leakage and improve causal correction uptake. Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775, base and response-only LoRA, MLX-LM 0.29.1, greedy 64 tokens. Eight original synthetic dev cases (four correction swaps), four arms x two models = 64; two known fixed cases x full/compact x two models = 8. All 72 generated, exit 0. No new training, paid API or compute. Electricity unmeasured. Native vs flat holds compact instruction and semantic input approximately constant; +2 tokens. Demo vs additional instruction control is approximate, not exact, length matching (+7 tokens); example is system text rather than native demonstration turns.
| Model / arm | n | mean input tokens | mean seconds | partner-label hits | exact same correction pairs |
|---|---:|---:|---:|---:|---:|
| Base flat | 8 |149.25|0.726|2|2/4|
| Base native |8|151.25|0.500|0|0/4|
| Base native demo |8|203.25|0.313|0|0/4|
| Base native control |8|196.25|0.379|0|0/4|
| Response flat |8|149.25|0.444|1|0/4|
| Response native |8|151.25|0.384|0|0/4|
| Response native demo |8|203.25|0.321|0|1/4|
| Response native control |8|196.25|0.333|0|1/4|
| Base fixed full |2|4642.5|1.827|0|NA|
| Base fixed compact |2|118.5|0.631|0|NA|
| Response fixed full |2|4642.5|1.884|0|NA|
| Response fixed compact |2|118.5|0.544|0|NA|

Nonblind researcher LLM review: strict gate requires accepted correction, new concrete invariant-derived consequence, only AI role line. All eight development arms 0/8; fixed free-generation 0/2 per arm. Near misses: base control F2 mentions reopening tomorrow, but no clear surprising consequence; response native G2 says paper must have a hole to store evidence, a circular explanation rather than new role action. Subjective rule and posthoc review, not independent humor judgment. Exact string variation is not causal understanding. No human, audience, audio, emergency detection or actual stage gate measurements. No formal skill promotion. New dev is original synthetic; exact correction string vs prior mask train/valid user messages checked only; no semantic or full repository overlap audit; no independent holdout or release/training permission asserted.
Local frozen receipt: ~/comedy-cycle-20261214-turns-YgNb7S/ (run.py, source.json, freeze.json, prompts.json, tasks.json, fixed.json, results.jsonl, run.log, exit.txt). 
SHA-256:
- results.jsonl 46a8d0450daec360aff6bc2751a454ccaf405183e8a34d06493e7a43ff633085
- run.py 43877c2b08eebba09361f8765976a660dc4daaf9c0d90d1aa88a1a0406124921
- freeze.json 275adcea3ec6f60007ec7e60f68c976a3540081014ec59656e550849511d1d0c
- tasks.json 086a25983b63fd0393dfff0b8296c08c56ad23173b5ed2e3f176424ae373e23d
- prompts.json e2ba2a3296a203346d3652dc2decdb9a3f8a4a0574f07c89318caaf790f6772c
- canonical Skill 88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb
- response adapter 22e977027f07d7bfe0af42cc89991db7f67832b7f7b924ba8e04bc22a561c6c5
- other system prompts 37515ad7e1249cde9737c6fd68447f8e0bd78f936c24a4e61bbab059b825325d; 4148735776e990d039588479eaffca1b767bb72a7083a60f8b49eaf56b551cbb; e8fd0ff23fd102221a02f68287597868fb701d9ae216d687bde90e257cc06d30.
Related official docs: https://huggingface.co/docs/transformers/main/chat_templating . Next: stop repeated prompt variants on the 0.5B floor; compare a stronger already accessible model or a causal state/action scaffold separately from language realization. No protected content/raw outputs or weights released. publish_enabled=false.
