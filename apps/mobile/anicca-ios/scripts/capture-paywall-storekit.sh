#!/usr/bin/env bash
# Launch the paywall through xcodebuild test so Anicca.storekit is applied.
# simctl install does not load a StoreKit configuration, which leaves the
# paywall on the offerings spinner.
set -euo pipefail
cd "$(dirname "$0")/.."

base="${PAYWALL_PROOF_DIR:-/tmp/anicca-paywall-proof}"
mkdir -p "$base"
PROOF_DIR=$(mktemp -d "$(cd "$base" && pwd)/run.XXXXXX")
# xcodebuild strips TEST_RUNNER_ when forwarding variables to the test process.
export PAYWALL_PROOF_DIR="$PROOF_DIR" TEST_RUNNER_PAYWALL_PROOF_DIR="$PROOF_DIR"
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  echo "proof_dir=$PROOF_DIR" >> "$GITHUB_OUTPUT"
  if [ -f config-source.txt ]; then cp config-source.txt "$PROOF_DIR/"; fi
fi

suite=aniccaiosUITests/PaywallStoreKitScreenshotTests
if [ "${PAYWALL_TEST:-}" = prices ]; then
  tests=("-only-testing:$suite/testPaywallStoreKitScreenshotJA"
         "-only-testing:$suite/testPaywallStoreKitScreenshotEN")
elif [ -z "${PAYWALL_TEST:-}" ]; then
  tests=("-only-testing:$suite" "-skip-testing:$suite/testTrialPurchaseShowsItsDays")
else
  if [ "$PAYWALL_TEST" = testTrialPurchaseShowsItsDays ] && [ -z "${TEST_RUNNER_ANICCA_STOREKIT_TEST_USER_ID:-}" ]; then
    echo "StoreKit trial needs the dedicated RevenueCat test identity." >&2
    exit 2
  fi
  tests=("-only-testing:$suite/$PAYWALL_TEST")
fi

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
  "${tests[@]}" \
  -resultBundlePath "$PROOF_DIR/PaywallStoreKit.xcresult" \
  INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9 \
  INFOPLIST_KEY_POSTHOG_API_KEY=offline-qa-unassigned INFOPLIST_KEY_MIXPANEL_TOKEN=REPLACE_ME \
  CODE_SIGNING_ALLOWED=NO
status=$?
set -e
echo "xcodebuild status=$status"
if [ "$status" -ne 0 ]; then exit "$status"; fi

case "${PAYWALL_TEST:-}" in
  prices|"") languages="ja en" ;;
  testPaywallStoreKitScreenshotJA) languages=ja ;;
  testPaywallStoreKitScreenshotEN) languages=en ;;
  *) exit 0 ;;
esac
for lang in $languages; do
  if [ ! -s "$PROOF_DIR/paywall-$lang.png" ]; then
    echo "Missing paywall-$lang.png in $PROOF_DIR" >&2
    exit 1
  fi
done
