"""Korean must remain selected from locale resolution through the current practice UI."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
V13 = APP / "V13"


class KoreanPractice(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_locale_and_fallback(self):
        code = (V13 / "OnboardingConfig.swift").read_text() + """
for tag in ["ko", "ko_KR", "KO-kr"] {
    L10n.lang = L10n.resolveLocale(tag)
    precondition(L10n.lang == "ko" && L10n.supportedLocales.contains(L10n.lang))
    precondition(L10n.t("閉じる", "Close", ko: "닫기") == "닫기")
    precondition(L10n.t("閉じる", "Close") == "Close")
}
"""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "main.swift"
            source.write_text(code)
            subprocess.run(["swift", str(source)], check=True)

    def test_existing_member_consent_in_the_menu_uses_korean(self):
        text = (APP / "V13/VoiceDuet.swift").read_text()
        controls = text.split("struct VoiceDuet: View", 1)[0] + text.split("struct VoiceConsentWithdrawal: View", 1)[1]
        self.assertEqual(controls.count('L10n.t6(ko: "'), 5)
        self.assertIn("음성 전송 동의 철회", controls)

    def test_current_surfaces(self):
        for file in ["V13/Elder/ElderShare", "V13/Elder/ElderPractices", "V13/Elder/ElderRecord",
                     "V13/Elder/ElderRoomView", "V13/MenuSheet", "Onboarding/PaywallIntroSteps",
                     "Onboarding/PaywallVariantBView", "V13/CrisisSupport"]:
            with self.subTest(file=file):
                text = (APP / (file + ".swift")).read_text()
                self.assertNotRegex(text, r"L10n\.t6\(\s*ja:")
        strings = (APP / "Resources/ko.lproj/Localizable.strings").read_text()
        self.assertIn('"common_close" = "닫기";', strings)
        paywall = (APP / "Onboarding/PaywallIntroSteps.swift").read_text()
        self.assertRegex(paywall, r'content\.title = .*"아니짜"')

    def test_silent_start_without_recorded_narration(self):
        first = (V13 / "Elder/ElderFirstMinuteView.swift").read_text()
        starts = first.split('Button(ui("start.voice"))')[1].split('Button(ui("start.quiet"))')[0]
        self.assertNotIn("if ElderVoice.speaks", starts)
        self.assertIn('Button(ui("start.quiet")) { onStart(false) }', first)

    def test_no_promises_of_missing_recordings_or_local_numbers_abroad(self):
        rows = {r["id"]: r["ko"] for r in json.loads((V13 / "Elder/elder-script.json").read_text())}
        self.assertNotIn("목소리", rows["ui.start.voice"])
        self.assertNotIn("듣기", rows["ui.listen"])
        crisis = (V13 / "CrisisSupport.swift").read_text()
        self.assertNotRegex(crisis, r'ko:\s*"[^"]*(?:119|112)')
