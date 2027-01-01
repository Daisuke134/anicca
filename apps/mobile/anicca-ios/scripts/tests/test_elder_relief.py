"""Exercise the app's Swift relief gate without a device or an account."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/V13/Elder/ElderRelief.swift"

HARNESS = r'''
import Foundation

var relief = ElderRelief()
let today = "2026-01-07"
func due(_ day: Int, worry: String? = "none", hard: String? = nil) -> Int? {
    relief.due(day: day, worry: worry, today: today, hardDay: hard)
}
precondition(due(6) == nil && due(7) == 7 && due(29) == 7)
precondition(due(30) == 30 && due(90) == 30)
precondition(due(7, worry: nil) == nil && due(30, hard: today) == nil)
precondition(due(8, worry: "work", hard: "2026-01-06") == 7)
relief.moneyDay = today
precondition(due(7) == nil && due(30) == nil)
precondition(!relief.claim(7, day: 7, worry: "work", today: today, hardDay: nil))
relief.moneyDay = "2026-01-06"
precondition(!relief.claim(7, day: 30, worry: "work", today: today, hardDay: nil))
precondition(relief.claim(7, day: 7, worry: "work", today: today, hardDay: nil))
precondition(!relief.claim(7, day: 7, worry: "work", today: today, hardDay: nil))
let saved = try JSONEncoder().encode(relief)
relief = try JSONDecoder().decode(ElderRelief.self, from: saved)
precondition(due(29) == nil && relief.avoidsMoney(on: today))
if due(30) != nil { print("FAIL: a changed day count must not ask twice on the same day"); exit(1) }
let later = "2026-01-30"
precondition(!relief.avoidsMoney(on: later))
precondition(relief.claim(30, day: 30, worry: "none", today: later, hardDay: nil))
precondition(relief.avoidsMoney(on: later))
relief = ElderRelief()
precondition(relief.claim(30, day: 42, worry: "none", today: later, hardDay: nil))
precondition(due(90) == nil && due(7) == nil)

precondition(ElderRelief.Answer.allCases.map(\.rawValue) == ["lighter", "little", "same", "heavier"])
for choice in ElderRelief.Answer.allCases.map(Optional.some) + [nil] {
    var response = ElderRelief.Response()
    precondition(!response.isClosed && response.submit(choice))
    precondition(response.isClosed && !response.submit(.lighter) && !response.submit(nil))
    precondition(response.answer == choice)
    // 送るのは「送ってよい」を押した時だけ。押すのは一度、送り先のIDが答えた時と同じ時だけ。
    for (send, offered, current, goes) in [(true, "a", "a", true), (false, "a", "a", false), (true, nil, nil, false),
                                           (true, nil, "a", false), (true, "a", "b", false), (true, "a", nil, false)]
        as [(Bool, String?, String?, Bool)] {
        var asked = response
        precondition(asked.settle(send: send, offeredID: offered, currentID: current) == (goes ? choice : nil))
        precondition(asked.settle(send: true, offeredID: "a", currentID: "a") == nil)
    }
}
var unanswered = ElderRelief.Response()
precondition(unanswered.settle(send: true, offeredID: "a", currentID: "a") == nil)

// 送った答えだけを、送ったIDで取り消せる。前の版の記録も読める。
let old = try JSONDecoder().decode(ElderRelief.self, from: Data(#"{"lastMilestone":7}"#.utf8))
precondition(!old.hasSent && old.sent(as: "a").isEmpty)
var kept = old
kept.recordSent("relief_7", as: "a")
kept.recordSent("relief_30", as: "b")
kept = try JSONDecoder().decode(ElderRelief.self, from: JSONEncoder().encode(kept))
precondition(kept.hasSent && kept.sent(as: "a") == ["relief_7"] && kept.sent(as: "c").isEmpty)
kept.forgetSent(as: "a")
precondition(kept.hasSent && kept.sent(as: "a").isEmpty && kept.sent(as: "b") == ["relief_30"])
kept.forgetSent(as: "b")
precondition(!kept.hasSent)
'''


class ElderReliefTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_relief(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text(HARNESS)
            exe = Path(tmp) / "relief"
            subprocess.run(["swiftc", str(SOURCE), str(main), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    unittest.main()
