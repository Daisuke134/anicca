# Verification Report — Spec 5 Step 1: OSS & Ampersand Simulator Benchmark Harness

- **Date:** 2026-12-10
- **Branch:** `spec/persimmon-ampersand-rl-replication-2026-12-10`
- **PR:** https://github.com/Daisuke134/anicca/pull/9752
- **Spec:** `docs/superpowers/specs/2026-12-10-persimmon-ampersand-rl-replication.md` (Step 1)

## 1. TDD Cycle
1. **RED:** Added `models/manager/eval/tests/test_simulator_benchmark.py` covering Gates G1–G4 before implementing `simulator_benchmark.py` (`ModuleNotFoundError: No module named 'models.manager.eval.simulator_benchmark'`).
2. **IMPLEMENT:** Implemented `models/manager/eval/simulator_benchmark.py` with:
   - `OSS_SIMULATOR_REGISTRY` (`osim-8b`, `mimesis-4b`, `mimesis-9b`, `userlm-8b`, `halo-gemma-2b`)
   - `BenchmarkCase` & `DEFAULT_ANICCA_SMOKE_CASES`
   - `strip_think_block()` for MIMESIS `<think>...</think>` private reasoning separation
   - `parse_ampersand_response()` & `call_ampersand_api()` for `send_message` vs `pass` tool-call parsing (reading `AMPERSAND_API_KEY` from environment)
   - `run_simulator_benchmark()` computing `action_accuracy`, `send_prob_mae`, `promptfoo_pass_rate`, and `prob_dispersion_std` (with Spec 4 `anicca_eval_provider` integration + deterministic fallback)
   - `render_markdown_table()` rendering explicit `UNMEASURED` tags when a model has not been executed live (`RULE REAL-E2E-EVIDENCE`)
3. **GREEN:** Re-ran unit tests and full `models/manager/` deterministic suite.

## 2. Verification Commands & Observed Results

### Unit Tests (Spec 5 Step 1)
```bash
PYTHONPATH=. python3 -m unittest models/manager/eval/tests/test_simulator_benchmark.py
```
- **Result:** `Ran 4 tests in 0.000s` — `OK`
  - `Gate1BenchmarkHarnessTest`: PASS
  - `Gate2AmpersandAdapterContractTest`: PASS
  - `Gate3OssRegistryAndMimesisThinkStripTest`: PASS
  - `Gate4LeaderboardMarkdownTest`: PASS

### Full `models/manager/` Regression Suite
```bash
PYTHONPATH=. /home/spark/.local/bin/uvx --with fastapi --with httpx --with pydantic pytest models/manager/ -q
```
- **Result:** `84 passed, 3 skipped, 1 warning in 0.75s` (exit code 0)

### CLI Smoke Run (No API Key / No GPU)
```bash
PYTHONPATH=. python3 -m models.manager.eval.simulator_benchmark
```
- **Result:** Exited 0 and rendered all 6 registered targets (`ampersand-v0.1`, `osim-8b`, `mimesis-4b`, `mimesis-9b`, `userlm-8b`, `halo-gemma-2b`) with explicit `UNMEASURED` tags without fabricating scores.
