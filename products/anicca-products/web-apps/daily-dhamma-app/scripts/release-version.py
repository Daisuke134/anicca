"""Use one version pair for Expo, Xcode and the IPA sent to Apple."""
import json
import os
from pathlib import Path
import plistlib
import re
import sys
import zipfile


def main(args):
    version = os.environ["MARKETING_VERSION"]
    build = os.environ["BUILD_NUMBER"]
    bundle = "com.dailydhamma.app"
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", version):
        sys.exit("Invalid Daily Dhamma version")
    if not re.fullmatch(r"[1-9][0-9]*", build) or int(build) <= 42:
        sys.exit("Expected a Daily Dhamma build number above 42")
    if args == ["prepare"]:
        path = Path("app.json")
        config = json.loads(path.read_text())
        expo = config["expo"]
        if expo["ios"]["bundleIdentifier"] != bundle:
            sys.exit("Wrong Daily Dhamma app config")
        expo["version"] = version
        expo["ios"]["buildNumber"] = build
        path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    elif len(args) == 2 and args[0] == "verify":
        with zipfile.ZipFile(args[1]) as ipa:
            roots = {match[1] for name in ipa.namelist()
                     if (match := re.match(r"^(Payload/[^/]+\.app)(?:/|$)", name))}
            if len(roots) != 1:
                sys.exit("Expected exactly one iOS application in the IPA")
            plist = roots.pop() + "/Info.plist"
            if ipa.namelist().count(plist) != 1:
                sys.exit("Expected one app Info.plist")
            info = plistlib.loads(ipa.read(plist))
        for key, value in (("CFBundleIdentifier", bundle), ("CFBundleShortVersionString", version),
                           ("CFBundleVersion", build)):
            if info.get(key) != value:
                sys.exit(f"Daily Dhamma IPA mismatch for {key}")
        print(f"Verified {bundle} {version} ({build})")
    else:
        sys.exit("Expected prepare or verify <path.ipa>")


if __name__ == "__main__":
    main(sys.argv[1:])
