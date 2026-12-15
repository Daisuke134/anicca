"""Regression tests for the frozen mixed-team results and the round-six join."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from models.manager.eval import mixed_risk as m
from models.manager.eval import mixed_risk_score as s


class Replay(unittest.TestCase):
    def test_frozen_forecasts(self):
        directory = Path(__file__).resolve().parents[1] / "evidence" / "mixed_risk"
        manifest = (directory / "predictions.sha256").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "6e2661a7f05a6cebdb6faf3f0e6c8d88a1bc08f032c20724c3db876e514dd4a9")
        report = json.loads((directory / "report.json").read_bytes())
        for row in manifest.decode().splitlines():
            digest, filename = row.split()
            raw = (directory / filename).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
            self.assertEqual(report["digests"][Path(filename).stem], digest)
            self.assertEqual(json.loads(raw)["prompts"], report["prompts"])

    def test_join_uses_group_and_player_not_target_order(self):
        players = [dict(group=str(i), player=str(j), human=str(j < 3).upper(),
                        actions=str(2*((i+j) % 3))) for i in range(16) for j in range(6)]
        past = [dict(p, round=str(t)) for t in range(1, 6) for p in players]
        labels = [dict(p, round="6") for p in reversed(players)]
        with patch.object(m, "source", return_value=past + labels):
            truth, roles = s.outcomes(None)
        for i in range(16):
            self.assertEqual(truth[i], [2*((i+j) % 3) for j in m.order(i)])
            self.assertEqual(roles[i], [j < 3 for j in m.order(i)])
        for bad in (labels[1:], labels + [labels[0]], labels[1:] + [dict(labels[0], human="TRUE")]):
            with patch.object(m, "source", return_value=past + bad), self.assertRaises(ValueError):
                s.outcomes(None)
