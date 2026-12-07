#!/usr/bin/env bash
# Verification-only. Run from apps/mobile/anicca-ios inside a throwaway CI checkout. Never run on a working copy you keep.
set -euo pipefail
cp maestro/v13-live-capture/verify-mock/VerifyMockOffering.swift aniccaios/Services/VerifyMockOffering.swift
python3 - <<'PY'
p = "aniccaios/Services/SubscriptionManager.swift"
s = open(p, encoding="utf-8").read()
old = "    func refreshOfferings() async -> Bool {\n"
assert old in s, "refreshOfferings signature not found"
s = s.replace(old, old + "        if VerifyMockOffering.install() { return true }\n", 1)
open(p, "w", encoding="utf-8").write(s)
PY
echo "paywall mock: ON (verification-only offering; real layout, stand-in StoreKit products)" >> config-source.txt
