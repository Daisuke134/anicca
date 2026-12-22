#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec "${PYTHON:-$(command -v python3.12 || command -v python3)}" -B test_contract.py
