#!/bin/sh
set -eu

# Team-wide pstack bootstrap for Anicca agents (Claude Code, Codex, Cursor, OpenCode, Pi, Antigravity)
# Source: https://github.com/backnotprop/pstack (MIT mirror of cursor/plugins/pstack)

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN=1
fi

run_cmd() {
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

echo "=== Anicca Team pstack Setup ==="
if command -v npx >/dev/null 2>&1; then
  run_cmd npx --yes skills add backnotprop/pstack
else
  echo "WARN: npx not found; install Node.js 20+ to install backnotprop/pstack via skills CLI." >&2
fi

if command -v agy >/dev/null 2>&1; then
  run_cmd agy plugin install https://github.com/backnotprop/pstack
else
  echo "INFO: agy (Antigravity CLI) not present on this host; skipping Antigravity plugin install."
fi

echo "=== Verifying project-local skill (skills/verify-anicca) ==="
test -f skills/verify-anicca/SKILL.md
test -f skills/verify-anicca/agents/openai.yaml
test -f scripts/verify_anicca.py
echo "OK: pstack team foundation files verified."
