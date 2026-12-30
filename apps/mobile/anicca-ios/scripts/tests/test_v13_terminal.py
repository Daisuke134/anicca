"""Exercise the shipping advance method with a recorder, without launching iOS."""
from pathlib import Path
import re
import shutil
import subprocess
import unittest

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"


class Terminal(unittest.TestCase):
    def test_view_does_not_own_completion(self):
        view = (V13 / "OnboardingView.swift").read_text()
        for event in ("onboardingCompleted", "onboardingStepCompleted"):
            self.assertNotIn("V13Analytics." + event + "(", view)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_last_transition_and_repeat(self):
        state = (V13 / "OnboardingState.swift").read_text()
        start = state.rindex("\n", 0, state.index("func advance()"))
        method = state[start:state.index("\n}", start)]
        view = (V13 / "OnboardingView.swift").read_text()
        skip = re.search(r'Maybe later".*?\{ state\.(\w+\(\)) \}', view, re.S).group(1)
        program = """
        enum OnboardingConfig {
            enum Kind { case notification, question }
            struct Step { let kind: Kind }
            static let steps = [Step(kind: .notification), Step(kind: .question), Step(kind: .question)]
        }
        @MainActor enum V13Analytics {
            static var events = [Int]()
            static func onboardingStepCompleted(_ index: Int) { events.append(index) }
            static func onboardingCompleted() { events.append(-1) }
        }
        enum SanghaGift {
            static func consumePendingJoin() {}
        }
        @MainActor enum UNUserNotificationCenter {
            enum Option { case alert, sound, badge }
            static var requests = 0
            static var respond: ((Bool, Error?) -> Void)?
            static func current() -> Self.Type { Self.self }
            static func requestAuthorization(options: [Option], _ callback: @escaping (Bool, Error?) -> Void) {
                requests += 1
                respond = callback
            }
        }
        @MainActor enum DispatchQueue {
            static var main: Self.Type { Self.self }
            static func async(_ callback: () -> Void) { callback() }
        }
        @MainActor enum ReminderPlanner {
            static var scheduled = 0
            static func scheduleNextDays(name: String, goal: String) { scheduled += 1 }
        }
        @MainActor final class Journey {
            var name = "", goal = ""
            var step = 0
            var offering = false
            var points = 0
        """ + method + """
        }
        MainActor.assumeIsolated {
            let journey = Journey()
            for _ in OnboardingConfig.steps {
                journey.offering = true
                journey.advance()
                precondition(!journey.offering)
            }
            print(V13Analytics.events)
            journey.advance()
            print(journey.step, journey.points)
            let restored = Journey()
            restored.step = journey.step
            restored.advance()
            print(restored.points, V13Analytics.events.count)
            for (skipFirst, granted) in [(true, true), (false, true), (false, false)] {
                V13Analytics.events = []
                UNUserNotificationCenter.requests = 0
                ReminderPlanner.scheduled = 0
                let pending = Journey()
                pending.requestNotificationPermission()
                pending.requestNotificationPermission()
                if skipFirst { pending.""" + skip + """ }
                UNUserNotificationCenter.respond!(granted, nil)
                pending.""" + skip + """
                pending.requestNotificationPermission()
                print(pending.step, pending.points, V13Analytics.events,
                      ReminderPlanner.scheduled, UNUserNotificationCenter.requests)
            }
        }
        """
        output = subprocess.check_output(["swift", "-"], input=program, text=True)
        self.assertEqual(output.splitlines(), ["[0, 1, 2, -1]", "3 30", "0 4",
                                               "1 10 [0] 0 1", "1 10 [0] 1 1", "1 10 [0] 0 1"])

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_renewal_restarts_everyone_once_and_keeps_answers(self):
        state = (V13 / "OnboardingState.swift").read_text()
        self.assertIn("step = s.resumedStep", state)
        self.assertIn("flow: Snapshot.currentFlow", state)
        start = state.index("struct Snapshot: Codable")
        snapshot = state[start:state.index("\n    }", start) + 6]
        program = """
        import Foundation
        struct InferredHabit: Codable {}
        """ + snapshot + """
        func read(_ json: String) -> Snapshot {
            try! JSONDecoder().decode(Snapshot.self, from: Data(json.utf8))
        }
        let old = read(#"{"step":1,"points":10,"answers":{"sleep":["late"]},"texts":{"name":"A"}}"#)
        print(old.resumedStep, old.answers["sleep"]![0], old.texts["name"]!)
        var done = old
        done.flow = Snapshot.currentFlow
        let reopened = try! JSONDecoder().decode(Snapshot.self, from: JSONEncoder().encode(done))
        print(reopened.resumedStep)
        """
        output = subprocess.check_output(["swift", "-"], input=program, text=True)
        self.assertEqual(output.splitlines(), ["0 late A", "1"])



if __name__ == "__main__":
    unittest.main()
