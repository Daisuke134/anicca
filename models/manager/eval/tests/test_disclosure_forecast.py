import unittest

from models.manager.eval.disclosure_forecast import examples, parse, report


def turn(text, value=''):
    act = dict(act="INFORM", slot="date", canonical_values=[value])
    return dict(speaker="USER", utterance=text, frames=[dict(service="trip", actions=[act])])


class DisclosureForecast(unittest.TestCase):
    def test_only_history_is_visible_even_when_target_changes(self):
        system = dict(speaker="SYSTEM", utterance="Which city?", frames=[])
        past = [turn("hello", "Monday"), system]
        a = examples([dict(turns=past+[turn("answer", " monday ")])])
        b = examples([dict(turns=past+[turn("secret", "Tuesday"), turn("future")])])
        self.assertEqual(a[1][:2], b[1][:2])
        self.assertIn("Which city?", a[1][1])
        self.assertNotIn("answer", a[1][1])
        self.assertEqual([r[2] for r in a], [1, 0])
        self.assertEqual([r[2] for r in b], [1, 1, 0])
        self.assertEqual(examples([dict(turns=[turn("hi")])])[0][2], 0)

    def test_paired_input_required(self):
        good = ["0 0 5 .1 .9", "0 1 5 .9 .1"]
        self.assertEqual(parse(good, 1), [[.1], [.9]])
        for lines in (good[:1], good*2, good[::-1], good[:1]*2,
                      [good[0], "0 1 5 nan nan"], [good[0], "0 1 5 1.2 -.2"],
                      [good[0], "0 1 5 .8 .1"], [good[0], "0 1 3 .9 .1"]):
            with self.assertRaises(ValueError):
                parse(lines, 1)

    def test_brier_and_paired_sign(self):
        cases = [(0, "", 1), (0, "", 0), (1, "", 1)]
        stats = report(cases, cases, [[0., 1., 0.], [1., 0., 1.]])
        self.assertEqual(stats["brier"]["manager"], 0)
        self.assertEqual(stats["brier"]["dev_by_turn"], 0)
        self.assertEqual(stats["manager_minus"]["qwen"], [-1, -1, -1])

    def test_scores_attached_to_other_input_are_rejected(self):
        import hashlib
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from models.manager.eval.disclosure_forecast import run

        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"test").mkdir()
            raw = b'[]'
            source = "test/questions.json"
            (root/source).write_bytes(raw)
            (root/"scores").write_text("incorrect-digest\n")
            with patch.dict("models.manager.eval.disclosure_forecast.PINS",
                            {source: hashlib.sha256(raw).hexdigest()}, clear=True):
                with self.assertRaisesRegex(ValueError, "input digest mismatch"):
                    run(root, root/"scores")
                (root/source).write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "source digest mismatch"):
                    run(root)
