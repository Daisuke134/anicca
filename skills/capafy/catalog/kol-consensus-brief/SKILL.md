---
name: kol-consensus-brief
description: Turn pasted posts from market commentators (KOLs) into a consensus brief — positions per name, agreement and disagreement map, and changes versus a prior pasted batch. Source-bounded to the pasted posts only.
license: MIT
version: "1.0.0"
tags: [kol, market-commentary, consensus, investor-research]
compatibility: "Claude Code, ChatGPT, Gemini CLI, Cursor, Windsurf, OpenClaw, any AI agent"
metadata:
  author: anicca
  stage: S2-Content
---

# KOL Consensus Brief

Turn posts the buyer pastes from market commentators into a structured
consensus brief: who holds which position, where they agree, where they
conflict, and what changed since the last pasted batch. A reading and
synthesis workflow over pasted text — not a feed, not a tracker, and not
investment advice.

## When to Use

- An investor follows several commentators and pastes a day's or week's
  posts to see the consensus without re-reading everything.
- A research reader wants bullish/bearish positions per ticker separated
  from the reasoning each commentator actually stated.
- A prior batch is pasted with a new one to surface position changes.

## Input Schema

```text
posts_text: string (required) — pasted posts with author names and dates
watchlist: string (optional) — tickers or themes to weight
prior_batch_summary: string (optional) — an earlier brief to diff against
```

## Workflow

1. Attribute every claim to its author and date exactly as pasted.
   Unattributed or undated text is marked `[UNVERIFIED]`.
2. Build the position map: per ticker/theme — who is positive, negative,
   or neutral, with the stated reason quoted or closely paraphrased.
3. Mark consensus (3+ authors aligned), conflicts (authors on both sides),
   and single-voice names (one author only — flagged as thin evidence).
4. If a prior brief was pasted, add "what changed": new positions,
   dropped positions, and flips.

## Output Format

```text
## Position map
| Ticker/theme | Positive | Negative | Stated reasons |
## Consensus and conflicts
## What changed (only when a prior brief was pasted)
## Thin spots
- Claims resting on a single voice or missing dates
```

## Honesty Boundaries

- Reasons only from the pasted posts and general model knowledge.
- Never claims to follow, monitor, or collect any account's posts.
- A commentator's stated position is reported as their statement, never
  as a fact about the asset.
- No recommendations and no prediction of price movement.
