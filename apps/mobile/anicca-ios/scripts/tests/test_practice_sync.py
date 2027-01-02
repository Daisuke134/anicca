from pathlib import Path
import json
import plistlib
import unittest
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parents[2]

class PracticeSyncTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / "aniccaios" / name).read_text(encoding="utf-8")

    def test_saved_and_erased_records_reach_sync(self):
        log = self.read("V13/MainTabsView.swift")
        self.assertIn('Notification.Name("v13.practice.syncRecorded")', log)
        self.assertIn('Notification.Name("v13.practice.syncErased")', log)
        self.assertIn("PracticeSync.shared", self.read("AppDelegate.swift"))
        sync = self.read("V13/PracticeSync.swift")
        self.assertIn("migrate(&state, owner: owner)", sync)
        self.assertIn("var training = false", sync)
        self.assertIn("pendingDeletions", sync)
        self.assertIn("PracticeSync.shared.start()", self.read("V13/V13Root.swift"))
        self.assertIn("PracticeSyncSettings()", self.read("V13/MenuSheet.swift"))

    def test_single_owner_queue_and_final_consent_check(self):
        sync = self.read("V13/PracticeSync.swift")
        self.assertFalse("ManagerPracticeSync" in sync)
        self.assertFalse("manager/practice" in self.read("V13/ChatClient.swift"))
        send = sync.split("private func send(", 1)[1].split("private func hasWork", 1)[0]
        auth = send.index("try await token(")
        check = send.index("Self.mayPost(")
        self.assertLess(auth, send.index("ChatClient.currentOwner() == owner", auth))
        self.assertLess(auth, check)
        self.assertLess(check, send.index("URLSession.shared.data("))
        self.assertIn("catch Failure.changed", sync)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_consent_changes_while_waiting_for_authentication(self):
        sync = self.read("V13/PracticeSync.swift")
        policy = sync.split("private static func mayPost", 1)[1].split("private func send(", 1)[0]
        code = """
struct State {
    var enabled = true, training = true, consentDirty = false
    var consentID: String? = "a"
    var revision = 1
    var pendingDeletions: [String] = []
}
func mayPost""" + policy + """
let batch: [String: Any] = ["consent_id": "a", "training_revision": 1]
let consent: [String: Any] = ["consent_id": "a", "training": true, "training_revision": 1]
var s = State()
precondition(mayPost("events", body: batch, state: s))
s.consentDirty = true
precondition(mayPost("consent", body: consent, state: s))
s.training = false
precondition(!mayPost("consent", body: consent, state: s))
precondition(!mayPost("events", body: batch, state: s))
s.training = true
precondition(!mayPost("events", body: batch, state: s))
s.consentDirty = false
s.revision = 3
precondition(!mayPost("events", body: batch, state: s))
precondition(!mayPost("events", body: ["consent_id": "a"], state: s))
s.consentDirty = true
precondition(!mayPost("consent", body: consent, state: s))
s.revision = 1
s.consentDirty = false
s.enabled = false
precondition(!mayPost("events", body: batch, state: s))
s.enabled = true
s.consentID = "new"
precondition(!mayPost("events", body: batch, state: s))
s.consentID = "a"
s.pendingDeletions = ["old"]
precondition(!mayPost("events", body: batch, state: s))
s.pendingDeletions = []
s.training = false
precondition(mayPost("events", body: batch, state: s))
"""
        with tempfile.TemporaryDirectory() as td:
            test = Path(td) / "main.swift"
            test.write_text(code)
            subprocess.run(["swift", str(test)], check=True, timeout=90)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_durable_revision_and_training_conflicts(self):
        sync = self.read("V13/PracticeSync.swift")
        self.assertEqual(sync.count('"training_revision": state.revision'), 2)
        self.assertLess(sync.index('"stale_training_consent"'), sync.index("throw Failure.consent"))
        self.assertIn("catch Failure.staleTraining", sync)
        state = sync.split("private struct State:", 1)[1].split("nonisolated static var distribution", 1)[0]
        code = """
import Foundation
struct Event: Codable { var training_allowed: Bool }
struct State:""" + state + """
var s = State()
s.enabled = true
s.consentID = "a"
precondition(s.revision == 0 && !s.training)
s.changeTraining(true)
s.changeTraining(true)
precondition(s.revision == 1 && s.training && s.consentDirty)
s.queue = [Event(training_allowed: true)]
let sent = s
s.changeTraining(false)
precondition(s.revision == 2 && !s.training && !s.queue[0].training_allowed)
s.changeTraining(true)
s.acknowledge(sent, revision: 1, training: true)
precondition(s.revision == 3 && s.consentDirty && !s.queue[0].training_allowed)
s.acknowledge(s, revision: 3, training: true)
precondition(!s.consentDirty && s.training)
s.queue.append(Event(training_allowed: true))
let data = try JSONEncoder().encode(s)
s = try JSONDecoder().decode(State.self, from: data)
precondition(s.training && s.revision == 3 && s.queue[1].training_allowed)
s.conflict(sent, revision: 6)
precondition(s.training && s.revision == 3)
s.conflict(s, revision: 6)
precondition(s.enabled && s.consentDirty && !s.training && s.revision == 6)
precondition(s.queue.count == 2 && !s.queue.contains { $0.training_allowed })
s.acknowledge(s, revision: 7, training: false)
precondition(!s.consentDirty && s.revision == 7)
s.changeTraining(true)
precondition(s.training && s.revision == 8 && !s.queue[1].training_allowed)
let switched = s
s.consentID = "b"
s.conflict(switched, revision: 9)
precondition(s.training && s.revision == 8)
s.trainingRevision = 2147483647
s.changeTraining(false)
s.changeTraining(true)
precondition(!s.training && s.revision == 2147483647)
var legacy = try JSONSerialization.jsonObject(with: data) as! [String: Any]
legacy.removeValue(forKey: "trainingRevision")
var old = try JSONDecoder().decode(State.self, from: JSONSerialization.data(withJSONObject: legacy))
old.normalizeLegacy()
precondition(old.enabled && !old.training && old.consentDirty && old.revision == 0)
precondition(old.queue.count == 2 && !old.queue.contains { $0.training_allowed })
"""
        with tempfile.TemporaryDirectory() as td:
            test = Path(td) / "main.swift"
            test.write_text(code)
            subprocess.run(["swift", str(test)], check=True, timeout=90)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_work_sessions(self):
        sync = self.read("V13/PracticeSync.swift")
        path = self.read("V13/Elder/ElderPath.swift")
        for name in ("ElderWorks", "ElderPractices", "SanghaView"):
            view = self.read("V13/Elder/" + name + ".swift")
            self.assertEqual(view.count("PracticeSync.shared.recordWork("), 1, name)
            self.assertLess(view.index("ElderRecord.endSitting("), view.index("PracticeSync.shared.recordWork("))
            self.assertIn('kind: "shared"' if name == "SanghaView" else 'kind: plan.kind', view)
            self.assertIn("beats.speeds(rung)" if name == "ElderWorks" else "notices.finish(at: sitting.elapsed, bells: sitting.bells)", view)
            if name == "SanghaView":
                self.assertIn("completed: !interrupted && sitting.elapsed >= sitting.total", view)
        code = """
import Foundation
enum AppConfig { static let appVersion = "1", appBuild = "1" }
enum ChatClient { typealias Owner = String; static func currentOwner() -> String? { "a" } }
enum PracticeView { static let dayFormat: DateFormatter = {
    let f = DateFormatter()
    f.timeZone = TimeZone(secondsFromGMT: 32400)
    f.dateFormat = "yyyy-MM-dd"
    return f
}() }
""" + path[path.index("struct ElderBeats:"):path.index("struct ElderPlan:")] + """
final class PracticeSync {
    static let distribution = "simulator"
    var state = State()
    func load(_ owner: String) -> State { state }
    func store(_ value: State, _ owner: String) { state = value }
    func initializeStorage(_ owner: String) {}
    func flushSoon() {}
""" + sync[sync.index("    struct Event:"):sync.index("    nonisolated static var distribution")].replace("private struct State", "struct State") + sync[sync.index("    struct WorkConsent"):sync.index("    func recorded(")] + """
}
let sync = PracticeSync()
let start = Date(timeIntervalSince1970: 16 * 3600)
let id = UUID()
sync.state.enabled = true
sync.state.consentID = "first"
sync.state.changeTraining(true)
let consent = sync.workConsent()
var n = ElderNotices()
let bells: [Double] = [20, 40, 60, 80, 100]
n.tap(at: 5, bells: bells)
n.tap(at: 41.25, bells: bells)
n.tap(at: 42, bells: bells)
n.finish(at: 82, bells: bells)
precondition(n.reactionMS == [nil, 1250, nil])
var called = ElderNotices()
called.call(at: 5)
called.tap(at: 5)
called.call(at: 15)
called.tap(at: 22)
called.tap(at: 23)
precondition(called.reactionMS == [0, nil] && called.own == 2)
var b = ElderBeats()
_ = b.shouldPlay(0, at: 0)
_ = b.tap(at: 4.75)
_ = b.shouldPlay(1, at: 5)
let played = b.finish(played: 2, at: 6)
let reactions = b.speeds(played) + Array<Int?>(repeating: 400, count: 205)
func save(_ uuid: UUID) {
    sync.recordWork(consent, id: uuid, kind: "beat", start: start, seconds: 6, completed: false, reactions: reactions)
}
save(id)
save(id)
let saved = try JSONEncoder().encode(sync.state)
sync.state = try JSONDecoder().decode(PracticeSync.State.self, from: saved)
precondition(sync.state.queue.count == 1)
let event = sync.state.queue[0]
let json = event.json()
_ = try JSONSerialization.data(withJSONObject: json)
precondition(event.type == "work_session" && event.event_id == id.uuidString && event.training_allowed)
precondition(event.local_day == "1970-01-02" && event.duration_s == 6 && !event.is_backfill && event.time_source == "recorded")
precondition(json["work_kind"] as? String == "beat" && json["completed"] as? Bool == false)
let series = json["reaction_ms"] as! [Any]
precondition(series.count == 200 && series[0] is NSNull && series[1] as? Int == -250)
precondition(json["response_opportunities"] as? Int == 207)
precondition(["day_duration_s", "day_deeds", "day_aware"].allSatisfy { json[$0] is NSNull })
precondition((json["precepts"] as! [String: Any]).values.allSatisfy { $0 is NSNull })
sync.state.changeTraining(false)
sync.state.changeTraining(true)
save(UUID())
precondition(sync.state.queue.count == 2 && sync.state.queue.allSatisfy { !$0.training_allowed })
sync.state.enabled = false
save(UUID())
sync.state.enabled = true
sync.state.consentID = "new"
save(UUID())
precondition(sync.state.queue.count == 2)
sync.recordWork(sync.workConsent(), id: UUID(), kind: "rest", start: start, seconds: 0, completed: true, reactions: [])
let rest = sync.state.queue.last!.json()
precondition((rest["reaction_ms"] as? [Any])?.isEmpty == true && rest["response_opportunities"] as? Int == 0)
"""
        with tempfile.TemporaryDirectory() as directory:
            test = Path(directory) / "main.swift"
            test.write_text(code)
            subprocess.run(["swift", str(test)], check=True, timeout=90)

    def test_notices_follow_the_validated_sitting(self):
        sit = self.read("V13/Elder/ElderPractices.swift").split("struct ElderSitView", 1)[1]
        self.assertNotIn("keepNotices()", sit.split("private func notice()", 1)[0])
        count = sit.split("private func count(", 1)[1].split("\n}", 1)[0]
        self.assertLess(count.index("guard let start = ElderRecord.endSitting"), count.index("keepNotices()"))

    def test_together_sitting_keeps_its_original_account(self):
        view = self.read("V13/Elder/SanghaView.swift")
        session = view.split("private struct SitTogetherSessionView", 1)[1]
        self.assertNotIn("keepNotices()", session.split("private func tapNotice()", 1)[0])
        record = session.split("private func recordSession(", 1)[1]
        self.assertLess(record.index("ElderRecord.endSitting("), record.index("keepNotices()"))
        self.assertIn("if completed, session.isCurrent", view)
        self.assertIn("owner == ChatClient.currentOwner()", view)
        self.assertIn("generation == AppState.shared.chatGeneration", view)
        self.assertIn("guard session.isCurrent", view.split("store.recordTogetherSit()", 1)[1].split("await realtime.publishDailyCheckin", 1)[0])
        self.assertIn("guard isCurrent()", session.split("Button(rejoiced", 1)[1].split("realtime.sendRejoice", 1)[0])
        refresh = view.split("let completedCodes = await", 1)[1].split("store.recordFriendPractice", 1)[0]
        self.assertIn("generation == AppState.shared.chatGeneration", refresh)
        self.assertIn("owner == ChatClient.currentOwner()", refresh)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_solo_and_shared_taps_use_the_bell_timeline(self):
        for name in ("ElderPractices", "SanghaView"):
            view = self.read("V13/Elder/" + name + ".swift")
            self.assertIn("notices.tap(at: sitting.responseTime(), bells: sitting.bells)", view, name)
        clock = self.read("V13/Elder/ElderVoice.swift").split("final class ElderSitting:", 1)[1]
        self.assertIn("CMTime(value: 1, timescale: 4)", clock)
        self.assertIn("elapsed = responseTime()", clock.split("func stop()", 1)[1])
        solo = self.read("V13/Elder/ElderPractices.swift")
        shared = self.read("V13/Elder/SanghaView.swift")
        callbacks = (solo[solo.index("private func halt()"):solo.index("private var remaining:")] +
                     shared[shared.index("private func stopEarly()"):shared.index("private func keepNotices()")])
        source = clock[clock.index("    private var lastResponseTime"):clock.index("    private func finish()")]
        code = """
import Foundation
struct ElderVoice { static let shared = ElderVoice(); func bell() {} }
class Player {
    var seconds = 20.09375, reads = 0
    func currentTime() -> Player { reads += 1; return self }
}
class Sitting {
    var player: Player? = Player()
    var elapsed = 20.0, total = 60.0
    enum Phase { case running, finished }
    var phase = Phase.running, early = false, open = false
    var sitting: Sitting { self }
    func release(silence: Bool) {}
    func onFinished(_ value: Bool) {}
    func count(_ seconds: Int, interrupted: Bool) { print(seconds, interrupted, player!.reads) }
    func recordSession(_ seconds: Int, interrupted: Bool) { count(seconds, interrupted: interrupted) }
""" + source + callbacks.replace("private func ", "func ") + """
}
for (displayed, actual) in [(29.75, 30.03125), (29.75, 29.99), (59.75, 60.05), (59.75, 59.99)] {
    let s = Sitting()
    s.open = displayed < 30
    s.elapsed = displayed
    s.player?.seconds = actual
    s.halt()
    s.halt()
    if s.open {
        let shared = Sitting()
        shared.elapsed = displayed
        shared.player?.seconds = actual
        shared.stopEarly()
        shared.stopEarly()
    }
}
let s = Sitting()
precondition(s.responseTime() == 20.09375 && s.elapsed == 20)
s.player?.seconds = 19
precondition(s.responseTime() == 20.09375)
s.player?.seconds = .nan
s.elapsed = 20.25
precondition(s.responseTime() == 20.25)
s.player?.seconds = 20.375
precondition(s.responseTime() == 20.375)
s.player?.seconds = 62
precondition(s.responseTime() == 60)
"""
        with tempfile.TemporaryDirectory() as directory:
            test = Path(directory) / "main.swift"
            test.write_text(code)
            result = subprocess.run(["swift", str(test)], check=True, timeout=90, text=True, stdout=subprocess.PIPE)
            self.assertEqual(result.stdout.splitlines(), [
                "30 false 1", "30 false 1", "29 true 1", "29 true 1", "60 false 1", "59 true 1",
            ])

    def test_session_disclosure(self):
        sync = self.read("V13/PracticeSync.swift")
        self.assertIn("PracticeSyncSettings.sessionDisclosure", self.read("V13/MainTabsView.swift"))
        self.assertIn("Self.sessionDisclosure", sync)
        copy = sync.split("static var sessionDisclosure: String", 1)[1].split("\n    }", 1)[0]
        for term in ("시작 시각", "開始時刻", "start time", "hora de inicio", "heure de début", "Startzeit", "horário de início",
                     "미응답", "未反応", "missed cues", "sin respuesta", "sans réponse", "ohne Reaktion", "sem resposta"):
            self.assertIn(term, copy)
        for term in ("初期設定はオン", "反応時間", "製品分析", "研究利用", "on by default", "reaction times", "product analytics", "research consent"):
            self.assertIn(term, sync)

    def test_disclosure(self):
        log = self.read("V13/MainTabsView.swift")
        self.assertNotIn("Skip any item. Entries stay on this device.", log)
        self.assertIn("While server storage is on", log)
        manifest = plistlib.loads((ROOT / "aniccaios/PrivacyInfo.xcprivacy").read_bytes())
        types = [r["NSPrivacyCollectedDataType"] for r in manifest["NSPrivacyCollectedDataTypes"]]
        self.assertIn("NSPrivacyCollectedDataTypeSensitiveInfo", types)
        self.assertIn("While server storage is on", log)
        self.assertIn("Aniccaのサーバーに保存します", self.read("V13/PracticeSync.swift"))
        for lang in ("en", "ja"):
            path = REPO / ("products/anicca-products/apps/landing/app/privacy/" + lang + "/page.tsx")
            if path.exists():
                self.assertIn("PostgreSQL", path.read_text())

if __name__ == "__main__":
    unittest.main()
