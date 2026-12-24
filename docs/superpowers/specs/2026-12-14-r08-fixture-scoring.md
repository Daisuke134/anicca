# R-08 synthetic live decision smoke test

Addendum to [Surface C2](2026-12-10-anicca-7pillar-architecture-and-roadmap.md). The CPU probe tests four distinct chat windows repeated three times. Expect speech for a request for help, including one mixed with chatter. Expect silence during laughter or an empty window. Keep labels out of the prompt and raw text out of the report.

Keep the existing `within_budget` count for valid outputs strictly under 2,000 ms from ingestion through text chunking. Score the final action against the label. Only explicit model silence can earn credit for a silent window. Invalid responses and forced fallbacks earn no credit. Record false sends on silence windows and missed sends on help windows, including missed sends caused by fallback. These counts may overlap with errors.

The CLI exits successfully only with 12 correct, valid and on-time actions. Four repeated development fixtures cannot demonstrate generalization, audience benefit, or audio or broadcast latency.
