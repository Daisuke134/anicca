# Model/data card: Qwen2.5 matched generation comparison
Status: internal research / no release of weights, no fine-tuning; site publish OFF.
- Qwen2.5-0.5B-Instruct and Qwen2.5-1.5B-Instruct, both GGUF Q4_K_M; 1.5B official revision 91cad51170dc346986eccefdc2dd33a9da36ead9, expected LFS SHA256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e. Exact weight digests and runtime in meta. Official model cards Apache-2.0 (not a license for third-party data).
- 12 previously public fixed stage probes, 6 new original fictional development scenarios. No private audio, external jokes, scraping, training, or independent holdout. No new license grant for existing scripts. Original generated text retained for research; no standalone dataset release.
- Inference on Mac mini, one request per model/arm/task, same seed/settings, deterministic gates supplied oracle event labels. No independent LLM judge, human judgment, audience or Voice.
- Reproduce: checkout base files referenced in meta (verify hashes), retrieve parent controller/core (or saved here), run python3.14 run.py 05b PATH_TO_05B and python3.14 run.py 15b PATH_TO_15B, then python3.14 score.py. tasks.json frozen before generation. No paid API; local power unmeasured.
- Public references: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF ; https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT builder, source data rights separate); https://arxiv.org/abs/2507.21476 (humor understanding, not permission to redistribute cartoons).

AAAI six-axis reference: https://arxiv.org/abs/2511.09133 (no corpus redistribution or evaluation in this run).
