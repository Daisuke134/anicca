# R-11 | Verify calibration eligibility

The roadmap requires consented real traces. A human label describes the
annotator, not the origin of the trace. An opaque string alone provides
no provenance. For nonempty inputs, check every label at scoring time
against the same current private v2 journal export as R-10. Use its strict
record validation (require_decisions=True) before displaying review material,
counting labels or scoring. Reject malformed consent and assignment fields
even when a matching delivery event exists. A sender receipt alone cannot
supply a v2 decision or permission to review text. Every label, including
independent and joined files without cards, requires a treated decision
with a linked in-window delivery event. Reject controls, missing delivery
and pre-decision events before counting or scoring. The participant's
device reports the event. It does not independently verify exposure or
authorize text review. For independent files the custodian must verify
current separate permission before use. Rely on that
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

Keep the trace hash assignment fixed. Within one submitted batch, use the
trusted journal to reject a person appearing in more than one of train,
dev and test, including across modes. Check before counting or scoring,
and check new cards against confirmed votes before display and save.
Reject the whole affected batch without printing identifiers or moving
traces between splits. Repeated cases in a single split are allowed.
The custodian still audits identity and leakage across separate batches.
See [grouped validation](https://scikit-learn.org/stable/modules/cross_validation.html#group-k-fold).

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

## Supervised blind collection on a private terminal

Research consent for decision metadata does **not** authorize text review.
The v2 journal excludes message text. Neither an action category nor an
engagement event reconstructs an answer. Without separately authorized,
de-identified review material, do not run collection. In the trusted
environment the custodian verifies the exact delivered response, current
review permission and its expiry, independent expert identity, blind
assignment, and the fixed rubric before preparing a private CARDS JSONL.
A file cannot attest those facts. Do not copy journal rows into CARDS.

Each card has exactly trace_id (from trace_key), failure_mode, labeler_id
(opaque reviewer code), context, response, rubric, review_allowed (true)
and expires_at (Unix seconds). One assignment per trace and mode.
Use one fixed rubric text per failure mode across all traces and reviewers
in CARDS. If multiple languages are needed, use the same approved multilingual
rubric for that mode. Reject mixed criteria before display, counting or
scoring. Other modes can have different criteria. Omit
identities, model hints, splits, outcomes and scores. Keep files outside
the repository. Never send them to reviewers. Use an unrecorded supervised
terminal without shell or file access for the reviewer.

Run the existing gate with HUMAN --journal JOURNAL --review-cards CARDS
--reviewer CODE to present only assigned material in random order. Require
a live terminal and a separate confirmation for each binary decision.
Skipping or quitting is not a failure label. Keep confirmed rows only, in
a private resumable HUMAN file. No aggregate or verdict during collection.
Reject unconfirmed deliveries, revoked or expired permissions, duplicate
assignments and changed content. Context and response must agree across
modes for each trace. Recheck before display, on resume and before save.
Set the cards file mode to 0600. Close the private terminal after each
session and do not retain its scrollback. Session exit 0 is never a pass.
Use --review-cards CARDS again with --counts-only and --judge-labels MODEL
to verify current approvals and the binding of confirmed decisions to cards.
Exclude withdrawn rows in the trusted environment before resuming. Never
edit source files to force acceptance. The custodian still audits independence,
split leakage and one-time use of the held-out set.
