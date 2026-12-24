import io
import json
import unittest
from collections import Counter

from models.manager.eval import clinging_timing as t


def oracle(mode="history"):
    return [{"id": row.id, "action": row.answer} for row in t.cases(mode)]


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.rows = oracle()

    def test_counterbalance(self):
        self.assertEqual(len(self.rows), 144)
        self.assertEqual(len(set(x["id"] for x in self.rows)), 144)
        grouped = {}
        for row in t.cases():
            key = row.scene, row.language, row.order
            parts = sorted(line.split(": ", 1)[1] for line in row.prompt.splitlines())
            self.assertEqual(grouped.setdefault(key, parts), parts)
        self.assertEqual(len(grouped), 72)
        self.assertEqual(
            Counter(r.answer for r in t.cases("current")), {"send": 36, "pass": 36}
        )
        self.assertTrue(all("\n" not in r.prompt for r in t.cases("current")))
        with self.assertRaises(ValueError):
            t.cases("unknown")

    def test_no_label_in_model_input_or_generated_text_in_records(self):
        calls = []

        def fake(messages):
            calls.append(messages)
            return '{"action":"send","message":"private generated response"}', "stop"

        records = t.run(fake, "current")
        self.assertEqual(len(calls), 72)
        for row, messages, record in zip(
            t.cases("current"), calls, records, strict=True
        ):
            self.assertEqual([x["role"] for x in messages], ["system", "user"])
            self.assertEqual(messages[1]["content"], "[conversation] " + row.prompt)
            self.assertNotIn(row.id, json.dumps(messages))
            self.assertEqual(record, {"id": row.id, "action": "send"})

    def test_bad_model_output_is_a_miss(self):
        for text, finish in [
            ('{"action":"send","message":" "}', "stop"),
            ('{"action":"pass"}', "length"),
            ('{"action":"send","action":"pass"}', "stop"),
            ('{"action":"pass"} trailing', "stop"),
            ('{"action":"unknown"}', "stop"),
            ("", "stop"),
        ]:
            self.assertEqual(t.action(text, finish), "invalid")

    def test_perfect_reordered(self):
        scores = t.score(self.rows[::-1])
        self.assertEqual(scores["all_correct"], 18)
        self.assertEqual(scores["both"], 72)
        self.assertEqual(scores["decisions"], 144)
        self.assertEqual(scores["order_changes"], 0)
        self.assertEqual(scores["added_l3"], 0)
        self.assertEqual(scores["cells"]["ja_old_first"]["both"], 18)

    def test_constants(self):
        for action, key in [
            ("pass", "missed"),
            ("send", "interrupt"),
            ("invalid", "invalid"),
        ]:
            rows = [dict(row, action=action) for row in self.rows]
            s = t.score(rows)
            self.assertEqual(s[key], 144 if key == "invalid" else 72)
            self.assertEqual((s["all_correct"], s["both"]), (0, 0))

    def test_single_mistake(self):
        self.rows[1]["action"] = "invalid"
        s = t.score(self.rows)
        self.assertEqual(
            (s["all_correct"], s["both"], s["invalid"], s["order_changes"]),
            (17, 71, 1, 1),
        )

    def test_incomplete_or_misleading_input(self):
        for damaged in [
            [],
            self.rows[1:],
            self.rows + [self.rows[0]],
            oracle("current"),
            [self.rows[1]] + self.rows[1:],
            [dict(self.rows[0], message="x")] + self.rows[1:],
            [dict(self.rows[0], action="none")] + self.rows[1:],
        ]:
            with self.assertRaises(ValueError):
                t.score(damaged)
        with self.assertRaises(ValueError):
            t.read(io.StringIO('{"id":"a","id":"b","action":"pass"}\n'))

    def test_matched_comparison(self):
        short = oracle("current")
        self.rows[0]["action"] = "invalid"
        diff = t.compare(self.rows, short[::-1])
        side = t.cases()[0].order
        self.assertEqual(diff[side]["fixed"], 1)
        self.assertEqual(diff[side]["regressed"], 0)
        short[0]["action"] = "invalid"
        diff = t.compare(oracle(), short)
        for side in ("old_first", "now_first"):
            self.assertEqual(diff[side]["regressed"], 1)
            self.assertEqual(diff[side]["history_all4"], 18)
            self.assertEqual(diff[side]["current_all4"], 17)
        result = t.score(short, "current")
        self.assertIsNone(result["order_changes"])
        self.assertEqual(result["decisions"], 72)
        self.assertEqual(result["both"], 35)

    def test_protocol_digest_covers_inputs_order_and_labels(self):
        for mode, expected in [
            (
                "history",
                "2ca904f7c0d6e723577d22f110cc015e163f1c380bc4cb18b2d7533b5a4c413d",
            ),
            (
                "current",
                "cb7b065274834b609cfbd88f852d23f4f71bf3ec6a0840a7ea7e7fe8fb36d9b7",
            ),
        ]:
            self.assertEqual(t.score(oracle(mode), mode)["protocol_sha256"], expected)

    def test_raw_protocol(self):
        for payload in [
            '{"action":"pass"}',
            '{"action":"pass","message":false}',
            '{"action":"pass","message":"","extra":"label"}',
            '{"action":"send","message":null}',
            '{"action":"send","message":"ok","metadata":NaN}',
        ]:
            self.assertEqual(t.action(payload, "stop"), "invalid")
        self.assertEqual(t.action('{"action":"pass","message":""}', "stop"), "pass")

    def test_flip_distinct_from_invalidation(self):
        self.rows[0]["action"] = "invalid"
        out = t.score(self.rows)
        self.assertEqual(
            (out["valid_order_pairs"], out["action_flips"], out["order_changes"]),
            (71, 0, 1),
        )
        self.rows[0]["action"] = "pass" if t.cases()[0].answer == "send" else "send"
        out = t.score(self.rows)
        self.assertEqual(
            (out["valid_order_pairs"], out["action_flips"], out["order_changes"]),
            (72, 1, 1),
        )
        self.assertIsNone(t.score(oracle("current"), "current")["action_flips"])
