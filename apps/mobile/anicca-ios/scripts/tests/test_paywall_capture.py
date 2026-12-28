"""Exercise the CI evidence boundary without Xcode or a simulator."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "capture-paywall-storekit.sh"
WORKFLOW = SCRIPT.parents[4] / ".github/workflows/anicca-paywall-storekit-proof.yml"


class PaywallCaptureTests(unittest.TestCase):
    def test_each_price_belongs_to_its_own_current_storekit_control(self):
        import json
        root = SCRIPT.parents[1]
        store = json.loads((root / "aniccaios/Anicca.storekit").read_text())
        self.assertEqual(store["settings"]["_storefront"], "USA")
        prices = {s["recurringSubscriptionPeriod"]: s["displayPrice"]
                  for g in store["subscriptionGroups"] for s in g["subscriptions"]}
        case = (root / "aniccaiosUITests/PaywallE2ETests.swift").read_text().split("private func capture(lang:", 1)[1]
        for plan, period in (("annual", "P1Y"), ("monthly", "P1M")):
            self.assertIn(f'let {plan} = app.buttons["paywall-plan-{plan}"]', case)
            self.assertIn(f'{plan}.label.contains("${prices[period]}")', case)
        self.assertIn('let disclosure = app.staticTexts["paywall-billing-disclosure"]', case)
        self.assertIn(f'disclosure.label.contains("${prices["P1Y"]}")', case)

    def test_prices_use_only_this_attempt_and_keep_xcode_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts").mkdir()
            script = root / "scripts" / SCRIPT.name
            shutil.copyfile(SCRIPT, script)
            for folder in ("paywall-proof", "previous"):
                (root / folder).mkdir()
                (root / folder / "paywall-en.png").write_text(folder)
            stub = root / "xcodebuild"
            stub.write_text("""#!/bin/bash
printf '%s\\n' "$@" > args
if [[ "$MODE" == fail ]]; then exit 65; fi
dir="${TEST_RUNNER_PAYWALL_PROOF_DIR:?}"
echo fresh > "$dir/paywall-ja.png"
if [[ "$MODE" == both ]]; then echo fresh > "$dir/paywall-en.png"; fi
""")
            stub.chmod(0o755)
            output = root / "output"
            attempts = set()
            for mode, expected in (("fail", 65), ("both", 0), ("partial", 1)):
                output.write_text("")
                env = dict(PATH=f"{tmp}:/bin:/usr/bin", SIMULATOR_NAME="mock",
                           PAYWALL_PROOF_DIR=str(root / "previous"), GITHUB_OUTPUT=str(output),
                           MODE=mode, PAYWALL_TEST="prices")
                result = subprocess.run(["bash", script], env=env)
                self.assertEqual(result.returncode, expected)
                self.assertEqual((root / "paywall-proof/paywall-en.png").read_text(), "paywall-proof")
                directory = Path(output.read_text().strip().split("=", 1)[1])
                self.assertNotIn(directory, attempts)
                attempts.add(directory)
                pngs = sorted(p.read_text().strip() for p in directory.glob("*.png"))
                self.assertEqual(pngs, ["fresh"] * {"fail": 0, "both": 2, "partial": 1}[mode])
            tests = [arg for arg in (root / "args").read_text().splitlines() if arg.startswith("-only-testing:")]
            self.assertEqual(tests, ["-only-testing:aniccaiosUITests/PaywallStoreKitScreenshotTests/"
                                     f"testPaywallStoreKitScreenshot{lang}" for lang in ("JA", "EN")])
            upload = WORKFLOW.read_text().split("actions/upload-artifact@")[-1]
            self.assertIn("${{ steps.capture.outputs.proof_dir }}/*.png", upload)
            self.assertNotIn("anicca-ios/paywall-proof", upload)
