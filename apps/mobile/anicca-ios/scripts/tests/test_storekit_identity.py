"""Regression checks for the StoreKit trial run; no device or account required."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"


class StoreKitIdentityTests(unittest.TestCase):

    def test_trial_only_passes_private_id_to_debug_simulator(self):
        workflow = (ROOT.parents[2] / ".github/workflows/anicca-paywall-storekit-proof.yml").read_text()
        self.assertIn("TEST_RUNNER_ANICCA_STOREKIT_TEST_USER_ID: ${{ github.event_name == 'workflow_dispatch' && inputs.test == 'testTrialPurchaseShowsItsDays' && secrets.ANICCA_STOREKIT_TEST_USER_ID || '' }}", workflow)
        ui = (ROOT / "aniccaiosUITests/PaywallE2ETests.swift").read_text()
        trial = ui.split("func testTrialPurchaseShowsItsDays() throws {")[1].split("\n    }")[0]
        key = '"ANICCA_STOREKIT_TEST_USER_ID"'
        self.assertLess(trial.index("XCTFail("), trial.index("app.launch()"))
        self.assertIn("app.launchEnvironment[" + key + "] = testUserID", trial)
        self.assertIn("#if DEBUG && targetEnvironment(simulator)", trial)
        self.assertIn('testUserID.hasPrefix("anicca-storekit-")', trial)
        self.assertIn('bought.productIdentifier, "ai.anicca.app.ios.yearly.b"', trial)
        self.assertIn("Your 7 days have begun", trial)
        self.assertNotIn("Self.snapshot(", trial)
        self.assertEqual(ui.count("--storekit-trial-test"), 1)
        self.assertNotIn("testUserID", next(s for s in trial.splitlines() if "launchArguments" in s))
        source = (APP / "Services/SubscriptionManager.swift").read_text()
        config = source.split("func configure() {")[1].split("Purchases.shared.delegate")[0]
        private = config.split("#if DEBUG && targetEnvironment(simulator)")[1].split("#endif")[0]
        self.assertIn('launchArguments.contains("--storekit-trial-test")', private)
        self.assertIn("environment[" + key + "]", private)
        self.assertIn('testUserID.hasPrefix("anicca-storekit-")', private)
        self.assertIn("with(appUserID: testUserID)", private)
        self.assertNotIn("print(", private)
        self.assertNotIn("with(appUserID:", config.replace(private, ""))

    def test_default_capture_excludes_trial_and_explicit_trial_needs_identity(self):
        import subprocess
        import tempfile
        script = ROOT / "scripts/capture-paywall-storekit.sh"
        with tempfile.TemporaryDirectory() as folder:
            stub = Path(folder) / "xcodebuild"
            stub.write_text('#!/bin/bash\nprintf "%s\\n" "$@" > "$PAYWALL_PROOF_DIR/../args"\nexit 65\n')
            stub.chmod(0o755)
            env = dict(PATH=folder + ":/bin:/usr/bin", SIMULATOR_NAME="mock", PAYWALL_PROOF_DIR=folder)
            trial = "testTrialPurchaseShowsItsDays"
            result = subprocess.run(["bash", script], env=env, capture_output=True)
            self.assertEqual(result.returncode, 65)
            args = (Path(folder) / "args").read_text()
            self.assertIn("-skip-testing:aniccaiosUITests/PaywallStoreKitScreenshotTests/" + trial, args)
            result = subprocess.run(["bash", script], env=dict(env, PAYWALL_TEST=trial), capture_output=True)
            self.assertEqual(result.returncode, 2)
            identity = "anicca-storekit-00000000-0000-4000-8000-000000000000"
            result = subprocess.run(["bash", script], env=dict(
                env, PAYWALL_TEST=trial, TEST_RUNNER_ANICCA_STOREKIT_TEST_USER_ID=identity), capture_output=True)
            self.assertEqual(result.returncode, 65)
            args = (Path(folder) / "args").read_text()
            self.assertIn("-only-testing:aniccaiosUITests/PaywallStoreKitScreenshotTests/" + trial, args)
            self.assertNotIn(identity, args + (result.stdout + result.stderr).decode())
