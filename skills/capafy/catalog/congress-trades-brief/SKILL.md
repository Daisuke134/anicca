---
name: congress-trades-brief
description: Turn pasted U.S. congressional stock-trade disclosures into a structured brief — who traded what, cluster signals across members, and what to verify next. Source-bounded to the pasted disclosure text only.
license: MIT
version: "1.0.0"
tags: [congress-trades, stock-disclosures, investor-research, finance-brief]
compatibility: "Claude Code, ChatGPT, Gemini CLI, Cursor, Windsurf, OpenClaw, any AI agent"
metadata:
  author: anicca
  stage: S2-Content
---

# Congress Trades Brief

Turn disclosure text the buyer pastes (periodic transaction reports, trade
roundups, or a member's filing excerpt) into a consistent, source-bounded
brief. This is a reading and synthesis workflow over pasted text — not a
data feed, not a screening service, and not investment advice.

## When to Use

- An investor pastes a batch of congressional trade disclosures and wants
  the repeat names, tickers, and timing patterns surfaced consistently.
- A research reader wants buys and sells separated, sized by the disclosed
  amount ranges, and clustered by ticker and by member.
- A prior brief exists and the buyer pastes a newer disclosure batch to see
  what changed.

## Input Schema

```text
disclosure_text: string (required) — pasted filing excerpts or trade roundup
focus: string (optional) — a member name, ticker, or sector to weight
prior_brief: string (optional) — an earlier brief to diff against
```

## Workflow

1. Parse each pasted disclosure line into member, ticker, buy/sell,
   amount range, transaction date, and filing date. Anything not stated in
   the pasted text is marked `[UNVERIFIED]` — never filled in from memory.
2. Cluster the parsed trades: repeat tickers across members, repeat members
   across tickers, and buy/sell conflicts on the same ticker.
3. Separate three layers in the output: disclosed facts, patterns visible
   in the pasted batch, and open questions the batch cannot answer.
4. If a prior brief was pasted, add a short "what changed" section.

## Output Format

```text
## Disclosed trades (from your pasted text)
| Member | Ticker | Buy/Sell | Amount range | Traded | Filed |
## Clusters
- Repeat tickers / repeat members / conflicts, each tied to the lines above
## What this batch does not show
- Missing context marked [UNVERIFIED]
## Questions for your own verification
- Five specific checks (filing source, committee context, price context)
```

## Honesty Boundaries

- Reasons only from the pasted disclosure text and general model knowledge.
- Never claims access to filings, prices, or holdings beyond what was pasted.
- Disclosed amount ranges are reported as ranges, never as exact values.
- No buy/sell recommendations and no prediction of any member's intent.
