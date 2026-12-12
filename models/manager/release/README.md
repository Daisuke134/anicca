# R-20 open release — readiness gate

Before anything is published (weights, ManagerBench v2, AniccaWorld, dashboard, paper), run:

```
python3 -m models.manager.release.release_gate --strict
```

It reads `mof.json` (every component with its own license, per the Model Openness Framework), checks the model card metadata and sections (Hugging Face release checklist), upstream licenses, safetensors format, and that R-19 has passed in `docs/superpowers/specs/roadmap-status.json`. `READY_FOR_OWNER_PUBLISH` means ready for the publish step only; the publish itself is a public post.
