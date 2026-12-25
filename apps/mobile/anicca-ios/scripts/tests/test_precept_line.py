"""The company's precept line, checked on the app: a no is a no, leaving is easy, no invented scarcity.

Rule: anicca-ops team/RULES.md, RULE CORE-BUDDHIST-INTERVENTIONS.
"""
import json
from pathlib import Path
import re
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
COURSE = APP / "V13" / "let-go-course.json"
LANGS = {"ja", "en"}


def read(path):
    return (APP / path).read_text(encoding="utf-8")


class PaywallTests(unittest.TestCase):
    def test_declining_a_purchase_does_not_open_a_second_offer(self):
        self.assertNotIn("Retention", read("Onboarding/PaywallVariantBView.swift"))
        self.assertFalse((APP / "Onboarding/RetentionOfferSheet.swift").exists())

    def test_no_invented_discount_or_deadline(self):
        for path in ("V13/PaywallBody.swift", "Onboarding/PaywallVariantBView.swift"):
            self.assertIsNone(re.search(r"One-time offer|1回限り|50%|countdown|strikethrough", read(path), re.I), path)

    def test_onboarding_and_notifications_do_not_hurry_anyone(self):
        hurry = re.compile(r"one-time offer|1回限り|last chance|最後のチャンス|今実行しろ", re.I)
        for path in ("V13/OnboardingView.swift", "Resources/ja.lproj/Localizable.strings",
                     "Resources/en.lproj/Localizable.strings"):
            self.assertIsNone(hurry.search(read(path)), path)

    def test_no_plan_is_chosen_for_the_person(self):
        self.assertIn("@State private var choice: Choice?", read("Onboarding/PaywallIntroSteps.swift"))

    def test_menu_leads_straight_to_apples_cancel_screen(self):
        menu = read("V13/MenuSheet.swift")
        self.assertIn(".manageSubscriptionsSheet(isPresented: $showManagePlan)", menu)
        self.assertIn("v13-menu-manage-plan", menu)
        row = menu.split("showManagePlan = true", 1)[1].split("v13-menu-manage-plan", 1)[0]
        self.assertIn("解約", row)
        for lang in ("en", "es", "fr", "de", "ptBR"):
            self.assertRegex(row, lang + r': "[^"]+"')


class CourseTests(unittest.TestCase):
    def setUp(self):
        self.days = json.loads(COURSE.read_text(encoding="utf-8"))

    def test_fourteen_short_days_in_order(self):
        self.assertEqual([d["day"] for d in self.days], list(range(1, 15)))
        self.assertTrue(all(d["minutes"] == 5 for d in self.days))

    def test_every_day_names_its_source_and_has_both_languages(self):
        for d in self.days:
            with self.subTest(day=d["day"]):
                self.assertRegex(d["ref"], r"^(MN|SN|AN|Dhp|Snp) \d+(\.\d+)?$")
                self.assertEqual(set(d["text"]), LANGS)
                for text in d["text"].values():
                    self.assertEqual(set(text), {"title", "meaning", "practice", "question"})
                    self.assertTrue(all(v.strip() for v in text.values()))

    def test_no_buddha_quotes_cures_or_guilt(self):
        banned = re.compile(r"ブッダ(は|が)言|「仏陀|治り|治る|治療|必ず|失敗|サボ|Buddha (said|says)|cure|heal|guarantee|you failed|streak", re.I)
        for d in self.days:
            for text in d["text"].values():
                self.assertIsNone(banned.search(" ".join(text.values())), d["day"])

    def test_missing_a_day_never_resets_and_the_first_three_days_are_free(self):
        source = read("V13/LetGoCourse.swift")
        self.assertIn("static let freeDays = 3", source)
        self.assertNotRegex(source, r"(?i)streak|reset\(")


class ScreenTests(unittest.TestCase):
    def setUp(self):
        self.view = read("V13/LetGoView.swift")

    def test_hidden_until_the_price_is_approved(self):
        self.assertIn("static var showLetGoCourse = false", read("V13/OnboardingConfig.swift"))
        self.assertIn("if OnboardingConfig.showLetGoCourse {", read("V13/MenuSheet.swift"))

    def test_price_comes_from_the_store_and_a_no_ends_there(self):
        self.assertIsNone(re.search(r"¥\d|\$\d+\.\d\d|\d円", self.view))
        self.assertIn("product.localizedPriceString", self.view)
        self.assertIn("自動更新はありません", self.view)
        self.assertIn("let-go-not-now", self.view)
        self.assertIn("無料で渡します", self.view)

    def test_help_is_never_behind_payment_and_answers_stay_on_the_device(self):
        content = self.view.split("private var content", 1)[1].split("// MARK: Check-in", 1)[0]
        self.assertLess(content.index("pause"), content.index("offer"))
        self.assertIn("findahelpline.com", self.view)
        analytics = read("V13/V13Analytics.swift").split("func letGoDayFinished", 1)[1].split("static func menuOpened", 1)[0]
        self.assertIsNone(re.search(r"note|feeling|trouble", analytics))
        shared = read("V13/V13Analytics.swift").split("func letGoBenefitShared", 1)[1].split("static func menuOpened", 1)[0]
        self.assertIn("permission.allows(", shared)
        self.assertIsNone(re.search(r"note", shared))
        self.assertIn('".letGo"', read("V13/ClingingSurvey.swift"))


if __name__ == "__main__":
    unittest.main()
