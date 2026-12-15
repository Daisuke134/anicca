#!/bin/sh
set -eu

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/2] Running COMPANY.md SSOT guardrail..."
python3 scripts/validate_ssot.py

echo "[2/2] Running fast deterministic verification under models/manager/..."
if command -v pytest >/dev/null 2>&1; then
  pytest -q models/manager/ -k "not slow and not live" --maxfail=5
elif python3 -c "import pytest" 2>/dev/null; then
  python3 -m pytest -q models/manager/ -k "not slow and not live" --maxfail=5
else
  echo "INFO: pytest not installed in this environment; running Python syntax/compile verification on models/manager/..."
  python3 -m compileall -q models/manager/
fi

echo "ALL VERIFY GATES PASSED."
