"""Run the real Xcode Cloud post-clone hook against isolated build inputs."""

import base64
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "ci_scripts/ci_post_clone.sh"
VARIABLE = "ANICCA_PRODUCTION_XCCONFIG_B64"


class CloudBuildConfigTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Xcode Cloud needs a post-clone hook")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.app = self.root / "checkout/apps/mobile/anicca-ios"
        self.hook = self.app / "ci_scripts/ci_post_clone.sh"
        self.hook.parent.mkdir(parents=True)
        shutil.copy2(SCRIPT, self.hook)
        self.target = self.app / "Configs/Production.xcconfig"
        self.target.parent.mkdir()
        self.target.write_text("existing production config\n")

    def test_the_release_profile_is_read_by_sh_and_a_cloud_value_wins(self):
        import json
        profile = SCRIPT.with_name("release-profile.env")
        read = lambda **env: subprocess.run(
            ["/bin/sh", "-euc", '. "$1"; printf "%s\\n" "$ANICCA_RELEASE_VERSION" "$ANICCA_RELEASE_ENTITLEMENT_MAP" '
             '"$ANICCA_CLOUD_PROFILE_SHA256" "$ANICCA_RELEASE_PROFILE_SHA256"', "sh", str(profile)],
            env=env, capture_output=True, text=True, check=True).stdout.splitlines()
        version, rights, cloud, release = read()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertEqual(len(json.loads(rights)), 1)
        for digest in (cloud, release):
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
        self.assertEqual(read(ANICCA_RELEASE_VERSION="9.9.9")[0], "9.9.9")

    def test_archive_reports_only_missing_names_or_failure_stage(self):
        import hashlib
        pre = self.hook.with_name("ci_pre_xcodebuild.sh")
        shutil.copy2(SCRIPT.with_name(pre.name), pre)
        config = ("REVENUECAT_API_KEY = fixture-sdk\n"
                  "REVENUECAT_ENTITLEMENT_ID = fixture-id\n"
                  "INFOPLIST_KEY_REVENUECAT_API_KEY = $(REVENUECAT_API_KEY)\n"
                  "INFOPLIST_KEY_REVENUECAT_ENTITLEMENT_ID = $(REVENUECAT_ENTITLEMENT_ID)\n")
        mapping = "ANICCA_RELEASE_ENTITLEMENT_MAP"
        profile = "ANICCA_CLOUD_PROFILE_SHA256"
        env = {"PATH": os.environ["PATH"], "CI_XCODEBUILD_ACTION": "archive"}
        valid = {mapping: '{"fixture-id":"fixture-pro"}',
                 profile: hashlib.sha256(b"fixture-sdk\0fixture-id\0fixture-pro").hexdigest()}
        for settings, message in [
            ({}, "missing " + mapping + ", " + profile),
            ({mapping: valid[mapping]}, "missing " + profile),
            ({**valid, mapping: "private-input"}, "entitlement map"),
            ({**valid, mapping: '{"fixture-id":null}'}, "entitlement map"),
            ({**valid, profile: "入力"}, "profile mismatch"),
            ({**valid, profile: "0" * 64}, "profile mismatch"),
            (valid, ""),
        ]:
            with self.subTest(stage=message):
                self.target.write_text(config)
                result = subprocess.run([str(pre)], cwd=self.root, env={**env, **settings},
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, not message)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "Unverified Xcode Cloud subscription configuration: "
                                 + message + "\n" if message else "")
                self.assertEqual(self.target.read_text(), config if message else
                                 config.replace("fixture-id", "fixture-pro"))

    def run_hook(self, encoded):
        env = dict(os.environ)
        env.pop(VARIABLE, None)
        if encoded is not None:
            env[VARIABLE] = encoded
        return subprocess.run(
            [str(self.hook)], cwd=self.root, env=env,
            capture_output=True, text=True, check=False,
        )

    def assert_preserved(self):
        self.assertEqual(self.target.read_text(), "existing production config\n")
        self.assertEqual(list(self.target.parent.glob(".Production.xcconfig.*")), [])

    def test_valid_config_is_exact_private_and_not_logged_from_another_cwd(self):
        config = b"REVENUECAT_API_KEY = fixture-only-key\nRESET_ON_LAUNCH = NO\n"
        result = self.run_hook(base64.b64encode(config).decode())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target.read_bytes(), config)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("fixture-only-key", result.stdout + result.stderr)
        self.assertEqual(list(self.target.parent.glob(".Production.xcconfig.*")), [])

    def test_missing_secret_fails_and_preserves_existing_config(self):
        result = self.run_hook(None)
        self.assertNotEqual(result.returncode, 0)
        self.assert_preserved()

    def test_empty_secret_fails_and_preserves_existing_config(self):
        result = self.run_hook("")
        self.assertNotEqual(result.returncode, 0)
        self.assert_preserved()

    def test_malformed_base64_cannot_replace_config_with_partial_output(self):
        result = self.run_hook(base64.b64encode(b"fixture-only-key").decode() + "!")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("fixture-only-key", result.stdout + result.stderr)
        self.assert_preserved()

    def test_empty_decoded_input_fails_and_preserves_existing_config(self):
        result = self.run_hook(" \n")
        self.assertNotEqual(result.returncode, 0)
        self.assert_preserved()


if __name__ == "__main__":
    unittest.main()
