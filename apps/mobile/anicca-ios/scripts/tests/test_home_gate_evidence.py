"""Replay synthetic Maestro dumps without launching an app or sending a message."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
GOALS = "v13-header-goals-pill"


def screen(*pairs):
    return json.dumps({"children": [
        {"attributes": {"resource-id": ident, "accessibilityText": text}}
        for ident, text in pairs
    ]})


def check(t0, t1, *, goals=False, tabs=False):
    with tempfile.TemporaryDirectory() as d:
        paths = [Path(d, name) for name in ("t0", "t1")]
        for path, data in zip(paths, (t0, t1)):
            path.write_text(data)
        args = [sys.executable, SCRIPTS / "e2e_gate_quote_check.py", *paths]
        if goals:
            args.append("--goals")
        if tabs:
            args.append("--tabs")
        return json.loads(subprocess.check_output(args, text=True))


class HomeGateEvidenceTests(unittest.TestCase):
    def test_nonquotes_cannot_prove_quote_change(self):
        for key in (GOALS, "v13-mascot-stage", "other"):
            with self.subTest(key=key):
                a, b = screen((key, "0/3")), screen((key, "1/3"))
                self.assertEqual(check(a, b)["status"], "failed")
        for wrong in ("x-quote-text", GOALS):
            a, b = [f'<node resource-id="{wrong}" text="{n}"/>' for n in ("A", "B")]
            self.assertEqual(check(a, b)["status"], "failed")

    def test_quote_change_uses_only_the_quote(self):
        a = screen((GOALS, "0/3"), ("quote-text", "One"))
        b = screen((GOALS, "1/3"), ("quote-text", "One"))
        self.assertEqual(check(a, b)["status"], "failed")
        c = screen((GOALS, "0/3"), ("quote-text", "Two"))
        self.assertEqual(check(a, c)["status"], "passed")
        d = '<node resource-id="quote-text" text="Two"/>'
        self.assertEqual(check(a, d)["status"], "passed")

    def test_goal_transition_keeps_localized_accessibility_labels(self):
        for prefix in ("", "Today's goals ", "今日のゴール "):
            a, b = [screen(("v13-mascot-stage", "steady"), (GOALS, prefix + n))
                    for n in ("0/3", "1/3")]
            verdict = check(a, b, goals=True)
            self.assertEqual(verdict["status"], "passed")
            self.assertNotIn("quote", verdict["detail"])

    def test_goals_fail_closed(self):
        a = screen((GOALS, "0/3"))
        for b in [screen((GOALS, n)) for n in ("0/3", "1/2", "2/3", "11/3", "1/0", "1/3 2/3")] + [
            "", "{", screen(("quote-text", "1/3")), screen(("v13-mascot-stage", "1/3")),
            screen((GOALS, "1/3"), (GOALS, "1/3")),
        ]:
            with self.subTest(b=b):
                self.assertEqual(check(a, b, goals=True)["status"], "failed")
        self.assertEqual(check(screen((GOALS, "10/30")), screen((GOALS, "1/30")),
                               goals=True)["status"], "failed")

    def test_recorded_english_accessibility_counter_49104651616(self):
        a = screen((GOALS, "Today's goals 0 of 3"))
        b = screen((GOALS, "Today's goals 1 of 3"))
        v = check(a, b, goals=True)
        self.assertEqual((v['status'], v['t0'], v['t1']), ('passed', '0/3', '1/3'))
        for text in ("1 of 4", "1 of 0", "1 of 3 1 of 3", "11 of 3", "1of3"):
            self.assertEqual(check(a, screen((GOALS, text)), goals=True)['status'], 'failed')
        self.assertEqual(check(a, b)['status'], 'failed')

    def test_four_tabs_present_and_old_goals_absent_in_both_snapshots(self):
        ids = tuple((f"v13-tab-{i}", "") for i in (0, 1, 2, 4))
        valid = screen(*ids)
        self.assertEqual(check(valid, valid, tabs=True)["status"], "passed")
        for invalid in ("", screen(*ids[:-1]), screen(*ids, ids[0]),
                        screen(*ids, ("v13-tab-3", "")), screen(*ids, (GOALS, ""))):
            self.assertEqual(check(valid, invalid, tabs=True)["status"], "failed")
            self.assertEqual(check(invalid, valid, tabs=True)["status"], "failed")
