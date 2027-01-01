#!/usr/bin/env python3
"""The one way the Anicca app leaves the factory. Works on any machine with `gh` and `asc`; no Xcode needed.

  python3 scripts/ship.py testflight 1.13.0 202612261700   build the pushed HEAD and send it to TestFlight
  python3 scripts/ship.py check      1.13.0 202612261700   everything that has to be true before Apple sees it
  python3 scripts/ship.py submit     1.13.0 202612261700   check, submit for review, and read the state back

`check` replaces the person who used to look: the walk through the whole app and the Maestro gate passed on exactly
this source (or on a later commit that changed no part of the app), the store texts match the app, and the build waiting at Apple is this one.
"""
import base64
import json
import re
import subprocess
import sys
import time

REPO, APP, FOLDER = "Daisuke134/anicca", "6755129214", "apps/mobile/anicca-ios"
PUBLISH = ".github/workflows/anicca-ios-publish-testflight.yml"
WALK, GATE = "anicca-elder-walk.yml", "anicca-e2e-gate.yml"
NOT_IN_THE_APP = ("docs/", f"{FOLDER}/maestro/", f"{FOLDER}/scripts/ship.py", f"{FOLDER}/scripts/store/", f"{FOLDER}/scripts/tests/")
STALE = re.compile(r"\bAI guide\b|\bchat\b|チャット|\bguide\b|\bguía\b|宗教", re.I)


def run(*command: str, data: str = "") -> str:
    done = subprocess.run(command, input=data or None, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{' '.join(command[:4])}: {done.stderr.strip()[:400]}")
    return done.stdout


def api(path: str, **body):
    extra = ["--method", "POST", "--input", "-"] if body else []
    return json.loads(run("gh", "api", f"repos/{REPO}/{path}", *extra, data=json.dumps(body) if body else ""))


def tag(version: str, build: str) -> str:
    return f"r02-store-{version}-{build}"


def allow(text: str, version: str, build: str, tree: str) -> str:
    """The publish workflow only builds sources it names. Add this one next to the newest store build."""
    if build in text:
        raise SystemExit(f"{build} was already used. Take a new number.")
    newest = max(re.findall(r'^ +\d+\.\d+\.\d+:(\d{12})\)$', text, re.M))
    for old, new in [
        (f"inputs.qa_build_number == '{newest}'", f"inputs.qa_build_number == '{build}' || inputs.qa_build_number == '{newest}'"),
        (f'"$BUILD_NUMBER" != {newest}', f'"$BUILD_NUMBER" != {build} && "$BUILD_NUMBER" != {newest}'),
        (f'"$BUILD_NUMBER" == {newest}', f'"$BUILD_NUMBER" == {build} || "$BUILD_NUMBER" == {newest}'),
        (f'"{newest}"', f'"{newest}", "{build}"'),
    ]:
        if old not in text:
            raise SystemExit(f"The publish workflow changed: {old} is gone.")
        text = text.replace(old, new)
    if f"'{version}'" not in text:
        known = re.search(rf"^ +(\d+\.\d+\.\d+):{newest}\)$", text, re.M)[1]
        if tuple(map(int, version.split("."))) <= tuple(map(int, known.split("."))):
            raise SystemExit(f"{version} is not newer than {known}.")
        for old, new in [
            (f"inputs.marketing_version == '{known}'", f"inputs.marketing_version == '{known}' || inputs.marketing_version == '{version}'"),
            (f'"$MARKETING_VERSION" == {known} ', f'"$MARKETING_VERSION" == {known} || "$MARKETING_VERSION" == {version} '),
            (f'"{known}")', f'"{known}", "{version}")'),
        ]:
            text = text.replace(old, new)
    text, pins = re.subn(rf"^( +)\d+\.\d+\.\d+:{newest}\)$",
                         lambda m: f"{m[1]}{version}:{build})\n{m[1]}  release_tree={tree} ;;\n{m[0]}", text, flags=re.M)
    if pins != 2 or f"'{version}'" not in text:
        raise SystemExit(f"The publish workflow does not know {version} yet.")
    return text


def release_text(sha: str) -> str:
    return base64.b64decode(api(f"contents/{PUBLISH}?ref={sha}")["content"]).decode()


def store_template(tags: list, build: str) -> str:
    """Use the pinned publisher without repurposing a failed tag or rolling back unknown changes."""
    ordered = sorted(((t["ref"], t["object"]["sha"]) for t in tags),
                     key=lambda item: item[0].rsplit("-", 1)[1], reverse=True)
    if not ordered or not re.fullmatch(r"[0-9]{12}", build) or build <= ordered[0][0].rsplit("-", 1)[1]:
        raise SystemExit("A new build above every existing store tag is required.")
    # Run 53184430581 tagged the plain app commit, which lacks the store signing checks for 1.15.22.
    ref, sha = ordered[0]
    if ref == "refs/tags/r02-store-1.15.22-202701020359":
        prior = ("refs/tags/r02-store-1.15.21-202701012357", "6a4a1537539d466026aabac83034ab75f17b78bf")
        if sha != "d19185769218db6a13b946944f416b0eb53bd9b4" or len(ordered) < 2 or ordered[1] != prior:
            raise SystemExit("Cannot verify the prior 1.15.21 publisher.")
        ref, sha = ordered[1]
    text = release_text(sha)
    _, version, number = ref.rsplit("-", 2)
    require_pins(text, version, number)
    return text


def require_pins(text: str, version: str, number: str) -> None:
    lines = [line.strip() for line in text.splitlines()]
    if (lines.count(f"{version}:{number})") != 2
            or not any(line.startswith('if expected["CFBundleShortVersionString"] in (')
                       and line.endswith(f'"{version}"):') for line in lines)):
        raise SystemExit("Missing store release pins or IPA verification.")


def testflight(version: str, build: str) -> None:
    commit = run("git", "rev-parse", "HEAD").strip()
    tree = run("git", "rev-parse", f"HEAD:{FOLDER}").strip()
    if api(f"commits/{commit}")["commit"]["tree"]["sha"] != run("git", "rev-parse", "HEAD^{tree}").strip():
        raise SystemExit("Push first.")
    tags = json.loads(run("gh", "api", f"repos/{REPO}/git/matching-refs/tags/r02-store-"))
    text = store_template(tags, build)
    workflow = allow(text, version, build, tree)
    require_pins(workflow, version, build)
    blob = api("git/blobs", content=workflow, encoding="utf-8")["sha"]
    base = api(f"commits/{commit}")["commit"]["tree"]["sha"]
    new = api("git/trees", base_tree=base, tree=[dict(path=PUBLISH, mode="100644", type="blob", sha=blob)])["sha"]
    sha = api("git/commits", message=f"ci(ios): allow {version} store {build}", tree=new, parents=[commit])["sha"]
    api("git/refs", ref=f"refs/tags/{tag(version, build)}", sha=sha)
    run("gh", "workflow", "run", PUBLISH.rsplit("/", 1)[1], "-R", REPO, "--ref", tag(version, build),
        "-f", f"expected_sha={sha}", "-f", f"qa_build_number={build}", "-f", f"marketing_version={version}")
    print(f"Building {version} ({build}) from {commit[:9]}. About an hour.")


def same_app(compared: dict) -> bool:
    """A later commit that only mends a test, a document or this command still tests the same app."""
    files = compared.get("files") or []
    names = [n for f in files for n in (f["filename"], f.get("previous_filename")) if n]
    return compared["status"] == "ahead" and 0 < len(files) < 300 and all(n.startswith(NOT_IN_THE_APP) for n in names)


def walked_on_xcode_cloud(checks: dict) -> bool:
    """The same walk on Xcode Cloud, one action per language. GitHub shows its result next to its own."""
    passed = {c["name"].split(" | ")[-1].split(" ")[0] for c in checks["check_runs"]
              if c["conclusion"] == "success" and c["app"]["slug"] != "github-actions"}
    return {"ElderWalk-ja", "ElderWalk-en"} <= passed


def problems(version: str, build: str) -> list:
    wrong = []
    # Xcode Cloud counts its builds in four digits. Its source is the release branch itself.
    source = api(f"commits/release/{version}")["sha"] if len(build) == 4 else api(f"commits/{tag(version, build)}")["parents"][0]["sha"]
    for name in (WALK, GATE):
        if name == WALK and walked_on_xcode_cloud(api(f"commits/{source}/check-runs?per_page=100")):
            continue
        runs = api(f"actions/workflows/{name}/runs?status=success&per_page=20")["workflow_runs"]
        if not any(sha == source or same_app(api(f"compare/{source}...{sha}")) for sha in {r["head_sha"] for r in runs}):
            wrong.append(f"{name} has not passed on {source[:9]}")

    def asc(*command: str):
        return json.loads(run("asc", *command, "--output", "json"))["data"]

    versions = [v for v in asc("versions", "list", "--app", APP) if v["attributes"]["versionString"] == version]
    if not versions:
        return wrong + [f"Version {version} does not exist at Apple"]
    texts = asc("localizations", "list", "--version", versions[0]["id"], "--paginate")
    names = [row for info in asc("apps", "info", "list", "--app", APP)
             if (info["attributes"].get("state") or info["attributes"].get("appStoreState")) != "READY_FOR_DISTRIBUTION"
             for row in asc("localizations", "list", "--app", APP, "--app-info", info["id"], "--type", "app-info", "--paginate")]
    if not texts or not names:
        wrong.append("Could not read the store texts")
    for row in texts + names:
        for field, value in row["attributes"].items():
            if field in ("name", "subtitle", "description", "promotionalText", "whatsNew", "keywords") and value \
                    and (found := STALE.search(value)):
                wrong.append(f"Store {row['attributes']['locale']} {field} says “{found[0]}”")
    attached = json.loads(run("asc", "versions", "view", "--version-id", versions[0]["id"], "--include-build", "--output", "json"))
    if build not in json.dumps(attached):
        wrong.append(f"Build {build} is not attached to {version}")
    return wrong


def submit(version: str, build: str) -> None:
    if wrong := problems(version, build):
        raise SystemExit("Not submitted.\n- " + "\n- ".join(wrong))
    rows = json.loads(run("asc", "versions", "list", "--app", APP, "--output", "json"))["data"]
    target = next(v["id"] for v in rows if v["attributes"]["versionString"] == version)
    run("asc", "versions", "update", "--version-id", target, "--release-type", "AFTER_APPROVAL")
    # Straight to Apple: the fastlane route refuses while any other page of ours waits, such as a custom product page.
    run("asc", "review", "submit", "--app", APP, "--version", version, "--build-number", build, "--confirm")
    for _ in range(40):
        time.sleep(30)
        rows = json.loads(run("asc", "versions", "list", "--app", APP, "--output", "json"))["data"]
        state = next(v["attributes"] for v in rows if v["attributes"]["versionString"] == version)
        state = state.get("appVersionState") or state.get("appStoreState")
        if state != "PREPARE_FOR_SUBMISSION" and state != "READY_FOR_REVIEW":
            return print(f"{version} ({build}): {state}")
    raise SystemExit("Apple did not confirm in 20 minutes. Read the workflow run before trying again.")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("testflight", "check", "submit") \
            or not re.fullmatch(r"\d+\.\d+\.\d+", sys.argv[2]) or not re.fullmatch(r"\d{4}|\d{12}", sys.argv[3]):
        raise SystemExit(__doc__)
    if sys.argv[1] == "check":
        found = problems(*sys.argv[2:])
        raise SystemExit("- " + "\n- ".join(found) if found else print("Ready to submit."))
    {"testflight": testflight, "submit": submit}[sys.argv[1]](*sys.argv[2:])
