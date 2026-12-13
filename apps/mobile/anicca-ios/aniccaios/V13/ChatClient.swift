import Foundation

/// チャット返信の取得口。返信はManagerの /manager/chat だけが作る(アプリ側で文を作らない)。
/// 認証は匿名ゲストトークン(/auth/guest、端末ごとのランダムUUIDのみ送る。個人情報なし)。
struct ChatClient {
    let baseURL: URL
    var session: URLSession = .shared
    private static let deviceKey = "anicca.device.v1"
    private static let tokenKey = "anicca.guest.token.v1"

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
        req.timeoutInterval = 38   // < 45s reply deadline, > server total_budget(30s)   // コールドスタート時も長く固まらないよう20秒で打ち切り再試行
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: ["device_id": Self.deviceID])
        guard let (data, resp) = try? await session.data(for: req),
              (resp as? HTTPURLResponse)?.statusCode == 200,
              let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let t = obj["token"] as? String else { return nil }
        UserDefaults.standard.set(t, forKey: Self.tokenKey)
        return t
    }

    /// チャットを開いたときに中継を起こしておく(無料枠のコールドスタート対策)。結果は使わない。
    static func warmUp(baseURL: URL, timeout: TimeInterval = 60) async {
        var u = URLComponents(url: baseURL, resolvingAgainstBaseURL: false)
        u?.path = "/health"
        guard let url = u?.url else { return }
        var req = URLRequest(url: url); req.timeoutInterval = timeout
        _ = try? await URLSession.shared.data(for: req)
    }

    /// 1通あたりの総待ち時間の上限(秒)。これを超えたら nil を返し、画面は「考え中」を外して再試行ボタンを出す。
    /// (以前は 3回 x (20秒 + 起こし60秒) まで続き、通信が不安定だと「Anicca is thinking ...」が数分出たままだった)
    static let replyDeadlineSeconds: Double = 45

    /// 失敗・遅延・不正な応答は nil(呼び出し側は再試行ボタン付きで正直に表示する)
    /// Apple JWT が中継と不一致(401)でもゲストトークンへ即切替し、最大3回で復帰する。ただし全体で replyDeadlineSeconds 秒まで。
    func reply(to message: String, context: [String: String], replyToDeliveryId: String? = nil) async -> String? {
        await ChatDeadline.run(seconds: Self.replyDeadlineSeconds) {
            await self.replyAttempts(to: message, context: context, replyToDeliveryId: replyToDeliveryId)
        }
    }

    private func replyAttempts(to message: String, context: [String: String], replyToDeliveryId: String?) async -> String? {
        var forceGuestRefresh = false
        for attempt in 0..<3 {
            if Task.isCancelled { return nil }   // 期限切れ: 以降の再試行・起こしをしない
            guard let t = await token(refresh: forceGuestRefresh || attempt > 0) else {
                if attempt < 2 {
                    await ChatClient.warmUp(baseURL: baseURL, timeout: 5)
                    try? await Task.sleep(nanoseconds: 500_000_000)
                    continue
                }
                return nil
            }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/chat"))
            req.httpMethod = "POST"
            req.timeoutInterval = 20
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            var payload: [String: Any] = ["message": message, "context": context]
            if let rid = replyToDeliveryId { payload["reply_to_delivery_id"] = rid }   // 刺激への返答であることをManagerに伝える(#1385。未知の項目は無視される)
            req.httpBody = try? JSONSerialization.data(withJSONObject: payload)
            guard let (data, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else {
                if attempt < 2 {
                    await ChatClient.warmUp(baseURL: baseURL, timeout: 5)
                    try? await Task.sleep(nanoseconds: 500_000_000)
                    continue
                }
                return nil
            }
            if code == 401 && attempt < 2 {
                forceGuestRefresh = true
                continue
            }
            if code >= 500 && attempt < 2 {
                try? await Task.sleep(nanoseconds: 600_000_000)
                continue
            }
            guard code == 200,
                  let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let r = obj["reply"] as? String, !r.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            else {
                if attempt < 2 { continue }
                return nil
            }
            return r
        }
        return nil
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
                    await ChatClient.warmUp(baseURL: baseURL, timeout: 5)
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
                await ChatClient.warmUp(baseURL: baseURL, timeout: 5)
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

/// 非同期処理に総時間の上限を付ける。期限までに終わらなければ operation をキャンセルして nil を返す。
/// 返答待ちが無限に続いて「考え中」が出たままになるのを防ぐ(テスト可能なように ChatClient から分離)。
enum ChatDeadline {
    static func run<T: Sendable>(seconds: Double, _ operation: @escaping @Sendable () async -> T?) async -> T? {
        await withTaskGroup(of: T?.self) { group in
            group.addTask { await operation() }
            group.addTask {
                try? await Task.sleep(nanoseconds: UInt64(max(0, seconds) * 1_000_000_000))
                return nil
            }
            let first = await group.next() ?? nil
            group.cancelAll()
            return first
        }
    }
}
