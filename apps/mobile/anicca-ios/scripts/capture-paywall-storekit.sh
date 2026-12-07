#!/usr/bin/env bash
# Launch the paywall through xcodebuild test so Anicca.storekit is applied.
# simctl install does not load a StoreKit configuration, which leaves the
# paywall on the offerings spinner.
set -euo pipefail
cd "$(dirname "$0")/.."

PROOF_DIR="${PAYWALL_PROOF_DIR:-/tmp/anicca-paywall-proof}"
mkdir -p "$PROOF_DIR" paywall-proof
export PAYWALL_PROOF_DIR="$PROOF_DIR"

SIM="${SIMULATOR_NAME:-}"
if [ -z "$SIM" ]; then
  # A tall phone keeps annual and monthly prices on the first screen.
  SIM=$(xcrun simctl list devices available | grep -E 'iPhone 16 Pro Max \(' | head -1 | sed -E 's/^ *([^(]+)\(.*/\1/' | sed 's/ *$//')
fi
if [ -z "$SIM" ]; then
  SIM=$(xcrun simctl list devices available | grep -m1 -oE 'iPhone [0-9A-Za-z ]+' | sed 's/ *$//')
fi
echo "simulator=$SIM proof=$PROOF_DIR"

set +e
xcodebuild test \
  -project aniccaios.xcodeproj \
  -scheme aniccaios \
  -destination "platform=iOS Simulator,name=${SIM}" \
  -only-testing:aniccaiosUITests/PaywallStoreKitScreenshotTests \
  -resultBundlePath "$PROOF_DIR/PaywallStoreKit.xcresult" \
  CODE_SIGNING_ALLOWED=NO
status=$?
set -e
cp -f "$PROOF_DIR"/paywall-ja.png "$PROOF_DIR"/paywall-en.png paywall-proof/ 2>/dev/null || true
echo "xcodebuild status=$status"
exit "$status"
