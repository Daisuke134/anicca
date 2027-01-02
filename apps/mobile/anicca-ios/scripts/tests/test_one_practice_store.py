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
enum PracticeSync { static func queue(_ days: [String: PracticeLog.Day]) {} }
struct ElderMemory {
    var hardPrecept: String?
    static var hint: String?
    static func load(for owner: ChatClient.Owner?, defaults: UserDefaults) -> ElderMemory {
        guard case .member("same")? = owner else { return ElderMemory() }
        return ElderMemory(hardPrecept: hint)
    }
    static func erase(for owner: ChatClient.Owner?, defaults: UserDefaults) { hint = nil }
}

final class RefusingDefaults: UserDefaults {
    var rejectPrimary = false
    var rejectMarker = false
    override func set(_ value: Any?, forKey key: String) {
        if rejectPrimary && key.hasSuffix(PracticeLog.onePracticeSuffix) { return }
        if rejectMarker && key.hasSuffix(".stopping") { return }
        super.set(value, forKey: key)
    }
    override func removeObject(forKey key: String) {
        if rejectPrimary && key.hasSuffix(PracticeLog.onePracticeSuffix) { return }
        super.removeObject(forKey: key)
    }
}

final class CorruptingDefaults: UserDefaults {
    override func set(_ value: Any?, forKey key: String) {
        super.set(Data([42]), forKey: key)
    }
}

@main struct Test {
    @MainActor static func main() {
        let suite = "one-practice." + UUID().uuidString
        let db = UserDefaults(suiteName: suite)!
        defer { db.removePersistentDomain(forName: suite) }
        let start = Date(timeIntervalSince1970: 1_770_000_000)
        let next = start.addingTimeInterval(86400)
        func load() -> OnePracticeStore { OnePracticeStore(defaults: db) }
        // An old retry must not erase a second enrollment, even when both erasures failed.
        do {
            let gated = RefusingDefaults(suiteName: suite)!
            var old = OnePracticeStore(defaults: gated)
            old.start(.aware, now: start)
            gated.rejectPrimary = true
            old.erase(confirmed: old.eraseTarget)
            precondition(old.state == .erasePending)
            let previous = old.stopToRetry
            var active = OnePracticeStore(defaults: gated)
            gated.rejectPrimary = false
            active.retryStop(confirmed: active.stopToRetry)
            active.start(.aware, now: next)
            precondition(active.eraseTarget != old.eraseTarget)
            gated.rejectPrimary = true
            active.erase(confirmed: active.eraseTarget)
            precondition(active.state == .erasePending)
            gated.rejectPrimary = false
            old.reload()
            old.retryStop(confirmed: previous)
            guard load().state == .erasePending else {
                print("stale retry erased another enrollment")
                exit(1)
            }
            active.retryStop(confirmed: active.stopToRetry)
            precondition(load().state == .ready(.aware))
        }
        // A failed first write is reported. Repeated, stale and expired displays are no-ops.
        do {
            let gated = RefusingDefaults(suiteName: suite)!
            let plan = OnePractice(goal: .aware, now: start) { true }
            let record = PracticeLog.storageKey(for: ChatClient.owner)! + PracticeLog.onePracticeSuffix
            db.set(try! JSONEncoder().encode(plan), forKey: record)
            var screen = OnePracticeStore(defaults: gated)
            var warnings = 0
            gated.rejectPrimary = true
            screen.markShown(id: plan.id, day: 0, now: start) { warnings += 1 }
            guard case .active(let before) = load().state else { fatalError() }
            precondition(warnings == 1 && before.summary(cue: true, at: next).shown == 0)
            gated.rejectPrimary = false
            screen.markShown(id: plan.id, day: 0, now: start) { warnings += 1 }
            gated.rejectPrimary = true
            screen.markShown(id: plan.id, day: 0, now: start) { warnings += 1 }
            screen.markShown(id: UUID(), day: 0, now: start) { warnings += 1 }
            screen.markShown(id: plan.id, day: 0, now: next) { warnings += 1 }
            guard case .active(let after) = load().state else { fatalError() }
            precondition(warnings == 1 && after.summary(cue: true, at: next).shown == 1)
            db.removeObject(forKey: record)
        }
        var first = load(), stale = load()
        precondition(first.state == .ready(.aware) && db.persistentDomain(forName: suite)?.isEmpty != false)
        let beforeEnrollment = stale.eraseTarget
        precondition(beforeEnrollment == nil)
        first.start(.aware, now: start)
        guard case let .active(original) = first.state else { fatalError("consented start") }
        stale.start(.alcohol, now: start)
        precondition(load().state == first.state)
        let deadline = start.addingTimeInterval(15 * 86400)
        precondition(original.questionDay(at: deadline.addingTimeInterval(-1)) == 13)
        precondition(!first.update { $0.answer(.yes, id: original.id, day: 13, now: deadline) })
        precondition(load().state == .active(original))
        precondition(first.update { $0.answer(.no, id: original.id, day: 0, now: next) })
        guard case let .active(answered) = load().state else { fatalError("reload") }
        precondition(answered != original && answered.questionDay(at: next) == nil)
        // A confirmation from before joining cannot affect a later practice.
        stale.erase(confirmed: beforeEnrollment)
        precondition(load().state == .active(answered))

        ChatClient.owner = .member("same")
        precondition(first.state == .unavailable, "old goal still visible on account switch")
        first.erase(confirmed: first.eraseTarget)
        precondition(first.state == .unavailable)
        for other in ["harm", "take", "body", "lie", "unknown"] {
            ElderMemory.hint = other
            precondition(load().state == .ready(.aware))
        }
        var member = load()
        ElderMemory.hint = "cloud"
        member.start(.aware, now: start)
        precondition(member.state == .ready(.alcohol), "reconfirm a changed offer")
        member.start(.tobacco, now: start)
        precondition(load().state == .ready(.alcohol), "no start for an unoffered goal")
        member.start(.alcohol, now: start)
        let initial = member.state
        guard case let .active(enrolled) = initial else { fatalError("accepted offer") }
        precondition(enrolled.goal == .alcohol)
        ElderMemory.hint = nil
        precondition(load().state == initial, "the chosen goal stays the same for all 14 days")
        AppState.shared.chatGeneration = UUID()
        precondition(member.state == .unavailable, "old display survived generation change")
        precondition(!member.update { $0.answer(.yes, id: enrolled.id, day: 0, now: next) })
        member.erase(confirmed: member.eraseTarget)
        precondition(member.state == .unavailable && load().state == initial)
        PracticeLog.erase(for: ChatClient.owner, defaults: db)
        precondition(load().state == .ready(.aware))
        ChatClient.owner = .guest("same")
        precondition(load().state == .active(answered))

        var reopened = load()
        var beforeErase = reopened
        reopened.erase(confirmed: reopened.eraseTarget)
        precondition(load().state == .ready(.aware))
        reopened.start(.aware, now: next)
        guard case .active(let newRun) = reopened.state, newRun.id != answered.id else { fatalError("new start") }
        beforeErase.update { $0.setPaused(true, id: answered.id, now: next) }
        precondition(load().state == reopened.state)
        let stored = db.persistentDomain(forName: suite)!
        precondition(stored.count == 1)
        let key = stored.keys.first!
        var corrupting = OnePracticeStore(defaults: CorruptingDefaults(suiteName: suite)!)
        precondition(!corrupting.update { $0.answer(.skip, id: newRun.id, day: 0, now: next.addingTimeInterval(86400)) })
        precondition(corrupting.state == .damaged && load().state == .damaged)
        precondition(!reopened.update { $0.answer(.no, id: newRun.id, day: 0, now: next.addingTimeInterval(86400)) })
        precondition(load().state == .damaged)
        for invalid: Any in [Data([42]), "damaged"] {
            db.set(invalid, forKey: key)
            var damaged = load()
            precondition(damaged.state == .damaged)
            damaged.start(.tobacco, now: next)
            precondition(load().state == .damaged)
            damaged.erase(confirmed: damaged.eraseTarget)
            precondition(load().state == .ready(.aware))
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
        adjusted.erase(confirmed: adjusted.eraseTarget)
        precondition(load().state == .ready(.aware))
        db.set(Data([34]), forKey: key)
        var corrupted = load()
        let corruptTarget = corrupted.eraseTarget
        db.set(Data([19]), forKey: key)
        corrupted.reload()
        corrupted.erase(confirmed: corruptTarget)
        guard db.data(forKey: key) == Data([19]) else {
            print("old confirmation erased another damaged record")
            exit(19)
        }
        corrupted.erase(confirmed: corrupted.eraseTarget)
        precondition(load().state == .ready(.aware))
        // Bulk erasure may succeed for every other key while this practice remains.
        let bulk = RefusingDefaults(suiteName: suite)!
        var bulkRun = load()
        bulkRun.start(.aware, now: start)
        let originalData = db.data(forKey: key)!
        bulk.rejectPrimary = true
        PracticeLog.erase(for: ChatClient.owner, defaults: bulk)
        var failures: [String] = []
        if load().state != .erasePending || db.data(forKey: key + ".stopping") == nil {
            failures.append("bulk")
        }
        var restored = load()
        restored.retryStop(confirmed: restored.stopToRetry)
        if load().state != .ready(.aware) { failures.append("retry") }
        PracticeLog.erase(for: ChatClient.owner, defaults: db)
        db.set(originalData, forKey: key)
        bulk.rejectMarker = true
        PracticeLog.erase(for: ChatClient.owner, defaults: bulk)
        if load().state != .erasePending { failures.append("memory") }
        PracticeLog.erase(for: ChatClient.owner, defaults: db)
        db.set("broken", forKey: key)
        bulk.rejectMarker = false
        PracticeLog.erase(for: ChatClient.owner, defaults: bulk)
        if load().state != .erasePending { failures.append("damaged") }
        db.set(originalData, forKey: key)
        if load().state != bulkRun.state { failures.append("different") }
        PracticeLog.erase(for: ChatClient.owner, defaults: db)

        // Answering in one window must not silently cancel a stop request in another.
        var writer = load()
        writer.start(.aware, now: start)
        guard case .active(let shared) = writer.state else { fatalError("practice expected") }
        var pauseTab = load(), eraseTab = load(), responseTab = load()
        let confirmed = eraseTab.eraseTarget
        precondition(writer.update { $0.answer(.yes, id: shared.id, day: 0, now: next) })
        precondition(!responseTab.update { $0.answer(.no, id: shared.id, day: 0, now: next) })
        pauseTab.update { $0.setPaused(true, id: shared.id, now: next) }
        guard case .active(var latest) = writer.state, case .active(let paused) = load().state else {
            fatalError("pause did not preserve record")
        }
        precondition(latest.setPaused(true, id: shared.id, now: next))
        if paused != latest { failures.append("pause") }
        eraseTab.erase(confirmed: confirmed)
        if load().state != .ready(.aware) { failures.append("erase") }
        precondition(failures.isEmpty, "stop-errors \(failures)")

        // A refused pause must survive another view, and a second refusal, without offering a question.
        let control = RefusingDefaults(suiteName: suite)!
        var attempt = OnePracticeStore(defaults: control)
        attempt.start(.aware, now: start)
        guard case .active(let accepted) = attempt.state else { fatalError("missing practice") }
        let oldTarget = attempt.eraseTarget
        let refused = next.addingTimeInterval(10)
        var staleTab = load()
        control.rejectPrimary = true
        precondition(!attempt.update { $0.setPaused(true, id: accepted.id, now: refused) })
        precondition(attempt.state == .pausePending && load().state == .pausePending)
        precondition(db.object(forKey: key + ".stopping") != nil)
        precondition(!staleTab.update { $0.answer(.skip, id: accepted.id, day: 0, now: refused) })
        attempt.retryStop(confirmed: attempt.stopToRetry)
        precondition(attempt.state == .pausePending)
        ChatClient.owner = .member("same")
        precondition(attempt.state == .unavailable && load().state == .ready(.aware))
        ChatClient.owner = .guest("same")
        control.rejectPrimary = false
        attempt.retryStop(confirmed: attempt.stopToRetry)
        guard case .active(let held) = load().state else { fatalError("failed to retry pause") }
        precondition(held.paused && held.updatedAt == refused && db.object(forKey: key + ".stopping") == nil)
        let restarted = refused.addingTimeInterval(86400)
        precondition(attempt.update { $0.setPaused(false, id: accepted.id, now: restarted) })
        guard case .active(let resumed) = load().state else { fatalError("failed resume") }
        precondition(resumed.questionDay(at: restarted) == nil)
        control.rejectPrimary = true
        control.rejectMarker = true
        precondition(!attempt.update { $0.setPaused(true, id: accepted.id, now: restarted) })
        precondition(load().state == .pausePending && db.object(forKey: key + ".stopping") == nil)
        attempt.erase(confirmed: oldTarget)
        precondition(load().state == .erasePending && attempt.state == .erasePending)
        attempt.retryStop(confirmed: attempt.stopToRetry)
        precondition(load().state == .erasePending)
        control.rejectPrimary = false
        control.rejectMarker = false
        attempt.retryStop(confirmed: attempt.stopToRetry)
        precondition(load().state == .ready(.aware))
        attempt.start(.aware, now: restarted)
        let newTarget = attempt.eraseTarget
        attempt.reload()
        attempt.erase(confirmed: oldTarget)
        precondition(attempt.eraseTarget == newTarget && newTarget != oldTarget && newTarget != nil)
        control.rejectPrimary = true
        attempt.erase(confirmed: newTarget)
        precondition(attempt.state == .erasePending && load().state == .erasePending)
        precondition(db.object(forKey: key + ".stopping") != nil)
        PracticeLog.erase(for: ChatClient.owner, defaults: db)
        precondition(db.object(forKey: key + ".stopping") == nil && load().state == .ready(.aware))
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
        section = menu.split("if let onLearned {", 1)[1].split('.accessibilityIdentifier("v13-menu-one-practice")', 1)[0]
        self.assertIn("NavigationLink {", section)
        self.assertEqual(section.count("OnePracticeScreen()"), 1)
        for route in ("passes", "stones", "walk", "everyday", "bedtime", "long"):
            self.assertEqual(menu.count(f'onWork("{route}")'), 1, route)


if __name__ == "__main__":
    unittest.main()
