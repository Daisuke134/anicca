"""Exercise the monthly summary with synthetic calendar days only."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ELDER = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder"
MONTH = (ELDER / "ElderRoomView.swift").read_text().split("private struct MonthView: View", 1)[1]


class MonthSummary(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "requires Swift")
    def test_only_recorded_values_and_complete_precepts(self):
        # Compile the app's rows. Keep only SwiftUI, the store and date arithmetic out of this test.
        rows = MONTH[MONTH.index("struct Row:"):MONTH.index("var body: some View")]
        script = """
import Foundation
struct PracticeLog {
    struct Day { var precepts: [Int: Bool] = [:]; var minutes: Int?; var deeds: Int?; var aware: Int? }
}
struct ElderRecord {
    struct Memory { var firstDay: String? = "1" }
    var memory = Memory()
    var days: [String: PracticeLog.Day] = [:]
}
enum ElderPath {
    static let precepts = ["harm", "take", "body", "lie", "cloud"]
    static func month(from first: String, value: (String) -> Int) -> (first: Int, last: Int) {
        func sum(_ range: ClosedRange<Int>) -> Int { range.map { value(String($0)) }.reduce(0, +) }
        return (sum(1...7), sum(22...28))
    }
}
enum Month {
""" + rows.replace("@MainActor ", "") + """
}
let yes = Dictionary(uniqueKeysWithValues: (0..<5).map { ($0, true) })
var record = ElderRecord()
record.days = ["1": .init(precepts: yes, minutes: 0),
               "7": .init(deeds: 1), "8": .init(minutes: 999),
               "21": .init(precepts: yes), "22": .init(aware: 1),
               "23": .init(precepts: [0: true, 1: true, 2: true, 3: true, 9: true]),
               "29": .init(precepts: yes, minutes: 999)]
let rows = Month.rows(record)
precondition(rows.count == 4)
precondition(rows[0].first.value == 0 && rows[0].last.value == nil)
precondition(rows[1].first.value == 1 && rows[1].last.value == nil)
precondition(rows[1].last.recordedDays == 0 && !rows[1].comparable)
precondition(rows[2].first.value == 1 && rows[2].last.value == nil)
precondition(rows[3].first.value == nil && rows[3].last.value == 1)
precondition(rows.filter { $0.last.positive }.map { $0.id } == ["month.aware"])
record.days["24"] = .init(precepts: yes.mapValues { !$0 }, minutes: 0, deeds: 0, aware: 0)
let zero = Month.rows(record)
precondition(zero[1].last.value == 0 && zero[1].last.recordedDays == 1 && zero[1].comparable)
precondition(!zero[1].last.positive && zero[2].last.value == 0)
record.days["25"] = .init(precepts: yes, minutes: 3)
let partial = Month.rows(record)
precondition(partial[1].last.value == 1 && partial[1].last.recordedDays == 2 && !partial[1].comparable)
precondition(partial[0].last.value == 3 && partial[0].last.recordedDays == 2)
record.memory.firstDay = nil
precondition(Month.rows(record).isEmpty)
print("ok")
"""
        result = subprocess.run(["swift", "-"], input=script, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr[:1300])
        self.assertEqual(result.stdout.strip(), "ok")

    def test_missing_and_coverage_labels_are_localized(self):
        words = {line["id"]: line for line in json.loads((ELDER / "elder-script.json").read_text())}
        for locale in ("ja", "en", "es", "fr", "de", "pt-BR", "ko"):
            labels = []
            for key in ("month.none", "month.unanswered", "month.logged", "month.answered"):
                self.assertIn('"' + key + '"', MONTH)
                labels.append(words["ui." + key][locale].strip())
            self.assertNotIn("", labels)
            self.assertEqual(len(set(labels)), 4)
        self.assertIn("if let value = week.value", MONTH)
        self.assertIn("if !row.comparable", MONTH)
