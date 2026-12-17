# Anicca `pstack` 6-Step Full-Stack Team Runbook (2026-12-17)

This runbook defines the unified verification and deployment workflow for all engineers and AI agents working on `Daisuke134/anicca`, built on **`pstack` (`backnotprop/pstack`, MIT)** principles (`principle-prove-it-works`, `subtract-before-you-add`, `principle-encode-lessons-in-structure`).

## 1. One-Command Team Setup (`pstack`)
```bash
bash scripts/setup_pstack_team.sh
```
Installs `pstack` skills (`verify-anicca`, `pstack` workflow skills) for Claude Code, Codex, and Cursor agents.

## 2. One-Command Full-Stack Verification (`Steps 1–6`)
```bash
python3 scripts/verify_anicca.py
# Machine-readable receipt for PR descriptions / CI:
python3 scripts/verify_anicca.py --json
```
Every PR MUST attach a fresh receipt with `fail == 0`. Host-unavailable checks (e.g., `ios_gate07_simulator` on Linux, `gpu_unsloth_trl_posttrain` without CUDA) are explicitly reported as `inconclusive` — never faked as `pass`.

## 3. Integrated 6-Step Architecture Map
| Step | Module | Real E2E Test | Core Invariant |
| :--- | :--- | :--- | :--- |
| **Step 1** | `models/manager/streams/live_stream_bridge.py` | `models/manager/streams/tests/test_live_stream_bridge_e2e.py` | Bluesky Jetstream WS → Live Manager API `/v1/intervene` → `/v1/decisions` (shadow-mode, zero PII) |
| **Step 2** | `models/manager/voice/realtime_voice_live_bridge.py` + `silero_vad_bargein.py` | `models/manager/voice/tests/test_realtime_voice_live_bridge_e2e.py` | Real `silero_vad.onnx` (MIT) + YouTube Live Chat → Live Manager API (`<2000ms` SLO) |
| **Step 3** | `models/manager/graph/live_world_pipeline.py` + `ontology/taxonomy.py` | `models/manager/graph/tests/test_live_world_pipeline_e2e.py` | Fail-closed Ontology + `TemporalPersonalGraph` (real/sim separated) + `SocialInfluenceGraph` + `AniccaWorld` |
| **Step 4** | `models/manager/eval/langfuse_live_bridge.py` | `models/manager/eval/tests/test_langfuse_live_bridge_e2e.py` | Zero-PII Langfuse OTLP/HTTP trace export + Human rubric annotations + R-10/R-11/R-18 unified readout |
| **Step 5** | `models/manager/eval/posttrain_promotion_pipeline.py` | `models/manager/eval/tests/test_posttrain_promotion_pipeline_e2e.py` | DR Causal Uplift → Canary-firewalled Unsloth/TRL DPO JSONL shard → R-19/L4/M4 + R-16 RSI gate |
| **Step 6** | `scripts/verify_anicca.py` + `scripts/setup_pstack_team.sh` | Full suite (`pass` / `fail` / `inconclusive` JSON receipt) | Single-command team verification across all 6 steps + guards |

## 4. Environment-Specific Handoff (Mac mini / GPU / Production)
1. **macOS / Mac mini**: Run iOS Simulator Gate 07 (`xcodebuild` / Maestro) and live external `wss://jetstream2.us-east.bsky.network` smoke test in shadow mode (`shadow_mode=True`).
2. **Self-Hosted Langfuse**: Point `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` at the self-hosted Langfuse collector; never export raw text or PII.
3. **GPU Runner (Modal / CUDA)**: Feed verified `unsloth_dpo.jsonl` (only after `canary_clean == True` and `is_synthetic_shard == False`) into Apache-2.0 `unsloth` + `trl.DPOTrainer`, then gate promotion strictly via `evaluate_candidate_for_promotion(...)`.
