#!/bin/bash
# Real Release screens on fresh simulators, with no live chat, purchase or share.
# Usage: scripts/capture-offline-screens.sh ja,en   (Configs/*.xcconfig must exist)
# Output: listing-offline/<lang>/*.png. Screens taken before a failure are kept.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${1:-}" =~ ^(ja|en|es|fr|de|pt-BR|ko)(,(ja|en|es|fr|de|pt-BR|ko))*$ ]] || { echo 'Expected ja, en, es, fr, de, pt-BR or ko, joined by commas' >&2; exit 2; }
IFS=, read -ra languages <<< "$1"
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/offline-screens.XXXXXXXX")
out=listing-offline
mkdir "$out"
git rev-parse HEAD > "$out/source.txt"
runtime=$(xcrun simctl list runtimes available --json | python3 -c '
import json, sys
print([x["identifier"] for x in json.load(sys.stdin)["runtimes"] if x["name"].startswith("iOS")][-1])')
# Offline SDK setup
# Only the temporary build uses loopback, including on an explicit flush.
cp -R . "$work/source"
python3 - "$work/source/aniccaios/Services/AnalyticsManager.swift" <<'PYTHON'
from pathlib import Path
import sys

source = Path(sys.argv[1])
code = source.read_text()
call = "Mixpanel.initialize(token: token, trackAutomaticEvents: false)"
if code.count(call) != 1 or code.count("Mixpanel.initialize(") != 1:
    sys.exit("Cannot isolate the offline SDK")
source.write_text(code.replace(call, call[:-1] + ', flushInterval: 0, serverURL: "http://127.0.0.1:9")'))
PYTHON
test_args=(-project "$work/source/aniccaios.xcodeproj" -scheme aniccaios -testPlan OnboardingTap
           -configuration Release -derivedDataPath "$work/build"
           -only-testing:aniccaiosUITests/OfflineScreensTests/testScreens
           -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO
           # The door to scenes that come days later. Only this test build has it.
           'OTHER_SWIFT_FLAGS=$(inherited) -D ELDER_SCENES'
           MARKETING_VERSION=1.13.0 CURRENT_PROJECT_VERSION=202612260900
           INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9
           INFOPLIST_KEY_POSTHOG_API_KEY=offline-qa-unassigned
           INFOPLIST_KEY_MIXPANEL_TOKEN=REPLACE_ME INFOPLIST_KEY_REVENUECAT_API_KEY=REPLACE_ME)
echo "Building for $runtime"
xcodebuild build-for-testing "${test_args[@]}" -destination 'generic/platform=iOS Simulator' -quiet > "$work/build.log" 2>&1 || { echo "::error::Offline build failed."; exit 1; }
app_plists=()
for plist in "$work"/build/Build/Products/*-iphonesimulator/*.app/Info.plist; do
  [[ -f "$plist" ]] || continue
  [[ "$(plutil -extract CFBundleIdentifier raw "$plist" 2>/dev/null)" == "ai.anicca.app.ios" ]] || continue
  app_plists+=("$plist")
done
[[ ${#app_plists[@]} == 1 ]] || exit 1
app_plist="${app_plists[0]}"
[[ "$(plutil -extract ANICCA_PROXY_BASE_URL raw "$app_plist")" == "http://127.0.0.1:9" ]] || exit 1
[[ "$(plutil -extract POSTHOG_API_KEY raw "$app_plist")" == "offline-qa-unassigned" ]] || exit 1
[[ "$(plutil -extract MIXPANEL_TOKEN raw "$app_plist")" == "REPLACE_ME" ]] || exit 1
[[ "$(plutil -extract REVENUECAT_API_KEY raw "$app_plist")" == "REPLACE_ME" ]] || exit 1

status=0
for lang in "${languages[@]}"; do
  # A fresh runner's first simulator can stall before the test starts. Retry only when
  # not one picture was taken; a failure inside the test is never repeated.
  for attempt in 1 2; do
    echo "Capturing $lang (attempt $attempt)"
    run="$work/$lang-$attempt"
    result="$run.xcresult"
    udid=$(xcrun simctl create "Screens-$lang-$attempt" com.apple.CoreSimulator.SimDeviceType.iPhone-15-Pro-Max "$runtime")
    trap 'xcrun simctl shutdown "$udid" >/dev/null 2>&1 || true; xcrun simctl delete "$udid" >/dev/null 2>&1 || true' EXIT
    xcrun simctl bootstatus "$udid" -b >/dev/null
    xcrun simctl status_bar "$udid" override --time '9:41' --batteryState charged --batteryLevel 100
    # The opening minutes as a video: a still picture cannot show whether the motion plays.
    xcrun simctl io "$udid" recordVideo --codec h264 "$run.mp4" >/dev/null 2>&1 &
    video=$!
    (sleep 420; kill -INT "$video" 2>/dev/null || true) >/dev/null 2>&1 &
    code=0
    TEST_RUNNER_ANICCA_SCREENS_LOCALE="$lang" xcodebuild test-without-building "${test_args[@]}" \
      -destination "platform=iOS Simulator,id=$udid" -resultBundlePath "$result" > "$run.log" 2>&1 || code=$?
    # Publish only assertion source line numbers, never raw test failure text.
    sed -nE 's@^.*ScreenshotTests\.swift:([0-9]+):.*error:.*@::error file=apps/mobile/anicca-ios/aniccaiosUITests/ScreenshotTests.swift,line=\1::Offline assertion@p' "$run.log"
    xcrun xcresulttool get test-results summary --path "$result" > "$run.json" 2>/dev/null || true
    xcrun xcresulttool export attachments --path "$result" --output-path "$run" >/dev/null 2>&1 || true
    kill -INT "$video" 2>/dev/null || true
    wait "$video" 2>/dev/null || true
    # Named screens only: the picture of the failure itself is not one of them.
    pictures=$({ grep -oE '"[0-9]{2}-[a-z-]+_[0-9]+_[^"]*[.]png"' "$run/manifest.json" 2>/dev/null || true; } | wc -l | tr -d ' ')
    if [[ $code == 0 || $pictures != 0 ]]; then
      container=$(xcrun simctl get_app_container "$udid" ai.anicca.app.ios data) &&
        python3 scripts/check-offline-screens-scenes.py "$container" "$lang" || status=1
    fi
    xcrun simctl shutdown "$udid" >/dev/null 2>&1 || true
    xcrun simctl delete "$udid" >/dev/null 2>&1 || true
    trap - EXIT
    echo "::notice::Offline screens ($lang) attempt=$attempt exit=$code pictures=$pictures seconds=$SECONDS"
    [[ $code != 0 && $pictures == 0 && $attempt == 1 ]] || break
  done
  python3 scripts/export-offline-screens.py "$run" "$out/$lang" "$run.json" "$code" || status=1
  cp "$run.mp4" "$out/$lang/motion.mp4" 2>/dev/null || echo "::warning::No video for $lang"
done
exit "$status"
