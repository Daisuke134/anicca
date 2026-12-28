#!/bin/sh
set -eu
if [ "${CI_WORKFLOW:-}" = 'Elder walk' ] && [ "${CI_XCODEBUILD_ACTION:?}" = build-for-testing ]; then
  # Stop before the tests if the app could reach a real server or a real counter.
  plist=$(find "${CI_DERIVED_DATA_PATH:?}/Build/Products" -path '*-iphonesimulator/aniccaios.app/Info.plist' -maxdepth 3)
  for pair in ANICCA_PROXY_BASE_URL=http://127.0.0.1:9 POSTHOG_API_KEY=offline-qa-unassigned \
              MIXPANEL_TOKEN=REPLACE_ME REVENUECAT_API_KEY=REPLACE_ME; do
    value=$(/usr/bin/plutil -extract "${pair%%=*}" raw -expect string -o - "$plist")
    [ "$value" = "${pair#*=}" ] || { echo "The walk is not offline: ${pair%%=*}" >&2; exit 1; }
  done
  echo 'The walk is offline'
  exit 0
fi
[ "${CI_XCODEBUILD_ACTION:?}" = archive ] || exit 0
. "$(CDPATH= cd "$(dirname "$0")" && pwd)/release-profile.env"
set -- "${CI_ARCHIVE_PATH:?}"/Products/Applications/*.app
[ "$#" = 1 ] && [ -d "$1" ] || exit 1
plist=$1/Info.plist
check() {
  value=$(/usr/bin/plutil -extract "$1" raw -expect string -o - "$plist")
  [ "$value" = "$2" ] || { echo "Invalid archive field: $1" >&2; exit 1; }
}
check CFBundleIdentifier ai.anicca.app.ios
check CFBundleShortVersionString "${ANICCA_RELEASE_VERSION:?}"
check CFBundleVersion "${CI_BUILD_NUMBER:?}"
check AniccaValidationSHA "${CI_COMMIT:?}"
check ANICCA_PROXY_BASE_URL https://anicca-proxy-production.up.railway.app/api
/usr/bin/python3 - "$plist" <<'PYPROFILE'
import hashlib, hmac, os, plistlib, re, sys
with open(sys.argv[1], 'rb') as stream:
    info = plistlib.load(stream)
values = [info.get(k) for k in ("REVENUECAT_API_KEY", "REVENUECAT_ENTITLEMENT_ID")]
if not all(isinstance(v, str) and v.strip() and "\0" not in v for v in values):
    sys.exit("Missing RevenueCat release profile")
profile = hashlib.sha256("\0".join(v.strip() for v in values).encode()).hexdigest()
expected = os.environ.get("ANICCA_RELEASE_PROFILE_SHA256", "")
if not re.fullmatch("[0-9a-f]{64}", expected) or not hmac.compare_digest(profile, expected):
    sys.exit("Unverified RevenueCat release profile")
PYPROFILE
echo 'Verified Anicca archive identity, authentication origin and RevenueCat profile'
