import Testing
import Foundation
@testable import aniccaios

/// anicca#9758 (P2-1): iOS から送る研究データ (Spec 1 v2 判断記録) の契約テスト。
/// サーバー側の同じ契約は models/manager/product/tests/test_ios_decision_records_contract.py が
/// fixtures/ios_v13_decision_records.json で固定している。キーや名前を変えるときは両方を直す。
@MainActor
@Suite(.serialized)
struct DecisionRecorderTests {
    /// サーバーの PII 遮断 (decision_records._FORBIDDEN_PII_KEYS) と同じ名前。どのキーにも出てはいけない。
    static let forbidden: Set<String> = ["message_text", "text", "raw_text", "body", "content", "prompt",
                                         "response_text", "name", "full_name", "first_name", "last_name",
                                         "email", "phone", "phone_number", "goal", "goal_text"]

    @Test("Signed pass retains the decision but cannot create a delivery")
    func signedPassEnvelope() throws {
        let id = "chat-" + UUID().uuidString.lowercased()
        let fields: [String: Any] = ["case_id": id, "choice": "pass", "backend": "test",
            "issued_ms": Int64(1765300000123), "mac": String(repeating: "a", count: 64),
            "policy": "typed-duet-v1"]
        let proof = try #require(ChatDecisionReceipt.parse(fields, choice: "pass", backend: "test"))
        #expect(ChatDecisionReceipt.parse(fields, choice: "listen", backend: "test") == nil)
        let body = DecisionRecordBuilder.chatDecision(caseId: id, at: Date(), priorTurns: 1,
            historyHash: "fixture", aiConsent: true, appVersion: "test")
        let row = try #require(proof.attach(to: body)["record"] as? [String: Any])
        #expect(row["chosen_action_id"] as? String == "no_send")
        #expect(row["delivery_id"] == nil)
        #expect(row["treatment_assigned"] as? Bool == false)
        #expect(row["decision_point_at"] as? Double == 1765300000.123)
    }

    private func freshRecorder() -> (DecisionRecorder, UserDefaults) {
        let suite = "DecisionRecorderTests." + UUID().uuidString
        let d = UserDefaults(suiteName: suite)!
        let r = DecisionRecorder()
        r.defaults = d
        r.account = { "member-A" }
        r.baseURL = { nil }   // ネットワークには出さない
        return (r, d)
    }

    private func withConsent(_ recorder: DecisionRecorder, _ on: Bool, _ body: () throws -> Void) rethrows {
        recorder.setConsent(on)
        try body()
    }

    private func withdraw(_ recorder: DecisionRecorder, at: Date = Date()) {
        guard let owner = recorder.memberWithdrawalScope else {
            Issue.record("Expected a member eligible for withdrawal")
            return
        }
        recorder.withdrawResearch(for: owner, at: at)
    }

    private func decode(_ data: Data) throws -> [String: Any] {
        try #require(JSONSerialization.jsonObject(with: data) as? [String: Any])
    }

    private func allKeys(_ v: Any) -> Set<String> {
        if let d = v as? [String: Any] { return d.keys.reduce(into: Set(d.keys)) { $0.formUnion(allKeys(d[$1]!)) } }
        if let a = v as? [Any] { return a.reduce(into: Set<String>()) { $0.formUnion(allKeys($1)) } }
        return []
    }

    @Test("chat decision has the Spec 1 v2 fields the server checks")
    func chatDecisionShape() throws {
        let body = DecisionRecordBuilder.chatDecision(caseId: "chat-A", at: Date(timeIntervalSince1970: 1_765_300_000),
                                                      priorTurns: 3, historyHash: String(repeating: "a", count: 64),
                                                      aiConsent: true, appVersion: "1.12.4")
        let id = try #require(body["record_id"] as? String)
        #expect(id.count == 64 && id.allSatisfy { $0.isHexDigit })
        let r = try #require(body["record"] as? [String: Any])
        let required: Set<String> = ["schema_version", "case_id", "delivery_id", "surface", "decision_point_at",
                                     "available", "consent", "personal_history", "treatment_assigned",
                                     "assigned_probability", "policy_mode", "candidate_ids", "candidate_probabilities",
                                     "chosen_action_id", "intervention_type", "policy_version", "backend",
                                     "fallback", "is_synthetic"]
        #expect(required.isSubset(of: Set(r.keys)))
        #expect(r["schema_version"] as? String == "v2")
        #expect(r["surface"] as? String == "chat")
        #expect(r["is_synthetic"] as? Bool == false)
        #expect(r["policy_mode"] as? String == "deterministic")
        #expect(r["assigned_probability"] as? Double == 1.0)
        let probs = try #require(r["candidate_probabilities"] as? [String: Double])
        #expect(abs(probs.values.reduce(0, +) - 1.0) < 1e-9)
        #expect((r["candidate_ids"] as? [String])?.contains(r["chosen_action_id"] as? String ?? "") == true)
        let consent = try #require(r["consent"] as? [String: Any])
        #expect(consent["research_data"] as? Bool == true)
        #expect(Self.forbidden.isDisjoint(with: allKeys(body)))
        #expect(DecisionRecordBuilder.encode(body) != nil)
    }

    @Test("push decision uses the push surface")
    func pushDecisionShape() throws {
        let body = DecisionRecordBuilder.pushDecision(caseId: "anicca-dm-X", at: Date(), historyHash: "h",
                                                      aiConsent: false, appVersion: "1")
        let r = try #require(body["record"] as? [String: Any])
        #expect(r["surface"] as? String == "push")
        #expect(r["chosen_action_id"] as? String == DecisionRecordBuilder.pushCandidate)
        #expect(Self.forbidden.isDisjoint(with: allKeys(body)))
    }

    @Test("only event names the server accepts and the app observes are built")
    func eventNames() throws {
        // 旧経路が送っていて全件はじかれていた名前
        #expect(DecisionRecordBuilder.event("delivered", caseId: "c", at: Date()) == nil)
        #expect(DecisionRecordBuilder.event("goal_done", caseId: "c", at: Date()) == nil)
        #expect(DecisionRecordBuilder.event("shown", caseId: "", at: Date()) == nil)
        #expect(DecisionRecordBuilder.event("shown", caseId: "account-withdrawal", at: Date()) == nil)
        for name in ["shown", "responded", "completed_step", "consent_revoked",
                     "notification_delivered", "notification_opened", "app_opened", "dismissed"] {
            let body = try #require(DecisionRecordBuilder.event(name, caseId: "c", at: Date(timeIntervalSince1970: 10)))
            let r = try #require(body["record"] as? [String: Any])
            #expect(r["event"] as? String == name)
            #expect(r["observed_at"] as? Double == 10)
            #expect((body["record_id"] as? String)?.count == 64)
        }
    }

    @Test("history hash uses choice ids only, in any order")
    func historyHash() {
        let choices = ["sleep": ["57"], "scn_e": ["e0"], "b5_e1": ["3", "1"]]
        let expected = DecisionRecordBuilder.sha256Hex("v13|b5_e1=1,3;scn_e=e0;sleep=57|turns=2")
        #expect(DecisionRecordBuilder.historyHash(answers: choices, priorTurns: 2) == expected)
        #expect(DecisionRecordBuilder.historyHash(answers: choices, priorTurns: 3) != expected)
        let mixed = ["goal_text": ["fixture"], "unknown": ["57"], "sleep": ["57", "fixture"],
                     "scn_e": ["e0"], "b5_e1": ["1", "3", "6"], "b5_unknown": ["3"], "morning": ["57"]]
        #expect(DecisionRecordBuilder.historyHash(answers: mixed, priorTurns: 2) == expected)
    }

    @Test("nothing is queued without research consent")
    func noConsentNoRecords() {
        let (r, _) = freshRecorder()
        withConsent(r, false) {
            r.chatReplyShown(caseId: "chat-1", priorTurns: 0, answers: [:], production: true)
            r.record("responded", caseId: "chat-1")
            r.pushReminder(caseId: "anicca-dm-1", deliveredAt: Date(), outcome: "notification_opened", production: true)
        }
        #expect(r.pending.isEmpty)
        #expect(r.latestCase(within: 3600) == nil)
    }

    @Test("a shown chat reply queues the decision before the shown event")
    func chatReplyQueued() throws {
        let (r, _) = freshRecorder()
        try withConsent(r, true) {
            r.chatReplyShown(caseId: "chat-2", priorTurns: 1, answers: ["sleep": ["57"]], production: true)
            #expect(r.pending.count == 2)
            let first = try decode(r.pending[0])
            let second = try decode(r.pending[1])
            #expect((first["record"] as? [String: Any])?["surface"] as? String == "chat")
            #expect((second["record"] as? [String: Any])?["event"] as? String == "shown")
            #expect(r.latestCase(within: 3600) == "chat-2")
        }
    }

    @Test("another consenting account cannot claim delivered notifications via open, dismiss or launch")
    func remindersAreAccountBound() {
        let (r, _) = freshRecorder()
        let t = Date(timeIntervalSince1970: 1_765_300_000)
        r.account = { "member-B" }
        r.setConsent(true, at: t)
        r.account = { "member-A" }
        r.setConsent(true, at: t+1)
        let ids = (0..<4).map { _ in "anicca-dm" + UUID().uuidString }
        let permissionA = r.surveyPermission
        r.bindReminders(ids, permission: permissionA)
        r.account = { "member-B" }
        // Scheduling may resume after the account changed.
        r.bindReminders(ids, permission: permissionA)
        let outcomes: [String?] = ["notification_opened", "dismissed", "app_opened", nil]
        for (id, outcome) in zip(ids, outcomes) {
            r.pushReminder(caseId: id, deliveredAt: t+3, outcome: outcome, outcomeAt: t+4, production: true)
        }
        #expect(r.pending.isEmpty)
        #expect(r.latestCase(within: 100, now: t+5) == nil)
        r.account = { "member-A" }
        r.pushReminder(caseId: ids[0], deliveredAt: t+3, production: true)
        #expect(r.pending.count == 2)
    }

    @Test("unbound, revoked and superseded reservations never become attributable")
    func reminderReservationLifetime() {
        let (r, _) = freshRecorder()
        let t = Date(timeIntervalSince1970: 1_765_300_000)
        r.bindReminders(["unconsented"], permission: r.surveyPermission)
        r.setConsent(true, at: t)
        let prior = r.surveyPermission
        r.bindReminders(["revoked"], permission: prior)
        r.setConsent(false, at: t+1)
        r.setConsent(true, at: t+2)
        r.bindReminders(["in-flight"], permission: prior)
        r.bindReminders(["cancelled"], permission: r.surveyPermission)
        r.bindReminders(["current"], replacing: ["cancelled"], permission: r.surveyPermission)
        for id in ["unconsented", "legacy", "revoked", "in-flight", "cancelled"] {
            r.pushReminder(caseId: id, deliveredAt: t+3, production: true)
        }
        #expect(r.pending.isEmpty)
        #expect(r.latestCase(within: 100, now: t+5) == nil)
        r.pushReminder(caseId: "current", deliveredAt: t+3, production: true)
        #expect(r.pending.count == 2)
    }

    @Test("a reservation outside the retention window is no longer measurable")
    func boundedReminderReservations() {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.bindReminders((0...64).map(String.init), permission: r.surveyPermission)
        r.pushReminder(caseId: "0", deliveredAt: Date(), production: true)
        #expect(r.pending.isEmpty)
        r.pushReminder(caseId: "64", deliveredAt: Date(), production: true)
        #expect(r.pending.count == 2)
    }

    @Test("opening chat cannot enroll reminders delivered before this person's opt-in")
    func deliveryBeforeConsent() {
        let (r, defaults) = freshRecorder()
        let t = Date(timeIntervalSince1970: 1_765_300_000)
        r.setConsent(true, at: t)
        r.bindReminders(["before", "at"], permission: r.surveyPermission)
        r.pushReminder(caseId: "before", deliveredAt: t-1, outcome: "notification_opened", outcomeAt: t+1, production: true)
        #expect(r.pending.isEmpty)
        #expect(r.latestCase(within: 100, now: t+1) == nil)
        let restarted = DecisionRecorder()
        restarted.defaults = defaults
        restarted.account = { "member-A" }
        restarted.baseURL = { nil }
        restarted.setConsent(true, at: t+5)
        restarted.pushReminder(caseId: "at", deliveredAt: t, production: true)
        #expect(restarted.pending.count == 2)
        withdraw(restarted, at: t+6)
        restarted.setConsent(true, at: t+8)
        restarted.bindReminders(["between", "after"], permission: restarted.surveyPermission)
        restarted.pushReminder(caseId: "between", deliveredAt: t+7, production: true)
        #expect(restarted.pending.count == 1)
        #expect(restarted.latestCase(within: 100, now: t+9) == nil)
        restarted.pushReminder(caseId: "after", deliveredAt: t+9, production: true)
        #expect(!restarted.hasConsent && restarted.pending.count == 1)
        restarted.account = { "member-B" }
        restarted.setConsent(true, at: t+8)
        restarted.bindReminders(["between", "after"], permission: restarted.surveyPermission)
        restarted.pushReminder(caseId: "between", deliveredAt: t+7, production: true)
        #expect(restarted.pending.isEmpty)
        restarted.pushReminder(caseId: "after", deliveredAt: t+9, production: true)
        #expect(restarted.pending.count == 2)
    }

    @Test("unknown opt-in time on upgrade never backfills earlier reminders")
    func consentWithoutStart() throws {
        let (r, defaults) = freshRecorder()
        let key = "anicca.decisionrecords.v2." + DecisionRecordBuilder.sha256Hex("member-A")
        let legacy: [String: Any] = ["consent": true, "cases": [], "queue": []]
        defaults.set(try PropertyListSerialization.data(fromPropertyList: legacy, format: .binary, options: 0), forKey: key)
        #expect(r.hasConsent)
        let original = defaults.data(forKey: key)
        r.pushReminder(caseId: "legacy", deliveredAt: Date()-600, production: true)
        #expect(r.pending.isEmpty)
        #expect(defaults.data(forKey: key) == original)
        r.bindReminders(["new"], permission: r.surveyPermission)
        r.pushReminder(caseId: "new", deliveredAt: Date()+1, production: true)
        #expect(r.pending.count == 2)
    }

    @Test("an outcome cannot belong to a later decision")
    func observationBeforeDecision() {
        let (r, _) = freshRecorder()
        let t = Date(timeIntervalSince1970: 1_765_300_000)
        r.setConsent(true, at: t)
        r.bindReminders(["push"], permission: r.surveyPermission)
        r.pushReminder(caseId: "push", deliveredAt: t+5, outcome: "notification_opened", outcomeAt: t+4, production: true)
        r.record("completed_step", caseId: "push", at: t+4)
        #expect(r.pending.count == 2)
        r.chatReplyShown(caseId: "chat", priorTurns: 0, answers: [:], at: t+2, production: true)
        #expect(r.latestCase(within: 100, now: t+3) == "chat")
        #expect(r.latestCase(within: 100, now: t+1) == nil)
    }

    @Test("a reminder recorded twice gives the same record ids")
    func pushIdempotent() throws {
        let (r, _) = freshRecorder()
        let at = Date(timeIntervalSince1970: 1_765_300_000)
        r.setConsent(true, at: at-1)
        do {
            r.bindReminders(["anicca-de-1"], permission: r.surveyPermission)
            r.pushReminder(caseId: "anicca-de-1", deliveredAt: at, production: true)
            r.pushReminder(caseId: "anicca-de-1", deliveredAt: at, production: true)
            #expect(r.pending.count == 4)
            let ids = try r.pending.map { try decode($0)["record_id"] as? String }
            #expect(ids[0] == ids[2] && ids[1] == ids[3])
            #expect(r.pending[0] == r.pending[2])   // 同じ内容なのでサーバーは重複を受け流す
        }
    }

    @Test("confirmed account withdrawal sends consent_revoked for every known case")
    func revoke() throws {
        let (r, _) = freshRecorder()
        withConsent(r, true) {
            r.chatReplyShown(caseId: "chat-3", priorTurns: 0, answers: [:], production: true)
            r.bindReminders(["anicca-dm-3"], permission: r.surveyPermission)
            r.pushReminder(caseId: "anicca-dm-3", deliveredAt: Date(), production: true)
        }
        withdraw(r)
        #expect(r.pending.count == 2)
        let added = try r.pending.map { try decode($0) }
        let events = added.compactMap { ($0["record"] as? [String: Any])?["event"] as? String }
        #expect(events == ["consent_revoked", "consent_revoked"])
        #expect(r.latestCase(within: 3600) == nil)
    }

    private func token(_ subject: String) -> String {
        let payload = Data("{\"sub\":\"\(subject)\"}".utf8).base64EncodedString()
            .replacingOccurrences(of: "=", with: "")
        return "header.\(payload).fixture"
    }

    private func connect(_ r: DecisionRecorder) {
        r.baseURL = { URL(string: "https://fixture.invalid/api") }
        let credential = token("member-A")
        r.credential = { _, _ in credential }
        r.upload = { _ in Issue.record("unexpected upload"); return nil }
    }

    private func ack(_ data: Data) -> (Int, Data) {
        let row = try! JSONSerialization.jsonObject(with: data) as! [String: Any]
        return (200, try! JSONSerialization.data(withJSONObject: ["accepted": true, "record_id": row["record_id"]!]))
    }

    // Start with a real offline parent and receipt. Prepare the boundary in one
    // plist write to avoid 500 full queue rewrites per test on the simulator.
    private func offlineQueue(_ size: Int, at t: Date) throws -> (DecisionRecorder, UserDefaults) {
        let (r, defaults) = freshRecorder()
        r.setConsent(true, at: t - 1)
        r.chatReplyShown(caseId: "older", priorTurns: 0, answers: [:], at: t, production: true)
        let key = try #require(r.surveyPermission?.owner)
        let data = try #require(defaults.data(forKey: key))
        let stored = try PropertyListSerialization.propertyList(from: data, options: [], format: nil)
        var state = try #require(stored as? [String: Any])
        var queue = try #require(state["queue"] as? [[String: Any]])
        for i in queue.count..<size {
            let body = try #require(DecisionRecordBuilder.event("responded", caseId: "older", at: t + Double(i) / 1000))
            let bytes = try #require(DecisionRecordBuilder.encode(body))
            queue.append(["id": UUID().uuidString, "data": bytes, "withdrawal": false])
        }
        state["queue"] = queue
        defaults.set(try PropertyListSerialization.data(fromPropertyList: state, format: .binary, options: 0), forKey: key)
        try #require(r.pending.count == size)
        return (r, defaults)
    }

    @Test("An offline callback never evicts its own decision from a full queue")
    func fullQueueKeepsParents() throws {
        let t = Date()
        let (r, _) = try offlineQueue(500, at: t)
        let before = r.pending
        r.record("completed_step", caseId: "older", at: t+2)
        let preserved = r.pending == before
        #expect(preserved)
        #expect(r.latestCase(within: 60, now: t+3) == "older")
        withdraw(r, at: t+4)
        #expect(r.pending.count == 1)
        let withdrawal = try decode(r.pending[0])
        #expect((withdrawal["record"] as? [String: Any])?["event"] as? String == "consent_revoked")
    }

    @Test("A partial offline batch never shifts credit to an older decision, even after restart")
    func noPartialBatch() throws {
        let t = Date()
        for push in [false, true] {
            let (r, defaults) = try offlineQueue(push ? 498 : 499, at: t)
            let before = r.pending
            if push {
                r.bindReminders(["new"], permission: r.surveyPermission)
                r.pushReminder(caseId: "new", deliveredAt: t+1, outcome: "notification_opened", outcomeAt: t+2, production: true)
            } else {
                r.chatReplyShown(caseId: "new", priorTurns: 1, answers: [:], at: t+1, production: true)
            }
            let restarted = DecisionRecorder()
            restarted.defaults = defaults
            restarted.account = { "member-A" }
            restarted.baseURL = { nil }
            restarted.record("responded", caseId: "new", at: t+3)
            let preserved = restarted.pending == before
            #expect(preserved)
            #expect(restarted.benefitInvitation(caseId: "new", at: t+1) == nil)
            #expect(restarted.latestCase(within: 60, now: t+4) == nil)
            withdraw(restarted, at: t+5)
            #expect(restarted.pending.count == 1)
            restarted.setConsent(true, at: t+6)
            restarted.chatReplyShown(caseId: "next", priorTurns: 0, answers: [:], at: t+7, production: true)
            #expect(restarted.latestCase(within: 60, now: t+8) == nil)
            #expect(restarted.pending.count == 1)
            restarted.account = { "member-B" }
            restarted.setConsent(true, at: t+6)
            restarted.chatReplyShown(caseId: "next", priorTurns: 0, answers: [:], at: t+7, production: true)
            #expect(restarted.latestCase(within: 60, now: t+8) == "next")
        }
    }

    @Test("A delayed goal cannot skip over an earlier omission when a later one is known")
    func delayedGoalAfterMultipleOmissions() throws {
        let t = Date()
        let (r, _) = try offlineQueue(500, at: t)
        r.chatReplyShown(caseId: "first", priorTurns: 1, answers: [:], at: t+10, production: true)
        r.chatReplyShown(caseId: "second", priorTurns: 2, answers: [:], at: t+30, production: true)
        #expect(r.latestCase(within: 60, now: t+20) == nil)
    }

    @Test("A duplicate delivery at capacity does not invalidate an already saved decision")
    func duplicateDeliveryAtCapacity() throws {
        let t = Date()
        let (r, _) = try offlineQueue(498, at: t)
        r.bindReminders(["saved"], permission: r.surveyPermission)
        r.pushReminder(caseId: "saved", deliveredAt: t+1, production: true)
        try #require(r.pending.count == 500)
        #expect(r.latestCase(within: 60, now: t+2) == "saved")
        r.pushReminder(caseId: "saved", deliveredAt: t+1, outcome: "notification_opened",
                       outcomeAt: t+3, production: true)
        #expect(r.pending.count == 500)
        #expect(r.latestCase(within: 60, now: t+4) == "saved")
        r.bindReminders(["same-time"], permission: r.surveyPermission)
        r.pushReminder(caseId: "same-time", deliveredAt: t+1, production: true)
        #expect(r.latestCase(within: 60, now: t+5) == nil)
    }

    @Test("Capacity recovery restores attribution only for a newer accepted batch")
    func capacityRecovery() async throws {
        let t = Date()
        let (r, _) = try offlineQueue(499, at: t)
        r.chatReplyShown(caseId: "dropped", priorTurns: 1, answers: [:], at: t+1, production: true)
        connect(r)
        let receipt = ack(r.pending[0])
        var attempts = 0
        r.upload = { _ in
            attempts += 1
            return attempts == 1 ? receipt : nil
        }
        await r.flush()
        r.baseURL = { nil }
        #expect(r.pending.count == 498)
        #expect(r.latestCase(within: 60, now: t+2) == nil)
        r.chatReplyShown(caseId: "recovered", priorTurns: 2, answers: [:], at: t+3, production: true)
        #expect(r.pending.count == 500)
        #expect(r.latestCase(within: 60, now: t+4) == "recovered")
    }

    @Test("An exact fit preserves the old queue and the complete new push")
    func exactFitBatch() throws {
        let t = Date()
        let (r, _) = try offlineQueue(497, at: t)
        let before = r.pending
        r.bindReminders(["push"], permission: r.surveyPermission)
        r.pushReminder(caseId: "push", deliveredAt: t+1, outcome: "notification_opened", outcomeAt: t+2, production: true)
        let preserved = r.pending.starts(with: before)
        #expect(preserved)
        let events = try r.pending.dropFirst(497).map { data in
            (try decode(data)["record"] as? [String: Any])?["event"] as? String
        }
        #expect(events == [nil, "notification_delivered", "notification_opened"])
        #expect(r.latestCase(within: 60, now: t+3) == "push")
    }

    @Test("Rejected chat and push decisions stop only their own callbacks, including after restart")
    func rejectedParent() async throws {
        for push in [false, true] {
            let (r, d) = freshRecorder()
            let t = Date()
            let id = (push ? "anicca-dm" : "chat-") + UUID().uuidString
            r.account = { "member-B" }
            r.setConsent(true, at: t - 2)
            r.chatReplyShown(caseId: id, priorTurns: 0, answers: [:], at: t, production: true)
            let otherOwner = r.pending
            r.account = { "member-A" }
            r.setConsent(true, at: t - 2)
            if push {
                r.bindReminders([id], permission: r.surveyPermission)
                r.pushReminder(caseId: id, deliveredAt: t, outcome: "notification_opened",
                               outcomeAt: t + 1, production: true)
            } else {
                r.chatReplyShown(caseId: id, priorTurns: 0, answers: [:], at: t, production: true)
            }
            let parent = try #require(r.pending.first)
            let start = r.pending.count
            r.chatReplyShown(caseId: "keep", priorTurns: 1, answers: [:], at: t - 1, production: true)
            let keep = Array(r.pending.dropFirst(start))
            r.record("completed_step", caseId: id, at: t + 3)
            let before = r.pending
            connect(r)
            r.upload = { _ in (503, Data()) }
            await r.flush()
            #expect(r.pending == before)
            var attempted: [Data] = []
            r.upload = { request in
                guard let body = request.httpBody else { return nil }
                attempted.append(body)
                return body == parent ? (422, Data()) : ack(body)
            }
            await r.flush()
            #expect(attempted == [parent] + keep)
            #expect(r.pending.isEmpty)
            let restarted = DecisionRecorder()
            restarted.defaults = d
            restarted.account = { "member-A" }
            restarted.baseURL = { nil }
            // A goal after the rejected decision must not move to the earlier "keep" case.
            #expect(restarted.latestCase(within: 60, now: t + 4) == nil)
            restarted.record("responded", caseId: id, at: t + 4)
            #expect(restarted.pending.isEmpty)
            restarted.record("responded", caseId: "keep", at: t + 5)
            #expect(restarted.pending.count == 1)
            withdraw(restarted)
            let revoked = try restarted.pending.map { try decode($0)["record"] as? [String: Any] }
            #expect(revoked.allSatisfy { $0?["event"] as? String == "consent_revoked" })
            #expect(Set(revoked.compactMap { $0?["case_id"] as? String }) == Set([id, "keep"]))
            restarted.account = { "member-B" }
            #expect(restarted.pending == otherOwner)
        }
    }

    @Test("A 422 on an event cannot suppress the rest of an accepted case")
    func rejectedEventOnly() async throws {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "chat", priorTurns: 0, answers: [:], production: true)
        r.record("responded", caseId: "chat")
        let queued = r.pending
        let shown = queued[1]
        connect(r)
        var attempted: [Data] = []
        r.upload = { request in
            guard let body = request.httpBody else { return nil }
            attempted.append(body)
            return body == shown ? (422, Data()) : ack(body)
        }
        await r.flush()
        #expect(attempted == queued)
        #expect(r.pending.isEmpty)
    }

    @Test("A queued repeat reminder can establish its own accepted parent")
    func repeatedReminderAfterRejection() async throws {
        let (r, _) = freshRecorder()
        let t = Date()
        r.setConsent(true, at: t)
        r.bindReminders(["push"], permission: r.surveyPermission)
        r.pushReminder(caseId: "push", deliveredAt: t, production: true)
        let parent = try #require(r.pending.first)
        r.pushReminder(caseId: "push", deliveredAt: t, outcome: "notification_opened",
                       outcomeAt: t + 2, production: true)
        let retry = Array(r.pending.dropFirst(2))
        connect(r)
        var attempted: [Data] = []
        r.upload = { request in
            guard let body = request.httpBody else { return nil }
            attempted.append(body)
            return attempted.count == 1 ? (422, Data()) : ack(body)
        }
        await r.flush()
        #expect(attempted == [parent] + retry)
        r.baseURL = { nil }
        r.record("completed_step", caseId: "push", at: t + 3)
        #expect(r.pending.count == 1)
    }

    @Test("withdrawal survives 422, transient errors, mismatched ACK and restart")
    func withdrawalRetry() async throws {
        let (r, d) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "case", priorTurns: 1, answers: [:], production: true)
        withdraw(r)
        let queued = try #require(r.pending.first)
        connect(r)
        for code in [422, 503, 200] {
            r.upload = { _ in (code, Data(#"{"accepted":true,"record_id":"other"}"#.utf8)) }
            await r.flush()
            #expect(r.pending == [queued])
        }
        let (again, _) = freshRecorder()
        again.defaults = d
        connect(again)
        let accepted = ack(queued)
        again.upload = { request in
            #expect(request.value(forHTTPHeaderField: "X-Anicca-Record-Scope") == "account-v2")
            return accepted
        }
        await again.flush()
        #expect(again.pending.isEmpty)
        #expect(!again.hasConsent)
    }

    @Test("withdrawal during token retrieval blocks sending a superseded body")
    func revokeBeforePost() async {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "case", priorTurns: 1, answers: [:], production: true)
        connect(r)
        let credential = token("member-A")
        r.credential = { _, _ in
            if r.hasConsent {
                r.baseURL = { nil }
                withdraw(r)
            }
            return credential
        }
        var posted: [Data] = []
        r.upload = { request in
            if let data = request.httpBody { posted.append(data) }
            return nil
        }
        await r.flush()
        #expect(!r.hasConsent)
        #expect(r.pending.count == 1)
        #expect(posted == r.pending)
    }

    @Test("an old response cannot pop a newly queued withdrawal")
    func revokeDuringPost() async throws {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "case", priorTurns: 0, answers: [:], production: true)
        let accepted = ack(try #require(r.pending.first))
        connect(r)
        var requests = 0
        r.upload = { _ in
            requests += 1
            guard requests == 1 else { return nil }
            r.baseURL = { nil }
            withdraw(r)
            return accepted
        }
        await r.flush()
        let data = try #require(r.pending.first)
        #expect((try decode(data)["record"] as? [String: Any])?["event"] as? String == "consent_revoked")
        #expect(r.pending.count == 1)
    }

    @Test("no guest fallback on member 401, ambiguous subject or account change")
    func accountContinuity() async {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "case", priorTurns: 0, answers: [:], production: true)
        let initial = r.pending
        connect(r)
        r.account = { "member-B" }
        #expect(!r.hasConsent && r.pending.isEmpty)
        await r.flush()
        r.account = { nil }
        await r.flush()
        r.account = { "member-A" }
        for invalid in ["invalid", token("guest:fixture"), token("member-B")] {
            r.credential = { _, _ in invalid }
            await r.flush()
        }
        let credential = token("member-A")
        var attempts = 0
        r.credential = { _, refresh in
            #expect(!refresh)
            return credential
        }
        r.upload = { request in
            #expect(request.value(forHTTPHeaderField: "X-Anicca-Record-Scope") == "account-v2")
            attempts += 1
            return (401, Data())
        }
        await r.flush()
        #expect(attempts == 1 && r.pending == initial)
    }

    @Test("legacy unbound data cannot adopt the current identity")
    func unboundQueue() async throws {
        let (r, d) = freshRecorder()
        let event = try #require(DecisionRecordBuilder.event("shown", caseId: "old", at: Date()))
        let revoked = try #require(DecisionRecordBuilder.event("consent_revoked", caseId: "old", at: Date()))
        let retained = try #require(DecisionRecordBuilder.encode(revoked))
        d.set([try #require(DecisionRecordBuilder.encode(event)), retained], forKey: "anicca.decisionrecords.queue.v1")
        d.set(true, forKey: "anicca.research.consent.v1")
        connect(r)
        await r.flush()
        #expect(!r.hasConsent && r.pending.isEmpty)
        #expect(d.object(forKey: "anicca.decisionrecords.queue.v1") == nil)
        #expect(d.array(forKey: "anicca.decisionrecords.unbound-withdrawals") as? [Data] == [retained])
    }

    @Test("switching off local collection never withdraws a member across devices")
    func localResearchSwitch() {
        for hasCase in [false, true] {
            let (r, _) = freshRecorder()
            r.setConsent(false)
            #expect(!r.researchWithdrawn && r.pending.isEmpty)
            r.setConsent(true)
            if hasCase { r.chatReplyShown(caseId: "case", priorTurns: 0, answers: [:], production: true) }
            r.setConsent(false)
            #expect(!r.hasConsent && r.pending.isEmpty && !r.researchWithdrawn)
            #expect(r.latestCase(within: 60) == nil)
            r.setConsent(true)
            #expect(r.hasConsent)
        }
    }

    @Test("The shipping recorder keeps old decisions offline and forwards only confirmed withdrawals")
    func retiredResearch() async throws {
        let (old, db) = freshRecorder()
        old.setConsent(true)
        old.chatReplyShown(caseId: "chat-3", priorTurns: 0, answers: [:], production: true)
        let original = old.pending
        #expect(!original.isEmpty)
        let r = DecisionRecorder(withdrawalsOnly: true)
        r.defaults = db
        r.account = { "member-A" }
        connect(r)
        await r.flush()
        #expect(r.surveyPermission == nil && !r.hasConsent && r.pending == original)
        r.baseURL = { nil }
        r.record("responded", caseId: "chat-3")
        #expect(r.pending == original)
        withdraw(r)
        let body = try #require(r.pending.first)
        #expect(r.researchWithdrawn && r.pending.count == 1)
        let event = try #require(decode(body)["record"] as? [String: Any])
        #expect(event["event"] as? String == "consent_revoked")
        connect(r)
        r.upload = { _ in (401, Data()) }
        await r.flush()
        #expect(r.pending == [body])
        let receipt = ack(body)
        r.upload = { _ in receipt }
        await r.flush()
        #expect(r.pending.isEmpty && r.researchWithdrawn)
    }

    @Test("Only the guest who enrolled on this device can confirm their withdrawal")
    func legacyGuest() throws {
        let (old, db) = freshRecorder()
        old.account = { "guest:A" }
        old.setConsent(true)
        old.chatReplyShown(caseId: "chat-3", priorTurns: 0, answers: [:], production: true)
        let r = DecisionRecorder(withdrawalsOnly: true)
        r.defaults = db
        r.baseURL = { nil }
        r.account = { "guest:A" }
        let owner = try #require(r.guestWithdrawalScope)
        r.account = { "guest:B" }
        r.setConsent(true)
        r.withdrawGuestResearch(for: owner)
        #expect(r.guestWithdrawalScope == nil && r.pending.isEmpty)
        r.account = { "guest:A" }
        #expect(r.pending == old.pending)
        r.withdrawGuestResearch(for: owner)
        #expect(r.researchWithdrawn && r.pending.count == 1 && r.guestWithdrawalScope == nil)
    }

    @Test("a fresh install can withdraw only the confirmed member without opting in")
    func emptyMemberWithdrawal() async throws {
        let (r, _) = freshRecorder()
        let owner = try #require(r.memberWithdrawalScope)
        #expect(!r.hasConsent && r.pending.isEmpty)
        for other in [nil, "guest:device-A", "member-B"] {
            r.account = { other }
            r.withdrawResearch(for: owner)
            #expect(r.pending.isEmpty && !r.researchWithdrawn)
            if other != "member-B" { #expect(r.memberWithdrawalScope == nil) }
        }
        r.account = { "member-A" }
        #expect(r.pending.isEmpty && !r.researchWithdrawn)
        r.withdrawResearch(for: owner)
        let body = try #require(r.pending.first)
        let envelope = try decode(body)
        let row = try #require(envelope["record"] as? [String: Any])
        #expect(Set(row.keys) == ["schema_version", "case_id", "event", "observed_at"])
        #expect(row["schema_version"] as? String == "v2")
        #expect(row["case_id"] as? String == "account-withdrawal")
        #expect(row["event"] as? String == "consent_revoked")
        #expect(r.latestCase(within: 60) == nil)
        r.setConsent(false)
        r.withdrawResearch(for: owner)
        #expect(r.pending == [body] && r.memberWithdrawalScope == nil)
        connect(r)
        let receipt = ack(body)
        r.upload = { request in
            #expect(request.value(forHTTPHeaderField: "X-Anicca-Record-Scope") == "account-v2")
            #expect(request.httpBody == body)
            return receipt
        }
        await r.flush()
        r.withdrawResearch(for: owner)
        r.setConsent(true)
        #expect(r.pending.isEmpty && r.researchWithdrawn && !r.hasConsent)
    }

    @Test("turning off during sign-in pauses locally without withdrawing an unresolved member")
    func pauseDuringSignIn() async {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "case", priorTurns: 0, answers: [:], production: true)
        r.account = { nil }
        r.setConsent(false)
        connect(r)
        await r.flush()
        r.account = { "member-A" }
        #expect(!r.hasConsent && !r.researchWithdrawn && r.pending.isEmpty)
    }

    @Test("a refreshed guest token must match the original device subject")
    func guestRefresh() async throws {
        let (r, _) = freshRecorder()
        r.account = { "guest:device-A" }
        r.setConsent(true)
        r.chatReplyShown(caseId: "case", priorTurns: 0, answers: [:], production: true)
        r.setConsent(false)
        let initial = r.pending
        let receipt = ack(try #require(initial.first))
        let guest = token("guest:device-A")
        let other = token("guest:device-B")
        connect(r)
        var refreshes: [Bool] = []
        var attempts = 0
        r.credential = { _, refresh in refreshes.append(refresh); return refresh ? other : guest }
        r.upload = { request in
            #expect(request.value(forHTTPHeaderField: "X-Anicca-Record-Scope") == nil)
            attempts += 1
            return attempts == 1 ? (401, Data()) : receipt
        }
        await r.flush()
        #expect(refreshes == [false, true])
        #expect(attempts == 1 && r.pending == initial)
        r.credential = { _, _ in guest }
        await r.flush()
        #expect(attempts == 2 && r.pending.isEmpty)
    }

    @Test("pending withdrawal prevents re-enrollment and new uploads")
    func renewedConsent() async throws {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "old", priorTurns: 0, answers: [:], production: true)
        withdraw(r)
        let withdrawal = try #require(r.pending.first)
        r.setConsent(true)
        r.chatReplyShown(caseId: "new", priorTurns: 0, answers: [:], production: true)
        connect(r)
        var requests = 0
        r.upload = { request in
            requests += 1
            #expect(request.httpBody == withdrawal)
            return (422, Data())
        }
        await r.flush()
        #expect(requests == 1 && r.pending == [withdrawal])
        #expect(!r.hasConsent)
    }

    @Test("a withdrawal receipt blocks re-enrollment for this account across restart")
    func receiptDoesNotReopenResearch() async throws {
        let (r, defaults) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "old", priorTurns: 0, answers: [:], production: true)
        withdraw(r)
        let receipt = ack(try #require(r.pending.first))
        connect(r)
        r.upload = { _ in receipt }
        await r.flush()
        #expect(r.pending.isEmpty)
        let restarted = DecisionRecorder()
        restarted.defaults = defaults
        restarted.baseURL = { nil }
        restarted.account = { "member-A" }
        restarted.setConsent(true)
        #expect(!restarted.hasConsent)
        restarted.chatReplyShown(caseId: "new", priorTurns: 0, answers: [:], production: true)
        #expect(restarted.pending.isEmpty)
        restarted.account = { "member-B" }
        restarted.setConsent(true)
        #expect(restarted.hasConsent)
        withdraw(restarted)
        restarted.setConsent(true)
        #expect(!restarted.hasConsent && restarted.researchWithdrawn)
    }

    @Test("upgrade drains only the withdrawal in a mixed legacy queue")
    func upgradeMixedQueue() async throws {
        let (r, defaults) = freshRecorder()
        let t = Date()
        r.setConsent(true, at: t)
        let key = try #require(r.surveyPermission?.owner)
        r.chatReplyShown(caseId: "new", priorTurns: 0, answers: [:], at: t, production: true)
        let data = try #require(defaults.data(forKey: key))
        let stored = try PropertyListSerialization.propertyList(from: data, options: [], format: nil)
        var state = try #require(stored as? [String: Any])
        var queue = try #require(state["queue"] as? [[String: Any]])
        let event = try #require(DecisionRecordBuilder.event("consent_revoked", caseId: "old", at: t-1))
        let withdrawal = try #require(DecisionRecordBuilder.encode(event))
        queue.insert(["id": UUID().uuidString, "data": withdrawal, "withdrawal": true], at: 0)
        state["queue"] = queue
        state.removeValue(forKey: "withdrawn")
        defaults.set(try PropertyListSerialization.data(fromPropertyList: state, format: .binary, options: 0), forKey: key)
        #expect(!r.hasConsent && r.pending == [withdrawal])
        #expect(r.latestCase(within: 60, now: t+1) == nil)
        let receipt = ack(withdrawal)
        connect(r)
        r.upload = { request in
            #expect(request.httpBody == withdrawal)
            return receipt
        }
        await r.flush()
        #expect(r.pending.isEmpty && r.researchWithdrawn)
    }

    @Test("only an explicit withdrawal response stops the current local account")
    func serverWithdrawal() async {
        for withdrawn in [false, true] {
            let (r, _) = freshRecorder()
            r.setConsent(true)
            r.chatReplyShown(caseId: "fresh", priorTurns: 0, answers: [:], production: true)
            connect(r)
            let detail = withdrawn ? "research_consent_withdrawn" : "invalid decision record"
            r.upload = { _ in (422, Data("{\"detail\":\"\(detail)\"}".utf8)) }
            await r.flush()
            #expect(r.pending.isEmpty)
            #expect(r.hasConsent == !withdrawn)
            #expect(r.researchWithdrawn == withdrawn)
            r.setConsent(true)
            #expect(r.hasConsent == !withdrawn)
        }
    }

    @Test("events from a different identity cannot enter a fresh account")
    func foreignCase() {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "case-A", priorTurns: 0, answers: [:], production: true)
        r.account = { "member-B" }
        r.setConsent(true)
        r.record("responded", caseId: "case-A")
        #expect(r.pending.isEmpty)
        r.account = { "member-A" }
        r.record("responded", caseId: "case-A")
        #expect(r.pending.count == 3)
    }

    @Test("changing the signed-in account while awaiting credentials cancels a send")
    func accountSwitchDuringAuth() async {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        r.chatReplyShown(caseId: "case-A", priorTurns: 0, answers: [:], production: true)
        let original = r.pending
        connect(r)
        let oldToken = token("member-A")
        r.credential = { _, _ in
            r.account = { "member-B" }
            return oldToken
        }
        await r.flush()
        #expect(!r.hasConsent && r.pending.isEmpty)
        r.account = { "member-A" }
        #expect(r.pending == original)
    }

    @Test("guest upload awaiting ACK cannot swallow a restarted member withdrawal flush")
    func pendingMemberWithdrawalAfterGuestSwitch() async throws {
        let (old, defaults) = freshRecorder()
        old.setConsent(true)
        old.chatReplyShown(caseId: "member-case", priorTurns: 0, answers: [:], production: true)
        withdraw(old)
        let withdrawal = try #require(old.pending.first)
        #expect(old.pending.count == 1)
        let (r, _) = freshRecorder()
        r.defaults = defaults
        r.account = { "guest:device-A" }
        r.setConsent(true)
        r.chatReplyShown(caseId: "guest-case", priorTurns: 0, answers: [:], production: true)
        let before = r.pending
        let guestDecision = try #require(before.first)
        let guest = token("guest:device-A")
        let member = token("member-A")
        let guestConfirmation = ack(guestDecision)
        let memberConfirmation = ack(withdrawal)
        connect(r)
        r.credential = { _, _ in guest }
        var attempts: [String] = []
        r.upload = { [weak r] req in
            guard let r else { return nil }
            if req.httpBody == guestDecision {
                #expect(req.value(forHTTPHeaderField: "Authorization") == "Bearer " + guest)
                attempts.append("guest")
                guard attempts.count == 1 else { return nil }
                // Chat opens for the member while guest's network request is outstanding.
                r.account = { "member-A" }
                r.credential = { _, _ in member }
                #expect(r.pending == [withdrawal])
                await r.flush()
                return guestConfirmation
            }
            #expect(req.httpBody == withdrawal)
            #expect(req.value(forHTTPHeaderField: "Authorization") == "Bearer " + member)
            attempts.append("withdrawal")
            // A simultaneous second trigger for the same owner must not re-post.
            if attempts.count == 2 { await r.flush() }
            return memberConfirmation
        }
        await r.flush()
        #expect(attempts == ["guest", "withdrawal"])
        #expect(r.pending.isEmpty && !r.hasConsent)
        r.account = { "guest:device-A" }
        #expect(r.pending == before)
    }

    @Test("A delayed signed reply does not extend the assignment window")
    func signedBenefitDeadline() throws {
        let issued: Int64 = 1_800_000_000_123
        let t = Date(timeIntervalSince1970: Double(issued) / 1000)
        let id = "chat-" + UUID().uuidString
        let permission = DecisionRecorder.SurveyPermission(owner: "fixture", revision: UUID())
        var invite = try #require(ReplyBenefit(caseId: id, shownAt: t + 1740,
                                               permission: permission, issuedMS: issued))
        #expect(invite.expiresAt == t + 1800)
        #expect(invite.consume(.worse, at: t + 1739, permission: permission, synthetic: false) == nil)
        #expect(invite.consume(.worse, at: t + 1800.001, permission: permission, synthetic: false) == nil)
        #expect(invite.consume(.worse, at: t + 1800, permission: permission, synthetic: false) != nil)
        #expect(ReplyBenefit(caseId: id, shownAt: t + 1801, permission: permission, issuedMS: issued) == nil)
    }

    @Test("Optional benefit stays with a specific shown reply and is recorded once")
    func immediateBenefit() async throws {
        let (r, _) = freshRecorder()
        let t = Date()
        let id = "chat-" + UUID().uuidString
        #expect(r.benefitInvitation(caseId: id, at: t) == nil)
        r.setConsent(true, at: t)
        #expect(r.benefitInvitation(caseId: id, at: t) == nil)
        r.chatReplyShown(caseId: id, priorTurns: 0, answers: [:], at: t, production: true)
        let invite = try #require(r.benefitInvitation(caseId: id, at: t))
        #expect(!r.recordBenefit(.same, for: invite, production: true, at: t + 1))
        connect(r)
        let accepted = r.pending.map(ack)
        var index = 0
        r.upload = { _ in defer { index += 1 }; return accepted[index] }
        await r.flush()
        r.baseURL = { nil }
        #expect(r.pending.isEmpty)
        r.chatReplyShown(caseId: "chat-" + UUID().uuidString, priorTurns: 1, answers: [:], at: t + 2, production: true)
        #expect(!r.recordBenefit(.worse, for: invite, production: false, at: t + 20))
        #expect(!r.recordBenefit(.worse, for: invite, production: true, at: t - 1))
        #expect(!r.recordBenefit(.worse, for: invite, production: true, at: t + 1801))
        #expect(r.recordBenefit(.worse, for: invite, production: true, at: t + 1800))
        #expect(!r.recordBenefit(.lighter, for: invite, production: true, at: t + 1800))
        #expect(r.pending.count == 3)
        let body = try decode(#require(r.pending.last))
        let row = try #require(body["record"] as? [String: Any])
        #expect(row["case_id"] as? String == id)
        #expect(row["delivery_id"] as? String == id)
        #expect(row["event"] as? String == "benefit_check")
        #expect(row["benefit_score"] as? Double == 0)
        #expect(row["is_synthetic"] as? Bool == false)
        #expect(allKeys(body).isDisjoint(with: Self.forbidden))
        withdraw(r)
        #expect(r.pending.count == 2)
        for data in r.pending {
            let retained = try decode(data)
            #expect((retained["record"] as? [String: Any])?["event"] as? String == "consent_revoked")
        }
    }

    @Test("A benefit invitation cannot cross accounts or a consent reset")
    func staleBenefit() throws {
        let (r, _) = freshRecorder()
        let t = Date()
        let id = "chat-" + UUID().uuidString
        r.setConsent(true, at: t)
        r.chatReplyShown(caseId: id, priorTurns: 0, answers: [:], at: t, production: true)
        let old = try #require(r.benefitInvitation(caseId: id, at: t))
        r.account = { "member-B" }
        r.setConsent(true, at: t)
        r.chatReplyShown(caseId: id, priorTurns: 0, answers: [:], at: t, production: true)
        #expect(!r.recordBenefit(.same, for: old, production: true, at: t + 1))
        r.account = { "member-A" }
        r.setConsent(false)
        r.setConsent(true)
        r.chatReplyShown(caseId: id, priorTurns: 0, answers: [:], at: t, production: true)
        #expect(!r.recordBenefit(.lighter, for: old, production: true, at: t + 1))
        #expect(DecisionRecordBuilder.event("benefit_check", caseId: id, at: t) == nil)
    }

    @Test("No rating without both receipts, including after server-side withdrawal")
    func missingBenefitReceipts() async throws {
        for rejected in [0, 1] {
            let (r, _) = freshRecorder()
            let t = Date()
            let id = "chat-" + UUID().uuidString
            r.setConsent(true, at: t)
            r.chatReplyShown(caseId: id, priorTurns: 0, answers: [:], at: t, production: true)
            let invitation = try #require(r.benefitInvitation(caseId: id, at: t))
            connect(r)
            let receipts = r.pending.map(ack)
            var index = 0
            r.upload = { _ in
                defer { index += 1 }
                return index == rejected ? (422, Data()) : receipts[index]
            }
            await r.flush()
            r.baseURL = { nil }
            #expect(r.pending.isEmpty)
            #expect(!r.recordBenefit(.lighter, for: invitation, production: true, at: t + 1))
        }
    }

    @Test func privateChatByIdentityAndGeneration() throws {
        let (_, d) = freshRecorder()
        let generation = UUID()
        let a = try #require(ChatLocalHistory(subject: "member-A", generation: generation))
        let b = try #require(ChatLocalHistory(subject: "member-B", generation: UUID()))
        let anon = try #require(ChatLocalHistory(subject: "guest:phone", generation: UUID()))
        #expect(ChatLocalHistory(subject: nil, generation: generation) == nil)
        #expect(ChatLocalHistory(subject: "", generation: generation) == nil)
        d.set(Data([99]), forKey: "v13.chat.messages")
        #expect(a.read(d) == nil)
        a.save(Data([1]), current: generation, in: d)
        #expect(b.read(d) == nil)
        #expect(anon.read(d) == nil)
        let returned = try #require(ChatLocalHistory(subject: "member-A", generation: UUID()))
        #expect(returned.read(d) == Data([1]))
        #expect(!a.isCurrent(returned.generation))
        a.save(Data([2]), current: returned.generation, in: d)
        #expect(returned.read(d) == Data([1]))
        b.save(Data([3]), current: b.generation, in: d)
        #expect(!d.dictionaryRepresentation().keys.contains { $0.contains("member-A") })
        returned.erase(d)
        #expect(a.read(d) == nil)
        #expect(d.data(forKey: "v13.chat.messages") == nil)
        #expect(b.read(d) == Data([3]))
    }

    @Test func studyDoesNotAcceptUnverifiedChat() {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        let stamp = Date()
        let id = "chat-" + UUID().uuidString
        let initialCount = r.pending.count
        r.chatReplyShown(caseId: id, priorTurns: 1, answers: [:], at: stamp, production: false)
        #expect(r.pending.count == initialCount)
        #expect(r.benefitInvitation(caseId: id, at: stamp) == nil)
        r.chatReplyShown(caseId: id, priorTurns: 1, answers: [:], at: stamp, production: true)
        #expect(r.benefitInvitation(caseId: id, at: stamp) != nil)
    }
    @Test func sandboxPushIsNotMeasured() {
        let (r, _) = freshRecorder()
        r.setConsent(true)
        let initial = r.pending.count
        r.bindReminders(["reminder"], permission: r.surveyPermission)
        r.pushReminder(caseId: "reminder", deliveredAt: Date(), outcome: "dismissed", production: false)
        #expect(r.pending.count == initial)
        r.pushReminder(caseId: "reminder", deliveredAt: Date(), outcome: "dismissed", production: true)
        #expect(r.pending.count > initial)
    }
}
