"""Offline execution of the dispatch, export and upload shells. No signing or network."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
import zipfile

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/anicca-ios-publish-testflight.yml"
TAG = "refs/tags/r02-internal-1.12.6-202612232045"
STORE = "refs/tags/r02-store-1.12.6-202612231015"
NEXT_STORE = "refs/tags/r02-store-1.12.7-202612232145"
STORE_TREE = "bb1daaebd0c8cc5a8af1ad93a06482282ab80e44"
TREE = "72d38f8a174c7c36caf9d10c01ce1fde8cd9dd9e"
SHA = "a" * 40
UPLOAD = "12345678-abcd-4321-a123-123456789abc"


class TestInternalFlight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        job = json.loads(subprocess.check_output([
            "ruby", "-ryaml", "-rjson", "-e",
            'puts YAML.load_file(ARGV[0])["jobs"]["publish_testflight"].to_json',
            str(WORKFLOW)]))
        cls.runner = job["runs-on"]
        steps = job["steps"]
        cls.shell = {s["name"]: s["run"] for s in steps if "run" in s}
        cls.steps = steps

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = dict(PATH=f"{self.root}:/usr/bin:/bin", HOME=str(self.root),
                        GITHUB_WORKSPACE=str(self.root), GITHUB_SHA=SHA, EXPECTED_SHA=SHA,
                        GITHUB_REF=TAG, GITHUB_RUN_ID="123", GITHUB_WORKFLOW_SHA=SHA, GITHUB_RUN_ATTEMPT="1",
                        GITHUB_REPOSITORY="Daisuke134/anicca", GITHUB_EVENT_NAME="workflow_dispatch",
                        GITHUB_WORKFLOW_REF=f"Daisuke134/anicca/.github/workflows/{WORKFLOW.name}@{TAG}",
                        MARKETING_VERSION="1.12.6", BUILD_NUMBER="202612232045",
                        ANICCA_RELEASE_PROFILE_SHA256=hashlib.sha256(b"fixture\0demo").hexdigest(),
                        ASC_KEY_ID="fixture", ASC_ISSUER_ID="fixture", TREE=TREE,
                        DELIVERY=f"Delivery UUID: {UPLOAD.upper()}", REMOTE=SHA, CDHASH="b" * 40)
        self.tool("gh", '''[[ "$1" == api && "$2" == "repos/Daisuke134/anicca/actions/workflows/anicca-ios-publish-testflight.yml/runs?branch=${GITHUB_REF#refs/tags/}&event=workflow_dispatch&per_page=1" ]] || exit 66
        echo "${RUN_MATCH-123:$GITHUB_SHA}"''')
        self.tool("git", '''case "$*" in
          *ls-remote*) printf '%s\\t%s\\n' "$REMOTE" "$GITHUB_REF";;
          *HEAD:apps/mobile/anicca-ios*) echo "$TREE";;
          *rev-parse*HEAD) echo "$GITHUB_SHA";;
          *) exit 66;;
        esac''')
        self.tool("codesign", '''target="${!#}"
        if [[ "$*" == *entitlements* ]]; then
          cat "$target/fixture.plist"
        elif [[ "$*" == *display* ]]; then
          echo "CDHash=$CDHASH" >&2
          echo "Authority=${AUTHORITY:-Apple Distribution}: Test (S5U8UH3JLJ)" >&2
        elif [[ "$*" == *"anchor apple generic"* ]]; then
          [[ "$UNTRUSTED" != 1 ]] || exit 66
          basename "$target" >> verified
        fi''')
        self.tool("getconf", '[[ "$1" == DARWIN_USER_TEMP_DIR ]] || exit 66; echo "$HOME/"')
        self.tool("xcrun", 'echo altool >> attempts')
        self.tool("xcodebuild", '''if [[ "$1" == -help ]]; then
          [[ ! "$UNSUPPORTED" ]] && echo "testFlightInternalTestingOnly : Bool"
          exit 0
        fi
        while [[ $# -gt 0 ]]; do
          if [[ "$1" == -exportOptionsPlist ]]; then
            python3 -c 'import plistlib,sys; d=plistlib.load(open(sys.argv[1],"rb")); print(d.get("destination","export"),d.get("testFlightInternalTestingOnly"),d.get("manageAppVersionAndBuildNumber"))' "$2" >> attempts
            if [[ "$2" == *InternalUpload.plist ]]; then
              echo "private fixture"
              echo "$DELIVERY"
              if [[ -n "$DECLARED" ]]; then
                bundle="$HOME/$DECLARED.xcdistributionlogs"
                pid=$$
                case "$DECLARED" in
                  wrongpid) pid=0 ;;
                  outside) bundle="$HOME/sub/other.xcdistributionlogs" ;;
                  traversal) bundle="$HOME/sub/../other.xcdistributionlogs" ;;
                  private) bundle="${TMPDIR}private.xcdistributionlogs" ;;
                esac
                mkdir -p "$bundle"
                log="$bundle/IDEDistribution.verbose.log"
                if [[ "$DECLARED" == symlink ]]; then
                  ln -s "$HOME/private" "$log"
                elif [[ "$DECLARED" == hardlink ]]; then
                  ln "$HOME/private" "$log"
                elif [[ "$DECLARED" == stale_file ]]; then
                  mv "$HOME/private" "$log"
                else
                  echo "$RECEIPT" > "$log"
                fi
                announce() {
                  echo '2026-12-06 20:48:36.785 xcodebuild['"$pid"':349160] [MT] IDEDistribution: -[IDEDistributionLogging _createLoggingBundleAtPath:]: Created bundle at path "'"$1"'".'
                }
                announce "$bundle"
                if [[ "$DECLARED" == duplicate ]]; then announce "$HOME/other.xcdistributionlogs"; fi
              fi
              if [[ -n "$TMPDIR" ]]; then
                logs="$TMPDIR/test.xcdistributionlogs"
                if [[ "$LINKS" == 1 ]]; then
                  mkdir -p "$HOME/outside" "$logs"
                  echo "$DETAIL" > "$HOME/outside/receipt.log"
                  ln -s "$HOME/outside" "$TMPDIR/link.xcdistributionlogs"
                  ln -s "$HOME/outside" "$logs/subdir"
                  ln -s "$HOME/outside/receipt.log" "$logs/link.log"
                  echo "$DETAIL" > "$TMPDIR/unrelated.log"
                elif [[ -n "$DETAIL" ]]; then
                  mkdir -p "$logs"
                  echo "$DETAIL" > "$logs/IDEDistribution.verbose.log"
                fi
              fi
            fi
            exit "${FAIL_EXPORT:-0}"
          fi
          shift
        done
        exit 67''')
        self.app = self.root / "build/aniccaios.xcarchive/Products/Applications/Test.app"
        self.app.mkdir(parents=True)
        (self.root / "build/ipa").mkdir()

    def tool(self, name, body):
        path = self.root / name
        path.write_text("#!/bin/bash\n" + body + "\n")
        path.chmod(0o700)

    def check_step(self, name, ok=True, **changes):
        result = subprocess.run(["/bin/bash", "-e", "-c", self.shell[name]],
                                cwd=self.root, env={**self.env, **changes}, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, (name, result.returncode, result.stderr[-220:]))

        self.assertNotIn(b"private fixture", result.stdout + result.stderr)
        self.assertNotIn(UPLOAD.encode(), (result.stdout + result.stderr).lower())
        return result.stdout

    def prepare(self, change_target=None, changes=None):
        info = dict(AniccaValidationSHA=SHA, ANICCA_PROXY_BASE_URL="https://anicca-proxy-production.up.railway.app/api",
                    CFBundleIdentifier="ai.anicca.app.ios", CFBundleShortVersionString=self.env["MARKETING_VERSION"],
                    CFBundleVersion=self.env["BUILD_NUMBER"], REVENUECAT_API_KEY="fixture", REVENUECAT_ENTITLEMENT_ID="demo")
        (self.app / "Info.plist").write_bytes(plistlib.dumps(info))
        with zipfile.ZipFile(self.root / "build/ipa/test.ipa", "w") as ipa:
            for suffix in ("", ".AniccaWidget", ".AniccaNotificationService"):
                bundle = info["CFBundleIdentifier"] + suffix
                path = "Payload/Test.app" + (f"/PlugIns/{suffix[1:]}.appex" if suffix else "")
                signed = {"application-identifier": "S5U8UH3JLJ." + bundle,
                          "com.apple.developer.team-identifier": "S5U8UH3JLJ",
                          "com.apple.security.application-groups": ["group.ai.anicca.app.ios"]}
                if not suffix:
                    signed.update({"aps-environment": "production", "com.apple.developer.applesignin": ["Default"],
                                   "com.apple.developer.usernotifications.time-sensitive": True})
                if suffix == change_target:
                    signed.update(changes)
                ipa.writestr(path + "/Info.plist", plistlib.dumps(dict(info, CFBundleIdentifier=bundle)))
                ipa.writestr(path + "/fixture.plist", plistlib.dumps(signed))
        self.check_step("Export IPA for App Store Connect")

    def use_store(self, tag=STORE):
        self.env.update(MARKETING_VERSION=tag.split("-")[-2], BUILD_NUMBER=tag.split("-")[-1],
                        GITHUB_REF=tag, TREE=STORE_TREE if tag.endswith("-202612231015") else TREE, GITHUB_RUN_ID="123",
                        GITHUB_WORKFLOW_REF=f"Daisuke134/anicca/.github/workflows/{WORKFLOW.name}@{tag}")
        self.tool("xcrun", '''echo altool >> attempts
        [[ "$*" == "altool --upload-app -f build/ipa/test.ipa -t ios --apiKey fixture --apiIssuer fixture" ]] || exit 67
        echo "private fixture" >&2
        echo "$DELIVERY"
        exit "${FAIL_UPLOAD:-0}"''')

    def test_store_upload_uses_inspected_file_without_internal_export(self):
        self.use_store()
        self.assert_store_upload()

    def test_1_12_7_uses_verified_store_ipa_and_reflection_tree(self):
        self.use_store(NEXT_STORE)
        self.assert_store_upload()

    def assert_store_upload(self):
        self.check_step("Verify release commit")
        self.prepare()
        output = self.check_step("Upload to TestFlight")
        self.assertEqual((self.root / "attempts").read_text().splitlines(), ["export None False", "altool"])
        self.assertFalse((self.root / "build/InternalUpload.plist").exists())
        self.assertCountEqual((self.root / "verified").read_text().splitlines(),
                              ["Test.app", "AniccaWidget.appex", "AniccaNotificationService.appex"])
        self.assertIn(hashlib.sha256((self.root / "build/ipa/test.ipa").read_bytes()).hexdigest().encode(), output)
        self.assertIn(hashlib.sha256(f"{SHA}:{UPLOAD}".encode()).hexdigest().encode(), output)

    def test_store_rejects_wrong_source_and_duplicate_dispatch(self):
        self.use_store()
        self.prepare()
        for change in ({"GITHUB_REF": TAG}, {"GITHUB_REF": "refs/heads/main"},
                       {"GITHUB_WORKFLOW_REF": "other"}, {"GITHUB_WORKFLOW_SHA": "b"*40},
                       {"BUILD_NUMBER": "202612232045"}, {"BUILD_NUMBER": "202612222055"}, {"TREE": TREE},
                       {"EXPECTED_SHA": "b"*40}, {"REMOTE": "b"*40}, {"TREE": "b"*40},
                       {"RUN_MATCH": ""}, {"RUN_MATCH": f"99:{SHA}"}, {"RUN_MATCH": "123:"+"b"*40},
                       {"GITHUB_RUN_ATTEMPT": "2"}, {"GITHUB_EVENT_NAME": "push"}):
            with self.subTest(**change):
                self.check_step("Verify release commit", False, **change)
                self.check_step("Upload to TestFlight", False, **change)
        for change in ({"AUTHORITY": "Apple Development"}, {"CDHASH": "e"*40}):
            self.check_step("Upload to TestFlight", False, **change)
        self.tool("gh", 'printf x >> build/ipa/test.ipa\necho "123:$GITHUB_SHA"')
        self.check_step("Upload to TestFlight", False)
        self.assertEqual((self.root / "attempts").read_text().splitlines(), ["export None False"])

    def test_store_2145_rejects_wrong_tuple_and_retry_before_signing_and_upload(self):
        self.use_store(NEXT_STORE)
        self.prepare()
        helper = self.root / ".github/scripts/verify-unassigned-testflight.sh"
        helper.parent.mkdir(parents=True)
        helper.write_text("exit 0")  # Store retries must never defer to the internal exception.
        for change in (dict(GITHUB_REF=STORE), dict(GITHUB_REF=TAG), dict(TREE=STORE_TREE),
                       dict(GITHUB_RUN_ATTEMPT="2"), dict(RUN_MATCH=""), dict(REMOTE="e"*40),
                       dict(GITHUB_WORKFLOW_SHA="b"*40), dict(GITHUB_EVENT_NAME="push"),
                       dict(MARKETING_VERSION="1.12.6"), dict(MARKETING_VERSION="1.12.5"),
                       dict(BUILD_NUMBER="202612231015"), dict(BUILD_NUMBER="202612232045")):
            with self.subTest(**change):
                self.check_step("Verify release commit", False, **change)
                self.check_step("Upload to TestFlight", False, **change)
        for tag in (NEXT_STORE.replace("1.12.7", "1.12.6"), NEXT_STORE.replace("store", "internal"),
                    TAG.replace("1.12.6", "1.12.7"), STORE.replace("1.12.6", "1.12.7")):
            with self.subTest(tag=tag):
                self.use_store(tag)
                self.check_step("Verify release commit", False)
                self.prepare()
                self.check_step("Upload to TestFlight", False)
        self.assertTrue(all(line.startswith("export ") for line in (self.root / "attempts").read_text().splitlines()))

    def test_store_never_retries_or_falls_back(self):
        self.use_store()
        self.prepare()
        for change in ({"DELIVERY": ""}, {"FAIL_UPLOAD": "1"}):
            output = self.check_step("Upload to TestFlight", False, **change)
            self.assertNotIn(b"Sender candidate SHA256", output)
            self.assertIn(b"Do not redispatch", output)
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export None False", "altool", "altool"])

    def test_pinned_versions_use_intel_image_and_sparse_checkout(self):
        pinned = "(inputs.marketing_version == '1.12.6' || inputs.marketing_version == '1.12.7')"
        self.assertEqual(self.runner, "${{ " + pinned + " && 'macos-15-intel' || 'macos-15' }}")
        self.assertIn(pinned + " && '/apps/mobile/anicca-ios/'", self.steps[0]["with"]["sparse-checkout"])
        for step in self.steps:
            if step.get("name") in ("Verify release commit", "Upload to TestFlight"):
                self.assertIn("inputs.qa_build_number == '202612232145'", step["env"]["GH_TOKEN"])

    def test_archive_uses_no_apple_account_for_internal_only(self):
        self.tool("xcodebuild", 'printf "%s\\n" "$@" > archive.args')
        for version in ("1.12.7", "1.12.6", "1.12.5"):
            self.check_step("Archive Release IPA", MARKETING_VERSION=version)
            args = (self.root / "archive.args").read_text().splitlines()
            self.assertEqual(args[0], "archive")
            for flag in ("-allowProvisioningUpdates", "-authenticationKeyPath", "-authenticationKeyID", "-authenticationKeyIssuerID"):
                self.assertEqual(flag in args, version == "1.12.5", flag)
            for flag in ("CODE_SIGN_IDENTITY=-", "AD_HOC_CODE_SIGNING_ALLOWED=YES"):
                self.assertEqual(flag in args, version != "1.12.5", flag)
            self.assertNotIn("CODE_SIGNING_ALLOWED=NO", args)

    def test_only_pinned_internal_archive_compiles_voice(self):
        self.tool("xcodebuild", 'printf "%s\\n" "$@" > archive.args')
        setting = "SWIFT_ACTIVE_COMPILATION_CONDITIONS=$(inherited) ANICCA_INTERNAL_VOICE"
        for change, enabled in (({}, True), ({"GITHUB_REF": STORE}, False),
                                ({"GITHUB_REF": "refs/heads/main"}, False),
                                ({"MARKETING_VERSION": "1.12.5"}, False),
                                ({"MARKETING_VERSION": "1.12.7"}, False),
                                ({"MARKETING_VERSION": "1.12.7", "BUILD_NUMBER": "202612232145",
                                  "GITHUB_REF": NEXT_STORE}, False),
                                ({"BUILD_NUMBER": "202612231015"}, False)):
            with self.subTest(**change):
                self.check_step("Archive Release IPA", **change)
                args = (self.root / "archive.args").read_text().splitlines()
                flags = [a for a in args if a.startswith("SWIFT_ACTIVE_COMPILATION_CONDITIONS=")]
                self.assertEqual(flags, [setting] if enabled else [])

    def test_internal_export_requires_apple_signatures_and_release_entitlements(self):
        self.prepare()
        self.check_step("Upload to TestFlight", False, AUTHORITY="Apple Development")
        self.check_step("Upload to TestFlight", False, UNTRUSTED="1")
        for target, change in (("", {"aps-environment": "development"}),
                               ("", {"com.apple.developer.applesignin": []}),
                               ("", {"com.apple.developer.usernotifications.time-sensitive": False}),
                               (".AniccaWidget", {"com.apple.security.application-groups": []}),
                               (".AniccaNotificationService", {"get-task-allow": True}),
                               (".AniccaNotificationService", {"application-identifier": "unexpected"})):
            with self.subTest(target=target, change=change):
                self.prepare(target, change)
                self.check_step("Upload to TestFlight", False)
        self.assertNotIn("upload", (self.root / "attempts").read_text())

    def test_exact_dispatch_only(self):
        step = "Verify release commit"
        self.check_step(step)
        for key, value in (("REMOTE", "b"*40), ("TREE", "b"*40), ("TREE", STORE_TREE),
                           ("TREE", "3a0a69b697baf768fa2724039719bfd987ca56a7"), ("GITHUB_REF", "refs/heads/main"),
                           ("GITHUB_WORKFLOW_REF", "other"), ("GITHUB_WORKFLOW_SHA", "c"*40),
                           ("EXPECTED_SHA", "d"*40), ("GITHUB_RUN_ATTEMPT", "2"),
                           ("BUILD_NUMBER", "202612220902"), ("MARKETING_VERSION", "1.12.7"),
                           ("MARKETING_VERSION", "1.12.5")):
            with self.subTest(key=key):
                self.check_step(step, False, **{key: value})

    def test_internal_rejects_ambiguous_or_different_dispatch(self):
        self.prepare()
        for match in ("", f"999:{SHA}", "123:" + "b" * 40):
            with self.subTest(match=match):
                self.check_step("Verify release commit", False, RUN_MATCH=match)
                self.check_step("Upload to TestFlight", False, RUN_MATCH=match)
        self.assertEqual((self.root / "attempts").read_text().splitlines(), ["export True False"])

    def test_only_unassigned_internal_job_may_retry_once(self):
        helper = Path(".github/scripts/verify-unassigned-testflight.sh")
        self.assertIn(str(helper), self.steps[0]["with"]["sparse-checkout"])
        dest = self.root / helper
        dest.parent.mkdir(parents=True)
        dest.write_bytes((WORKFLOW.parents[2] / helper).read_bytes())
        self.prepare()
        self.tool("gh", '''case "$2" in
          repos/Daisuke134/anicca/actions/runs/123/attempts/1/jobs) cat "$HOME/jobs.json";;
          repos/Daisuke134/anicca/check-runs/42/annotations) cat "$HOME/reason.json";;
          repos/Daisuke134/anicca/actions/workflows/*) echo "${RUN_MATCH-123:$GITHUB_SHA}";;
          *) exit 66;;
        esac''')
        job = dict(id=42, run_id=123, run_attempt=1, head_sha=SHA, head_branch=TAG.removeprefix("refs/tags/"),
                   name="publish_testflight", status="completed", conclusion="cancelled", steps=[],
                   labels=["macos-15-intel"], runner_id=0, runner_name="", runner_group_id=0,
                   runner_group_name="", check_run_url="https://api.github.com/repos/Daisuke134/anicca/check-runs/42")
        note = dict(annotation_level="failure",
                    message="The job was not acquired by Runner of type hosted even after multiple attempts")
        jobs = self.root / "jobs.json"
        reason = self.root / "reason.json"
        reason.write_text(json.dumps([note]))
        first = dict(total_count=1, jobs=[job])
        self.env.update(GITHUB_RUN_ATTEMPT="2")
        steps = ("Verify release commit", "Upload to TestFlight")
        for change in (dict(steps=[{"name": "upload"}]), dict(runner_id=23), dict(status="in_progress"),
                       dict(conclusion="failure"), dict(run_id=456), dict(head_sha="b" * 40),
                       dict(run_attempt=2), dict(head_branch="main"), dict(check_run_url="other")):
            jobs.write_text(json.dumps(dict(first, jobs=[dict(job, **change)])))
            for step in steps:
                with self.subTest(change=change, step=step):
                    self.check_step(step, False)
        jobs.write_text(json.dumps(dict(first, total_count=2)))
        self.check_step(steps[0], False)
        jobs.write_text(json.dumps(first))
        for notes in ([], [dict(note, message="manually cancelled")], [note, note]):
            reason.write_text(json.dumps(notes))
            for step in steps:
                self.check_step(step, False)
        reason.write_text(json.dumps([note]))
        for step in steps:
            self.check_step(step, False, GITHUB_RUN_ATTEMPT="3")
            self.check_step(step, False, RUN_MATCH="")
            self.check_step(step)
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export True False", "upload True False"])

    def test_internal_only(self):
        self.prepare()
        self.check_step("Upload to TestFlight")
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export True False", "upload True False"])
        self.assertCountEqual((self.root / "verified").read_text().splitlines(),
                              ["Test.app", "AniccaWidget.appex", "AniccaNotificationService.appex"])
        self.assertIn("1.12.5", self.steps[-1]["if"])

    def test_sender_candidate_requires_separate_apple_verification(self):
        self.prepare()
        digest = hashlib.sha256(f"{SHA}:{UPLOAD}".encode()).hexdigest()
        for delivery in ("", self.env["DELIVERY"]):
            output = self.check_step("Upload to TestFlight", DELIVERY=delivery, DETAIL=f"Delivery UUID: {UPLOAD}")
            self.assertIn(f"Sender candidate SHA256 {digest}".encode(), output)
            self.assertIn(b"Signing provenance unverified", output)
            self.assertIn(b"Do not redispatch", output)

    def test_only_the_fresh_bundle_declared_by_this_xcode_process(self):
        self.prepare()
        receipt = f"Delivery UUID: {UPLOAD}"
        unrelated = self.root / "other.xcdistributionlogs"
        unrelated.mkdir()
        (unrelated / "other.log").write_text(receipt.replace("abcd", "cdab"))
        for name in ("fresh", "private"):
            output = self.check_step("Upload to TestFlight", DECLARED=name, DELIVERY="", RECEIPT=receipt)
            self.assertIn(b"distribution_logs=present candidates=one", output)
            self.assertNotIn(str(self.root).encode(), output)
            self.assertIn(hashlib.sha256(f"{SHA}:{UPLOAD}".encode()).hexdigest().encode(), output)
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export True False", "upload True False", "upload True False"])

    def test_ambiguous_or_unrelated_declarations_never_produce_a_candidate(self):
        self.prepare()
        (self.root / "stale.xcdistributionlogs").mkdir()
        (self.root / "linked.xcdistributionlogs").symlink_to(self.root / "stale.xcdistributionlogs")
        (self.root / "sub").mkdir()
        cases = ["wrongpid", "outside", "traversal", "duplicate", "stale", "linked",
                 "symlink", "hardlink", "stale_file", "conflict"]
        for case in cases:
            with self.subTest(case=case):
                receipt = f"Delivery UUID: {UPLOAD}"
                (self.root / "private").write_text(receipt)
                output = self.check_step("Upload to TestFlight", False, DECLARED=case,
                                         RECEIPT=receipt, DELIVERY=receipt.replace("abcd", "cdab"))
                self.assertNotIn(b"Sender candidate SHA256", output)
                self.assertNotIn(str(self.root).encode(), output)
                self.assertIn(b"Do not redispatch", output)
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export True False"] + ["upload True False"] * len(cases))

    def test_receipt_requires_a_standalone_line(self):
        self.prepare()
        for line in (f"Failed Delivery UUID: {UPLOAD}", f"Delivery UUID: {UPLOAD}/xx",
                     f"Delivery UUID: {UPLOAD} rejected", f"Delivery UUID: {UPLOAD}?lookup"):
            with self.subTest(line=line):
                output = self.check_step("Upload to TestFlight", False, DELIVERY=line)
                self.assertNotIn(b"Sender candidate SHA256", output)
                self.assertIn(b"distribution_logs=absent candidates=none", output)

    def test_receipt_scope_and_normalization(self):
        self.prepare()
        line = f" \tdELivery uUID:\t{UPLOAD.upper()} \r"
        output = self.check_step("Upload to TestFlight", DELIVERY=line, LINKS="1",
                                 DETAIL=f"Delivery UUID: {UPLOAD.replace('a', 'c')}")
        self.assertIn(b"distribution_logs=absent candidates=one", output)
        self.assertIn(hashlib.sha256(f"{SHA}:{UPLOAD}".encode()).hexdigest().encode(), output)
        output = self.check_step("Upload to TestFlight", DELIVERY=line, DETAIL=f"Delivery UUID: {UPLOAD}")
        self.assertIn(b"distribution_logs=present candidates=one", output)

    def test_lookup_and_failed_request_are_not_delivery_candidates(self):
        self.prepare()
        for method in ("GET", "Failed PATCH"):
            with self.subTest(method=method):
                output = self.check_step("Upload to TestFlight", False, DELIVERY="",
                                         DETAIL=f"{method} /v1/buildUploads/{UPLOAD}")
                self.assertNotIn(b"Sender candidate SHA256", output)
                self.assertIn(b"Do not redispatch", output)
                self.assertIn(b"distribution_logs=present candidates=none", output)
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export True False", "upload True False", "upload True False"])

    def test_missing_or_conflicting_receipt_never_retries(self):
        self.prepare()
        for delivery in ("", f"Request UUID: {UPLOAD}", f"Delivery UUID: {UPLOAD}x",
                         f"Delivery UUID: {UPLOAD}\nDelivery UUID: {UPLOAD.replace('a', 'c')}"):
            output = self.check_step("Upload to TestFlight", False, DELIVERY=delivery)
            expected = b"multiple" if "\n" in delivery else b"none"
            self.assertIn(b"distribution_logs=absent candidates=" + expected, output)
            self.assertNotIn(b"Sender candidate SHA256", output)
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export True False"] + ["upload True False"] * 4)

    def test_internal_numbers_and_tags_cannot_use_store_upload(self):
        self.env.update(MARKETING_VERSION="1.12.5", BUILD_NUMBER="202612211035", GITHUB_REF="refs/heads/main")
        for change in ({"BUILD_NUMBER": "202612220901"}, {"BUILD_NUMBER": "202612221306"},
                       {"BUILD_NUMBER": "202612221352"}, {"BUILD_NUMBER": "202612221707"},
                       {"BUILD_NUMBER": "202612221835"}, {"BUILD_NUMBER": "202612231015"},
                       {"BUILD_NUMBER": "202612231345"}, {"BUILD_NUMBER": "202612231730"}, {"BUILD_NUMBER": "202612231920"},
                       {"BUILD_NUMBER": "202612232015"}, {"BUILD_NUMBER": "202612232045"},
                       {"GITHUB_REF": NEXT_STORE}, {"BUILD_NUMBER": "202612232145"},
                       {"GITHUB_REF": STORE}, {"BUILD_NUMBER": "202612222055"},
                       {"BUILD_NUMBER": "202612230730"},
                       {"GITHUB_REF": "refs/tags/r02-internal-1.12.6-202612220901"},
                       {"GITHUB_REF": TAG}, {"GITHUB_REF": "refs/tags/r02-internal-future"}):
            with self.subTest(**change):
                self.check_step("Verify release commit", False, **change)
                self.env.update(BUILD_NUMBER=change.get("BUILD_NUMBER", "202612211035"))
                self.prepare()
                self.check_step("Upload to TestFlight", False, **change)
                self.env["BUILD_NUMBER"] = "202612211035"
        self.assertEqual((self.root / "attempts").read_text().splitlines(), ["export None None"] * 19)

    def test_previous_store_tuple_is_retired(self):
        self.use_store()
        self.tool("gh", 'echo "123:$GITHUB_SHA"')
        for number, tree in (("202612222055", TREE),
                             ("202612230730", "8a4948ef33db536b95d8718eeb313b1dd29bb125")):
            with self.subTest(number=number):
                old = f"refs/tags/r02-store-1.12.6-{number}"
                self.env.update(BUILD_NUMBER=number, GITHUB_REF=old, TREE=tree,
                                GITHUB_WORKFLOW_REF=f"Daisuke134/anicca/.github/workflows/{WORKFLOW.name}@{old}")
                self.check_step("Verify release commit", False)
                self.prepare()
                self.check_step("Upload to TestFlight", False)
        self.assertNotIn("altool", (self.root / "attempts").read_text())

    def test_previous_internal_tuple_is_retired(self):
        for number, tree in (("202612220901", "c2735392755911e045451551cfac1b201b912ac8"),
                             ("202612221306", "b6db333d26bf5aa71735198607edb7fd3eb47ef6"),
                             ("202612221352", "b6db333d26bf5aa71735198607edb7fd3eb47ef6"),
                             ("202612221707", "3a0a69b697baf768fa2724039719bfd987ca56a7"),
                             ("202612221835", "c224d39f58be5429dbf6c3ffbe4c4ca48b97d004"),
                             ("202612231345", "5eceb764edb314b73b34b6949000978f896cd9c7"),
                             ("202612231730", "5e8c6cf03f06aa6becea5cfc9670b20c0e200bd8"),
                             ("202612231920", "7f061341f3a894cf8fc1bde09c5fa467ec640f48"),
                             ("202612232015", TREE)):
            with self.subTest(number=number):
                previous = f"refs/tags/r02-internal-1.12.6-{number}"
                self.env.update(BUILD_NUMBER=number, GITHUB_REF=previous,
                                GITHUB_WORKFLOW_REF=f"Daisuke134/anicca/.github/workflows/{WORKFLOW.name}@{previous}",
                                TREE=tree)
                self.check_step("Verify release commit", False)
                self.prepare()
                self.check_step("Upload to TestFlight", False)
        self.assertEqual((self.root / "attempts").read_text().splitlines(), ["export True False"] * 9)

    def test_original_release_still_uses_verified_ipa(self):
        self.env.update(MARKETING_VERSION="1.12.5", BUILD_NUMBER="202612211035", GITHUB_REF="refs/heads/main")
        self.check_step("Verify release commit")
        self.prepare()
        self.check_step("Upload to TestFlight")
        self.assertEqual((self.root / "attempts").read_text().splitlines(), ["export None None", "altool"])

    def test_missing_capability_or_changed_evidence_never_sends(self):
        self.check_step("Export IPA for App Store Connect", False, UNSUPPORTED="1")
        self.prepare()
        for change in ({"CDHASH": "e"*40}, {"REMOTE": "e"*40}, {"ANICCA_RELEASE_PROFILE_SHA256": "bad"}):
            self.check_step("Upload to TestFlight", False, **change)
        options = self.root / "build/ExportOptions.CI.plist"
        settings = plistlib.loads(options.read_bytes())
        settings["testFlightInternalTestingOnly"] = False
        options.write_bytes(plistlib.dumps(settings))
        self.check_step("Upload to TestFlight", False)
        self.assertEqual((self.root / "attempts").read_text().splitlines(), ["export True False"])

    def test_no_fallback_after_uncertain_upload(self):
        self.prepare()
        self.check_step("Upload to TestFlight", False, FAIL_EXPORT="1")
        self.assertEqual((self.root / "attempts").read_text().splitlines(),
                         ["export True False", "upload True False"])


if __name__ == "__main__":
    unittest.main()
