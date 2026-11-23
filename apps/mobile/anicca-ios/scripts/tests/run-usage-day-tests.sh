#!/usr/bin/env bash
set -euo pipefail
app_root="$(cd "$(dirname "$0")/../.." && pwd)"
test_dir="$(mktemp -d)"
trap 'rm -rf "$test_dir"' EXIT
swiftc "$app_root/aniccaios/Services/UsageDayStore.swift" \
  "$app_root/scripts/tests/UsageDayStoreTests.swift" -o "$test_dir/usage-day-tests"
"$test_dir/usage-day-tests"
