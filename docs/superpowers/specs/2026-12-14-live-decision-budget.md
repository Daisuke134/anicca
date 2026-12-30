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

## R-14 chat input to the runner

A YouTube tombstone identifies a deleted message by its resource ID.
Exclude that ID from the entire page regardless of order and suppress
replays on later pages of the same poller. Keep other messages eligible.
This prevents new delivery only. It cannot retract an earlier sink call
or stop audio already playing. The streaming receiver handles pending
speech separately.

## Reproduction

Run `python -m models.manager.simulation.youtube_live_benchmark MODEL.gguf`
for the original aggregate-input, free-text policy. Add `--compact` for a
local, synthetic-text-only policy selecting a single fixed English line or
silence with one token. This requires a tokenizer with single-token YES and
NO (tested with Qwen3 4B Instruct 2507). A truncated choice fails validation.
These policies change inputs, decoding, CPU thread counts and the task.
Differences in speed cannot be attributed to a single factor.

### 判断前のチャット反応

配信判断ごとに window_id と、判断前の集計終了秒、窓幅、投稿件数、笑い表現を含む件数、質問・緊張表現を含む件数を残す。送信と見送りで同じ定義を使う。区間は両端を含み、未来の投稿は次の窓まで保留する。同じ投稿内の複数の同種表現は1件。異種の重なりは許す。モデル入力と記録は同じ集計を使い、生成中に届いた投稿を遡って加えない。本文と投稿者IDは出力しない。投稿0件の窓は反応率の評価から除く。これは発話前の文脈であり、発話後の笑いや本人の便益とは別に扱う。

## Speech timings and invalid clocks

The YouTube world and arena both enforce the unrounded, exclusive 2,000 ms
deadline. A window with neither speech stage is a text decision only. If
either speech stage is supplied, require all three durations (STT, decision,
TTS) to be finite nonnegative numbers. Missing or invalid timing must not
become permission to speak. Separate those blocked requests from late ones.
Keep the p95 for executed sends, and report the requested p95 and its budget
verdict only when every requested send has complete stage timings. An
intentional pass is not a speech request. A simulated sum is never evidence
of live microphone input or audible playback.

The offline CPU probe reports an invalid outer duration as null and excludes
it from on-time credit. If any window lacks a valid duration, the overall
median is unknown and the probe cannot pass. This does not change the
policy's accuracy score.
