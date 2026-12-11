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

    private func freshRecorder() -> (DecisionRecorder, UserDefaults) {
        let suite = "DecisionRecorderTests." + UUID().uuidString
        let d = UserDefaults(suiteName: suite)!
        let r = DecisionRecorder()
        r.defaults = d
        r.baseURL = { nil }   // ネットワークには出さない
        return (r, d)
    }

    private func withConsent(_ on: Bool, _ body: () throws -> Void) rethrows {
        let prev = UserDefaults.standard.object(forKey: ResearchConsent.key)
        UserDefaults.standard.set(on, forKey: ResearchConsent.key)
        defer { UserDefaults.standard.set(prev, forKey: ResearchConsent.key) }
        try body()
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
        let a = DecisionRecordBuilder.historyHash(answers: ["sleep": ["57"], "b5_1": ["3", "1"]], priorTurns: 2)
        let b = DecisionRecordBuilder.historyHash(answers: ["b5_1": ["1", "3"], "sleep": ["57"]], priorTurns: 2)
        #expect(a == b)
        #expect(a.count == 64)
        #expect(a != DecisionRecordBuilder.historyHash(answers: ["sleep": ["57"], "b5_1": ["3", "1"]], priorTurns: 3))
    }

    @Test("nothing is queued without research consent")
    func noConsentNoRecords() {
        let (r, _) = freshRecorder()
        withConsent(false) {
            r.chatReplyShown(caseId: "chat-1", priorTurns: 0, answers: [:])
            r.record("responded", caseId: "chat-1")
            r.pushReminder(caseId: "anicca-dm-1", deliveredAt: Date(), outcome: "notification_opened")
        }
        #expect(r.pending.isEmpty)
        #expect(r.latestCase(within: 3600) == nil)
    }

    @Test("a shown chat reply queues the decision before the shown event")
    func chatReplyQueued() throws {
        let (r, _) = freshRecorder()
        try withConsent(true) {
            r.chatReplyShown(caseId: "chat-2", priorTurns: 1, answers: ["sleep": ["57"]])
            #expect(r.pending.count == 2)
            let first = try decode(r.pending[0])
            let second = try decode(r.pending[1])
            #expect((first["record"] as? [String: Any])?["surface"] as? String == "chat")
            #expect((second["record"] as? [String: Any])?["event"] as? String == "shown")
            #expect(r.latestCase(within: 3600) == "chat-2")
        }
    }

    @Test("a reminder recorded twice gives the same record ids")
    func pushIdempotent() throws {
        let (r, _) = freshRecorder()
        let at = Date(timeIntervalSince1970: 1_765_300_000)
        try withConsent(true) {
            r.pushReminder(caseId: "anicca-de-1", deliveredAt: at)
            r.pushReminder(caseId: "anicca-de-1", deliveredAt: at)
            #expect(r.pending.count == 4)
            let ids = try r.pending.map { try decode($0)["record_id"] as? String }
            #expect(ids[0] == ids[2] && ids[1] == ids[3])
            #expect(r.pending[0] == r.pending[2])   // 同じ内容なのでサーバーは重複を受け流す
        }
    }

    @Test("turning consent off sends consent_revoked for every known case")
    func revoke() throws {
        let (r, _) = freshRecorder()
        try withConsent(true) {
            r.chatReplyShown(caseId: "chat-3", priorTurns: 0, answers: [:])
            r.pushReminder(caseId: "anicca-dm-3", deliveredAt: Date())
        }
        let before = r.pending.count
        try withConsent(false) {
            r.consentRevoked()
            let added = try r.pending.dropFirst(before).map { try decode($0) }
            let events = added.compactMap { ($0["record"] as? [String: Any])?["event"] as? String }
            #expect(events == ["consent_revoked", "consent_revoked"])
            #expect(r.latestCase(within: 3600) == nil)
        }
    }
}
