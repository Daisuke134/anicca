# Verify the December 15 comedy research artifact finding

Job 152037964069 failed on one entry from #9924 even though the iOS change
itself scanned cleanly. Inspect the exact commit, document scope and confirm
that only the immutable artifact digest is adjudicated. Require the pinned
historical diff to fail before and pass after. Both a directory scan and
another commit containing the same bytes must still raise a finding. Keep
the detector, configuration, checkout and full-history job unchanged.
Do not print matches or include report content from the research packet.

The subsequent order-swapped summary in the same research branch produced
a second finding in job 152058346475. Independently repeat both controls for
that file. The tests must detect the same content elsewhere for both files.

Job 152103139951 finds a third artifact in the cross-model study on
the same branch. Require the pinned summary digest, the nine file
entries, the source check and both positive controls again. Preserve
detection for all other revisions, including future research summaries.

For the factorial and scope-isolation SFT summaries, require independent
SHA-256 matches against both public tokenizer files from each explicit
model revision. Check each historical fingerprint separately so its
sibling still triggers. Verify both pinned diffs and repeat the new
commit and directory controls with identical bytes at the same paths.
Do not change any detector, path rule or scan scope.

## Review manifest checksums in seven later summaries

Jobs 153071893614 and 153063077265 report the same eleven historical
findings. Each is a 64-character hexadecimal digest in a review file
manifest under `local_hashes` or `hashes`. The file names end in
`-key.json`. The private review files are unavailable for recomputation.

Require all eleven fingerprints to match the seven original diffs before
the change and none afterward. Removing any one exception must restore
only that finding on its original diff. The same seven files in a new
commit and in a directory must still trigger all eleven findings.
Keep the detector rules and full-history scan unchanged.

## Verified blind scoring artifacts

Job 154027347280 flags eleven more historical lines in the full repository scan. Each entry is the SHA-256 of the corresponding blind scoring artifact in a research manifest. Verify against the original bytes before recording the exact commit, path, rule and line. Only those historical occurrences may be suppressed. Removing each exception must restore its finding and newly committed copies and working files must still be detected. Keep full history, directory scans and detection rules intact. For new manifests, list file names and SHA-256 values as separate fields.

## Autonomous state tracker checksum

Job 154034624556 reports one additional historical manifest checksum at
line 143 of the autonomous state tracker summary in commit a7dfbd2510.
The retained blind scoring file, pair list and generator each reproduce
their recorded SHA-256. Only this original fingerprint may be ignored.
Verify the original commit before and after the change with gitleaks 8.30.1.
A new commit of the same summary and a working-directory copy must still
be detected. Leave the history scan and rules unchanged.

## Action and consequence pilot

Job 154062019976 flags line 83 of the pilot manifest in commit 9c04b5b254.
Recomputing SHA-256 on the seven retained artifacts matches all seven fields,
including the blind scoring key file digest. Scope the adjudication to this
commit, path, rule and line only. Scan the same material in a new commit and
an ordinary directory as positive controls. Do not publish scoring keys.

## Consequence realization pilot

Job 154086035829 flags a single manifest entry at line 147 in c9612b8504.
Recompute all seven SHA-256 values from the retained files, including the
blind scoring key file. Require equality with the original historical line.
Check that only that immutable commit, path, rule and line are adjudicated.
The same bytes in a fresh commit and a directory must remain detectable.
Keep full-history scanning and all secret rules unchanged. For future
summaries use separate filename and digest fields after verification.

## Semantic realization pilot

Job 154111179395 flags line 91 of the summary at 83c6809b89. Verify
the SHA-256 of each of the nine retained artifacts against the manifest,
including the blind scoring file. Limit adjudication to this historical
fingerprint. Require the same bytes to trigger both a directory scan and
a new commit scan. Keep all rules and full history scanning enabled.

## Role binding pilot

Job 154142223836 flags line 77 of the role binding summary at 827f89fd83.
Recompute all eight SHA-256 values from the retained artifacts. Match the
blind scoring digest to the reported line. Adjudicate only this fingerprint.
The original bytes must still trigger both a directory and a new commit scan.
Use the verified name and sha256 columns for new summaries as described in
[the manifest procedure](https://github.com/Daisuke134/anicca-ops/blob/main/team/metrics/comedy-manifests.md).

## Checkpoint ablation pilot

Job 154177208568 flags the scoring key file digest on line 119 and the
tokenizer configuration and tokenizer file digests on lines 151 and 153
at 1bf75e61f8. Verify all eight run files and nine pinned base files against
the retained originals. Match each detected line to its own SHA-256. Restrict
the historical decision to these three exact fingerprints. Test that directory
and fresh commit scans still flag all three lines. For future reports separate
file names from digests in both hashes and historical_training.base_files.

## Control-language echo

Job 154211105543 detects line 113 of the control-echo summary in 9699dda961.
Verify all seven digests from the retained run, including the blind scoring
file, before adjudicating that exact historical line. Require the same bytes
to trigger both a fresh commit and directory scan. For subsequent summaries,
verify against original files and separate names and SHA-256 values before
publishing. Scan the resulting summary and preserve the original locally.

## Public-domain masking pilot

Job 154259180601 also detects two entries in the base_files map of
8d951cc8fc062d40a8f353532ffca726bfe903fe. Compare all nine files against
the recorded Qwen2.5-0.5B-Instruct snapshot. Require exact SHA-256 equality
for tokenizer_config.json (71) and tokenizer.json (73). Limit the decision
to those two historical fingerprints. With the same configuration, a new
commit and a working directory containing those bytes must still fail.

## Replay through balanced receipts
Job 156473236311 reports 58 historical fingerprints. Recompute SHA-256 against
the immutable [MLX Qwen snapshot](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/tree/8b403126fc14f14cfc99bb4cfa72ecbc129ea677)
for added_tokens.json, tokenizer_config.json, special_tokens_map.json and tokenizer.json
in each of 14 manifests (including embedded manifests). The remaining two
values must match token_exposure.py and token-exposure.json in the same
commit f57d473315, comedy/research/2026-12-21-0055-balanced. All 58 match.
Apply only the exact historical fingerprints to the existing history ledger.
The working tree and new commits remain subject to scanning.
