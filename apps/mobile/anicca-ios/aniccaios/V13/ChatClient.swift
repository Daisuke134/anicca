import Foundation
import CoreFoundation

/// チャット返信の取得口。返信はManagerの /manager/chat だけが作る(アプリ側で文を作らない)。
/// 会員と匿名ゲストの認証を分け、処理開始時の本人に固定する。
struct ChatClient {
    let baseURL: URL
    var session: URLSession = .shared
    /// /manager/chat と /auth/guest 専用のセッション。1リクエスト18秒・総待ち(resource)20秒。
    /// 共有セッションを汚さず、返答の総待ちを確実に20秒で打ち切るためのもの。
    var chatSession: URLSession = ChatClient.defaultChatSession
    /// テスト用: 返答の総待ち時間を上書きする(本番は nil で replyDeadlineSeconds=20 を使う)。
    var deadlineOverride: Double? = nil
    private static let deviceKey = "anicca.device.v1"
    private static let tokenKey = "anicca.guest.token.v1"

    /// /manager/chat + /auth/guest 用の専用セッション。request=18s / resource=20s。
    static let defaultChatSession: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.timeoutIntervalForRequest = 18
        c.timeoutIntervalForResource = 20
        c.waitsForConnectivity = false
        return URLSession(configuration: c)
    }()

    private static var deviceID: String {
        if let v = UserDefaults.standard.string(forKey: deviceKey) { return v }
        let v = UUID().uuidString
        UserDefaults.standard.set(v, forKey: deviceKey)
        return v
    }

    enum Owner: Equatable, Sendable {
        case guest(String)
        case member(String)
    }

    var identity: @MainActor @Sendable () -> Owner? = { ChatClient.currentOwner() }

    @MainActor static func currentOwner() -> Owner? {
        switch AppState.shared.authStatus {
        case .signedOut: return .guest(ChatClient.deviceID)
        case .signingIn: return nil
        case .signedIn(let c):
            guard !c.userId.isEmpty, !c.userId.hasPrefix("guest:") else { return nil }
            return .member(c.userId)
        }
    }

    var memberToken: @MainActor @Sendable (String, URL, Bool) async -> String? = { owner, url, refresh in
        guard case let .signedIn(c) = AppState.shared.authStatus, c.userId == owner else { return nil }
        var request = URLRequest(url: url)
        do { try await NetworkSessionManager.shared.setAuthHeaders(for: &request, forceRefresh: refresh) }
        catch { return nil }
        guard let header = request.value(forHTTPHeaderField: "Authorization"),
              header.hasPrefix("Bearer ") else { return nil }
        return String(header.dropFirst(7))
    }

    func token(refresh: Bool) async -> String? {
        guard let owner = await identity() else { return nil }
        return await credential(for: owner, refresh: refresh)
    }

    @MainActor
    func token(forLiveMember owner: Owner, refresh: Bool = false) async -> String? {
        guard case .member = owner else { return nil }
        return await credential(for: owner, refresh: refresh)
    }

    @MainActor
    private func credential(for owner: Owner, refresh: Bool) async -> String? {
        guard !Task.isCancelled, identity() == owner else { return nil }
        if case let .member(id) = owner {
            guard let value = await memberToken(id, baseURL, refresh), !value.isEmpty,
                  !Task.isCancelled, identity() == owner else { return nil }
            return value
        }
        guard case let .guest(device) = owner else { return nil }
        if !refresh, let t = UserDefaults.standard.string(forKey: Self.tokenKey) { return t }
        var req = URLRequest(url: baseURL.appendingPathComponent("auth/guest"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: ["device_id": device])
        // chatSession: request=18s / resource=20s。コールドスタートや回線不良でも総待ちを超えない。
        guard let (data, resp) = try? await chatSession.data(for: req),
              (resp as? HTTPURLResponse)?.statusCode == 200,
              let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let t = obj["token"] as? String else { return nil }
        guard !Task.isCancelled, identity() == owner, !t.isEmpty else { return nil }
        UserDefaults.standard.set(t, forKey: Self.tokenKey)
        return t
    }

    /// チャットを開いたときに中継を起こしておく(無料枠のコールドスタート対策)。結果は使わない。
    func warmUp(timeout: TimeInterval = 60) async {
        var u = URLComponents(url: baseURL, resolvingAgainstBaseURL: false)
        u?.path = "/health"
        guard let url = u?.url else { return }
        var req = URLRequest(url: url); req.timeoutInterval = timeout
        _ = try? await session.data(for: req)
    }

    /// 1通あたりの総待ち時間の上限(秒)。これを超えたら失敗(timeout)を返し、画面は「考え中」を外して即「もう一度送る」を出す。
    /// 45秒はユーザーには固まったままに見えるため20秒に短縮した (成田さん t5284u "Mascot is not talking back on real app")。
    static let replyDeadlineSeconds: Double = 20

    /// 返答の取得。成功は reply と実測レイテンシ、失敗は理由(timeout / http_<code> / decode / no_token / degraded)と
    /// 実測レイテンシを返す。呼び出し側は失敗で即「もう一度送る」を出し、V13Analytics に記録する。
    func reply(to message: String, context: [String: String], replyToDeliveryId: String? = nil) async -> ChatReplyOutcome {
        let started = ContinuousClock.now
        let attempt = await ChatDeadline.run(seconds: deadlineOverride ?? Self.replyDeadlineSeconds) {
            await self.replyAttempts(to: message, context: context, replyToDeliveryId: replyToDeliveryId)
        }
        let elapsed = started.duration(to: .now).components
        let latencyMs = Int(elapsed.seconds * 1000 + elapsed.attoseconds / 1_000_000_000_000_000)
        guard let attempt else { return .failure(reason: "timeout", latencyMs: latencyMs) }   // 総待ちの期限でキャンセルされた
        switch attempt {
        case .silence(let proof): return .silence(proof)
        case .reply(let r, let proof): return .success(reply: r, latencyMs: latencyMs, receipt: proof)
        case .failure(let reason): return .failure(reason: reason, latencyMs: latencyMs)
        }
    }

    private enum ChatSendResult: Sendable {
        case reply(String, ChatDecisionReceipt?)
        case silence(ChatDecisionReceipt?)
        case http(Int, retryable: Bool?)
        case decode
        case transport
        case timeout
        case degraded
    }

    /// 返り値 nil はキャンセル(期限切れ)のみ。代替案内(degraded)と生成成功は区別する。
    private func replyAttempts(to message: String, context: [String: String], replyToDeliveryId: String?) async -> ChatAttempt? {
        guard let owner = await identity(), var t = await credential(for: owner, refresh: false) else { return .failure("no_token") }
        var refreshedToken = false
        var retriedServer = false
        let started = ContinuousClock.now
        while true {
            if Task.isCancelled { return nil }
            guard await identity() == owner else { return .failure("no_token") }
            let result = await sendChat(t, message: message, context: context, replyToDeliveryId: replyToDeliveryId)
            if Task.isCancelled { return nil }
            guard await identity() == owner else { return .failure("no_token") }
            switch result {
            case .silence(let proof): return .silence(proof)
            case .reply(let r, let proof):
                return .reply(r, proof)
            case .http(let code, let retryable):
                if code == 401 && !refreshedToken {
                    guard let fresh = await credential(for: owner, refresh: true) else { return .failure("no_token") }
                    if case .member = owner, fresh == t { return .failure("no_token") }
                    t = fresh
                    refreshedToken = true
                    continue
                }
                if !retriedServer && Self.canRetryChat(status: code, retryable: retryable,
                                                        elapsed: started.duration(to: .now)) {
                    retriedServer = true
                    try? await Task.sleep(nanoseconds: 600_000_000)
                    continue
                }
                return .failure("http_\(code)")
            case .decode:
                return .failure("decode")                 // 200 だが reply が無い/空
            case .timeout:
                return .failure("timeout") // 応答だけ遅い可能性。自動で同じ POST を重ねない。
            case .degraded:
                return .failure("degraded")
            case .transport:
                // 切断時は、上流が発言を処理済みか判断できない。
                return .failure("transport")
            }
        }
    }

    // 中継が送信前の失敗と明示した場合だけ再送する。空の503も処理済みか不明。
    static func canRetryChat(status: Int, retryable: Bool?, elapsed: Duration) -> Bool {
        guard (500...599).contains(status), elapsed < .seconds(5) else { return false }
        return retryable == true
    }

    // JSONSerialization bridges 0 and 1 to Bool via NSNumber. Only true/false
    // may authorize a repeated POST or attest to a simulated reply.
    private static func jsonBool(_ value: Any?) -> Bool? {
        guard let n = value as? NSNumber, CFGetTypeID(n) == CFBooleanGetTypeID() else { return nil }
        return n.boolValue
    }

    /// /manager/chat を chatSession(request=18s / resource=20s)で1回だけ呼ぶ。
    private func sendChat(_ token: String, message: String, context: [String: String], replyToDeliveryId: String?) async -> ChatSendResult {
        var req = URLRequest(url: baseURL.appendingPathComponent("manager/chat"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        let typedChat = context["intervention_channel"] == "chat"
        var payload: [String: Any] = ["message": message, "context": context]
        if typedChat { payload["supports_explicit_pass"] = true }
        if let rid = replyToDeliveryId { payload["reply_to_delivery_id"] = rid }   // 刺激への返答であることをManagerに伝える(#1385。未知の項目は無視される)
        req.httpBody = try? JSONSerialization.data(withJSONObject: payload)
        let data: Data
        let resp: URLResponse
        do {
            (data, resp) = try await chatSession.data(for: req)
        } catch let error as URLError where error.code == .timedOut {
            return .timeout
        } catch {
            return .transport
        }
        guard let code = (resp as? HTTPURLResponse)?.statusCode else { return .transport }
        if code != 200 {
            if data.isEmpty { return .http(code, retryable: nil) }
            guard let errorBody = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
                return .http(code, retryable: false)
            }
            guard let flag = errorBody["retryable"] else { return .http(code, retryable: nil) }
            return .http(code, retryable: Self.jsonBool(flag) ?? false)
        }
        guard let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return .decode }
        if let flag = obj["degraded"] {
            guard let degraded = Self.jsonBool(flag) else { return .decode }
            if degraded { return .degraded }
        }
        var proof: ChatDecisionReceipt?
        if typedChat {
            guard let simulated = Self.jsonBool(obj["simulated"]), let choice = obj["choice"] as? String else { return .decode }
            if !simulated {
                // A user's explicit request for silence is never a research decision.
                guard obj.count == 4, choice == "pass", obj["backend"] as? String == "request",
                      obj["reply"] as? String == "" else { return .decode }
                return .silence(nil)
            }
            proof = ChatDecisionReceipt.parse(obj["manager_receipt"], choice: choice, backend: obj["backend"] as? String)
            if choice == "pass" {
                guard let reply = obj["reply"] as? String, reply.isEmpty else { return .decode }
                return .silence(proof)
            }
            guard ["comic", "listen", "encourage"].contains(choice) else { return .decode }
        }
        guard let r = obj["reply"] as? String, !r.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            return .decode
        }
        return .reply(r, proof)
    }

    /// ツイン保存の総待ち時間の上限(秒)。コールドスタートや障害時に面談完了画面が固まり続けないよう打ち切る。
    static let twinDeadlineSeconds: Double = 45

    /// 回答からサーバー側にこの人のツイン(Big Fiveプロフィール)を作る。同じ人で何度呼んでも1件のまま(冪等)。
    /// 名前は送らない。200以外は false(呼び出し側は次回また試す)。
    func createTwin(answers: [String: String]) async -> Bool {
        await ChatDeadline.run(seconds: Self.twinDeadlineSeconds) {
            await self.createTwinAttempts(answers: answers)
        } ?? false
    }

    private func createTwinAttempts(answers: [String: String]) async -> Bool {
        guard let owner = await identity() else { return false }
        var rejected: String?
        var renewed = false
        for attempt in 0..<3 {
            if Task.isCancelled { return false }
            guard await identity() == owner else { return false }
            guard let t = await credential(for: owner, refresh: rejected != nil) else {
                if case .member = owner { return false }
                if attempt < 2 {
                    await warmUp(timeout: 5)
                    try? await Task.sleep(nanoseconds: 800_000_000)
                    continue
                }
                return false
            }
            if case .member = owner, t == rejected { return false }
            rejected = nil
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/twin"))
            req.httpMethod = "POST"
            req.timeoutInterval = 20
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            req.httpBody = try? JSONSerialization.data(withJSONObject: ["answers": answers])
            if let (_, resp) = try? await session.data(for: req),
               let code = (resp as? HTTPURLResponse)?.statusCode {
                guard await identity() == owner else { return false }
                if code == 200 { return true }
                if code == 401 && !renewed && attempt < 2 {
                    rejected = t
                    renewed = true
                    continue
                }
                if code >= 500 && attempt < 2 {
                    try? await Task.sleep(nanoseconds: 800_000_000)
                    continue
                }
                return false
            }
            if attempt < 2 {
                await warmUp(timeout: 5)
                try? await Task.sleep(nanoseconds: 800_000_000)
                continue
            }
        }
        return false
    }

    /// Habit inference from conversation is paused until we can verify a
    /// purpose-specific, revocable opt-in on the server. Do not do any I/O here.
    func inferHabits(source: String, text: String, locale: String) async -> [InferredHabit]? {
        return nil
    }

    /// The home message is a decision, never a fabricated user message.
    @MainActor func opening(id: UUID, language: String, timeBand: String, preference: String?,
                 authorized: @MainActor (_ firstAttempt: Bool) -> Bool) async -> String? {
        guard let owner = identity() else { return nil }
        let allowed = ["calm", "confidence", "focus", "self_love", "letting_go"]
        let context = ["source": "daily_home", "language": language, "time_band": timeBand,
                       "desired_state": preference.flatMap { allowed.contains($0) ? $0 : nil } ?? "unknown"]
        var req = URLRequest(url: baseURL.appendingPathComponent("manager/decisions"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: ["delivery_id": id.uuidString, "context": context])
        var rejected: String?
        for attempt in 0..<2 {
            guard let token = await credential(for: owner, refresh: attempt > 0),
                  !token.isEmpty, token != rejected else { return nil }
            req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
            guard !Task.isCancelled, identity() == owner, authorized(attempt == 0) else { return nil }
            guard let (data, response) = try? await chatSession.data(for: req),
                  let status = (response as? HTTPURLResponse)?.statusCode,
                  !Task.isCancelled, identity() == owner else { return nil }
            if status == 401 && attempt == 0 { rejected = token; continue }
            guard status == 200,
                  let result = try? JSONDecoder().decode(ModelWordDecision.self, from: data),
                  result.isValid(for: id.uuidString), result.send,
                  ["teaching", "question"].contains(result.chosen.kind) else { return nil }
            return result.chosen.text.trimmingCharacters(in: .whitespacesAndNewlines)
        }
        return nil
    }

    enum PlanAnswer { case unreachable, answered(ElderPlan?) }

    /// AIの長老が考えた一日。送るのは記号と数だけ（ElderMemory.known）。考えるのに十秒ほどかかるので、長めに待つ。
    @MainActor func elderPlan(_ known: [String: Any], for owner: Owner,
                              permitted: @MainActor () -> Bool) async -> PlanAnswer {
        guard let body = try? JSONSerialization.data(withJSONObject: known) else { return .unreachable }
        var req = URLRequest(url: baseURL.appendingPathComponent("manager/elder-plan"))
        req.httpMethod = "POST"
        req.timeoutInterval = 75
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = body
        for attempt in 0..<2 {
            guard !Task.isCancelled, identity() == owner, permitted(),
                  let token = await credential(for: owner, refresh: attempt > 0), !token.isEmpty,
                  !Task.isCancelled, identity() == owner, permitted() else { return .unreachable }
            req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
            guard let (data, response) = try? await session.data(for: req),
                  !Task.isCancelled, identity() == owner, permitted(),
                  let status = (response as? HTTPURLResponse)?.statusCode else { return .unreachable }
            if status == 401 && attempt == 0 { continue }
            return .answered(status == 200 ? try? JSONDecoder().decode(ElderPlan.self, from: data) : nil)
        }
        return .unreachable
    }

    private static let planVoiceSession: URLSession = {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.urlCache = nil
        return URLSession(configuration: configuration)
    }()

    enum PlanVoiceAnswer { case ready(Data), pending, unavailable }

    /// AIの長老が作った説法の音声（同一の長老の声・Qwen3-TTS m4a）をサーバーから取得する。
    /// 別の声へのフォールバックは一切しない。生成中なら .pending、未提供なら .unavailable。
    @MainActor func elderPlanVoice(planID: String, for owner: Owner, permitted: @MainActor () -> Bool) async -> PlanVoiceAnswer {
        guard UUID(uuidString: planID) != nil else { return .unavailable }
        var req = URLRequest(url: baseURL.appendingPathComponent("manager/elder-plan/\(planID)/voice"))
        req.httpMethod = "GET"
        req.timeoutInterval = 30
        for attempt in 0..<2 {
            guard !Task.isCancelled, identity() == owner, permitted(),
                  let token = await credential(for: owner, refresh: attempt > 0), !token.isEmpty,
                  !Task.isCancelled, identity() == owner, permitted() else { return .unavailable }
            req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
            guard let (data, response) = try? await Self.planVoiceSession.data(for: req),
                  !Task.isCancelled, identity() == owner, permitted(),
                  let status = (response as? HTTPURLResponse)?.statusCode else { return .unavailable }
            if status == 401 && attempt == 0 { continue }
            if status == 200, !data.isEmpty { return .ready(data) }
            if status == 202 { return .pending }
            return .unavailable
        }
        return .unavailable
    }

    /// ロケールを渡して Manager モデルが実行時に生成する UI 文言を取得する (固定翻訳なし)。
    func fetchUICopy(locale: String, intents: [String]) async -> [String: String]? {
        guard let owner = await identity(), !intents.isEmpty else { return nil }
        var rejected: String?
        for attempt in 0..<2 {
            guard let t = await credential(for: owner, refresh: attempt > 0) else { return nil }
            if case .member = owner, t == rejected { return nil }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/ui-copy"))
            req.httpMethod = "POST"
            req.timeoutInterval = 25
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            req.httpBody = try? JSONSerialization.data(withJSONObject: ["locale": locale, "intents": intents])
            guard let (data, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { return nil }
            guard await identity() == owner else { return nil }
            if code == 401 && attempt == 0 { rejected = t; continue }
            guard code == 200,
                  let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let strings = obj["strings"] as? [String: String] else { return nil }
            return strings
        }
        return nil
    }

    /// 保存の読み戻し (保存検証用): サーバーに保存されたツインの profile と stats (記憶件数等) を返す。
    /// 401 は同じ本人として1回だけ再試行する。200以外・通信失敗は nil。
    func fetchTwin() async -> [String: Any]? {
        guard let owner = await identity() else { return nil }
        var rejected: String?
        for attempt in 0..<2 {
            guard let t = await credential(for: owner, refresh: attempt > 0) else { return nil }
            if case .member = owner, t == rejected { return nil }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/twin"))
            req.httpMethod = "GET"
            req.timeoutInterval = 20
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            guard let (data, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { return nil }
            guard await identity() == owner else { return nil }
            if code == 401 && attempt == 0 { rejected = t; continue }
            guard code == 200,
                  let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
            return obj
        }
        return nil
    }
}

/// 四つの実践（気づき・座禅・善行・五戒）の日次記録をサーバーへ送る。
/// 本人指示 2027-01-02: 進捗は端末の中だけに置かず、DBに記録して
/// パーソナライズとManagerの学習に使う。送るのは数だけ（自由文なし）。
/// 失敗しても端末の記録が正本として残り、次の保存で全期間を再送する。
enum ManagerPracticeSync {
    private static var pending: [String: PracticeLog.Day]?
    private static var sending = false

    @MainActor static func queue(_ days: [String: PracticeLog.Day]) {
        pending = days
        guard !sending else { return }
        sending = true
        Task { @MainActor in
            defer { sending = false }
            while let snapshot = pending {
                pending = nil
                await send(snapshot)
            }
        }
    }

    @MainActor private static func send(_ days: [String: PracticeLog.Day]) async {
        guard let owner = ChatClient.currentOwner(), let base = ManagerConfig.baseURL,
              !days.isEmpty, PracticeSync.shared.enabled, PracticeSync.shared.training else { return }
        let sorted = days.sorted { $0.key > $1.key }
        var recent: [String: PracticeLog.Day] = [:]
        for index in 0..<min(400, sorted.count) {
            recent[sorted[index].key] = sorted[index].value
        }
        var serializedDays: [String: [String: Any]] = [:]
        for (key, day) in recent {
            var entry: [String: Any] = [:]
            if let aware = day.aware { entry["aware"] = aware }
            if let deeds = day.deeds { entry["deeds"] = deeds }
            if let minutes = day.minutes { entry["minutes"] = minutes }
            if !day.precepts.isEmpty {
                entry["precepts"] = Dictionary(uniqueKeysWithValues: day.precepts.map { (String($0.key), $0.value) })
            }
            if !entry.isEmpty { serializedDays[key] = entry }
        }
        guard !serializedDays.isEmpty else { return }
        let payload: [String: Any] = ["source": "ios", "days": serializedDays]
        guard let body = try? JSONSerialization.data(withJSONObject: payload) else { return }
        let client = ChatClient(baseURL: base)
        for attempt in 0..<2 {
            guard ChatClient.currentOwner() == owner, PracticeSync.shared.enabled, PracticeSync.shared.training,
                  let token = await client.token(refresh: attempt > 0),
                  !token.isEmpty else { return }
            var req = URLRequest(url: base.appendingPathComponent("manager/practice"))
            req.httpMethod = "POST"
            req.timeoutInterval = 20
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
            req.httpBody = body
            guard let (_, resp) = try? await client.session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { return }
            if code == 401 && attempt == 0 { continue }
            return
        }
    }
}

/// 返答の結果。成功は返信本文と実測レイテンシ(ms)、失敗は理由と実測レイテンシ。
enum ChatReplyOutcome: Sendable, Equatable {
    case silence(ChatDecisionReceipt?)
    case success(reply: String, latencyMs: Int, receipt: ChatDecisionReceipt?)
    case failure(reason: String, latencyMs: Int)
}

/// replyAttempts の中間結果。nil(戻り値)はキャンセル(期限切れ)だけを表す。
enum ChatAttempt: Sendable, Equatable {
    case reply(String, ChatDecisionReceipt?)
    case silence(ChatDecisionReceipt?)
    case failure(String)
}

/// クイック返信チップの送信可否。返答待ち(pending>0)の間は連打で同じ文が何通も飛ぶのを防ぐ。
enum V13ChatSendGate {
    static func quickReplyAllowed(pending: Int) -> Bool { pending == 0 }
}

/// 非同期処理に総時間の上限を付ける。期限までに終わらなければ operation をキャンセルして nil を返す。
/// 返答待ちが無限に続いて「考え中」が出たままになるのを防ぐ(テスト可能なように ChatClient から分離)。
enum ChatDeadline {
    static func run<T: Sendable>(seconds: Double, _ operation: @escaping @Sendable () async -> T?) async -> T? {
        guard seconds > 0, !Task.isCancelled else { return nil }
        // A task group waits for all its children on scope exit, even after cancelAll.
        // One reader takes the first terminal event. Finishing the stream drops late
        // results; cancelling a slow URLSession does not block the UI on its cleanup.
        let stream = AsyncStream<T?>(bufferingPolicy: .bufferingOldest(1)) { continuation in
            let worker = Task {
                guard !Task.isCancelled else { return }
                continuation.yield(await operation())
                continuation.finish()
            }
            let timer = Task {
                do { try await Task.sleep(for: .seconds(seconds)) } catch { return }
                continuation.finish()
            }
            continuation.onTermination = { _ in
                timer.cancel()
                worker.cancel()
            }
        }
        var iterator = stream.makeAsyncIterator()
        let value = await iterator.next()
        return Task.isCancelled ? nil : (value ?? nil)
    }
}

/// A one-shot request. Never infer it from the person's mood or ordinary chat.
enum ComedyFormat: String, CaseIterable {
    case oneLiner = "one_liner"
    case ogiri

    func turn(lang: String) -> ChatTurn {
        let ja = lang == "ja"
        let ko = lang == "ko"
        let text: String
        switch self {
        case .oneLiner:
            text = ja ? "日用品を主役に、やさしい一発ネタをひとつ！" :
                   ko ? "일상 물건을 주인공으로, 따뜻한 한 줄 유머 하나만 들려주세요!" :
                        "Give me one gentle one-liner about an everyday object!"
        case .ogiri:
            text = ja ? "大喜利！「この目覚まし時計、妙にやさしい。なぜ？」一言でどうぞ。" :
                   ko ? "한 줄 개그! ‘이 자명종, 묘하게 다정하다. 왜일까?’ 한마디로 부탁해요." :
                        "One-line comedy challenge! Why is this alarm clock unusually kind?"
        }
        return ChatTurn(text: text, context: ["lang": lang, "comedy_format": rawValue], replyTo: nil)
    }
}

struct ChatTurn: Identifiable, Equatable {
    let id = UUID()
    let text: String
    let context: [String: String]
    let replyTo: String?
    var comedy: ComedyFormat? { context["comedy_format"].flatMap(ComedyFormat.init(rawValue:)) }
}

/// In-memory only. Retrying preserves the original context and does not consume a new turn.
struct ChatOutbox {
    private var waiting: Set<UUID> = []
    private var activeComedy: UUID?
    private(set) var failed: [UUID: ChatTurn] = [:]
    var pending: Int { waiting.count }

    mutating func stopWaiting() {
        waiting.removeAll()
        activeComedy = nil
    }

    mutating func consumeStop(_ text: String) -> Bool {
        guard !waiting.isEmpty else { return false }
        let punctuation = CharacterSet(charactersIn: ".。!！¡")
        switch text.trimmingCharacters(in: .whitespacesAndNewlines.union(punctuation)).lowercased() {
        case "停止", "返事不要", "返信不要", "返信いらない", "返信しないで", "やめて", "ストップ",
             "stop", "please stop", "no reply", "do not reply", "don't reply", "don’t reply",
             "para", "no respondas", "arrête", "ne réponds pas",
             "stopp", "antworte nicht", "pare", "não responda",
             "멈춰", "그만", "정지", "답장 안 해도 돼", "답장하지 마", "답장 필요 없어", "그만해":
            stopWaiting()
            return true
        default:
            return false
        }
    }

    mutating func begin(_ turn: ChatTurn) -> Bool {
        if turn.comedy != nil {
            guard waiting.isEmpty else { return false }
            activeComedy = turn.id
        } else {
            // If the person moves on to a conversation, never interrupt it with a late joke.
            if let activeComedy { waiting.remove(activeComedy) }
            activeComedy = nil
            failed = failed.filter { $0.value.comedy == nil }
        }
        guard waiting.insert(turn.id).inserted else { return false }
        failed.removeValue(forKey: turn.id)
        return true
    }

    /// Check both sides of the network await. Only the original, still active
    /// account may retry an interrupted turn. Superseded jokes stay retired.
    mutating func canContinue(_ turn: ChatTurn, active: Bool) -> Bool {
        guard waiting.contains(turn.id) else { return false }
        guard active, !Task.isCancelled else {
            finish(turn, failed: active)
            return false
        }
        return true
    }

    @discardableResult
    mutating func finish(_ turn: ChatTurn, failed didFail: Bool) -> Bool {
        guard waiting.remove(turn.id) != nil else { return false }
        if activeComedy == turn.id { activeComedy = nil }
        if didFail { failed[turn.id] = turn }
        return true
    }
}
