# Internal experiment data/model card
- Base: Qwen/Qwen2.5-0.5B-Instruct-GGUF Q4_K_M; exact artifact hash/runtime in meta.json. Upstream model terms separate from generated material; no new checkpoint/release.
- Fixed: 12 existing Dec 6 regression rows at pinned main, no tuning/training. Dev: 8 original fictional scenarios; no third-party corpus, consented human answers or audience data. No release/training clearance asserted. Not holdout.
- Outputs: 80 single-turn text generations, raw responses.jsonl, including failures. No independent judge, human, audio or audience assessment.
- Reproduce: Python 3.14.7, llama-server build 12359 b1b770d90. Set COMEDY_GGUF to hash-verified local file; copy canonical inputs at pinned main per run.py; use frozen tasks.json, python3 run.py and python3 score.py. prepare.py records construction. No paid API; electricity unmeasured.
- Rights: code and original dev items prepared for internal Anicca research; no release license declared in this experiment. Source files/model retain their own applicable terms. Publish OFF.
