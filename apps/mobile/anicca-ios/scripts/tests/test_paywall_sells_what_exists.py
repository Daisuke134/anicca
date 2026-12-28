"""The price screen may only promise what the elder's room gives (chat is gone)."""
import re
import unittest
from pathlib import Path

RES = Path(__file__).resolve().parents[2] / "aniccaios/Resources"
KEYS = ("paywall_b_title",)
LANGS = ("ja", "en", "es", "fr", "de", "pt-BR")
CHAT = re.compile(r"chat|チャット|通まで|通目|messag|mensaje|mensage|nachricht|écrit|weiterschreib|convers", re.I)


class PaywallCopyTests(unittest.TestCase):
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
