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
