# Step 6: Manager integration rehearsal and execution boundaries

This verifies five pinned branches together in a **disposable local checkout**. A passing result is only evidence for loopback fixtures, not a deployed service, an official ManagerBench result, real intervention benefit, a live voice/stream reliability claim, or a readiness/promotion approval. No repo merge, CI dispatch, external delivery or cloud spend occurs.

## Mac fixture run

Use macOS with `/usr/bin/sandbox-exec`, Git, and a prepared Python env holding FastAPI, uvicorn, numpy, websockets, httpx and onnxruntime. Known rehearsal runtime: Python 3.13.12, fastapi 0.168.1, uvicorn 0.58.0, numpy 2.5.5, websockets 17.4, httpx 0.29.0, onnxruntime 1.32.0. Preinstall in an isolated env; the runner does not install packages. The runner fetches public Git source first. It then tests under a kernel sandbox allowing only loopback, sterile environment/home, and a preflight that must reject non-loopback connections with a permission error. macOS only; no unsafe fallback on Linux.

If running the real VAD fixture, obtain the [Silero v6.3 ONNX artifact](https://raw.githubusercontent.com/snakers4/silero-vad/63d4a2a7bfce8cd9bb39ed8fa0afcb5236d73e01/src/silero_vad/data/silero_vad.onnx); expected SHA-256 is `f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31`, Git blob `f3aa68d990e039c19832edc9c04f79e473bf71b3`, size 2,204,103 bytes. Voice tests at the pinned SHA have a hard-coded fixture path. The runner exclusively creates that path, checks the vetted binary, removes only what it creates, and refuses to overwrite an existing directory or symlink. Do not pass weights or data from production.

```sh
python3 scripts/verify_manager_step6.py \
  --base 73ea8d26a562f8b354e1dc0ffce5e75ab2dc18b2 \
  --step f02b394661f31411fbebb012314c404b4a33b6a9 \
  --step 17d386b63571f8e22d5fdb0c5506a3e8ee9bc262 \
  --step 77af265e37cb6a4a8ee0a4f8c98c7b0df671ca1c \
  --step 0dfef936cb6b079ca526c4d7538ed1648d2ca313 \
  --step 9e56efaa307329498809f50036a4af0925facde8 \
  --silero-artifact /path/to/verified-silero-v6.3.onnx
```

Full 40-hex pins only, one per step in order. Check merge tree and conflicts. Resolve conflicts on the owning branch and update the explicit reviewed pin; do not apply `ours` or `theirs`. Exit 0 means all fixture tests passed with zero skips. Exit 1 means failures, errors, or skips. Exit 2 means preflight or merge blocked testing. Save the redacted JSON, exact inputs and proof of network isolation. This runner is install-independent after the preceding source/dependency setup; no command here should contact providers while fixtures execute.

## Exact Mac / GPU work after this rehearsal

- **Mac / iOS:** On an approved iOS 26 simulator or branch-capable existing runner, check the exact candidate app commit, runtime, test JUnit, and same-build six-language screenshots and demo recording. A diagnostic or source lint is not simulator E2E. Read existing jobs/artifacts before enqueueing another. Obtain founder approval on the actual release-candidate videos before App Store submission.
- **Mac / live and voice:** Assign a single operator. Run the preregistered live/voice gates using an authorized test surface, no secrets or raw participant data in artifacts. Distinguish dry-run or synthetic audio and mocked provider transports from measured real end-to-end operation.
- **GPU / model training:** First establish the approved account scope, quota/headroom, expense cap, existing jobs, original weights provenance and an independently fixed evaluation. Do not silently substitute a retrained adapter for the historical original. Validate clean restore of exact model/adapter digests before identifying a candidate.
- **Independent sealed evaluation:** Await the approved eligible holdout, its authoritative custodian and identity-separated provenance. Freeze model/data/protocol hashes and report known label origin, eligible count, outcome windows, and uncertainty. Keep the sealed cases out of training, tuning, and mutable release receipts. A fixture result or unsigned observation never permits promotion.
- **Release:** No publication/merge/deploy, live provider calls, usage writes, real participant data or training is performed by this runner. Record explicit remaining gates and link the verified runtime receipts separately.
