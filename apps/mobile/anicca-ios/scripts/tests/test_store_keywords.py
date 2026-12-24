"""App Store keyword field: Apple's written rules, checked on the drafts for the next version."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import store_keywords as sk

DOCS = Path(__file__).resolve().parents[5] / "docs" / "app-store"
APP_LANGUAGES = {"ja", "en-US", "en-GB", "en-AU", "en-CA", "es-ES", "es-MX",
                 "fr-FR", "fr-CA", "de-DE", "pt-BR", "pt-PT"}


class RuleTests(unittest.TestCase):
    def codes(self, keywords, name="Anicca – Buddhist AI Guide", subtitle="Chat about meditation and life"):
        return {code for code, _ in sk.problems(keywords, name, subtitle)}

    def test_accepts_a_clean_field(self):
        self.assertEqual(self.codes("buddha,theravada,letting go"), set())

    def test_flags_more_than_100_characters(self):
        self.assertIn("too_long", self.codes(",".join(["abcdefghi"] * 11)))

    def test_counts_characters_not_bytes(self):
        self.assertNotIn("too_long", self.codes("無" * 100, "アニッチャ", "瞑想"))

    def test_flags_a_word_already_in_name_or_subtitle(self):
        self.assertIn("in_name", self.codes("buddha,Meditation"))
        self.assertIn("in_name", self.codes("瞑想,無常", "アニッチャ AI長老", "仏教と瞑想の振り返り"))

    def test_flags_singular_and_plural_of_the_same_word(self):
        self.assertIn("duplicate", self.codes("precept,precepts"))
        self.assertIn("in_name", self.codes("guides"))

    def test_flags_repeated_terms_spaces_and_empty_slots(self):
        self.assertIn("duplicate", self.codes("buddha,buddha"))
        self.assertIn("spacing", self.codes("buddha, dharma"))
        self.assertIn("spacing", self.codes("buddha,,dharma"))

    def test_flags_competing_app_names(self):
        self.assertIn("competitor", self.codes("calm,buddha"))
        self.assertNotIn("competitor", self.codes("calmness"))


class DraftTests(unittest.TestCase):
    def test_drafts_cover_exactly_the_languages_the_app_speaks(self):
        self.assertEqual({p.stem for p in (DOCS / "next").glob("*.strings")}, APP_LANGUAGES)

    def test_drafts_change_only_the_keyword_field(self):
        for path in (DOCS / "next").glob("*.strings"):
            with self.subTest(locale=path.stem):
                self.assertEqual(set(sk.read_strings(path)), {"keywords"})

    def test_drafts_pass_every_rule_and_use_the_field(self):
        for locale in sorted(APP_LANGUAGES):
            with self.subTest(locale=locale):
                info = sk.read_strings(DOCS / "1.12.7-info" / f"{locale}.strings")
                keywords = sk.read_strings(DOCS / "next" / f"{locale}.strings")["keywords"]
                self.assertEqual(sk.problems(keywords, info["name"], info["subtitle"]), [])
                self.assertGreaterEqual(len(keywords), 90)

    def test_audit_finds_the_live_japanese_repeats(self):
        row = sk.audit(DOCS / "1.12.7", DOCS / "1.12.7-info")["ja"]
        self.assertEqual(row["length"], 30)
        self.assertEqual({d for c, d in row["problems"] if c == "in_name"}, {"瞑想", "仏教"})


if __name__ == "__main__":
    unittest.main()
