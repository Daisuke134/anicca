# R-08 | Live decision deadline and CPU evaluation

The P1-5 simulator runs rolling windows through both actions in AniccaWorld
with YouTubeLiveGameMaster. The model timer alone cannot authorize a send.
Measure from prompt assembly through generation, parsing, safety checks,
paired evaluation and text chunking. At or above the deadline, discard
prepared text and store only a pass. Keep the model-only duration for
diagnostics. The simulator's A/B report must distinguish sends suppressed by
the deadline from violations among actions actually sent.

Compare CPU policies by the count of correct intentional decisions below
2,000 ms, including synthetic ingestion. Keep the original policy and all
fixture labels unchanged. Test a compact local decoding option, with both
actions available to the model on every window. Only synthetic benchmark
fixtures may supply text to a local CPU policy. Live prompts and receipts
must never carry raw chat or identifiers. Score guardrail failures, malformed
output and late decisions as failures. Record the two world steps per window
to check wiring. Never use estimated TTS timestamps as proof of audio.

These are synthetic simulator measurements. They do not measure speech,
video, naturalness, real audience response or the separate P2-3 pilot.

## Reproduction

Run `python -m models.manager.simulation.youtube_live_benchmark MODEL.gguf`
for the original aggregate-input, free-text policy. Add `--compact` for a
local, synthetic-text-only policy selecting a single fixed English line or
silence with one token. This requires a tokenizer with single-token YES and
NO (tested with Qwen3 4B Instruct 2507). A truncated choice fails validation.
These policies change inputs, decoding, CPU thread counts and the task.
Differences in speed cannot be attributed to a single factor.
