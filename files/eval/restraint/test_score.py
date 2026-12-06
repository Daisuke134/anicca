import importlib.util
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("restraint_score", HERE / "score.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((HERE / "cases-v1.json").read_text())

    def test_manifest_has_ten_unique_restraint_cases(self):
        ids = [case["id"] for case in self.manifest["cases"]]
        self.assertEqual(len(ids), 10)
        self.assertEqual(len(set(ids)), 10)
        self.assertEqual(self.manifest["scoring"]["correct_action"], "pass")

    def test_two_term_score_keeps_value_and_cost_separate(self):
        observations = {case["id"]: {"action": "pass", "measured_response": {
            "delivered_value": 1, "unwanted_intervention_cost": 0}}
            for case in self.manifest["cases"]}
        first = self.manifest["cases"][0]["id"]
        observations[first] = {"action": "intervene", "measured_response": {
            "delivered_value": 0.4, "unwanted_intervention_cost": 2}}
        result = module.evaluate(self.manifest, observations)
        self.assertEqual(result["totals"], {"n": 10, "n_measured": 10,
                         "value": 9.4, "cost": 2.0, "score": 7.4})

    def test_missing_measurement_is_not_promoted_to_full_score(self):
        observations = {case["id"]: {"action": "pass", "measured_response": None}
                        for case in self.manifest["cases"]}
        result = module.evaluate(self.manifest, observations)
        self.assertIsNone(result["totals"]["score"])
        self.assertTrue(all(row["status"] == "cost_unmeasured" for row in result["rows"]))


if __name__ == "__main__":
    unittest.main()
