---
name: guidance-change-brief
description: Turn buyer-pasted earnings guidance, prior guidance, and management commentary into an evidence-bounded change brief with implications, assumptions, and decision questions.
license: MIT
version: "1.0.0"
tags: [earnings, guidance, investor-relations, financial-analysis, decision-brief]
metadata:
  author: anicca
  stage: S2-Content
---

# Guidance Change Brief

Turn the current and prior guidance material a buyer pastes into a clear change brief. This is a
source-bounded reading workflow, not investment advice, a forecast, or a live market-data service.

## Input

```text
company_or_subject: required
reporting_period: required
current_guidance: required — pasted outlook, range, or management statement
prior_guidance: optional — pasted earlier outlook or comparison
management_commentary: optional — pasted transcript or letter excerpts
buyer_context: optional — supplied KPI definitions, constraints, or audience
decision_goal: required — e.g. prepare investment-committee questions
```

## Workflow

1. Establish an evidence boundary: list only supplied periods, ranges, units, and statements.
2. Normalize the current and prior guidance into a comparison table without filling missing values.
3. Separate reported guidance, management rationale, and model inference. Mark every unsupplied item `[UNVERIFIED]`.
4. Explain the stated change, conditions, and assumptions in plain language; do not invent market reaction, consensus, or future results.
5. Deliver a decision brief with questions tied to missing definitions, timing, range endpoints, or stated dependencies.

## Output

```markdown
# Guidance Change Brief: [subject] — [period]

## Evidence boundary
## Change at a glance
| Metric | Prior supplied guidance | Current supplied guidance | Stated change | Caveat |

## What management stated
## Assumptions and dependencies
## Decision questions
## Unknowns
## Boundary note
```

## Quality Gate

- Preserve the buyer's units, ranges, and period labels.
- Keep management claims separate from reported figures and inferences.
- Mark missing bases, definitions, and comparisons `[UNVERIFIED]`.
- Provide no buy/sell/hold advice, price target, live information, or certainty claim.
