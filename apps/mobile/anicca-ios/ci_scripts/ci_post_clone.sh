#!/bin/sh
set -eu
umask 077

# The walk through every screen (scripts/xcode-cloud-walk.json). It gets no secret, and the app it builds can
# reach no server. Same settings as scripts/capture-offline-screens.sh, which passes them to xcodebuild directly.
if [ "${CI_WORKFLOW:-}" = 'Elder walk' ]; then
  cd "$(dirname "$0")/.."
  for name in Production Staging; do
    cp "Configs/$name.xcconfig.example" "Configs/$name.xcconfig"
    cat >> "Configs/$name.xcconfig" <<'OFFLINE'

OTHER_SWIFT_FLAGS = $(inherited) -D ELDER_SCENES
INFOPLIST_KEY_ANICCA_PROXY_BASE_URL = http:/$()/127.0.0.1:9
INFOPLIST_KEY_POSTHOG_API_KEY = offline-qa-unassigned
OFFLINE
  done
  sed -i '' -E 's@https://anicca-proxy-[a-z]+[.]up[.]railway[.]app/api@http://127.0.0.1:9@' aniccaios.xcodeproj/project.pbxproj
  sed -i '' '/<TestAction/,/>/s/buildConfiguration = "Debug"/buildConfiguration = "Release"/' \
    aniccaios.xcodeproj/xcshareddata/xcschemes/aniccaios.xcscheme
  exit 0
fi

if [ -z "${ANICCA_PRODUCTION_XCCONFIG_B64:-}" ]; then
  printf '%s\n' 'Missing Xcode Cloud secret ANICCA_PRODUCTION_XCCONFIG_B64' >&2
  exit 1
fi

app_dir=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
config_dir="$app_dir/Configs"
mkdir -p "$config_dir"
config_file=$(mktemp "$config_dir/.Production.xcconfig.XXXXXX")
trap 'rm -f "$config_file"' EXIT

printf '%s' "$ANICCA_PRODUCTION_XCCONFIG_B64" | /usr/bin/base64 --decode > "$config_file"
if [ ! -s "$config_file" ]; then
  printf '%s\n' 'Decoded production configuration is empty' >&2
  exit 1
fi

if [ -n "${CI_XCODE_CLOUD:-}" ]; then
  checkout=$(git -C "$app_dir" rev-parse --verify HEAD)
  if [ "${CI_COMMIT:-}" != "$checkout" ]; then
    printf '%s\n' 'Xcode Cloud source mismatch' >&2
    exit 1
  fi
  printf '\nANICCA_VALIDATION_SHA = %s\n' "$checkout" >> "$config_file"
fi
chmod 600 "$config_file"
mv -f "$config_file" "$config_dir/Production.xcconfig"
