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

# Film the whole run, so the flow can be watched and not only seen in stills.
UDID=$(xcrun simctl list devices available | grep -F "${SIM} (" | head -1 | grep -oE '[0-9A-F-]{36}')
xcrun simctl boot "$UDID" 2>/dev/null || true
xcrun simctl bootstatus "$UDID"
xcrun simctl io "$UDID" recordVideo --codec h264 --force "$PROOF_DIR/flow.mp4" &
FILM=$!

set +e
xcodebuild test \
  -project aniccaios.xcodeproj \
  -scheme aniccaios \
  -destination "platform=iOS Simulator,id=${UDID}" \
  -parallel-testing-enabled NO \
  -only-testing:aniccaiosTests/LetGoCourseTests \
  -only-testing:aniccaiosUITests/LetGoStoreKitTests \
  -only-testing:aniccaiosUITests/PaywallStoreKitScreenshotTests \
  -resultBundlePath "$PROOF_DIR/PaywallStoreKit.xcresult" \
  CODE_SIGNING_ALLOWED=NO
status=$?
set -e
kill -INT "$FILM" 2>/dev/null || true
wait "$FILM" 2>/dev/null || true
cp -f "$PROOF_DIR/flow.mp4" paywall-proof/ 2>/dev/null || true
cp -f "$PROOF_DIR"/*.png paywall-proof/ 2>/dev/null || true
echo "xcodebuild status=$status"
exit "$status"
