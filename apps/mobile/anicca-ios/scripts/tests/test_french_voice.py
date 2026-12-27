"""The elder says "tu" to one person. A formal "vous" screen reads like another speaker."""
import json
import re
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder/elder-script.json"
FORMAL = re.compile(r"\b(vous|votre|vos|\w{2,}ez)\b", re.IGNORECASE)
# "chez" is a preposition; hundred.3 speaks to two people sitting together.
PLURAL = {"hundred.3"}


def formal(text):
    return [w for w in FORMAL.findall(text) if w.lower() not in {"chez", "assez", "nez"}]


class FrenchVoiceTests(unittest.TestCase):
    def test_formal_words_are_seen(self):
        self.assertEqual(formal("Du jour où vous ouvrez l’app. Parcourez ce chemin."), ["vous", "ouvrez", "Parcourez"])
        self.assertEqual(formal("Chez moi, c’est assez."), [])

    def test_the_elder_never_says_vous_to_one_person(self):
        rows = json.loads(SCRIPT.read_text(encoding="utf-8"))
        bad = {r["id"]: formal(r.get("fr", "")) for r in rows if r["id"] not in PLURAL}
        self.assertEqual({k: v for k, v in bad.items() if v}, {})


if __name__ == "__main__":
    unittest.main()
