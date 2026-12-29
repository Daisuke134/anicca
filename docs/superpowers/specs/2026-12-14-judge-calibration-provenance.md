# R-11 | Verify calibration eligibility

The roadmap requires consented real traces. A human label describes the
annotator, not the origin of the trace. An opaque string alone provides
no provenance. For nonempty inputs, check every label at scoring time
against the same current private v2 journal export as R-10. Rely on that
export for research consent, person-wide withdrawal, availability, conflict
handling and explicit exclusion of synthetic cases. Reject the entire batch
if a key is unmatched, including after withdrawal. No fallback to other
data sources. Empty input remains insufficient. A missing journal with
nonempty input is unverifiable and must not score.

Use the SHA-256 digest of the compact JSON pair [person_id, case_id] (UTF-8
with ASCII escapes) as trace_id, computed inside the trusted environment by
trace_key. Do not copy raw ids or trace text to labels, diagnostics or reports.
Each trace may be labelled once per failure mode. Apply the same validation
in the Python gate and CLI. Each of dev and test needs at least 30 human
passes and 30 failures per mode. Score the 0.85 threshold on test only.

Run python -m evals.promptfoo.judge_calibration_gate LABELS --journal JOURNAL
with authorized private files. Legacy ids cannot be verified by guessing
the subject. A trusted journal and independently collected human labels
remain prerequisites. This check cannot authenticate either file or prove
the held-out split has never been inspected.

Keep the source journal and labels read-only, including when output is an
alias of either file. Reject duplicated JSON fields before parsing a verdict.

## Keep test scores sealed during collection

Check the human label counts across all 12 cells (three modes, dev and
test, pass and fail) before computing any test scores. If even one cell
is short, return `insufficient` (CLI exit 2). For every mode, report only
`n_pass` and `n_fail` under `test` and omit the mode's `passes` verdict.
Keep dev diagnostics and per-mode sample sufficiency available. Once all
cells qualify, report the existing test metrics and verdicts unchanged.

## Independent collection and final scoring

Keep the human and model files separate inside the authorized environment.
Run `python -m evals.promptfoo.judge_calibration_gate HUMAN --journal JOURNAL --counts-only`
while collecting. HUMAN uses the existing human fields without `judge_pass`.
Recheck consent, reject any model verdict, and report only counts by mode
and split. Even when all 12 cells reach 30, this command must never run
the scorer. Exit 2 means insufficient and 0 means ready for a separate
evaluation, never a passed model. A missing input is not an empty batch.

For the single final evaluation, replace `--counts-only` with
`--judge-labels MODEL`. Each MODEL row contains exactly `trace_id`,
`failure_mode`, boolean `judge_pass` and a nonempty `judge_profile_id`
identifying the frozen model, prompt and rubric. Require one profile per
mode and exactly one verdict per human trace and mode, independent of
file order. Reject extra, missing or repeated verdicts without exposing
identifiers. Never persist a joined label file. The existing joined-file
command remains valid. Keep all input files read-only.

Operators still verify independent human authorship, pre-registration of
the profile and one-time use of the held-out split. The command validates
the shape and consistency of the files and cannot establish those facts.
