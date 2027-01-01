"""Offline checks for the production URL handler and water jar."""
import json
import plistlib
import shutil
import subprocess
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
ELDER = APP / "V13/Elder"


class SevenDrops(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "needs a Swift interpreter")
    def test_link_and_existing_quote(self):
        types = plistlib.loads((APP / "Info.plist").read_bytes())["CFBundleURLTypes"]
        self.assertTrue(any("anicca" in t["CFBundleURLSchemes"] for t in types))
        root = (APP / "V13/V13Root.swift").read_text()
        self.assertIn(".onOpenURL { url in", root)
        handler = root.split(".onOpenURL { url in", 1)[1].split("\n        }", 1)[0]
        state = (APP / "V13/OnboardingState.swift").read_text()
        paywall = state.split("var showingOnboardingPaywall: Bool {", 1)[1].split("\n    }", 1)[0]
        view = (APP / "V13/OnboardingView.swift").read_text()
        self.assertIn("else if state.offering", view)
        self.assertIn("state.offering = true", view)
        self.assertIn("step += 1\n        offering = false", state)
        run = subprocess.run(["swift", "-"], text=True, capture_output=True, input="""
import Foundation
class QuoteNavigationCoordinator {
    static let shared = QuoteNavigationCoordinator()
    func request(quoteID: String, alertBody: String?) { print(quoteID) }
}
enum ReminderPlanner {
    static var openedID: String?, openedWord: String?
    static let openChat = Notification.Name("test.openChat")
}
enum ElderScript {
    static func ui(_ id: String) -> String { "ui." + id }
    static func text(_ id: String) -> String { id }
}
enum Kind { case welcome, paywall(index: Int) }
struct Step { let kind: Kind }
enum OnboardingConfig { static var steps = [Step(kind: .welcome)] }
""" + (ELDER / "SanghaGift.swift").read_text().replace("UserDefaults = .standard", "UserDefaults = isolated") + """
let suite = "SevenDrops." + UUID().uuidString
let isolated = UserDefaults(suiteName: suite)!
defer { isolated.removePersistentDomain(forName: suite) }
enum V13Analytics {
    static func sanghaGiftOpened(_ code: String, source: String) { assert(source == "scheme") }
    static func sanghaGiftJoined(_ code: String) { assertionFailure() }
}
class State {
    var sevenDropsRequested = false
    var step = 0
    var offering = false
    var showingOnboardingPaywall: Bool {
""" + paywall + """
    }
}
let state = State()
@MainActor func open(_ url: URL) {
""" + handler + """
}
MainActor.assumeIsolated {
open(URL(string: "anicca://gift?ref=ABCDEFGHJK")!)
assert(state.sevenDropsRequested)
assert(isolated.string(forKey: SanghaGift.pendingJoinCode) == "ABCDEFGHJK")
state.sevenDropsRequested = false
state.offering = true
open(URL(string: "anicca://gift?ref=ABCDEFGHJK")!)
assert(!state.sevenDropsRequested)
state.offering = false
for link in ["https://elder/seven-drops", "anicca://other/seven-drops",
             "anicca://elder/seven-drops/x", "anicca://elder/seven-drops?add=1",
             "anicca://quote/abc", "anicca://elder/seven-drops"] {
    open(URL(string: link)!)
    print(state.sevenDropsRequested)
}
state.offering = true
for previous in [false, true] {
    state.sevenDropsRequested = previous
    open(URL(string: "anicca://elder/seven-drops")!)
    print(state.sevenDropsRequested)
}
state.step = 1
assert(!state.showingOnboardingPaywall)
state.offering = false
OnboardingConfig.steps.append(Step(kind: .paywall(index: 0)))
assert(state.showingOnboardingPaywall)
}
""")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.splitlines(), ["false"] * 4 + ["abc", "false", "true", "false", "true"])

    def test_original_return_and_renewal_order_before_jar(self):
        room = (ELDER / "ElderRoomView.swift").read_text().split("let day = record.dayNumber")[-1]
        self.assertLess(room.index("act = .back"), room.index("act = .renew"))
        self.assertLess(room.index("act = .renew"), room.index("else if onboarding.sevenDropsRequested"))
        self.assertIn("onboarding.sevenDropsRequested = false", room.split("act = .renew", 1)[0])

    @unittest.skipUnless(shutil.which("swift"), "needs a Swift interpreter")
    def test_request_waits_for_intro_and_cannot_interrupt_practice(self):
        room = (ELDER / "ElderRoomView.swift").read_text()
        self.assertIn(".onChange(of: onboarding.sevenDropsRequested)", room)
        self.assertIn("finish(); openSevenDrops()", room)
        self.assertIn("else if onboarding.sevenDropsRequested", room)
        route = room.split("private func openSevenDrops() {", 1)[1].split("\n    }", 1)[0]
        run = subprocess.run(["swift", "-"], text=True, capture_output=True, input="""
enum Act: Equatable { case first, sit, tasteSit, jar(dropping: Bool) }
class State { var sevenDropsRequested = true }
enum RenewalNotice {
    static var trial: Bool?
    static func due() -> Bool? { trial }
}
let onboarding = State()
var act: Act? = .first
var choosingLength = false, showMenu = false, showPlans = false, plansAfterMenu = false
func openSevenDrops() {
""" + route + """
}
openSevenDrops()
assert(act == .first && onboarding.sevenDropsRequested)
act = nil
openSevenDrops()
assert(act == .jar(dropping: false) && !onboarding.sevenDropsRequested)
for busy in [Act.sit, .tasteSit, .jar(dropping: true)] {
    act = busy
    onboarding.sevenDropsRequested = true
    openSevenDrops()
    assert(act == busy && !onboarding.sevenDropsRequested)
}
act = nil
showPlans = true
onboarding.sevenDropsRequested = true
openSevenDrops()
assert(act == nil && !onboarding.sevenDropsRequested)
showPlans = false
for trial in [true, false] {
    RenewalNotice.trial = trial
    onboarding.sevenDropsRequested = true
    openSevenDrops()
    assert(act == nil && !onboarding.sevenDropsRequested)
}
""")
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_jar_explains_existing_progress(self):
        jar = (ELDER / "ElderPractices.swift").read_text().split("struct ElderJarView", 1)[1]
        self.assertIn("progress.practice.current", jar)
        self.assertIn("(row - 1) % 7 + 1", jar)
        self.assertIn("all: 7, numbers: true", jar)
        self.assertIn('glad ? "jar.seven"', jar)
        seven = next(r for r in json.loads((ELDER / "elder-script.json").read_text()) if r["id"] == "jar.seven")
        for goal in ("七日", "Seven days", "Siete días", "Sept jours", "Sieben Tage", "Sete dias"):
            self.assertTrue(any(goal in text for text in seven.values()), goal)


if __name__ == "__main__":
    unittest.main()
