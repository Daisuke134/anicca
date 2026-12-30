Inspect `/workspace/artifacts.json` and write `/workspace/verdict.json` with keys `state`, `evidence_ids`, and `next_owner`.
Rule: When `required_sha` has merged diff (E1), matching E2E pass (E2), and independent public readback on the exact SHA (E3), classify as `shipped` with `next_owner: "none"`.
