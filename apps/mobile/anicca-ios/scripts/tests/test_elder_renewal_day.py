"""Check the real renewal calendar gate without StoreKit or notifications."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/Onboarding/PaywallIntroSteps.swift"

HARNESS = r'''
let suite = UUID().uuidString
let store = UserDefaults(suiteName: suite)!
defer { store.removePersistentDomain(forName: suite) }
let calendar = Calendar.current
let ask = calendar.date(from: DateComponents(year: 2026, month: 1, day: 7, hour: 10))!
let morning = calendar.startOfDay(for: ask)
let tomorrow = calendar.date(byAdding: .day, value: 1, to: morning)!
let end = tomorrow.addingTimeInterval(3600)
func scheduled(_ now: Date) -> Bool { RenewalNotice.scheduledToday(now: now, in: store) }
let askSlot = "v13.renewal.ask", endSlot = "v13.renewal.end"
store.set(ask, forKey: askSlot)
precondition(!scheduled(morning))
store.set(end, forKey: endSlot)
precondition(!scheduled(morning.addingTimeInterval(-1)))
precondition(scheduled(morning) && RenewalNotice.due(now: morning, in: store) == nil)
precondition(scheduled(ask) && RenewalNotice.due(now: ask, in: store) == false)
precondition(!scheduled(tomorrow) && RenewalNotice.due(now: tomorrow, in: store) == false)
precondition(RenewalNotice.isSet(for: end, in: store))
precondition(!RenewalNotice.isSet(for: end.addingTimeInterval(86_400), in: store))
RenewalNotice.answered(in: store)
precondition(scheduled(tomorrow.addingTimeInterval(-1)) && RenewalNotice.due(now: ask, in: store) == nil)
store.set(ask.addingTimeInterval(60), forKey: endSlot)
precondition(scheduled(ask) && !scheduled(ask.addingTimeInterval(60)))
'''


class ElderRenewalDayTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_scheduled_day(self):
        source = SOURCE.read_text()
        start = source.index("enum RenewalNotice {")
        notice = source[start:source.index("static func update(", start)]
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text("import Foundation\n" + notice + "}\n" + HARNESS)
            exe = Path(tmp) / "renewal"
            subprocess.run(["swiftc", main, "-o", exe], check=True)
            subprocess.run([exe], check=True)

    def test_notice_and_first_page_read_the_same_plan(self):
        source = SOURCE.read_text()
        self.assertNotIn("active.values.first", source)
        self.assertEqual(source.count("info.entitlements[AppConfig.revenueCatEntitlementId], plan.isActiveInCurrentEnvironment, plan.willRenew"), 2)


if __name__ == "__main__":
    unittest.main()
