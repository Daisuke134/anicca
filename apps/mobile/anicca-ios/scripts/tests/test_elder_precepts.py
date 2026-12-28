"""Run the plan's precept calculation on synthetic days, without an account or a network."""
import shutil
import subprocess
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"


class PreceptHistory(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "requires Swift")
    def test_only_complete_days_are_sent_in_week_order(self):
        source = (V13 / "Elder/ElderRecord.swift").read_text()
        plan = source.split("static func askPlan()", 1)[1]
        calculation = plan.split("let practice = current", 1)[1].split("let known = memory.known", 1)[0]
        self.assertIn("precepts: kept", plan)
        # Compile the actual calculation. Stand in for the private store and the calendar.
        path = (V13 / "Elder/ElderPath.swift").read_text()
        start = path.index("    static func keptIfComplete(")
        kept = path[start:path.index("\n    }",start)+6]
        code = """
struct Day { var precepts: [Int: Bool] }
enum ElderPath {
""" + kept + """
    static let precepts = ["harm", "take", "body", "lie", "cloud"]
    static func week(ending today: String) -> [String] {
        ["one", "two", "three", "four", "five", "six", today]
    }
}
struct Log { let days: [String: Day] }
func read(_ store: Log?) -> [Int] {
    func log() -> Log? { store }
    let today = "today"
""" + calculation + """
    return kept
}
let all = Day(precepts: [0:true, 1:true, 2:true, 3:true, 4:true])
let none = Day(precepts: [0:false, 1:false, 2:false, 3:false, 4:false])
print(read(nil))
print(read(Log(days: ["earlier": all, "one": all, "two": Day(precepts: [0:false]),
    "three": none, "four": Day(precepts: [:]),
    "five": Day(precepts: [0:true, 1:true, 2:true, 3:true, 9:true]),
    "today": Day(precepts: [0:true, 1:false, 2:false, 3:true, 4:true, 9:true])])))
"""
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])
        self.assertEqual(result.stdout.splitlines(), ["[]", "[5, 0, 3]"])


if __name__ == "__main__":
    unittest.main()
