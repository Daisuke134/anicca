"""Regression checks for the StoreKit trial run; no device or account required."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"


class TrialReceiptTests(unittest.TestCase):
    def test_annual_b_is_one_week_free(self):
        store = json.loads((APP / "Anicca.storekit").read_text())
        offer, = [s["introductoryOffer"] for g in store["subscriptionGroups"]
                  for s in g["subscriptions"] if s["productID"] == "ai.anicca.app.ios.yearly.b"]
        self.assertEqual((offer["paymentMode"], offer["numberOfPeriods"], offer["subscriptionPeriod"]),
                         ("free", 1, "P7D"))

    def test_after_purchase_keeps_seven_languages_and_one_today_label(self):
        page = (APP / "Onboarding/PaywallIntroSteps.swift").read_text().split("struct PaywallBegunStepView: View {")[1]
        for fragment in ("今日：1時間まで、好きな長さで座れる", "Today: sit any length, up to 1 hour",
                         "told ? date(ask) : from(ask)", "date(trial.end)", "いま、座ってみる",
                         "RenewalNotice.registered(for: trial.end)"):
            self.assertIn(fragment, page)
        self.assertNotIn('ui("d.today")', page)
        blocks = page.split("L10n.t6(")[1:]
        self.assertGreaterEqual(len(blocks), 7)
        for block in blocks:
            self.assertEqual(re.findall(r'\b(ko|ja|en|es|fr|de|ptBR): "', block),
                             ["ko", "ja", "en", "es", "fr", "de", "ptBR"])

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
