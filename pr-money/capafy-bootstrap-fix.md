Summary of capafy-autopublish bootstrap fix

What I changed:
- `skills/capafy-autopublish/scripts/publish_prepare.sh`
  - Validate `SKILL.md` frontmatter using `yaml.safe_load` and fail loudly if invalid.
  - Generate `AGENTS.md`, `SOUL.md`, and `IDENTITY.md` in the copied workspace (`$WS/skills/$SKILL_NAME`) derived from SKILL.md frontmatter and the listing title.
  - Delete any `BOOTSTRAP.md` to avoid OpenClaw default bootstrap text.
  - Set OpenClaw runtime config to skip bootstrap (see below).
- `skills/capafy-autopublish/scripts/build_config.py`
  - Added model mapping for "Gemini 3.5 Flash Lite": `google/gemini-3.5-flash-lite`.
  - Added HOSTED_MAX_TOKENS entry for the new model (8192).
- `skills/capafy-autopublish/test/test_publish_prepare_writes_bootstrap_files.py`
  - New test that runs `publish_prepare.sh` into a temporary CAPAFY_PUBLISH_HOME and asserts that `AGENTS.md`, `SOUL.md`, and `IDENTITY.md` were created, `BOOTSTRAP.md` is absent, and `openclaw.json` contains `skipBootstrap`.

Notes:
- The script now writes OpenClaw runtime config with `agents.defaults.skipBootstrap = true` into `$CAPAFY_PUBLISH_HOME/.openclaw/openclaw.json` so the packaged agent does not run the first-run BOOTSTRAP ritual.
- The SKILL.md frontmatter validation uses `yaml.safe_load` and requires `name` and `description` fields.

Files changed are in the workspace; a patch file has been written at `pr-money/capafy-bootstrap-fix.patch` inside this repo.
