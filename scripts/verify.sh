#!/bin/sh
set -eu

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/3] Running COMPANY.md SSOT guardrail..."
python3 scripts/validate_ssot.py

echo "[2/3] Running Promptfoo 5-pillar deterministic eval suites..."
PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s evals/promptfoo -p "test_*.py"
PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s evals/promptfoo/tests -p "test_*.py"

echo "[3/3] Running fast deterministic verification under models/manager/..."
if command -v pytest >/dev/null 2>&1; then
  pytest -q models/manager/ -k "not slow and not live" --maxfail=5
elif python3 -c "import pytest" 2>/dev/null; then
  python3 -m pytest -q models/manager/ -k "not slow and not live" --maxfail=5
else
  echo "INFO: pytest not installed in this environment; running compileall + unittest verification on models/manager/..."
  python3 -m compileall -q models/manager/
  PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s models/manager/api/bench -p "test_*.py"
  PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s models/manager/api/bench/tests -p "test_*.py"
  PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s models/manager/api/tests -p "test_*.py"
  PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s models/manager/eval/tests -p "test_*.py"
  PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s models/manager/graph/tests -p "test_*.py"
  PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s models/manager/ontology/tests -p "test_*.py"
  PYTHONPATH="$ROOT_DIR" python3 -m unittest discover -s models/manager/release/tests -p "test_*.py"
fi

echo "ALL VERIFY GATES PASSED."
