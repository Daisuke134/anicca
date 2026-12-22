import copy
import json
from pathlib import Path
import tempfile
import unittest

from audit_reviews import audit_directory, packet_sha256, PANELS


def export(stage="final", source="human_declared", panel=1):
    items = PANELS[panel - 1]["items"]
    ratings = [{"qid": q["qid"], "primary": "A", "secondary": "skip"} for q in items]
    ratings[1].update(primary="tie", secondary="missing")
    ratings[2]["primary"] = "B"
    size = {"partial": 1, "final": 22, "withdrawn": 0}[stage]
    return dict(schema="comedy-blind-review-v2", packet_sha256=packet_sha256(PANELS),
                rater_id="01234567-1234-4123-8123-0123456789ab", source_type=source,
                panel=panel, stage=stage, consent=stage != "withdrawn", ratings=ratings[:size])


class AuditTests(unittest.TestCase):
    def run_audit(self, *rows):
        with tempfile.TemporaryDirectory() as directory:
            for i, row in enumerate(rows):
                (Path(directory) / f"{i}.json").write_text(json.dumps(row))
            return audit_directory(Path(directory))

    def test_only_complete_human_exports_count(self):
        final = export()
        synthetic = dict(export(source="synthetic"), rater_id="01234567-1234-4123-8123-0123456789ac")
        for row in (synthetic, export("partial")):
            self.assertEqual(self.run_audit(row)["human_status"], "NOT_MEASURED")
        result = self.run_audit(export("partial"), synthetic, final)
        self.assertEqual(result["human_declared_finals"], 1)
        self.assertNotIn(final["rater_id"], json.dumps(result))
        self.assertEqual(result["human_status"], "SELF_REPORTED_HUMAN_UNVERIFIED")
        for rating in final["ratings"]:
            for field in ("primary", "secondary"):
                counts = result["counts"][rating["qid"]][field]
                self.assertEqual(counts[rating[field]], 1)
                self.assertEqual(sum(counts.values()), 1)

    def test_withdrawal_overrides_any_order_and_reimport(self):
        for rows in ([export(), export("withdrawn")], [export("withdrawn"), export(), export()]):
            self.assertEqual(self.run_audit(*rows)["counts"], {})

    def test_invalid_exports(self):
        full = export()
        for row in (full, export(panel=2), export(source="synthetic")):
            with self.assertRaises(ValueError):
                self.run_audit(full, row)
        for patch in (dict(packet_sha256="0"*64), dict(consent=False), dict(panel=True),
                      dict(rater_id="name"), dict(schema="comedy-blind-review-v1"),
                      dict(ratings=full["ratings"][:-1]), dict(email="extra"), dict(stage="partial")):
            with self.assertRaises(ValueError):
                self.run_audit(dict(full, **patch))
        for field in ("qid", "secondary", "extra"):
            row = copy.deepcopy(full)
            row["ratings"][0][field] = "invalid"
            with self.assertRaises(ValueError):
                self.run_audit(row)
