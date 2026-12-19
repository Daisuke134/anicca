import unittest

from scripts.public_english_first_guard import audit_public_english_first


class PublicEnglishFirstGuardTests(unittest.TestCase):
    def test_primary_english_and_secondary_japanese_pass(self):
        pages = [
            {
                "route": "/en",
                "is_html": True,
                "is_secondary_locale": False,
                "content": '<html lang="en"><body><h1>Let go of obsessions.</h1></body></html>',
            },
            {
                "route": "/ja",
                "is_html": True,
                "is_secondary_locale": True,
                "content": '<html lang="ja"><body><h1>執着を手放す。</h1></body></html>',
            },
        ]
        report = audit_public_english_first(pages)
        self.assertTrue(report.passed)
        self.assertEqual(report.primary_pages_checked, 1)
        self.assertEqual(report.secondary_pages_skipped, 1)

    def test_fails_when_primary_public_page_is_japanese_or_missing_lang(self):
        pages = [
            {
                "route": "/",
                "is_html": True,
                "is_secondary_locale": False,
                "content": '<html lang="ja"><body><h1>これは日本語メインページです</h1></body></html>',
            },
            {
                "route": "/managerbench",
                "is_html": True,
                "is_secondary_locale": False,
                "content": "<html><body><h1>ManagerBench</h1></body></html>",
            },
        ]
        report = audit_public_english_first(pages)
        self.assertFalse(report.passed)
        reasons = {v["reason"] for v in report.violations}
        self.assertIn("primary_html_lang_not_en:ja", reasons)
        self.assertIn("missing_html_lang_attribute", reasons)
        self.assertTrue(any(r.startswith("primary_page_cjk_ratio_exceeded:") for r in reasons))


if __name__ == "__main__":
    unittest.main()
