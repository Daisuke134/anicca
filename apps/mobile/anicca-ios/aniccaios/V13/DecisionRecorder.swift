import Foundation
import CryptoKit

// 介入の「判断」と「その後に起きたこと」を、研究データとして Manager に記録する (anicca#9758 / スペック P2-1)。
// 送り先: 中継の POST /manager/decision-records (Spec 1 v2 スキーマ、サーバー側で ID は仮名化される)。
//
// 守ること (docs/superpowers/specs/2026-12-10-micro-intervention-loop.md §3):
// - 研究データへの任意の同意 (ResearchConsent) がオンのときだけ送る。既定はオフ。チャットの同意とは別。
// - 本文・目標文・名前など個人情報は送らない。送るのは種類・時刻・ランダムID・ハッシュだけ。
// - 判断は表示より前に記録する。確率は実際の割り当て確率をそのまま書く (チャット返信・リマインダー通知は毎回出すので 1.0 / deterministic)。
// - 面: chat (ホームのチャット返信) と push (朝夜の端末内リマインダー)。ぽよタップは V13 に判断点がまだないので対象外。
// - 端末に保存した送信待ちの列から送り、成功または不正 (422) で列から外す。record_id で再送しても重複しない。
//
// 旧経路の /manager/outcomes は "delivered"/"goal_done" を送っていたが、サーバーはこの名前を受け付けず、
// 判断も記録されていないため全件はじかれていた (2026-12-11 確認)。この記録に置き換える。

/// 研究データ (介入と結果の記録) への任意の同意。チャットを使うための同意とは別で、断ってもアプリは全部使える。
enum ResearchConsent {
    static let key = "anicca.research.consent.v1"
    static let version = "research-v1-2026-12-11"
    static var agreed: Bool { UserDefaults.standard.bool(forKey: key) }

    /// オン→オフにしたときは、それまでの記録すべてに consent_revoked を送り、以後は何も送らない。
    @MainActor static func set(_ on: Bool) {
        let was = agreed
        UserDefaults.standard.set(on, forKey: key)
        if was && !on { DecisionRecorder.shared.consentRevoked() }
    }
}

/// 送る JSON を作る純粋関数 (テスト対象)。
enum DecisionRecordBuilder {
    static let schemaVersion = "v2"
    static let chatCandidate = "chat_reply"
    static let personaVersion = "v13"
    static let chatPolicyVersion = "v13-chat-companion"
    static let pushCandidate = "local_reminder"
    static let pushPolicyVersion = "v13-local-reminder-0800-2000"

    static func sha256Hex(_ s: String) -> String {
        SHA256.hash(data: Data(s.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    static func recordId(_ parts: [String]) -> String { sha256Hex(parts.joined(separator: "|")) }

    /// 判断直前の状態のハッシュ。選択肢の ID だけを並べ替えて使い、自由入力 (目標文など) は入れない。
    static func historyHash(answers: [String: [String]], priorTurns: Int) -> String {
        let parts = answers.keys.sorted().map { k in k + "=" + (answers[k] ?? []).sorted().joined(separator: ",") }
        return sha256Hex(personaVersion + "|" + parts.joined(separator: ";") + "|turns=\(priorTurns)")
    }

    static func epoch(_ d: Date) -> Double { (d.timeIntervalSince1970 * 1000).rounded() / 1000 }

    /// 介入を出す判断 1 件。今の V13 はどの面も「毎回出す」ので no-send の枝はなく、確率は 1.0 (deterministic)。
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

    /// 朝 8 時・夜 8 時の端末内リマインダー通知を出す判断 (ReminderPlanner)。決まった時刻に毎回出す。
    static func pushDecision(caseId: String, at: Date, historyHash: String,
                             aiConsent: Bool, appVersion: String) -> [String: Any] {
        decision(surface: "push", caseId: caseId, at: at, candidate: pushCandidate, policyVersion: pushPolicyVersion,
                 backend: "device", priorTurns: 0, historyHash: historyHash,
                 aiConsent: aiConsent, appVersion: appVersion)
    }

    /// 判断のあとに起きたこと。event はサーバーの v2 名のうち、このアプリで実際に観測できるものに限る。
    static let allowedEvents: Set<String> = ["shown", "responded", "completed_step", "consent_revoked",
                                             "notification_delivered", "notification_opened", "app_opened", "dismissed"]

    static func event(_ name: String, caseId: String, at: Date) -> [String: Any]? {
        guard allowedEvents.contains(name), !caseId.isEmpty else { return nil }
        let t = epoch(at)
        let record: [String: Any] = [
            "schema_version": schemaVersion,
            "case_id": caseId,
            "delivery_id": caseId,
            "event": name,
            "observed_at": t,
        ]
        return ["record_id": recordId(["event", caseId, name, String(format: "%.3f", t)]), "record": record]
    }

    static func encode(_ body: [String: Any]) -> Data? {
        guard JSONSerialization.isValidJSONObject(body) else { return nil }
        return try? JSONSerialization.data(withJSONObject: body, options: [.sortedKeys])
    }
}

/// 送信待ちの列 (端末に保存) と送信。失敗しても画面には何も出さない。
@MainActor final class DecisionRecorder {
    static let shared = DecisionRecorder()

    private let queueKey = "anicca.decisionrecords.queue.v1"
    private let casesKey = "anicca.decisionrecords.cases.v1"
    private let maxQueue = 500
    private let maxCases = 200
    private var flushing = false
    var defaults: UserDefaults = .standard
    var baseURL: () -> URL? = { ManagerConfig.baseURL }

    private struct KnownCase: Codable { let id: String; let at: Double }

    // MARK: queue
    var pending: [Data] { (defaults.array(forKey: queueKey) as? [Data]) ?? [] }

    private func enqueue(_ body: [String: Any], bypassConsent: Bool = false) {
        guard bypassConsent || ResearchConsent.agreed, let data = DecisionRecordBuilder.encode(body) else { return }
        var q = pending
        q.append(data)
        if q.count > maxQueue { q.removeFirst(q.count - maxQueue) }
        defaults.set(q, forKey: queueKey)
    }

    private var knownCases: [KnownCase] {
        guard let d = defaults.data(forKey: casesKey) else { return [] }
        return (try? JSONDecoder().decode([KnownCase].self, from: d)) ?? []
    }

    private func remember(_ caseId: String, at: Date) {
        var c = knownCases.filter { $0.id != caseId }
        c.append(KnownCase(id: caseId, at: at.timeIntervalSince1970))
        if c.count > maxCases { c.removeFirst(c.count - maxCases) }
        defaults.set(try? JSONEncoder().encode(c), forKey: casesKey)
    }

    /// 直近の (within 秒以内の) 介入の判断 (チャット・通知のどちらでも)。目標達成を、最後に出した介入の
    /// 近い結果 (proximal outcome) として記録するのに使う。
    func latestCase(within: TimeInterval, now: Date = Date()) -> String? {
        knownCases.max(by: { $0.at < $1.at }).flatMap { now.timeIntervalSince1970 - $0.at <= within ? $0.id : nil }
    }

    // MARK: API used by the screens
    /// チャット返信を表示する直前に呼ぶ。判断と「表示した」を記録する。
    func chatReplyShown(caseId: String, priorTurns: Int, answers: [String: [String]], at: Date = Date()) {
        guard ResearchConsent.agreed else { return }
        let hash = DecisionRecordBuilder.historyHash(answers: answers, priorTurns: priorTurns)
        enqueue(DecisionRecordBuilder.chatDecision(caseId: caseId, at: at, priorTurns: priorTurns, historyHash: hash,
                                                   aiConsent: ConsentStore.agreed, appVersion: Self.appVersion))
        if let e = DecisionRecordBuilder.event("shown", caseId: caseId, at: at) { enqueue(e) }
        remember(caseId, at: at)
        flushSoon()
    }

    /// 端末内リマインダー通知 1 件の判断と結果。配信時刻を判断時刻とし、開いた/閉じた/30 分以内にアプリを開いたを記録する。
    /// record_id は配信時刻から決まるので、タップ時と次の起動時の両方から呼んでも重複しない。
    /// 状態ハッシュは保存済みのオンボーディング回答から作るので、どちらの経路から呼んでも同じ内容になる。
    func pushReminder(caseId: String, deliveredAt: Date, outcome: String? = nil, outcomeAt: Date = Date()) {
        guard ResearchConsent.agreed else { return }
        let hash = DecisionRecordBuilder.historyHash(answers: OnboardingState.storedAnswers(defaults), priorTurns: 0)
        enqueue(DecisionRecordBuilder.pushDecision(caseId: caseId, at: deliveredAt, historyHash: hash,
                                                   aiConsent: ConsentStore.agreed, appVersion: Self.appVersion))
        if let e = DecisionRecordBuilder.event("notification_delivered", caseId: caseId, at: deliveredAt) { enqueue(e) }
        if let outcome, let e = DecisionRecordBuilder.event(outcome, caseId: caseId, at: outcomeAt) { enqueue(e) }
        remember(caseId, at: deliveredAt)
        flushSoon()
    }

    func record(_ event: String, caseId: String, at: Date = Date()) {
        guard ResearchConsent.agreed, let e = DecisionRecordBuilder.event(event, caseId: caseId, at: at) else { return }
        enqueue(e)
        flushSoon()
    }

    /// 同意を取り消したとき: 記録済みの判断すべてに consent_revoked を送り、端末の記録を消す。
    func consentRevoked(at: Date = Date()) {
        for c in knownCases {
            if let e = DecisionRecordBuilder.event("consent_revoked", caseId: c.id, at: at) { enqueue(e, bypassConsent: true) }
        }
        defaults.removeObject(forKey: casesKey)
        flushSoon()
    }

    static var appVersion: String {
        (Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String) ?? "-"
    }

    // MARK: sending
    func flushSoon() { Task { await flush() } }

    /// 先頭から順に送る。200 と 422 (不正なので再送しても通らない) は列から外す。通信失敗や 5xx は残して次回。
    func flush() async {
        guard !flushing, let base = baseURL(), !pending.isEmpty else { return }
        flushing = true
        defer { flushing = false }
        while let head = pending.first {
            let code = await post(head, base: base)
            guard let code, code == 200 || code == 422 else { return }
            var q = pending
            if !q.isEmpty { q.removeFirst() }
            defaults.set(q, forKey: queueKey)
        }
    }

    private func post(_ body: Data, base: URL) async -> Int? {
        for attempt in 0..<2 {
            guard let t = await ChatClient(baseURL: base).token(refresh: attempt == 1) else { return nil }
            var req = URLRequest(url: base.appendingPathComponent("manager/decision-records"))
            req.httpMethod = "POST"
            req.timeoutInterval = 20
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            req.httpBody = body
            guard let (_, resp) = try? await URLSession.shared.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { return nil }
            if code == 401 && attempt == 0 { continue }
            return code
        }
        return nil
    }
}
