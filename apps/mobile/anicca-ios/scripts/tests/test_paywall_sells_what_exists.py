"""The price screen may only promise what the elder's room gives (chat is gone)."""
import json
import re
import unittest
from pathlib import Path

RES = Path(__file__).resolve().parents[2] / "aniccaios/Resources"
KEYS = ("paywall_b_title",)
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR")
CHAT = re.compile(r"chat|チャット|通まで|通目|messag|mensaje|mensage|nachricht|écrit|weiterschreib|convers", re.I)


class PaywallCopyTests(unittest.TestCase):
    def test_trial_describes_suggested_time_not_a_picker_or_a_stop_time(self):
        app = RES.parent
        rows = {row["id"]: row for row in json.loads((app / "V13/Elder/elder-script.json").read_text())}
        begun = (app / "Onboarding/PaywallIntroSteps.swift").read_text().split("struct PaywallBegunStepView", 1)[1]
        contract = (app / "V13/MenuSheet.swift").read_text().split("private var plan: some View", 1)[1].split("} footer:", 1)[0]
        self.assertIn('detail: ElderScript.ui("d.todayPractice")', contract)
        self.assertNotIn("any length", contract)
        # A practice without a timer is also available on the free path.
        self.assertIn('ui("d.r3")', (app / "Onboarding/PaywallIntroSteps.swift").read_text())
        for lang, suggested, start in (
            ("ja", "提案", "提案"), ("en", "suggest", "suggest"), ("es", "suger", "suger"),
            ("fr", "propos", "propos"), ("de", "empfohl", "empfehl"),
            ("pt-BR", "suger", "suger"), ("ko", "추천", "추천")
        ):
            with self.subTest(lang=lang):
                self.assertIn(suggested, rows["ui.d.r3"][lang].lower())
                self.assertIn("15", rows["ui.d.r3f"][lang])
                self.assertIn("1", rows["ui.d.r3d"][lang])
                self.assertIn(start, rows["ui.d.todayPractice"][lang].lower())
        self.assertIn('ui("d.todayPractice")', begun)

    def test_price_screen_does_not_sell_chat(self):
        for lang in LANGS:
            strings = (RES / f"{lang}.lproj/Localizable.strings").read_text(encoding="utf-8")
            for key in KEYS:
                found = re.findall(rf'^"{key}" = "(.*)";$', strings, re.M)
                self.assertEqual(len(found), 1, (lang, key))
                self.assertIsNone(CHAT.search(found[0]), (lang, key, found[0]))

    def test_price_screen_is_the_elders_room_and_the_last_of_four_steps(self):
        app = RES.parent
        price = (app / "Onboarding/PaywallVariantBView.swift").read_text(encoding="utf-8")
        for old in ("AppBackground(", "AppTheme", "ChunkyButtonStyle", "design: .serif", "RetentionOfferSheet"):
            self.assertNotIn(old, price)
        self.assertIn('ui("d.free"), action: onDismiss', price)
        self.assertIn("PaywallLook.ground", price)
        steps = (app / "Onboarding/PaywallIntroSteps.swift").read_text(encoding="utf-8")
        page = steps.split("struct PaywallPage", 1)[1].split("struct PaywallEntryStepView", 1)[0]
        self.assertLess(page.index("PaywallButtonStyle()"), page.index("PaywallButtonStyle(free: true)"))
        before, after = steps.split("struct PaywallBegunStepView", 1)
        self.assertEqual(before.count("PaywallPage(title:"), 3)  # choose, compare, reminder: "stay free" on each
        self.assertEqual(before.count("onFree: onFree"), 3)
        self.assertEqual(after.count("PaywallPage(title:"), 1)  # after the trial began
        # No promise to someone who refused, or whose notice was never set.
        self.assertIn("told = await RenewalNotice.registered(for: trial.end)", after)
        self.assertIn("guard [.authorized, .provisional, .ephemeral].contains(status) else { return false }", before)
        room = (app / "V13/Elder/ElderRoomView.swift").read_text(encoding="utf-8")
        self.assertIn("plansFirst: false", room)
        self.assertNotIn("plansFirst = true", room)



if __name__ == "__main__":
    unittest.main()
