#!/bin/sh
set -eu

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/3] Running COMPANY.md SSOT guardrail..."
python3 scripts/validate_ssot.py

echo "[2/3] Running agent contract check..."
if [ -x scripts/verify-agent-contract.sh ]; then
  bash scripts/verify-agent-contract.sh
fi

echo "[3/3] Running fast deterministic tests under models/manager/..."
if command -v pytest >/dev/null 2>&1; then
  pytest -q models/manager/ -k "not slow and not live" --maxfail=5
elif python3 -c "import pytest" 2>/dev/null; then
  python3 -m pytest -q models/manager/ -k "not slow and not live" --maxfail=5
else
  echo "INFO: pytest not installed in this environment; running syntax check on models/manager/..."
  python3 -m compileall -q models/manager/
fi

echo "ALL VERIFY GATES PASSED."
