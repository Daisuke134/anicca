"""The walk waits for the elder's own words. They must be the words in the script, in every supported language."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class WalkLanguages(unittest.TestCase):
    def test_korean_region_and_capture_language(self):
        project = (ROOT / "aniccaios.xcodeproj/project.pbxproj").read_text()
        regions = project.split("knownRegions = (", 1)[1].split(");", 1)[0]
        self.assertRegex(regions, r"(?m)^\s*ko,")
        capture = (ROOT / "scripts/capture-offline-screens.sh").read_text()
        pattern = capture.split(" =~ ", 1)[1].split(" ]]", 1)[0]
        for selection in ("ko", "ja,en", "es,fr,de,pt-BR,ko"):
            self.assertRegex(selection, pattern)
        self.assertNotRegex("ko,unknown", pattern)

    def test_the_walk_knows_the_words_of_every_language(self):
        data = json.loads((ROOT / "aniccaios/V13/Elder/elder-script.json").read_text())
        rows = {r["id"]: r for r in (data if isinstance(data, list) else data["lines"])}
        test = (ROOT / "aniccaiosUITests/ScreenshotTests.swift").read_text()
        found = re.findall(r'^ +"([\w-]+)": \("(\w+)", "([^"]+)", "([^"]+)", "([^"]+)", "([^"]+)"\),$', test, re.M)
        self.assertEqual({f[0] for f in found}, {"ja", "en", "es", "fr", "de", "pt-BR", "ko"})
        for lang, locale, inward, outward, listen, in_row in found:
            self.assertEqual(locale.split("_")[0], lang.split("-")[0])
            self.assertTrue(rows["first.in"][lang].startswith(inward), lang)
            self.assertTrue(rows["first.out"][lang].startswith(outward), lang)
            self.assertEqual(rows["ui.listen"][lang], listen)
            self.assertEqual(rows["ui.inrow"][lang], in_row)


if __name__ == "__main__":
    unittest.main()
