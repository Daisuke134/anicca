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


if __name__ == "__main__":
    unittest.main()
