# Maritime AI Interview -> Synthetic Persona (Piece 1)

Short, adaptive 5-8 minute mobile interview protocol ("the app for the hard days", EN + JA) inspired by Park et al. 2024's semi-structured interview method, paired with a pure-Node persona builder that feeds Anicca's per-user simulator.

## Files
- `questions.json`: 10 core questions with stable option IDs aligned to iOS on-device axes and adaptive follow-up prompts.
- `persona.js`: `loadQuestions()`, `buildPersona()`, `toSimProfile()`, and `interventionKinds()`.
- `persona.test.js`: `node:test` verification suite.

## Pipeline
```text
interview (questions.json)
  -> buildPersona({ personId, answers, transcript })
  -> POST /chat { message, sim: { person_id, profile: toSimProfile(persona) } }
  -> simulate() decision + interventionKinds(persona)
```
`toSimProfile(persona)` maps `self_love -> confidence` and `procrastination -> self_doubt`, selects the first pain point as primary, passes `local_hour` through, and validates via `../sim/per-user-sim.js`.

## Privacy
- No names, emails, birth dates, or phone numbers are stored in the persona record.
- `life_story_summary` is trimmed to <= 500 chars and regex-redacted for emails and phone numbers.
- `consent.simulation` and `consent.research_data` default to `false` unless explicitly opted in.

## Disclaimer
Outputs of the downstream simulator are simulation hypotheses for selecting a candidate intervention, not measured effects on a human. Observed human outcomes are tracked separately.
