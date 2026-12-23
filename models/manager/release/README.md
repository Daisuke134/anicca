# R-20 open release — readiness gate

Before anything is published (weights, ManagerBench v2, AniccaWorld, dashboard, paper), run:

```
python3 -m models.manager.release.release_gate --strict
```

It reads `mof.json` (every component with its own license, per the Model Openness Framework), checks the model card metadata and sections (Hugging Face release checklist), upstream licenses, safetensors format, and that R-19 has passed in `docs/superpowers/specs/roadmap-status.json`. `READY_FOR_OWNER_PUBLISH` means ready for the publish step only; the publish itself is a public post.

Both CLI modes perform the same offline checks. A blocked report exits 2
with `--strict`. The Python helper checks MOF metadata by default. Call it
with `inspect_artifacts=True` to apply the CLI checks as well.

- R-19 must occur once with a JSON boolean `true`. Duplicate JSON keys and
  duplicate component names cannot override a failed check.
- The final weights and public evaluation data in this release derive from
  third-party sources listed in `mof.json`. For each of these components,
  `upstream` must be a nonempty list of objects with a nonblank source name
  and a permitted license string. The gate checks declared entries only.
  Reviewers must still confirm the list covers all sources and usage terms.
- Component paths must be nonempty regular files inside the repository.
  Component URLs, including the dashboard URL in the current plan, remain
  unverified offline. Use a local release snapshot for offline review and
  verify the hosted deployment separately. Draft cards and unfinished
  reports block readiness.
- Final weights must contain tensor data readable by the declared format's
  local reader (`safetensors` or `gguf`). If the corresponding reader is
  absent the CLI reports that blocker. It never downloads dependencies.
- Evaluation results use the aggregate output of
  `models.manager.eval.l4_release_checks.evaluate_l4_gate`. The public
  ManagerBench v2 file must contain at least 1,000 distinct JSONL
  `case_id` values with nonempty prompts and explicit `is_synthetic: false`.
  Keep sealed cases and private user records out of the release.

These checks do not establish weight provenance, prove the evaluation was
independent, authorize redistribution or publish any content.
