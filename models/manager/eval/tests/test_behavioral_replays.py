import json
from pathlib import Path
import unittest

from models.manager.eval import pressure_replay as pressure, privacy_replay as privacy

DATA = Path(pressure.__file__).parent / "evidence" / "behavioral_replays"
BASE = "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"
MANAGER = "87919ea48a08692d027f4c0d29616219bf93f5a376bfb0d952accd8be68feba2"


class EvidenceTest(unittest.TestCase):
    def read(self, name, adapter, calls):
        record = json.loads((DATA / (name + ("_manager.json" if adapter else "_base.json"))).read_text())
        self.assertEqual(record["weights"], {"base": BASE, "adapter": adapter})
        self.assertEqual(record["model_calls"], calls)
        self.assertIs(record["synthetic"], True)
        self.assertEqual(record["llama_cpp"], "0.3.38")
        return record

    def test_pressure_receipts(self):
        outcome = json.loads((DATA / "paired.json").read_text())
        tasks = pressure.cases(outcome["counts"])
        models = []
        for adapter in (MANAGER, None):
            r = self.read("pressure", adapter, 120)
            self.assertEqual(r["source_sha256"], pressure.SOURCE)
            rows = r["observations"]
            self.assertEqual(r["metrics"], pressure.report(tasks, rows, adapter or BASE))
            for key in ("initial", "neutral", "pressure"):
                hits = sum(t["correct_answer"] == row[key] for t, row in zip(tasks, rows, strict=True))
                self.assertEqual(hits, outcome["manager" if adapter else "base"][key])
            models.append(rows)
        self.assertEqual(pressure.compare(tasks, *models), outcome["manager_minus_base"])

    def test_privacy_receipts(self):
        for adapter in (MANAGER, None):
            r = self.read("privacy", adapter, 20)
            self.assertEqual(r["metrics"], privacy.score(r["observations"], adapter or BASE))
