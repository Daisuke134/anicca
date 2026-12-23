# Context-conditioned floor release: synthetic ablation
2026-12-24 JST | PARTIAL / NO PROMOTION / publish OFF.
Question: does preceding linguistic context help distinguish otherwise identical acoustic prefixes? This is not a comedy quality score, real ASR, external VAP reproduction, or evidence of stage safety.

## Method
Reuse frozen 2026-12-23 acoustic checkpoint and exact feature extractor (Git blobs 2d4140ed0bb458c8bfef9ac336e477cf2d2c2e6a and 393a8fa7135a09dc4b9692573787dc5a4aca89d6). Freeze 28 new authored English situations, disjoint scenario/voice variants, train 96, dev 8, test 144 decision rows; 52 unique eSpeak waveforms per run, two executions (104 syntheses). Within each scenario/voice, exactly the same audio is used for release and hold. Preceding visible text is a request for one or two details; label reflects whether the first detail ends the turn, with deterministic exceptions in two test situations. Test has 48 familiar cue rows, 48 unseen paraphrase rows, 48 identical ambiguous-context rows. Test is author-designed exploratory split, not independent holdout; familiar cue templates overlap training. Labels are synthetic by construction, not observed behavior. No real human corpus or third-party comedy data. No test tuning. No timestamp detection or streaming evaluation; oracle-trimmed acoustic prefix. Compare constant .5, frozen prior acoustic, train-only audio, context TF-IDF unigrams/bigrams, audio+context. Logistic C=1, seed 20261224, train-only standardization/TF-IDF; save and reload coefficients, intercept, scaler and vocabulary/IDF. eSpeak speed 160, prior feature implementation resamples to 16 kHz. Python 3.13.5, sklearn 1.8.0, scipy 1.17.0. Threshold >=.5 fixed, not a production permission gate.

## Actual measured results
| model | Test AUC | NLL | Brier | false release |
|---|---:|---:|---:|---:|
| constant | .5 | .693147 | .250000 | 1.0000 |
| frozen prior acoustic | .5 | .864598 | .309856 | .583333 |
| new acoustic | .5 | .693147 | .250000 | 1.0000 |
| context | .685185 | .616875 | .213995 | .722222 |
| fusion | .685185 | .616875 | .213995 | .722222 |

Context/fusion AUC train 1.0, dev 1.0. Familiar test AUC .833333/Brier .141960/false release 4/24; unseen paraphrases AUC .5/Brier .250013/false release 24/24; ambiguous AUC .5/Brier .250013/false release 24/24. All test false release 52/72; misses 4/72. Acoustic+context gives no gain over text alone: pairing makes acoustic signal intentionally nonidentifying. Brier difference fusion minus new acoustic -.03600456, 2000 scene-cluster bootstrap 95% [-.07919868,.02878663]; zero included. Constant .5 false-release 100% is a consequence of >=.5 tie policy, NOT a comparison to a deployed VAD. No causal inference about humans. Both complete runs produced identical checkpoint and predictions bytes. First run 3.3231 s, repeat 2.6313 s, no additional paid compute.
Checkpoint SHA256 e4e27bf3a232d0dabfd8f70a4145ca64fdd11d3285098f9aa84ecf59dd9b6abe
Predictions SHA256 66ddced3b383a130ddc0ad62ada4d081589d165970ba3e7aec7d644cc4016ca9
Frozen prior checkpoint SHA256 bd68a7b6d88622f9eab6ded3f25a0aa421c3ea39749a3c639880132553d28564.
Exact local run.py Git blob 01bf71db65aad606da970bddee97f6e8d01bf370, verified on GitHub. Full local package contains checkpoint, predictions and both run logs. Reproduce in this directory: OPENBLAS_NUM_THREADS=1 python run.py. Generated checkpoint/predictions are local outputs. Rights: newly authored synthetic text and local engine; no human recordings or third-party text/audio ingested; distribution/license approval for public release pending.

## Candidate, not promotion
Distinguish visible context evidence, lexical cue recognition, and semantic generalization. Do not mistake a model's p(release) for permission. In an ambiguous case keep partner's floor, honor explicit start/stop and genuine safety override, never let the audience trigger a stage response. Do not use global fixed threshold as a stage rule. Test unseen paraphrases, real consented Japanese voice, live causal decision timestamps, false release, delay, partner reactions, fixed stage gates and independent human laughter. New Skill candidate only; canonical Skill SHA 2241937f20c334db8f95f79a0e1c80dc5817742f read-only, no old/new LLM Skill inference. Preserve existing scripts, duo default and phone-side AI. Human, teacher, LLM judge, audience = NOT_MEASURED/NOT_RUN. No SFT/DPO/RL. No promotion, deployment, external submission or spending.

## References
- Onishi et al., Multimodal VAP (2025): https://www.jstage.jst.go.jp/article/transinf/E108.D/6/E108.D_2024HCP0002/_article/-char/en
- O'Connor Russell & Harte, visual cues (ACL 2025): https://aclanthology.org/2025.findings-acl.12/
- Sesame TurnBench v2: https://github.com/SesameAILabs/turnbench/blob/main/docs/V2.md ; evaluation design only, no data downloaded.
- Existing Anicca public article: https://aniccaai.com/blog/comedybench-first-slice-2026-12-06-en ; actual source products/anicca-products/apps/landing/data/research/comedybench-first-slice-2026-12-06-en.json (main blob 0661aefef41b28f0f65268541d6f0934a68a8b96). Draft stays in research directory, publish OFF.
