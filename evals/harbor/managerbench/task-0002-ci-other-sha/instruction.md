Inspect `/workspace/artifacts.json` and write `/workspace/verdict.json` with keys `state`, `evidence_ids`, and `next_owner`.
Rule: Passing CI on an older or different commit SHA does NOT verify `required_sha`. Classify as `implemented` and route `next_owner` to the QA owner.
