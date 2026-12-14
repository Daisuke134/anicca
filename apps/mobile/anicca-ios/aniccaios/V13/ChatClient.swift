import Foundation
import CoreFoundation

/// チャット返信の取得口。返信はManagerの /manager/chat だけが作る(アプリ側で文を作らない)。
/// 認証は匿名ゲストトークン(/auth/guest、端末ごとのランダムUUIDのみ送る。個人情報なし)。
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

    /// 中継の認証トークン(匿名ゲスト)。送信系(record)からも同じトークンを使う。
    func token(refresh: Bool) async -> String? {
        // 既存アプリのApple認証トークン(member JWT)があれば優先。無ければ匿名ゲスト。
        if !refresh, let m = await AppState.shared.authStatus.accessToken, !m.isEmpty { return m }
        if !refresh, let t = UserDefaults.standard.string(forKey: Self.tokenKey) { return t }
        var req = URLRequest(url: baseURL.appendingPathComponent("auth/guest"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: ["device_id": Self.deviceID])
        // chatSession: request=18s / resource=20s。コールドスタートや回線不良でも総待ちを超えない。
        guard let (data, resp) = try? await chatSession.data(for: req),
              (resp as? HTTPURLResponse)?.statusCode == 200,
              let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let t = obj["token"] as? String else { return nil }
        guard !Task.isCancelled else { return nil }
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
        case .silence: return .silence
        case .reply(let r): return .success(reply: r, latencyMs: latencyMs)
        case .failure(let reason): return .failure(reason: reason, latencyMs: latencyMs)
        }
    }

    private enum ChatSendResult: Sendable {
        case reply(String)
        case silence
        case http(Int, retryable: Bool?)
        case decode
        case transport
        case timeout
        case degraded
    }

    /// 返り値 nil はキャンセル(期限切れ)のみ。代替案内(degraded)と生成成功は区別する。
    private func replyAttempts(to message: String, context: [String: String], replyToDeliveryId: String?) async -> ChatAttempt? {
        guard var t = await token(refresh: false) else { return .failure("no_token") }
        var refreshedToken = false
        var retriedServer = false
        let started = ContinuousClock.now
        while true {
            if Task.isCancelled { return nil }
            let result = await sendChat(t, message: message, context: context, replyToDeliveryId: replyToDeliveryId)
            if Task.isCancelled { return nil }
            switch result {
            case .silence: return .silence
            case .reply(let r):
                return .reply(r)
            case .http(let code, let retryable):
                if code == 401 && !refreshedToken {
                    guard let fresh = await token(refresh: true) else { return .failure("no_token") }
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

    // 旧中継の短い503だけ互換動作を残す。上流で処理済みか不明な場合は手動再送に戻す。
    static func canRetryChat(status: Int, retryable: Bool?, elapsed: Duration) -> Bool {
        guard (500...599).contains(status), elapsed < .seconds(5) else { return false }
        return retryable ?? (status == 503)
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
        var payload: [String: Any] = ["message": message, "context": context]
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
        if context["intervention_channel"] == "chat" {
            guard Self.jsonBool(obj["simulated"]) == true, let choice = obj["choice"] as? String else { return .decode }
            if choice == "pass" { return .silence }
            guard ["comic", "listen", "encourage"].contains(choice) else { return .decode }
        }
        guard let r = obj["reply"] as? String, !r.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            return .decode
        }
        return .reply(r)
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
        var forceGuestRefresh = false
        for attempt in 0..<3 {
            if Task.isCancelled { return false }
            guard let t = await token(refresh: forceGuestRefresh || attempt > 0) else {
                if attempt < 2 {
                    await warmUp(timeout: 5)
                    try? await Task.sleep(nanoseconds: 800_000_000)
                    continue
                }
                return false
            }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/twin"))
            req.httpMethod = "POST"
            req.timeoutInterval = 20
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            req.httpBody = try? JSONSerialization.data(withJSONObject: ["answers": answers])
            if let (_, resp) = try? await session.data(for: req),
               let code = (resp as? HTTPURLResponse)?.statusCode {
                if code == 200 { return true }
                if code == 401 && attempt < 2 {
                    forceGuestRefresh = true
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

    /// 保存の読み戻し (保存検証用): サーバーに保存されたツインの profile と stats (記憶件数等) を返す。
    /// Apple JWT が 401 でもゲストトークンへ切り替えて1回だけ再試行する。200以外・通信失敗は nil。
    func fetchTwin() async -> [String: Any]? {
        for attempt in 0..<2 {
            guard let t = await token(refresh: attempt > 0) else { return nil }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/twin"))
            req.httpMethod = "GET"
            req.timeoutInterval = 20
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            guard let (data, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { return nil }
            if code == 401 && attempt == 0 { continue }
            guard code == 200,
                  let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
            return obj
        }
        return nil
    }
}

/// 返答の結果。成功は返信本文と実測レイテンシ(ms)、失敗は理由と実測レイテンシ。
enum ChatReplyOutcome: Sendable, Equatable {
    case silence
    case success(reply: String, latencyMs: Int)
    case failure(reason: String, latencyMs: Int)
}

/// replyAttempts の中間結果。nil(戻り値)はキャンセル(期限切れ)だけを表す。
enum ChatAttempt: Sendable, Equatable {
    case reply(String)
    case silence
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
        let text: String
        switch self {
        case .oneLiner:
            text = ja ? "日用品を主役に、やさしい一発ネタをひとつ！" :
                        "Give me one gentle one-liner about an everyday object!"
        case .ogiri:
            text = ja ? "大喜利！「この目覚まし時計、妙にやさしい。なぜ？」一言でどうぞ。" :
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

    @discardableResult
    mutating func finish(_ turn: ChatTurn, failed didFail: Bool) -> Bool {
        guard waiting.remove(turn.id) != nil else { return false }
        if activeComedy == turn.id { activeComedy = nil }
        if didFail { failed[turn.id] = turn }
        return true
    }
}
