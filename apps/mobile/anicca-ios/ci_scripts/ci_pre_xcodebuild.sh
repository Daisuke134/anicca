#!/bin/sh
set -eu
case "${CI_XCODEBUILD_ACTION:?Missing Xcode Cloud action}" in
  archive) ;;
  analyze|build|build-for-testing|test-without-building) exit 0 ;;
  *) exit 1 ;;
esac
cd "$(dirname "$0")/.."
if [ -f ci_scripts/release-profile.sh ]; then
  . ./ci_scripts/release-profile.sh
  sed -i '' "s/MARKETING_VERSION = [^;]*;/MARKETING_VERSION = $ANICCA_RELEASE_VERSION;/; s/CURRENT_PROJECT_VERSION = [^;]*;/CURRENT_PROJECT_VERSION = ${CI_BUILD_NUMBER:?};/" aniccaios.xcodeproj/project.pbxproj
fi
python3 - <<'PYTHON'
import hashlib
import hmac
import json
import os
import re
import sys
import tempfile
from pathlib import Path


ERROR = "Unverified Xcode Cloud subscription configuration: "


def require(ok, stage="configuration format"):
    if not ok:
        sys.exit(ERROR + stage)


def prepare(data, owner, expected):
    text = data.decode("utf-8")
    require("\x00" not in text and "/*" not in text and "*/" not in text)
    names = ("REVENUECAT_API_KEY", "REVENUECAT_ENTITLEMENT_ID")
    fields = {}
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        entry = line.strip()
        if not entry or entry.startswith("//"):
            continue
        require(not entry.startswith("#") and not entry.endswith("\\"))
        match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*(.*)", entry)
        require(match)
        name, value = match.groups()
        require(not name.startswith("ANICCA_E2E_"))
        if name in names or name in ("INFOPLIST_KEY_" + key for key in names):
            require(name not in fields)
            fields[name] = i, value
    for key in names:
        require(
            key in fields
            and fields.get("INFOPLIST_KEY_" + key, (None, None))[1] == "$(" + key + ")"
        )
    sdk = fields[names[0]][1]
    line_no, configured = fields[names[1]]
    lookup = owner["lookup_key"]
    require(re.fullmatch(r"[a-zA-Z0-9_.-]+", lookup))
    require(configured in (lookup, owner["id"]), "entitlement mismatch")
    require(sdk and expected.isascii() and hmac.compare_digest(hashlib.sha256((sdk + "\0" + owner["id"] + "\0" + lookup).encode()).hexdigest(), expected), "profile mismatch")
    if configured != lookup:
        before, sep, after = lines[line_no].partition("=")
        lines[line_no] = before + sep + after.replace(configured, lookup, 1)
    return "".join(lines).encode("utf-8")


try:
    names = ("ANICCA_RELEASE_ENTITLEMENT_MAP", "ANICCA_CLOUD_PROFILE_SHA256")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        sys.exit(ERROR + "missing " + ", ".join(missing))
    stage = "configuration file"
    target = Path("Configs/Production.xcconfig")
    require(not target.parent.is_symlink() and not target.is_symlink() and target.is_file(), stage)
    require(not os.environ.get("ANICCA_E2E_XCCONFIG_B64"), "test configuration present")
    stage = "entitlement map"
    rights = json.loads(os.environ["ANICCA_RELEASE_ENTITLEMENT_MAP"], object_pairs_hook=tuple)
    require(isinstance(rights, tuple), stage)
    ((internal, lookup),) = rights
    require(re.fullmatch("[a-zA-Z0-9_-]+", internal), stage)
    require(isinstance(lookup, str) and re.fullmatch(r"[a-zA-Z0-9_.-]+", lookup), stage)
    stage = "configuration file"
    raw = target.read_bytes()
    fixed = prepare(raw, {"id": internal, "lookup_key": lookup}, os.environ["ANICCA_CLOUD_PROFILE_SHA256"])
    if fixed != raw:
        stage = "configuration write"
        with tempfile.TemporaryDirectory(dir=target.parent) as folder:
            temp = Path(folder) / target.name
            with temp.open("xb") as out:
                os.fchmod(out.fileno(), 0o600)
                out.write(fixed)
            temp.replace(target)
except Exception:
    sys.exit(ERROR + stage)
PYTHON
