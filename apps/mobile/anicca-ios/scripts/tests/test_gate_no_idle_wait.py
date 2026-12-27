"""The gate stops looking for Apple's sign-in sheet once the sheet is gone."""
import unittest
from pathlib import Path

import yaml

GATE = Path(__file__).resolve().parents[2] / "maestro" / "gate"


def repeats(commands):
    for command in commands or []:
        if isinstance(command, dict):
            for name, body in command.items():
                if name == "repeat":
                    yield body
                if isinstance(body, dict):
                    yield from repeats(body.get("commands"))


class GateNoIdleWaitTests(unittest.TestCase):
    def test_every_cancel_loop_ends_when_the_sheet_is_gone(self):
        loops = [
            (path.name, loop)
            for path in sorted(GATE.glob("*.yaml"))
            for loop in repeats(list(yaml.safe_load_all(path.read_text()))[-1])
            if "Cancel" in str(loop["commands"])
        ]
        self.assertTrue(loops)
        for name, loop in loops:
            with self.subTest(name):
                self.assertEqual(loop.get("while"), {"visible": "Cancel"})
                self.assertEqual(loop.get("times"), 5)


if __name__ == "__main__":
    unittest.main()
