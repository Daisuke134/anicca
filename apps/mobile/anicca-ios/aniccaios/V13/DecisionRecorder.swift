import Foundation
import Combine
import CryptoKit
#if canImport(StoreKit)
import StoreKit
#endif

// 介入の「判断」と「その後に起きたこと」を、研究データとして Manager に記録する (anicca#9758 / スペック P2-1)。
// 送り先: 中継の POST /manager/decision-records (Spec 1 v2 スキーマ、サーバー側で ID は仮名化される)。
//
// 守ること (docs/superpowers/specs/2026-12-10-micro-intervention-loop.md §3):
// - 撤回以外は研究データへの任意の同意 (ResearchConsent) がオンのときだけ送る。既定はオフ。チャットの同意とは別。
// - 本文・目標文・名前など個人情報は送らない。送るのは種類・時刻・ランダムID・ハッシュだけ。研究用の返信評価は明示的に送った場合だけ数値を含む。
// - 返信は吹き出しの表示確認時に記録し、署名付き pass は表示なしで記録する。1.0 はサーバーで返信と沈黙を選ぶ確率を示さない。
// - 面: chat (ホームのチャット返信) と push (朝夜の端末内リマインダー)。ぽよタップは V13 に判断点がまだないので対象外。
// - 端末に保存した送信待ちの列から送り、撤回は一致する受領確認があるまで残す。record_id で再送しても重複しない。
//
// 旧経路の /manager/outcomes は "delivered"/"goal_done" を送っていたが、サーバーはこの名前を受け付けず、
// 判断も記録されていないため全件はじかれていた (2026-12-11 確認)。この記録に置き換える。

/// A transport envelope only. The service verifies ownership and the MAC.
struct ChatDecisionReceipt: Equatable, Sendable {
    let caseID: String
    let choice: String
    let backend: String
    let issuedMS: Int64
    let mac: String

    static func parse(_ value: Any?, choice: String, backend: String?) -> Self? {
        guard let fields = value as? [String: Any], fields.count == 6,
              let id = fields["case_id"] as? String, id.hasPrefix("chat-"),
              UUID(uuidString: String(id.dropFirst(5))) != nil,
              ["listen", "encourage", "comic", "pass"].contains(choice),
              fields["choice"] as? String == choice,
              let backend, !backend.isEmpty, backend.utf8.count <= 192,
              fields["backend"] as? String == backend,
              fields["policy"] as? String == "typed-duet-v1",
              let ms = fields["issued_ms"] as? Int64, ms > 1, ms < 100_000_000_000_000,
              let mac = fields["mac"] as? String, mac.utf8.count == 64,
              mac.allSatisfy({ $0.isHexDigit }) else { return nil }
        return Self(caseID: id, choice: choice, backend: backend, issuedMS: ms, mac: mac)
    }

    func attach(to body: [String: Any]) -> [String: Any] {
        var result = body
        guard var record = body["record"] as? [String: Any] else { return body }
        record["decision_point_at"] = Double(issuedMS) / 1000
        if choice == "pass" {
            record.removeValue(forKey: "delivery_id")
            record["treatment_assigned"] = false
            record["chosen_action_id"] = "no_send"
            record["candidate_ids"] = ["no_send"]
            record["candidate_probabilities"] = ["no_send": 1.0]
        }
        result["record"] = record
        result["manager_receipt"] = ["case_id": caseID, "choice": choice, "backend": backend,
                                     "policy": "typed-duet-v1", "issued_ms": issuedMS, "mac": mac] as [String: Any]
        return result
    }
}

/// 研究データ (介入と結果の記録) への任意の同意。チャットを使うための同意とは別で、断ってもアプリは全部使える。
enum ResearchConsent {
    static let version = "research-v1-2026-12-11"
    @MainActor static var agreed: Bool { DecisionRecorder.shared.hasConsent }
    @MainActor static func set(_ on: Bool) {
        // 同意の表示だけではゲスト識別子を作らない。ChatClient と同じ端末 UUID を使う。
        if on, case .signedOut = AppState.shared.authStatus,
           UserDefaults.standard.object(forKey: DecisionRecorder.deviceKey) == nil {
            UserDefaults.standard.set(UUID().uuidString, forKey: DecisionRecorder.deviceKey)
        }
        DecisionRecorder.shared.setConsent(on)
    }
}

/// 送る JSON を作る純粋関数 (テスト対象)。
enum DecisionRecordBuilder {
    static let schemaVersion = "v2"
    static let chatCandidate = "chat_reply"
    static let personaVersion = "v13"
    static let chatPolicyVersion = "v13-chat-companion"
    static let pushCandidate = "local_reminder"
    static let pushPolicyVersion = "v13-daily-words-2"

    static func sha256Hex(_ s: String) -> String {
        SHA256.hash(data: Data(s.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    static func recordId(_ parts: [String]) -> String { sha256Hex(parts.joined(separator: "|")) }

    // 面談の自由記述も answers に入るため、質問ごとに既知の選択肢だけを使う。
    private static let historyChoices: [String: Set<String>] = {
        var ids: [String: Set<String>] = [:]
        for step in OnboardingConfig.diagnosticSteps {
            switch step.kind {
            case let .choice(key, _, _, options):
                ids[key, default: []].formUnion(options.map(\.id))
            case let .scenario(key, options):
                for option in options {
                    ids[key, default: []].insert(option.id)
                    for (trait, value) in option.values { ids[trait, default: []].insert(value) }
                }
            default: break
            }
        }
        for question in InterviewBank.questions where question.kind != .free {
            ids[question.twinKey, default: []].formUnion(question.options.map(\.id))
        }
        return ids
    }()

    static func historyHash(answers: [String: [String]], priorTurns: Int) -> String {
        let parts = answers.keys.sorted().compactMap { key -> String? in
            guard let allowed = historyChoices[key] else { return nil }
            let values = (answers[key] ?? []).filter(allowed.contains).sorted()
            return values.isEmpty ? nil : key + "=" + values.joined(separator: ",")
        }
        return sha256Hex(personaVersion + "|" + parts.joined(separator: ";") + "|turns=\(priorTurns)")
    }

    static func epoch(_ d: Date) -> Double { (d.timeIntervalSince1970 * 1000).rounded() / 1000 }

    /// 通常は送信を記録し、署名付き pass は attach で no_send に切り替える。どちらも記録する確率は 1.0。
    /// OPE (方策の事後評価) には使えない。使えるようにするには、出す/待つをランダムに選び確率を書く必要がある (計画書参照)。
    static func decision(surface: String, caseId: String, at: Date, candidate: String, policyVersion: String,
                         backend: String, priorTurns: Int, historyHash: String,
                         aiConsent: Bool, appVersion: String) -> [String: Any] {
        let record: [String: Any] = [
            "schema_version": schemaVersion,
            "case_id": caseId,
            "delivery_id": caseId,
            "surface": surface,
            "decision_point_at": epoch(at),
            "available": true,
            "consent": ["simulation": aiConsent, "research_data": true,
                        "consent_version": ResearchConsent.version] as [String: Any],
            "personal_history": ["persona_version": personaVersion, "history_hash": historyHash,
                                 "prior_turns_count": max(0, priorTurns)] as [String: Any],
            "treatment_assigned": true,
            "assigned_probability": 1.0,
            "policy_mode": "deterministic",
            "candidate_ids": [candidate],
            "candidate_probabilities": [candidate: 1.0] as [String: Double],
            "chosen_action_id": candidate,
            "intervention_type": "other",
            "policy_version": policyVersion,
            "backend": backend,
            "fallback": false,
            "is_synthetic": false,
            "app_version": appVersion,
        ]
        return ["record_id": recordId(["decision", caseId]), "record": record]
    }

    /// チャット返信を出す判断 (ホーム画面のチャット)。
    static func chatDecision(caseId: String, at: Date, priorTurns: Int, historyHash: String,
                             aiConsent: Bool, appVersion: String) -> [String: Any] {
        decision(surface: "chat", caseId: caseId, at: at, candidate: chatCandidate, policyVersion: chatPolicyVersion,
                 backend: "companion", priorTurns: priorTurns, historyHash: historyHash,
                 aiConsent: aiConsent, appVersion: appVersion)
    }

    /// 端末内の毎日のひとことを出す判断 (ReminderPlanner)。本人が選んだ時刻に毎回出す。
    static func pushDecision(caseId: String, at: Date, historyHash: String,
                             aiConsent: Bool, appVersion: String) -> [String: Any] {
        decision(surface: "push", caseId: caseId, at: at, candidate: pushCandidate, policyVersion: pushPolicyVersion,
                 backend: "device", priorTurns: 0, historyHash: historyHash,
                 aiConsent: aiConsent, appVersion: appVersion)
    }

    /// 判断のあとに起きたこと。event はサーバーの v2 名のうち、このアプリで実際に観測できるものに限る。
    static let allowedEvents: Set<String> = ["shown", "responded", "completed_step", "consent_revoked",
                                             "notification_delivered", "notification_opened", "app_opened", "dismissed"]

    static let accountWithdrawalID = "account-withdrawal"

    static func event(_ name: String, caseId: String, at: Date) -> [String: Any]? {
        guard allowedEvents.contains(name), !caseId.isEmpty else { return nil }
        let t = epoch(at)
        var record: [String: Any] = [
            "schema_version": schemaVersion,
            "case_id": caseId,
            "event": name,
            "observed_at": t,
        ]
        if caseId == accountWithdrawalID {
            guard name == "consent_revoked" else { return nil }
        } else {
            record["delivery_id"] = caseId
        }
        return ["record_id": recordId(["event", caseId, name, String(format: "%.3f", t)]), "record": record]
    }

    static func encode(_ body: [String: Any]) -> Data? {
        guard JSONSerialization.isValidJSONObject(body) else { return nil }
        return try? JSONSerialization.data(withJSONObject: body, options: [.sortedKeys])
    }
}

/// 送信待ちの列 (端末に保存) と送信。失敗しても画面には何も出さない。
@MainActor final class DecisionRecorder: ObservableObject {
    static let shared = DecisionRecorder(withdrawalsOnly: true)
    private let withdrawalsOnly: Bool

    init(withdrawalsOnly: Bool = false) {
        self.withdrawalsOnly = withdrawalsOnly
    }
    fileprivate static let deviceKey = "anicca.device.v1"

    private let maxQueue = 500
    private let maxCases = 200
    // A suspended upload must not consume a newly signed-in user's flush.
    // Keep at most one drain per local identity, without persisting the lock.
    private var flushingScopes: Set<String> = []
    var defaults: UserDefaults = .standard
    var baseURL: () -> URL? = { ManagerConfig.baseURL }

    // Apple 会員はサーバー発行の userId。ゲストは auth/guest と同じ端末 UUID 由来の sub。
    var account: @MainActor () -> String? = {
        switch AppState.shared.authStatus {
        case .signingIn: return nil
        case .signedIn(let member):
            guard !member.userId.isEmpty, !member.userId.hasPrefix("guest:") else { return nil }
            return member.userId
        case .signedOut:
            guard let device = UserDefaults.standard.string(forKey: DecisionRecorder.deviceKey),
                  UUID(uuidString: device) != nil else { return nil }
            return "guest:" + DecisionRecordBuilder.sha256Hex(device).prefix(32)
        }
    }

    var credential: @MainActor (URL, Bool) async -> String? = { base, refresh in
        switch AppState.shared.authStatus {
        case .signingIn: return nil
        case .signedOut:
            return await ChatClient(baseURL: base).token(refresh: refresh)
        case .signedIn:
            // 会員の期限切れは既存の会員用更新処理だけを使う。ゲストへ切り替えない。
            var req = URLRequest(url: base)
            do { try await NetworkSessionManager.shared.setAuthHeaders(for: &req) }
            catch { return nil }
            guard let value = req.value(forHTTPHeaderField: "Authorization"),
                  value.hasPrefix("Bearer ") else { return nil }
            return String(value.dropFirst(7))
        }
    }

    var upload: @MainActor (URLRequest) async -> (Int, Data)? = { request in
        guard let (data, response) = try? await URLSession.shared.data(for: request),
              let http = response as? HTTPURLResponse else { return nil }
        return (http.statusCode, data)
    }

    private struct KnownCase: Codable {
        let id: String
        let at: Double
        var rated: Bool?
        var decisionAcknowledged: Bool?
        var shownAcknowledged: Bool?
        var decisionRejected: Bool?
        var silent: Bool?
    }
    private struct Entry: Codable {
        let id: UUID
        let data: Data
        let withdrawal: Bool
    }
    private struct State: Codable {
        var consent = false
        // The current service cannot renew a withdrawn research enrollment.
        var withdrawn: Bool?
        // Local lower bound, never exported. Older states lack this field.
        var consentSince: Double?
        // Local-only IDs of notifications scheduled for this account and enrollment.
        var reminderIDs: [String]?
        // Local attribution boundary. Never send a goal against an older decision
        // just because the most recent batch did not fit while offline.
        var lastOmittedDecisionAt: Double?
        var cases: [KnownCase] = []
        var queue: [Entry] = []
    }

    // 旧版は送信者を保存していない。本人を推測して同意や撤回を転送しない。
    private func retireLegacyQueue() {
        let key = "anicca.decisionrecords.queue.v1"
        if let old = defaults.array(forKey: key) as? [Data] {
            let isolated = old.filter {
                guard let payload = try? JSONSerialization.jsonObject(with: $0) as? [String: Any],
                      let record = payload["record"] as? [String: Any] else { return false }
                return record["event"] as? String == "consent_revoked"
            }
            if !isolated.isEmpty {
                let quarantine = "anicca.decisionrecords.unbound-withdrawals"
                let prior = defaults.array(forKey: quarantine) as? [Data] ?? []
                defaults.set(prior + isolated.filter { !prior.contains($0) }, forKey: quarantine)
            }
            defaults.removeObject(forKey: key)
        }
        defaults.removeObject(forKey: "anicca.research.consent.v1")
        defaults.removeObject(forKey: "anicca.decisionrecords.cases.v1")
    }

    private var lastIdentifiedScope: (key: String, isMember: Bool)?
    private var scope: String? {
        guard let subject = account(), !subject.isEmpty else { return nil }
        let key = "anicca.decisionrecords.v2." + DecisionRecordBuilder.sha256Hex(subject)
        lastIdentifiedScope = (key, !subject.hasPrefix("guest:"))
        return key
    }

    private func state(_ key: String) -> State? {
        guard let data = defaults.data(forKey: key) else { return State() }
        guard var value = try? PropertyListDecoder().decode(State.self, from: data) else { return nil }
        // Older clients could queue new decisions behind an unacknowledged withdrawal.
        if value.queue.contains(where: { $0.withdrawal }) {
            value = State(withdrawn: true, queue: value.queue.filter { $0.withdrawal })
        }
        return value
    }

    private func save(_ value: State, _ key: String) {
        guard let data = try? PropertyListEncoder().encode(value) else { return }
        defaults.set(data, forKey: key)
    }

    private var current: State? { scope.flatMap { state($0) } }
    var researchWithdrawn: Bool { current?.withdrawn == true }
    var hasConsent: Bool { !withdrawalsOnly && current?.consent == true }
    var pending: [Data] { current?.queue.map(\.data) ?? [] }
    // Keep rejected IDs for withdrawal, never for attribution or ratings.
    private var knownCases: [KnownCase] { current?.cases.filter { $0.decisionRejected != true } ?? [] }

    // A survey invitation is valid only for the same participant and consent epoch.
    // Never persist this capability or send it to analytics.
    struct SurveyPermission: Equatable {
        let owner: String
        let revision: UUID

        func allows(current: SurveyPermission?, synthetic: Bool) -> Bool {
            !synthetic && self == current
        }
    }

    @Published private var consentRevision = UUID()
    var surveyPermission: SurveyPermission? {
        guard !withdrawalsOnly, let key = scope, state(key)?.consent == true else { return nil }
        return SurveyPermission(owner: key, revision: consentRevision)
    }

    var memberWithdrawalScope: String? {
        guard let key = scope, lastIdentifiedScope?.isMember == true,
              let value = state(key), value.withdrawn != true else { return nil }
        return key
    }

    var guestWithdrawalScope: String? {
        guard let key = scope, lastIdentifiedScope?.isMember == false,
              state(key)?.consent == true else { return nil }
        return key
    }

    func withdrawGuestResearch(for owner: String, at: Date = Date()) {
        guard guestWithdrawalScope == owner else { return }
        updateConsent(false, key: owner, withdraw: true, at: at)
    }

    func withdrawResearch(for owner: String, at: Date = Date()) {
        guard memberWithdrawalScope == owner else { return }
        updateConsent(false, key: owner, withdraw: true, at: at)
    }

    func setConsent(_ on: Bool, at: Date = Date()) {
        guard !withdrawalsOnly else { return }
        // A member switch controls this device. Preserve guest case withdrawals.
        let currentKey = scope
        guard let key = currentKey ?? (on ? nil : lastIdentifiedScope?.key) else { return }
        let guest = currentKey != nil && lastIdentifiedScope?.isMember == false
        updateConsent(on, key: key, withdraw: !on && guest, at: at)
    }

    private func updateConsent(_ on: Bool, key: String, withdraw: Bool, at: Date) {
        guard var value = state(key), value.withdrawn != true else { return }
        consentRevision = UUID()
        retireLegacyQueue()
        if on {
            if !value.consent || value.consentSince == nil {
                value.consentSince = at.timeIntervalSince1970
            }
        } else if withdraw {
            var ids = value.cases.map(\.id)
            value = State()
            // Another device may hold this member's cases. Never invent a delivery.
            if ids.isEmpty && lastIdentifiedScope?.isMember == true {
                ids.append(DecisionRecordBuilder.accountWithdrawalID)
            }
            for id in ids {
                if let event = DecisionRecordBuilder.event("consent_revoked", caseId: id, at: at),
                   let data = DecisionRecordBuilder.encode(event) {
                    value.queue.append(Entry(id: UUID(), data: data, withdrawal: true))
                }
            }
            if !value.queue.isEmpty { value.withdrawn = true }
        } else {
            value = State()
        }
        value.consent = on
        // 同意状態と送信待ちを一括で更新する。上限や再同意で撤回を追い出さない。
        save(value, key)
        flushSoon()
    }

    /// Save the decision, delivery, optional immediate reaction and attribution
    /// together. Removing a single old row could strand all its callbacks.
    private func enqueueDecision(_ decision: [String: Any], caseId: String, at: Date,
                                 delivery: String?, reaction: [String: Any]? = nil) {
        guard !withdrawalsOnly, let key = scope, var value = state(key), value.consent else { return }
        var batch = [decision]
        if let delivery {
            guard let receipt = DecisionRecordBuilder.event(delivery, caseId: caseId, at: at) else { return }
            batch.append(receipt)
        }
        if let reaction { batch.append(reaction) }
        let encoded = batch.compactMap(DecisionRecordBuilder.encode)
        guard encoded.count == batch.count, value.queue.count + batch.count <= maxQueue else {
            let timestamp = at.timeIntervalSince1970
            // A repeated delivery callback may lose a reaction, but its decision is already saved.
            if value.cases.contains(where: { $0.id == caseId && $0.at == timestamp }) { return }
            value.lastOmittedDecisionAt = max(value.lastOmittedDecisionAt ?? timestamp, timestamp)
            save(value, key)
            return
        }
        value.queue.append(contentsOf: encoded.map { Entry(id: UUID(), data: $0, withdrawal: false) })
        value.cases.removeAll { $0.id == caseId }
        value.cases.append(KnownCase(id: caseId, at: at.timeIntervalSince1970, silent: delivery == nil))
        if value.cases.count > maxCases { value.cases.removeFirst(value.cases.count - maxCases) }
        save(value, key)
    }

    /// 指定秒数内の直近の判断を返す。目標チェックリストからの呼び出しはまだない。
    func latestCase(within: TimeInterval, now: Date = Date()) -> String? {
        let end = now.timeIntervalSince1970
        // Do not shift credit to an older case when the latest decision failed.
        guard let value = current, let latest = value.cases.filter({ $0.at <= end && end - $0.at <= within })
            .max(by: { $0.at < $1.at }), latest.decisionRejected != true else { return nil }
        // A delayed goal may predate the last omission. We cannot exclude an earlier gap.
        if let omitted = value.lastOmittedDecisionAt, omitted >= latest.at { return nil }
        return latest.id
    }

    static func verifiedProduction() async -> Bool {
        #if canImport(StoreKit) && !DEBUG && !targetEnvironment(simulator)
        guard #available(iOS 16.0, *),
              let result = try? await AppTransaction.shared,
              case .verified(let transaction) = result else { return false }
        return transaction.environment == .production && !Task.isCancelled
        #else
        return false
        #endif
    }

    // MARK: API used by the screens
    /// A pass has a decision and withdrawal handle but no exposure or rating.
    func recordSignedChat(_ proof: ChatDecisionReceipt, priorTurns: Int, answers: [String: [String]],
                          at: Date, production: Bool, permission: SurveyPermission) {
        guard production, hasConsent, permission == surveyPermission, ConsentStore.agreed else { return }
        let hash = DecisionRecordBuilder.historyHash(answers: answers, priorTurns: priorTurns)
        guard DecisionRecordBuilder.epoch(at) >= Double(proof.issuedMS) / 1000 else {
            if let key = scope, var value = state(key) {
                let omitted = at.timeIntervalSince1970
                value.lastOmittedDecisionAt = max(value.lastOmittedDecisionAt ?? omitted, omitted)
                save(value, key)
            }
            return
        }
        let body = DecisionRecordBuilder.chatDecision(caseId: proof.caseID, at: at, priorTurns: priorTurns,
            historyHash: hash, aiConsent: true, appVersion: Self.appVersion)
        enqueueDecision(proof.attach(to: body), caseId: proof.caseID, at: at,
                        delivery: proof.choice == "pass" ? nil : "shown")
        flushSoon()
    }

    /// チャット返信の表示を確認した時に一度だけ呼ぶ。端末側の判断と「表示した」を記録する。
    func chatReplyShown(caseId: String, priorTurns: Int, answers: [String: [String]], at: Date = Date(), production: Bool) {
        guard production, hasConsent else { return }
        let hash = DecisionRecordBuilder.historyHash(answers: answers, priorTurns: priorTurns)
        let decision = DecisionRecordBuilder.chatDecision(caseId: caseId, at: at, priorTurns: priorTurns,
                                                         historyHash: hash, aiConsent: ConsentStore.agreed,
                                                         appVersion: Self.appVersion)
        enqueueDecision(decision, caseId: caseId, at: at, delivery: "shown")
        flushSoon()
    }

    /// Bind only newly generated IDs. Never infer ownership from delivered notifications.
    func bindReminders(_ ids: [String], replacing cancelled: [String] = [], permission: SurveyPermission?) {
        guard let permission, surveyPermission == permission,
              var value = state(permission.owner), value.consent else { return }
        if value.consentSince == nil { value.consentSince = Date().timeIntervalSince1970 }
        let removed = Set(cancelled)
        let retained = (value.reminderIDs ?? []).filter { !removed.contains($0) }
        // Keep recent deliveries across reschedules. An evicted ID cannot be measured.
        value.reminderIDs = Array((retained + ids).suffix(64))
        save(value, permission.owner)
    }

    /// 端末内リマインダー通知 1 件の判断と結果。配信時刻を判断時刻とし、開いた/閉じた/30 分以内にアプリを開いたを記録する。
    /// record_id は配信時刻から決まるので、タップ時と次の起動時の両方から呼んでも重複しない。
    /// 状態ハッシュは保存済みのオンボーディング回答から作るので、どちらの経路から呼んでも同じ内容になる。
    func pushReminder(caseId: String, deliveredAt: Date, outcome: String? = nil, outcomeAt: Date = Date(), production: Bool) {
        // A tap/open callback is not evidence of who scheduled it. Never backfill on upgrade.
        guard production, let value = current, value.consent,
              value.reminderIDs?.contains(caseId) == true,
              let start = value.consentSince, deliveredAt.timeIntervalSince1970 >= start else { return }
        let hash = DecisionRecordBuilder.historyHash(answers: OnboardingState.storedAnswers(defaults), priorTurns: 0)
        let decision = DecisionRecordBuilder.pushDecision(caseId: caseId, at: deliveredAt, historyHash: hash,
                                                         aiConsent: ConsentStore.agreed, appVersion: Self.appVersion)
        let reaction = outcome.flatMap { name in
            outcomeAt >= deliveredAt ? DecisionRecordBuilder.event(name, caseId: caseId, at: outcomeAt) : nil
        }
        enqueueDecision(decision, caseId: caseId, at: deliveredAt, delivery: "notification_delivered", reaction: reaction)
        flushSoon()
    }

    func benefitInvitation(caseId: String, at: Date, issuedMS: Int64? = nil) -> ReplyBenefit? {
        guard knownCases.contains(where: {
            $0.id == caseId && $0.silent != true && $0.at == at.timeIntervalSince1970 && $0.rated != true
        }) else { return nil }
        return ReplyBenefit(caseId: caseId, shownAt: at, permission: surveyPermission, issuedMS: issuedMS)
    }

    func canRate(_ invitation: ReplyBenefit) -> Bool {
        invitation.isCurrent(surveyPermission) && knownCases.contains {
            $0.id == invitation.caseId && $0.at == invitation.shownAt.timeIntervalSince1970
                && $0.decisionAcknowledged == true && $0.shownAcknowledged == true && $0.rated != true
        }
    }

    // Persist the single-use marker and serialized response together. Never
    // displace a withdrawal or its associated decision to make room for a rating.
    @discardableResult
    func recordBenefit(_ rating: ReplyBenefit.Rating, for invitation: ReplyBenefit,
                       production: Bool, at: Date = Date()) -> Bool {
        var invitation = invitation
        guard canRate(invitation), let key = scope, var value = state(key), value.consent,
              value.queue.count < maxQueue,
              let i = value.cases.firstIndex(where: {
                  $0.id == invitation.caseId && $0.at == invitation.shownAt.timeIntervalSince1970
              }), value.cases[i].rated != true,
              let event = invitation.consume(rating, at: at, permission: surveyPermission,
                                             synthetic: !production),
              let data = DecisionRecordBuilder.encode(event) else { return false }
        value.cases[i].rated = true
        value.queue.append(Entry(id: UUID(), data: data, withdrawal: false))
        save(value, key)
        flushSoon()
        return true
    }

    func record(_ event: String, caseId: String, at: Date = Date()) {
        guard !withdrawalsOnly, event != "consent_revoked", let key = scope, var value = state(key),
              value.consent, value.cases.contains(where: {
                  $0.id == caseId && $0.decisionRejected != true && $0.at <= at.timeIntervalSince1970
              }),
              let e = DecisionRecordBuilder.event(event, caseId: caseId, at: at),
              let data = DecisionRecordBuilder.encode(e) else { return }
        guard value.queue.count < maxQueue else { flushSoon(); return }
        value.queue.append(Entry(id: UUID(), data: data, withdrawal: false))
        save(value, key)
        flushSoon()
    }

    static var appVersion: String {
        (Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String) ?? "-"
    }

    // MARK: sending
    func flushSoon() {
        guard baseURL() != nil else { return }
        Task { await flush() }
    }

    // sub は送信先の照合だけに使う。署名・期限の検証は引き続き中継が行う。
    private static func subject(_ token: String) -> String? {
        let parts = token.split(separator: ".", omittingEmptySubsequences: false)
        guard parts.count == 3, parts.allSatisfy({ !$0.isEmpty }) else { return nil }
        var text = parts[1].replacingOccurrences(of: "-", with: "+").replacingOccurrences(of: "_", with: "/")
        text += String(repeating: "=", count: (4 - text.count % 4) % 4)
        guard let bytes = Data(base64Encoded: text),
              let payload = try? JSONSerialization.jsonObject(with: bytes) as? [String: Any] else { return nil }
        return payload["sub"] as? String
    }

    private struct Rejection: Decodable { let detail: String }
    private struct Receipt: Decodable { let accepted: Bool; let record_id: String }
    private struct Envelope: Decodable {
        let record_id: String
        let record: Payload?
        struct Payload: Decodable {
            let case_id: String?
            let event: String?
            let surface: String?
        }
    }

    func flush() async {
        retireLegacyQueue()
        guard let base = baseURL(), let owner = account(), let key = scope,
              flushingScopes.insert(key).inserted else { return }
        defer { flushingScopes.remove(key) }
        var refreshGuest = false
        while account() == owner, let value = state(key), let head = value.queue.first,
              head.withdrawal || (!withdrawalsOnly && value.consent) {
            if withdrawalsOnly {
                guard let record = try? JSONDecoder().decode(Envelope.self, from: head.data).record,
                      record.event == "consent_revoked", record.surface == nil else { return }
            }
            guard let token = await credential(base, refreshGuest), account() == owner,
                  Self.subject(token) == owner else { return }
            // 認証の待機中に撤回されていたら、古い本文を送らない。
            guard state(key)?.queue.first?.id == head.id else { continue }
            var request = URLRequest(url: base.appendingPathComponent("manager/decision-records"))
            request.httpMethod = "POST"
            request.timeoutInterval = 20
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
            if !owner.hasPrefix("guest:") {
                request.setValue("account-v2", forHTTPHeaderField: "X-Anicca-Record-Scope")
            }
            request.httpBody = head.data
            let result = await upload(request)
            guard account() == owner, var latest = state(key) else { return }
            guard latest.queue.first?.id == head.id else { continue }
            guard let (code, data) = result else { return }
            if code == 401 && owner.hasPrefix("guest:") && !refreshGuest {
                refreshGuest = true
                continue
            }
            if code == 200 {
                guard let receipt = try? JSONDecoder().decode(Receipt.self, from: data), receipt.accepted,
                      let sent = try? JSONDecoder().decode(Envelope.self, from: head.data),
                      receipt.record_id == sent.record_id else { return }
                if let record = sent.record, let id = record.case_id,
                   let index = latest.cases.firstIndex(where: { $0.id == id }) {
                    if record.event == nil && record.surface == "chat" {
                        latest.cases[index].decisionAcknowledged = true
                    } else if record.event == "shown" {
                        latest.cases[index].shownAcknowledged = true
                    }
                }
            } else if code == 422, !head.withdrawal,
                      (try? JSONDecoder().decode(Rejection.self, from: data))?.detail == "research_consent_withdrawn" {
                save(State(withdrawn: true), key)
                consentRevision = UUID()
                return
            } else if code != 422 || head.withdrawal {
                return
            }
            if head.withdrawal { objectWillChange.send() }
            latest.queue.removeFirst()
            if code == 422,
               let parent = (try? JSONDecoder().decode(Envelope.self, from: head.data))?.record,
               parent.event == nil, parent.surface == "chat" || parent.surface == "push",
               let id = parent.case_id {
                // A repeat reminder may already have queued another decision.
                // Only discard callbacks up to that decision, never withdrawals.
                var rejected = true
                latest.queue = latest.queue.filter { entry in
                    guard rejected, !entry.withdrawal,
                          let row = (try? JSONDecoder().decode(Envelope.self, from: entry.data))?.record,
                          row.case_id == id else { return true }
                    if row.event == nil { rejected = false; return true }
                    return row.event == "consent_revoked"
                }
                if rejected, let index = latest.cases.firstIndex(where: { $0.id == id }) {
                    latest.cases[index].decisionRejected = true
                }
            }
            save(latest, key)
            refreshGuest = false
        }
    }
}

/// In-memory invitation bound to the specific reply and consent epoch at display.
/// Retain the encoded event for retries. Never persist this permission.
struct ReplyBenefit {
    enum Rating: Double {
        case lighter = 1
        case same = 0.5
        case worse = 0
    }

    let caseId: String
    let shownAt: Date
    let expiresAt: Date
    private var permission: DecisionRecorder.SurveyPermission?

    init?(caseId: String, shownAt: Date, permission: DecisionRecorder.SurveyPermission?,
          issuedMS: Int64? = nil) {
        let start = issuedMS.map { Date(timeIntervalSince1970: Double($0) / 1000) } ?? shownAt
        expiresAt = start + 1800
        guard shownAt <= expiresAt else { return nil }
        guard let permission, !permission.owner.isEmpty,
              DecisionRecordBuilder.epoch(shownAt).isFinite,
              caseId.hasPrefix("chat-"), caseId.utf8.count == 41,
              let id = UUID(uuidString: String(caseId.dropFirst(5))),
              id.uuid.6 >> 4 == 4, id.uuid.8 >> 6 == 2 else { return nil }
        self.caseId = caseId
        self.shownAt = shownAt
        self.permission = permission
    }

    func isCurrent(_ current: DecisionRecorder.SurveyPermission?) -> Bool {
        permission != nil && permission == current
    }

    mutating func consume(_ rating: Rating, at: Date, permission: DecisionRecorder.SurveyPermission?,
                          synthetic: Bool) -> [String: Any]? {
        let observed = DecisionRecordBuilder.epoch(at)
        guard self.permission?.allows(current: permission, synthetic: synthetic) == true,
              at >= shownAt, at <= expiresAt,
              observed.isFinite, observed <= DecisionRecordBuilder.epoch(expiresAt) else { return nil }

        self.permission = nil
        let name = "benefit_check"
        let record: [String: Any] = [
            "schema_version": DecisionRecordBuilder.schemaVersion,
            "case_id": caseId,
            "delivery_id": caseId,
            "event": name,
            "observed_at": observed,
            "benefit_score": rating.rawValue,
            "is_synthetic": false
        ]
        return ["record_id": DecisionRecordBuilder.recordId(["event", caseId, name]), "record": record]
    }
}

/// A generation is valid only for one continuous login. Returning to the
/// same member restores their own saved transcript, never their old callbacks.
struct ChatLocalHistory: Sendable {
    let generation: UUID
    private let key: String

    init?(subject: String?, generation: UUID) {
        guard let subject, !subject.isEmpty else { return nil }
        self.generation = generation
        key = "v13.chat.by-owner." + DecisionRecordBuilder.sha256Hex("chat|" + subject)
    }

    func isCurrent(_ current: UUID) -> Bool { generation == current }

    func read(_ defaults: UserDefaults = .standard) -> Data? {
        defaults.data(forKey: key)
    }

    func save(_ data: Data, current: UUID, in defaults: UserDefaults = .standard) {
        guard isCurrent(current) else { return }
        defaults.set(data, forKey: key)
    }

    @MainActor func canClaimOpening(now: Date, last: Date?, in defaults: UserDefaults = .standard) -> Bool {
        let today = Calendar.current.startOfDay(for: now)
        if let last, last >= today || now.timeIntervalSince(last) < 300 { return false }
        if let claimed = defaults.object(forKey: key + ".opening") as? Date, claimed >= today { return false }
        return true
    }

    /// Recheck and reserve together just before dispatch. Silence and lost responses still count.
    @MainActor func claimOpening(now: Date, last: Date?, in defaults: UserDefaults = .standard) -> Bool {
        guard canClaimOpening(now: now, last: last, in: defaults) else { return false }
        defaults.set(now, forKey: key + ".opening")
        return true
    }

    func erase(_ defaults: UserDefaults = .standard) {
        defaults.removeObject(forKey: key)
        defaults.removeObject(forKey: key + ".opening")
        defaults.removeObject(forKey: "v13.chat.messages")
    }
}
