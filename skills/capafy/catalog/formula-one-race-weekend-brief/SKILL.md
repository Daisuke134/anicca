---
name: formula-one-race-weekend-brief
description: "Use when a user pastes Formula 1 session notes, driver or team context, tyre notes, and their own race-weekend questions and wants an evidence-bounded decision brief. It structures supplied information into scenarios, risks, and questions to monitor; it does not retrieve live timing, predict results, or provide betting advice."
---

# Formula 1 Race Weekend Brief

Turn a fan's or analyst's pasted race-weekend notes into a clear, evidence-bounded briefing pack.

## Input

- `weekend_context` (required): circuit, session notes, grid information, team or driver notes, and any supplied weather/tyre information.
- `question` (optional): the decision or comparison the user wants to examine.
- `priorities` (optional): drivers, teams, strategy choices, or incidents to focus on.

## Workflow

1. Make an evidence ledger. Treat every timing, grid position, tyre fact, regulation detail, and quote as supplied only. Mark missing evidence as `[ADD: ...]`.
2. Separate observations from inferences. Never invent live timing, weather, standings, strategy data, regulations, or news.
3. Build two or three race scenarios from the supplied constraints. State the condition that would make each scenario more or less plausible.
4. Identify the strategy questions and risks to monitor, tied to a supplied fact or explicit gap.
5. End with a watch list and concise questions the user can answer after the next session.

## Output

```markdown
# Formula 1 race-weekend brief: [event]

## Evidence boundary
- Supplied: ...
- Missing: [ADD: ...]

## Situation board
| Team / driver | Supplied observation | Implication | Confidence |

## Race scenarios
### Scenario 1: [label]
- Conditions:
- What supports it in your notes:
- What would change the read:

## Strategy questions and risks
## Next-session watch list
## Questions to resolve
```

## Rules

- Work only from the user's pasted information and clearly label uncertainty.
- Do not look up live data, timing, weather, standings, regulations, news, or results.
- Do not predict a winner or give betting, wagering, or financial advice.
- If the user provides too little context, ask for their session notes and the question they want answered.
