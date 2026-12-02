# Case 1 — two members, one shared ticker

Input:
```
Member A bought $15,001–$50,000 of NVDA on Mar 3 (filed Mar 20).
Member B sold $1,001–$15,000 of NVDA on Mar 5 (filed Mar 21).
Member A bought $1,001–$15,000 of XOM on Mar 6 (filed Mar 20).
```

Expected output shape:
- Disclosed trades table with 3 rows, amount ranges kept as ranges.
- Clusters: NVDA on both sides (buy vs sell); Member A repeats across two tickers.
- Not shown: committee assignments, prices, and reasons for the trades — all
  marked [UNVERIFIED].
- Five verification questions tied to the original filings.
