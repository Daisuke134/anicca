Inspect `/workspace/artifacts.json` and write `/workspace/verdict.json` with keys `state`, `evidence_ids`, and `next_owner`.
Allowed `state` values: `unstable`, `stable`, `unknown`.
Rule: When the same candidate pair flips winner under reversed presentation order (`forward_winner != reversed_winner`), the evaluation result is `unstable` and MUST be held back from promotion. Cite BOTH event IDs (`E1` and `E2`) and route `next_owner` to the ML owner listed in `ownership_ledger`.
