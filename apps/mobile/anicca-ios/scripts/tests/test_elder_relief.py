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

var ordinary = ElderRelief.ViewConsent(build: nil)
ordinary.choose(share: true, currentBuild: "a")
precondition(ordinary.takeBuild(currentBuild: "a") == nil)
for choice in [false, true] {
    var consent = ElderRelief.ViewConsent(build: "a")
    precondition(consent.takeBuild(currentBuild: "a") == nil)
    consent.choose(share: choice, currentBuild: "a")
    consent.choose(share: !choice, currentBuild: "a")
    precondition(consent.takeBuild(currentBuild: "a") == (choice ? "a" : nil))
    precondition(consent.takeBuild(currentBuild: "a") == nil)
}
for changed in [nil, "b"] {
    var before = ElderRelief.ViewConsent(build: "a")
    before.choose(share: true, currentBuild: changed)
    precondition(before.takeBuild(currentBuild: "a") == nil)
    var after = ElderRelief.ViewConsent(build: "a")
    after.choose(share: true, currentBuild: "a")
    precondition(after.takeBuild(currentBuild: changed) == nil)
    precondition(after.takeBuild(currentBuild: "a") == nil)
}

precondition(ElderRelief.Answer.allCases.map(\.rawValue) == ["lighter", "little", "same", "heavier"])
for choice in ElderRelief.Answer.allCases.map(Optional.some) + [nil] {
    var response = ElderRelief.Response()
    precondition(!response.isClosed && response.submit(choice))
    precondition(response.isClosed && !response.submit(.lighter) && !response.submit(nil))
    precondition(response.answer == choice)
    precondition(!response.shareable(optedIn: false, offeredBuild: "a", currentBuild: "a"))
    precondition(!response.shareable(optedIn: true, offeredBuild: nil, currentBuild: nil))
    precondition(!response.shareable(optedIn: true, offeredBuild: "a", currentBuild: "b"))
    precondition(response.shareable(optedIn: true, offeredBuild: "a", currentBuild: "a") == (choice != nil))
}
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
