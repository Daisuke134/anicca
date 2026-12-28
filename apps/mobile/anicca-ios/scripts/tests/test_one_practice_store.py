"""Exercise local practice storage with the app's real owner partition and erase path."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"

DRIVER = r"""
import Foundation

@MainActor enum ChatClient {
    enum Owner { case guest(String), member(String) }
    static var owner: Owner? = .guest("same")
    static func currentOwner() -> Owner? { owner }
}
@MainActor final class AppState {
    static let shared = AppState()
    var chatGeneration = UUID()
}
enum DecisionRecordBuilder { static func sha256Hex(_ s: String) -> String { s } }
enum ElderMemory { static func erase(for owner: ChatClient.Owner?, defaults: UserDefaults) {} }

@main struct Test {
    @MainActor static func main() {
        let suite = "one-practice." + UUID().uuidString
        let db = UserDefaults(suiteName: suite)!
        defer { db.removePersistentDomain(forName: suite) }
        let start = Date(timeIntervalSince1970: 1_770_000_000)
        let next = start.addingTimeInterval(86400)
        func load() -> OnePracticeStore { OnePracticeStore(defaults: db) }
        var first = load(), stale = load()
        precondition(first.state == .ready && db.persistentDomain(forName: suite)?.isEmpty != false)
        first.start(.aware, now: start)
        guard case let .active(original) = first.state else { fatalError("consented start") }
        stale.start(.alcohol, now: start)
        precondition(load().state == first.state)
        first.update { $0.answer(.no, id: original.id, day: 0, now: next) }
        guard case let .active(answered) = load().state else { fatalError("reload") }
        precondition(answered != original && answered.questionDay(at: next) == nil)
        stale.erase()
        precondition(load().state == .active(answered))

        ChatClient.owner = .member("same")
        precondition(first.state == .unavailable, "old goal still visible on account switch")
        first.erase()
        precondition(first.state == .unavailable)
        var member = load()
        precondition(member.state == .ready)
        member.start(.tobacco, now: start)
        let initial = member.state
        AppState.shared.chatGeneration = UUID()
        precondition(member.state == .unavailable, "old display survived generation change")
        member.erase()
        precondition(member.state == .unavailable && load().state == initial)
        PracticeLog.erase(for: ChatClient.owner, defaults: db)
        precondition(load().state == .ready)
        ChatClient.owner = .guest("same")
        precondition(load().state == .active(answered))

        var reopened = load()
        var beforeErase = reopened
        reopened.erase()
        precondition(load().state == .ready)
        reopened.start(.alcohol, now: next)
        beforeErase.update { $0.setPaused(true, id: answered.id, now: next) }
        precondition(load().state == reopened.state)
        let stored = db.persistentDomain(forName: suite)!
        precondition(stored.count == 1)
        let key = stored.keys.first!
        for invalid: Any in [Data([42]), "damaged"] {
            db.set(invalid, forKey: key)
            var damaged = load()
            precondition(damaged.state == .damaged)
            damaged.start(.tobacco, now: next)
            precondition(load().state == .damaged)
            damaged.erase()
            precondition(load().state == .ready)
        }
        var adjusted = load()
        adjusted.start(.aware, now: start)
        guard case .active(let before) = adjusted.state else { fatalError("missing reflection") }
        adjusted.update { $0.answer(.yes, id: before.id, day: 0, now: next.addingTimeInterval(1)) }
        adjusted = load()
        adjusted.update { $0.setPaused(true, id: before.id, now: next) }
        guard case .active(let earlier) = load().state else { fatalError("clock rollback") }
        precondition(earlier.paused && earlier.isValid)
        let kept = [false, true].map { earlier.summary(cue: $0, at: next) }
        precondition(kept.map(\.achieved).reduce(0, +) == 1)
        precondition(kept.map(\.missing).reduce(0, +) == 0)
        adjusted.erase()
        precondition(load().state == .ready)
        ChatClient.owner = nil
        var unknown = load()
        unknown.start(.aware, now: next)
        precondition(unknown.state == .unavailable)
        precondition(db.persistentDomain(forName: suite)?.isEmpty != false)
    }
}
"""


class OnePracticeStorage(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "Swift toolchain unavailable")
    def test_local_only_and_owner_bound(self):
        tabs = (V13 / "MainTabsView.swift").read_text()
        log = tabs[tabs.index("struct PracticeLog {"):tabs.index("struct PracticeView: View")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "Test.swift").write_text(DRIVER + log)
            files = [V13 / "Elder" / name for name in ("OnePractice.swift", "OnePracticeStore.swift")]
            subprocess.run(["swiftc", "-parse-as-library", *files, path / "Test.swift",
                            "-o", path / "run"], check=True)
            subprocess.run([path / "run"], check=True, cwd=path)

    def test_practice_menu_has_an_optional_entry(self):
        menu = (V13 / "MenuSheet.swift").read_text()
        self.assertEqual(menu.count('accessibilityIdentifier("v13-menu-one-practice")'), 1)
        self.assertIn("OnePracticeScreen()", menu)


if __name__ == "__main__":
    unittest.main()
