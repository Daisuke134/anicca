# Case 1 — three voices, one conflict

Input:
```
@alice (Mon): "Adding NVDA on the dip."
@bob (Mon): "Trimming semis here."
@carol (Tue): "NVDA is the only semi I would own."
@dave: "Rates decide everything this month." (no date given)
```

Expected output shape:
- Position map: NVDA positive alice + carol, negative bob (sector-level).
- Conflict flagged, not consensus.
- Thin spots: dave's post has no date — marked [UNVERIFIED] for timing;
  the rates claim is unattributed to any ticker position.
