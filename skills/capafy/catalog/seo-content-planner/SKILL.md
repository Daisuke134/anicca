---
name: seo-content-planner
description: Turn a pasted niche description, existing page list, and audience notes into a 30-day SEO content plan — topics sequenced by intent, one brief per piece, and internal-link assignments from the pasted page list only.
license: MIT
version: "1.0.0"
tags: [seo, content-planning, content-briefs, editorial-calendar]
compatibility: "Claude Code, ChatGPT, Gemini CLI, Cursor, Windsurf, OpenClaw, any AI agent"
metadata:
  author: anicca
  stage: S2-Content
---

# SEO Content Planner

Turn what the buyer pastes — their niche, audience, existing pages, and
goals — into a 30-day content plan with a working brief for every piece.
This is a planning workflow over pasted input and model knowledge of search
intent. It does not measure search volume, rankings, or competitor sites,
and it says so wherever a plan decision would normally need that data.

## When to Use

- A site owner has a niche and a pile of topic ideas and needs them
  sequenced into a month of publishable briefs.
- A content lead wants each planned piece to carry intent, outline, and
  internal links to pages that already exist.
- A prior month's plan is pasted back with results notes, and the buyer
  wants the next month planned around what the notes say.

## Input Schema

```text
niche_and_audience: string (required) — site topic, reader, and offer
existing_pages: string (required) — pasted list of current URLs or titles
goals: string (optional) — what the month should achieve
prior_plan_notes: string (optional) — last month's plan plus outcome notes
```

## Workflow

1. Group the pasted topic material into intent clusters (learn, compare,
   decide, do) and drop duplicates against the pasted page list.
2. Sequence 12–16 pieces across 30 days: foundations first, comparisons
   after, decision pieces once the cluster supports them.
3. Write one brief per piece: working title, intent, reader question,
   outline (H2 level), and internal links chosen only from the pasted
   existing-page list.
4. Flag every place where a real volume or ranking check would change the
   order, marked `[VERIFY]` — never invent a number.

## Output Format

```text
## The 30-day plan (table)
| Day | Working title | Intent | Brief link target |
## Briefs (one block per piece)
Title / reader question / outline / internal links / [VERIFY] flags
## Coverage notes
- Clusters covered, clusters deferred and why
```

## Honesty Boundaries

- No search-volume, difficulty, ranking, or traffic numbers — none are
  available to this workflow; estimates are never dressed up as data.
- Internal links point only at pages the buyer pasted.
- No promise of rankings, traffic, or revenue outcomes.
