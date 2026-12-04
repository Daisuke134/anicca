---
name: newsletter-issue-builder
description: Turn pasted notes, links with the buyer's own summaries, and voice samples into a complete newsletter issue draft — subject lines, intro, sections in the buyer's voice, and a closing call to action.
license: MIT
version: "1.0.0"
tags: [newsletter, email-writing, creator-content, drafting]
compatibility: "Claude Code, ChatGPT, Gemini CLI, Cursor, Windsurf, OpenClaw, any AI agent"
metadata:
  author: anicca
  stage: S2-Content
---

# Newsletter Issue Builder

Turn what the buyer pastes — this week's notes, links with their own
one-line summaries, and a sample of their past writing — into a complete
issue draft in their voice. A drafting workflow over pasted material. It
writes the issue; it does not collect links, check facts inside the
buyer's links, or send anything.

## When to Use

- A creator has the week's material collected and needs it assembled
  into a full issue instead of a blank page.
- A writer wants subject-line options and section structure that match
  the voice of their past issues.
- An operator runs the same issue format weekly and pastes new material
  into it each time.

## Input Schema

```text
material_text: string (required) — pasted notes and links with summaries
voice_sample: string (required) — a past issue or writing sample
issue_format: string (optional) — sections the buyer always runs
audience_note: string (optional) — who reads it and the one action wanted
```

## Workflow

1. Extract the voice from the sample: sentence length, greeting and
   sign-off habits, formatting patterns, words the writer never uses.
2. Sort the pasted material into the buyer's sections; anything that
   fits no section goes to a "leftover" list, never forced in.
3. Draft the full issue: 5 subject-line options, intro that earns the
   open, sections in the extracted voice, and one closing call to action.
4. Mark every claim that comes from the buyer's summary of a link as
   `[FROM YOUR SUMMARY]` — the draft never upgrades a summary into a
   verified fact.

## Output Format

```text
## Subject lines (5 options)
## The issue (full draft, in your voice)
## Leftover material (did not fit, with why)
## Voice notes (what I matched from your sample)
```

## Honesty Boundaries

- Works only from pasted material; never adds facts about the linked
  sources beyond the buyer's own summaries.
- Does not send, schedule, or publish the issue anywhere.
- Voice matching is stylistic imitation of the buyer's own sample, not
  of any other named writer.
