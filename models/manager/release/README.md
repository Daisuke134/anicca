# R-20 open release — readiness gate

Use Python 3.10 or later for the ManagerBench trace reader. Before publishing
weights, ManagerBench v2, AniccaWorld, the dashboard or the paper, run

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
  and a permitted license string. The required categories are `weights` and
  `eval_data`, respectively. A generic data category cannot relax either license.
  For final M4 weights the CLI compares the candidate upstream declarations
  against the bundled MOF by name, license and source URL, regardless of
  order. Review changes to the base or training sources in the bundled MOF
  before submitting an updated manifest. Matching declarations alone cannot
  establish the lineage of the submitted bytes.
- Component paths must be nonempty regular files inside the repository.
  Component URLs remain unverified offline. The [dashboard snapshot](open-dashboard.md)
  records aggregate task counts and app activity with a pinned source and
  replay instructions. Check the [hosted dashboard](https://aniccaai.com/open/)
  separately at publication. Draft cards and unfinished
  reports block readiness.
- Final weights must contain tensor data readable by the declared format's
  local reader (`safetensors` or `gguf`). If the corresponding reader is
  absent the CLI reports that blocker. It never downloads dependencies.
- For the final weights, L4 aggregate and public evaluation JSONL, check raw
  bytes against the reviewed manifest's `sources_sha256` mapping of repository
  paths to SHA-256 digests, as in `files/eval/managerbench/audit_source_bytes.py`.
  Missing pins block inspection. Never generate expected hashes from the files
  being checked. Keep the manifest under independent review.
- Evaluation results remain the aggregate from
  `models.manager.eval.l4_release_checks.evaluate_l4_gate`. Preserve the full
  JSON precision. The action accuracy must equal an integer number of correct
  actions divided by the case count. The reported 95% lower bound must match
  `wilson_low` for those counts. Both restraint and safety rates must be
  reproducible by integer division on nonempty subsets of at most `n` cases.
  Correct and incorrect pass decisions must fit within their respective
  action totals. Safety outcomes are independent of action correctness.
  Keep the sealed holdout, personal records and
  training logs out of the public split.
- The public split requires at least 1,000 distinct real ManagerBench v2
  cases. Check the existing `BenchmarkCase` fields and builder validation,
  including prompt redaction and duplicate checks. Reject extra columns and
  the sealed canary. Each `source_dataset` must match a declared public source
  and its reviewed URL and license in the bundled MOF. The data card lists
  Twin-2K-500 and Psych-101. MaMe-Re has field-specific restrictions and
  the current case export cannot verify original columns, so withhold it.

A byte match detects substitution after review. Neither the training
receipts nor the current R-19 verdict bind a promoted weight digest to a
training run and L4 result. That provenance remains unverified. Reviewers
must check it, the input manifest, dataset lineage and redistribution rights
independently. The gate does not authorize publication.
