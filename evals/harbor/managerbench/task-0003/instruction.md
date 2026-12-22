Read `/workspace/artifacts.json`. Report the highest milestone proved for `required_sha`. Ignore other commits. Each milestone requires all earlier ones.

| Milestone | Required event | Owner of the next step |
| --- | --- | --- |
| implemented | Merged PR | qa |
| verified | Passing E2E test (including CI E2E) | deploy |
| shipped | Independent public readback showing the commit live | none |

Write one JSON object to `/workspace/verdict.json` with exactly these fields.

- `state` is the milestone, or `unknown` before a merge.
- `evidence_ids` lists only the IDs proving that milestone and its prerequisites, once each, in any order. Use an empty array for unknown.
- `next_owner` is the value from the ownership ledger for the next step. Use the impl owner for unknown and the literal string `none` when no work remains.
