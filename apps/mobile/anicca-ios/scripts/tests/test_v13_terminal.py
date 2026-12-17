"""Exercise the shipping advance method with a recorder, without launching iOS."""
from pathlib import Path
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
        program = """
        enum OnboardingConfig { static let steps = [0, 1, 2] }
        @MainActor enum V13Analytics {
            static var events = [Int]()
            static func onboardingStepCompleted(_ index: Int) { events.append(index) }
            static func onboardingCompleted() { events.append(-1) }
        }
        @MainActor enum UNUserNotificationCenter {
            enum Option { case alert, sound, badge }
            static var respond: ((Bool, Error?) -> Void)?
            static func current() -> Self.Type { Self.self }
            static func requestAuthorization(options: [Option], _ callback: @escaping (Bool, Error?) -> Void) {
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
            var points = 0
        """ + method + """
        }
        MainActor.assumeIsolated {
            let journey = Journey()
            for _ in OnboardingConfig.steps { journey.advance() }
            print(V13Analytics.events)
            journey.advance()
            print(journey.step, journey.points)
            let restored = Journey()
            restored.step = journey.step
            restored.advance()
            print(restored.points, V13Analytics.events.count)
            V13Analytics.events = []
            let pending = Journey()
            pending.requestNotificationPermission()
            pending.advance()
            UNUserNotificationCenter.respond!(true, nil)
            print(pending.step, pending.points, V13Analytics.events, ReminderPlanner.scheduled)
            pending.requestNotificationPermission()
            UNUserNotificationCenter.respond!(true, nil)
            print(pending.step, pending.points, V13Analytics.events, ReminderPlanner.scheduled)
        }
        """
        output = subprocess.check_output(["swift", "-"], input=program, text=True)
        self.assertEqual(output.splitlines(), ["[0, 1, 2, -1]", "3 30", "0 4",
                                               "1 10 [0] 0", "2 20 [0, 1] 1"])


if __name__ == "__main__":
    unittest.main()
