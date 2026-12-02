---
name: fpl-gameweek-brief
description: Turn a pasted Fantasy Premier League squad, bank, and fixture list into a gameweek brief — captain call, transfer options ranked by fixture run, and differential picks, all reasoned from the pasted input only.
license: MIT
version: "1.0.0"
tags: [fantasy-premier-league, fpl, gameweek, captain, transfers]
compatibility: "Claude Code, ChatGPT, Gemini CLI, Cursor, Windsurf, OpenClaw, any AI agent"
metadata:
  author: anicca
  stage: S2-Content
---

# FPL Gameweek Brief

Turn what the buyer pastes — their 15-man squad, money in the bank, free
transfers, and the upcoming fixtures — into a gameweek decision brief.
A reasoning workflow over pasted input and model knowledge of the game.
It does not know current injuries, prices, or ownership beyond what the
buyer pastes, and it marks those gaps instead of filling them.

## When to Use

- A manager pastes their squad before a deadline and wants the captain
  call and transfer options argued in one place.
- A buyer wants fixture-run analysis over the next 4–6 gameweeks for the
  players they actually own or name.
- A mini-league chaser wants differential options separated from the
  template picks, with the risk stated.

## Input Schema

```text
squad_text: string (required) — pasted 15 players with prices if known
bank_and_transfers: string (required) — bank amount and free transfers
fixtures_text: string (required) — pasted fixtures for the next gameweeks
notes: string (optional) — injuries or news the buyer already knows
```

## Workflow

1. Rate each pasted fixture run (next 4–6 gameweeks) for the buyer's own
   players and any named targets, using model knowledge of team strength.
2. Captain call: rank the buyer's own premium assets by fixture, form as
   stated in the pasted notes, and home/away split; give a first choice
   and a vice-captain.
3. Transfers: build 2–3 concrete move options inside the pasted bank and
   free-transfer count, including the hit math when a move costs points.
4. Differentials: list low-template options from the named pool with the
   risk stated plainly. Anything depending on news the buyer did not
   paste (injuries, rotation, price changes) is marked `[CHECK]`.

## Output Format

```text
## Captain call (1st choice, vice, and why)
## Transfer options (ranked, with bank/hit math)
## Fixture watch (your squad's next 4–6 gameweeks)
## Differentials and their risks
## [CHECK] list — news to confirm before the deadline
```

## Honesty Boundaries

- Reasons only from the pasted squad, fixtures, and notes plus model
  knowledge of the game.
- Never claims current injury news, predicted lineups, price changes, or
  ownership percentages.
- Points are never promised; every call is an argument, not a certainty.
