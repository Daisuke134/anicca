"""Run the offline comparison with the app's real schedule, script and sampler."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"
ELDER = APP / "V13/Elder"


class AwaySelectionTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "requires Swift")
    def test_comparison(self):
        source = (ELDER / "ElderPath.swift").read_text()

        def part(start, end):
            i = source.index(start)
            return source[i:source.index(end, i)]

        # Compile the app's pure types and methods without the UIKit-dependent view.
        swift = part("import Foundation", "    var text: String") + "}\n"
        swift += part("enum ElderScript", "    static func text(")
        swift += part("    static func notice(", "    /// 届いた通知") + "}\n"
        swift += "enum ElderPath {\n" + part("    static let away:", "    // MARK: 昼の鐘")
        swift += part("    static let earliestBell", "    /// 手で決める")
        swift += part("    private static var civil:", "    /// その日で終わる") + "}\n"
        source = (APP / "V13/OnboardingState.swift").read_text()
        swift += "enum ReminderPlanner {\n" + part("    enum BellAction:", "    private static func category") + "}\n"
        with tempfile.TemporaryDirectory() as folder:
            main = Path(folder) / "main.swift"
            main.write_text(swift + CHECKS)
            shutil.copy(ELDER / "elder-script.json", folder)
            exe = Path(folder) / "check"
            subprocess.run(["swiftc", str(APP / "Services/BetaDistribution.swift"),
                            str(ROOT / "scripts/ElderAwaySelection.swift"), str(main),
                            "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


CHECKS = r"""
typealias A = ElderAwaySelection
let scope = A.Scope(owner: "fixture", revision: 1)
let arm = A.Arm(minute: 480, text: "sermon.chou.4")
func run(_ day: String = "04", _ history: [String:A.Result] = [:],
         scope current: A.Scope? = scope, allowed: Bool = true, stopped: Bool = false,
         manual: Bool = false, minutes: [Int] = [480, 720]) -> A? {
    A.compare(last: "2026-12-31", today: "2027-01-" + day, minutes: minutes,
              authorized: allowed, paused: stopped, manual: manual,
              scope: current, history: history, sample: { $0.mean })
}
for (day, text) in [("04", arm.text), ("08","ui.push.away.7"), ("15","ui.push.away.14")] {
    precondition(run(day)?.choice.text == text)
}
for day in ["01","03","05","07","14","16"] { precondition(run(day) == nil) }
precondition(run(allowed: false) == nil && run(stopped: true) == nil && run(manual: true) == nil)
precondition(run(scope: nil) == nil && run(minutes: [299,1291]) == nil)
precondition(run()?.clickRate == nil)
func result(_ seen: Bool?, _ tap: Bool?, _ practice: Bool?) -> A.Result {
    .init(scope: scope, arm: arm, displayed: seen, response: tap.map { $0 ? .defaultTap : .noTap }, practised: practice)
}
precondition(A.Response.button(.back).returnsToApp && A.Response.defaultTap.returnsToApp)
for action in [ReminderPlanner.BellAction.fewer, .later, .noticed, .show] {
    precondition(!A.Response.button(action).returnsToApp)
}
precondition(!A.Response.noTap.returnsToApp)
let sampled = A.compare(last: "2026-12-31", today: "2027-01-04", minutes: [480,480,720],
                        authorized: true, paused: false, manual: false, scope: scope, history: [:])
precondition([480,720].contains(sampled!.choice.minute))
let win = result(true, false, true), loss = result(true, true, false)
let closed = ["one": win, "two": loss, "pending": result(true, false, nil)]
let report = run("04", closed)!
precondition(report.displays == 3 && report.taps == 1 && report.clickRate == 1.0/3)
precondition(report.posterior.alpha == 2 && report.posterior.beta == 2)
precondition(run("04", ["two":loss])?.choice.minute == 720)
precondition(run("04", ["one":win])?.choice == arm)
precondition(run("08", closed)?.posterior.alpha == 1)
precondition(run("04", closed, scope: .init(owner: "other", revision: 1)) == nil)
precondition(run("04", closed, scope: .init(owner: "fixture", revision: 2)) == nil)
let fewer = A.Result(scope: scope, arm: arm, displayed: true,
                     response: .button(ReminderPlanner.BellAction(rawValue: "ELDER_FEWER")!), practised: nil)
let partial = run("04", ["one":fewer, "two":result(nil,true,nil)])!
precondition(partial.displays == 1 && partial.taps == 1 && partial.clickRate == nil)
precondition(run("04", ["one":fewer])?.clickRate == 0)
for missing in [result(nil,true,true),result(false,false,false),result(true,nil,nil)] {
    let report = run("04", ["unknown":missing])!
    precondition(report.clickRate == nil && report.posterior.alpha == 1 && report.posterior.beta == 1)
}
print("Synthetic only: displayed=\(report.displays) return_taps=\(report.taps) CTR=\(report.clickRate!)")
"""


if __name__ == "__main__":
    unittest.main()
