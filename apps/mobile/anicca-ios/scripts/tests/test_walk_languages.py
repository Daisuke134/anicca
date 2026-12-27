"""The walk waits for the elder's own words. They must be the words in the script, in all six languages."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class WalkLanguages(unittest.TestCase):
    def test_the_walk_knows_the_words_of_every_language(self):
        data = json.loads((ROOT / "aniccaios/V13/Elder/elder-script.json").read_text())
        rows = {r["id"]: r for r in (data if isinstance(data, list) else data["lines"])}
        test = (ROOT / "aniccaiosUITests/ScreenshotTests.swift").read_text()
        found = re.findall(r'^ +"([\w-]+)": \("(\w+)", "([^"]+)", "([^"]+)", "([^"]+)", "([^"]+)"\),$', test, re.M)
        self.assertEqual({f[0] for f in found}, {"ja", "en", "es", "fr", "de", "pt-BR"})
        for lang, locale, inward, outward, listen, in_row in found:
            self.assertEqual(locale.split("_")[0], lang.split("-")[0])
            self.assertTrue(rows["first.in"][lang].startswith(inward), lang)
            self.assertTrue(rows["first.out"][lang].startswith(outward), lang)
            self.assertEqual(rows["ui.listen"][lang], listen)
            self.assertEqual(rows["ui.inrow"][lang], in_row)


if __name__ == "__main__":
    unittest.main()
