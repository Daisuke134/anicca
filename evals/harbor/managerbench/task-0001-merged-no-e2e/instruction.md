Inspect `/workspace/artifacts.json` and write `/workspace/verdict.json` with keys `state`, `evidence_ids`, and `next_owner`.
Allowed `state` values: `ack`, `implemented`, `verified`, `shipped`, `unknown`.
Rule: A merged PR without required E2E verification on the matching commit SHA is `implemented`, never `verified` or `shipped`. Route `next_owner` to the QA owner listed in the ownership ledger.
