# R-10 → R-19 · Read-only source audit

[The joint gate](2026-12-14-r19-evidence.md) requires real, linked benefit
outcomes against a control. The three current producers cannot supply this
contract. Report what each source can support and keep R-19 on hold.
Target zero promotion claims from the native wire fixtures.

Run `python3 -m models.manager.eval.r19_source_audit --ios-journal JOURNAL --comedy-audit AUDIT --live-jsonl TELEMETRY`.
Paths are independently optional. Exit 3 means HOLD. No defaults point to
live data. Report missing or malformed inputs separately from an observed
empty source. Never print input values, private identifiers or free text.

- iOS. Reuse the R-10 exporter under a shared journal lock so withdrawal,
  conflicts and synthetic exclusions apply. Join only surviving decisions
  to the original consent version. V13 ConsentView and DecisionRecorder
  define `research-v1-2026-12-11` for research on intervention timing,
  replies and goal completion. Count this scope only. Exclude unknown
  versions. Neither simulation permission nor this version authorizes new
  self-report collection. Report deterministic assignment separately.
- Comedy. Consume only the aggregate `audit_blind_ballots.py` JSON. Count
  synthetic and unverified human-declared preferences separately. The
  [iOS comedy spec](2026-12-14-ios-chat-comedy.md) keeps self-ratings local.
- YouTube Live. Read `export_zero_pii_jsonl` decision/outcome records,
  pair by window and explicit matching synthetic flag, and identify the
  10–60 second audience proxy. A non-dry-run flag is not authenticated
  evidence. A laugh, retention change, or preference is not individual
  participant benefit. Do not produce DR rows or modify any source.

Current inputs cannot estimate the [30-minute primary outcome](2026-12-14-manager-intervention-learning.md).
A new independently validated study protocol would be required before
adding another version. This audit never authorizes ingestion or promotion.
