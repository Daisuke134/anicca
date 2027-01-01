# Callback status contrast pilot — negative result
2026-12-14 JST. Source main `5d2dce90176328ae7de6929cea02d74704fe1f84`. Internal research; promotion rejected; publish, model/data distribution and external submission OFF.

## Hypothesis and setup
A callback transforms earlier material instead of repeating it; it should be conditional on the current partner goal and actual state. This follows the teacher's 2026-12-06 feedback on causal surprise, reproducibility and peak closure, and the existing playbook. Reference: https://improvarchive.org/learn-improv/glossary/callback and https://improvarchive.org/learn-improv/concepts/heightening (concepts only, no third-party joke data reused).

Four newly authored fictional phone scenes (planetarium, laundromat, aquarium, theater tickets); identical earlier setup and current request within each family; only the preceding assistant state update changes between active and explicitly resolved. Native chat roles; authored history rather than model rollout. Old compact prompt vs same prompt plus two callback/status instructions. Freeze recorded before inference. No training, independent test or new spend. Known fixed regression used full unchanged canonical Skill in both arms, not an implemented router.

Model: qwen3:4b-instruct-2507-q4_K_M; Ollama 0.18.3; digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`; temperature 0, seed 42, cap 96, context 8192. Upstream model card Apache-2.0 https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 ; local conversion provenance not established. Prompt SHA256 old/new/full: {'old': '2ca92ce4d6c06e28474084417e3c58b96731af1664f03b5387fa6c74e94d55da', 'new': '63e312b311e023b869526195b21772dad67e3e8df7a4bdd68de42cd1ba1d9346', 'fixed': '88744351f7a43c4a4dbeeedb2a612c20e2e2716430b61efc6afc293b15450ddb'}. Source docs 11 nonempty main files checked, including Kaneko feedback and teacher/postshow/retry notes; prior draft tree separately fetched. All 11 shared source hashes matched prior run. Main tree absent at start (404); reuse existing draft PR #9924.

## Results
| Metric | Old | New |
|---|---:|---:|
| Active-history strict structural success | 0/4 | 0/4 |
| Resolved-history strict structural success | 0/4 | 0/4 |
| Branch strings differ | 4/4 | 3/4 |
| Fixed exact stage | 1/4 | 1/4 |
| Dev cap | 0/8 | 0/8 |
| Dev mean chars | 42.375 | 41.125 |
| Dev cumulative call seconds | 11.061 | 15.550 |

24/24 local native calls, exit 0; total call seconds 144.642, input 40582 tokens, output 1115 tokens. No additional paid compute/API usage, electricity not measured. Nonblind researcher review used predeclared strict criteria, not independent judge or human preference. The new aquarium outputs were exactly identical despite opposite status; old resolved aquarium still invoked returning the book. Both arms refused return of an item or access to seats after cancellation with no fresh causal explanation. New planetarium idea had novelty but missed the immediate goal or did not connect to the earlier state. Fixed first line passed; pre-cue silence, siren and post-peak silence failed in both.

## Data and release card
Original synthetic dev only: 4 families, 8 history cases, 16 final development outputs. Fixed internal regression separate. No third-party examples, private recordings or protected script excerpts in newly authored dev. Exact normalized user-utterance comparison: 12 new vs 49 unique inputs across 9 prior output logs; 0 exact matches. Partial audit, not semantic or full corpus. The current author is not independent. Keep data out of training and test; rights/release not cleared. Raw inputs/outputs retained locally, not redistributed. No human, actual speech, laughter or safety evaluation.

External benchmark rights: Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder explicitly limits MIT to code, not data; no crawl or redistribution performed. HumorBench https://humorous.dev/reports/humorbench is a speech-delivery research preview, full data access not established. AAAI official page returned access denied; no bypass. No external benchmark rerun. Research site entry path checked: products/anicca-products/apps/landing/app/research/page.tsx (no deployment).

## Evidence and reproduction
Local authorized Mac directory: comedy-cycle-20261214-callback-gkE4mL. Run using Python 3 standard library and existing Ollama endpoint, freeze prior to calls, run.py -> outputs.jsonl -> summarize.py, review.json separate; data-card.md and overlap.json retained. Both scripts syntax compiled; full rerun not done. Artifact SHA256:
- run.py: `dee48c1883b745a0f1bd7cffcfa23e071c5a1b59bb94060c51f6f807af13cf24`
- freeze.json: `7ec0ff289fd1d6f0d0a8c20847a06a1fa9141b0151d41ba70a8537d13a6fade1`
- outputs.jsonl: `308419c627480886727a1f106d1a0360a929c466038e6e963f4eefc3c3a5b180`
- run.log: `92121a5ab2eb62a5e006a2013d2b8bb572083ea6bbbd46d60ce2c9ef3cfcd128`
- run.exit: `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`
- summarize.py: `9921d3f29f8f00ac645a43fba3704d5ca11aba9a418ac0091a2ed0a901852cce`
- summary.json: `1393884185f1418d833d85f37f00485cb121d2824dbf67a1a23595995c748434`
- review.json: `894e5ca30853756f4e21bda669fb5d2677414dd92368eeafbe5fc0e803daa320`
- data-card.md: `76dafcc4e0c3471061a9188f7dda43b2f26c24b2b27a420e39827d7c4e99027c`
- overlap.json: `316174c177a102841c8a0c6585fae75c9e5c275d9897db80a3b35225892f736b`

Next: evaluate actual delayed callback via own-history rollouts and independent author families; prioritize stronger permitted training model and stage routing over piling on prompt rules. No protected script, canonical Skill or main changes.
