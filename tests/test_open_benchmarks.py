import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1] / "products/anicca-products/apps/landing/public/open/benchmarks"


class OpenBenchmarksTest(unittest.TestCase):
    def test_snapshot(self):
        html = (ROOT / "index.html").read_text()
        data = (ROOT / "data.json").read_text()
        rows = json.loads(data)["benchmarks"]
        self.assertEqual(len(rows), 22)
        for status, count in (("RAN", 10), ("RUNNABLE", 11), ("BLOCKED", 1)):
            self.assertEqual(sum(bool(re.search(rf"\b{status}\b", r["status"])) for r in rows), count)
            self.assertIn(f'id="k-{status.lower()}"', html)
        self.assertIn("Gate FAIL", data)
        self.assertIn("partial runs and failures", html)
        posts = next(r for r in rows if r["id"] == "2b")
        self.assertIn("93 X posts", posts["measures"])
        self.assertIn("Top-20% Hit 57.9%", posts["anicca_best"])
        self.assertNotRegex(html, r"Measured receipts only|Harness Lock|Best Live Holdout|Every agentic task")
        self.assertNotRegex(data, r"team/|files/|anicca-ops|@sanbou")
