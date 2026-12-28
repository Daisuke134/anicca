#!/bin/sh
# Every change to the app itself gets a new version name, so TestFlight always offers the newest build first.
# Compares HEAD with its first parent: the base of a pull request, or the previous main.
set -eu
cd "$(git rev-parse --show-toplevel)"
app=apps/mobile/anicca-ios
file=$app/ci_scripts/release-profile.sh
version() { git show "$1:$file" 2>/dev/null | sed -n 's/.*ANICCA_RELEASE_VERSION:=\([0-9.]*\)}.*/\1/p'; }

base=$(git rev-parse HEAD^1)
if git diff --quiet "$base" HEAD -- "$app" ":(exclude)$app/scripts" ":(exclude)$app/ci_scripts" \
    ":(exclude,glob)$app/*Tests/**" ":(exclude,glob)$app/**/*.md"; then
  echo "version: the app did not change"; exit 0
fi
old=$(version "$base"); new=$(version HEAD)
[ -n "$new" ] || { echo "version: ANICCA_RELEASE_VERSION not found in $file"; exit 1; }
[ -n "$old" ] || { echo "version: $new (first)"; exit 0; }
newest=$(printf '%s\n%s\n' "$old" "$new" | sort -t. -k1,1n -k2,2n -k3,3n | tail -1)
if [ "$new" = "$old" ] || [ "$newest" != "$new" ]; then
  echo "version: the app changed but $old -> $new. Raise ANICCA_RELEASE_VERSION in $file."; exit 1
fi
echo "version: $old -> $new"
