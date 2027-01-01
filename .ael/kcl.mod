[package]
name = "life_manager"
edition = "v0.13.3"
version = "0.1.0"

[dependencies]
ael = { path = ".gen/ael" }
packs = { path = ".gen/packs" }

[ael]
ignore = [".agents/**", ".anicca-keep", ".claude/**", ".codegraph/**", ".devpost-hackathon-state.json", ".dockerignore", ".env.example", ".git/**", ".gitattributes", ".githooks/**", ".github/**", ".gitignore", ".gitleaks.toml", ".gitleaksignore", ".oss-self-contained-baseline.json", ".pii-shape-allowlist", ".ralph/**", ".superpowers/**", ".vcsdd/**", "AGENTS.md", "BOOTSTRAP.md", "CANONICAL-SOURCES.md", "CHANGELOG.md", "CLAUDE.md", "CONTRIBUTING.md", "DESIGN.md", "GOAL-sprint-4-M1-M2.md", "HEARTBEAT.md", "IDENTITY.md", "LICENSE", "MEMORY.md", "README.ja.md", "README.md", "REVIEW.md", "SECURITY.md", "SOUL.md", "START-HERE.md", "THESIS.md", "THIRD_PARTY_NOTICES.md", "TOOLS.md", "adapters/**", "apps/**", "benchmarks/**", "bin/**", "comedy/**", "completions/**", "config/**", "control-room/**", "devpost-submission.md", "docs/**", "evals/**", "execution-notes-self-improve.md", "files/**", "fundraising/**", "hermes-plugin/**", "identity/**", "install.sh", "integrations/**", "ledger/**", "loops/**", "marketing/**", "nixpacks.worker.toml", "ops/**", "package-lock.json", "package.json", "plugins/**", "products/**", "railway.worker.toml", "requirements-ci.txt", "requirements-runtime.txt", "runtime/**", "scratch_login_9228_filled.png", "scratch_step1.png", "scratch_step2.png", "scripts/**", "services/**", "skills/**", "skills-lock.json", "specs/**", "start-local.sh", "state/**", "team/**", "team-outbox/**", "templates/**", "test/**", "tests/**", "tools/**", "vendor/**", "videos/**", "winning-muse/**", "models/manager/README.md", "models/manager/eval/**", "models/manager/graph/**", "models/manager/posttrain/**", "models/manager/product/**", "models/manager/release/**", "models/manager/v0/**", "models/shared/**", "agent-os/**"]
