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
        req.timeoutInterval = 45   // 無料枠の中継は無通信後の初回が約20秒以上かかる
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
    static func warmUp(baseURL: URL) async {
        var u = URLComponents(url: baseURL, resolvingAgainstBaseURL: false)
        u?.path = "/health"
        guard let url = u?.url else { return }
        var req = URLRequest(url: url); req.timeoutInterval = 60
        _ = try? await URLSession.shared.data(for: req)
    }

    /// 失敗・遅延(60秒)・不正な応答は nil(呼び出し側は「つながらない」と正直に表示する)
    func reply(to message: String, context: [String: String], replyToDeliveryId: String? = nil) async -> String? {
        for attempt in 0..<2 {
            guard let t = await token(refresh: attempt == 1) else { return nil }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/chat"))
            req.httpMethod = "POST"
            req.timeoutInterval = 60
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            var payload: [String: Any] = ["message": message, "context": context]
            if let rid = replyToDeliveryId { payload["reply_to_delivery_id"] = rid }   // 刺激への返答であることをManagerに伝える(#1385。未知の項目は無視される)
            req.httpBody = try? JSONSerialization.data(withJSONObject: payload)
            req.timeoutInterval = 30   // 1回30秒。失敗は1回だけ再試行(合計で最大約60秒。「考え中」のまま長く固まらない)
            guard let (data, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else {
                if attempt == 0 { continue }   // 通信失敗・タイムアウトは新しいトークンで1回だけ再試行
                return nil
            }
            if (code == 401 || code >= 500) && attempt == 0 { continue }   // トークン期限切れ/サーバ一時エラー→再試行
            guard code == 200,
                  let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let r = obj["reply"] as? String, !r.trimmingCharacters(in: .whitespaces).isEmpty
            else { return nil }
            return r
        }
        return nil
    }

    /// 回答からサーバー側にこの人のツイン(Big Fiveプロフィール)を作る。同じ人で何度呼んでも1件のまま(冪等)。
    /// 名前は送らない。200以外は false(呼び出し側は次回また試す)。
    func createTwin(answers: [String: String]) async -> Bool {
        for attempt in 0..<2 {
            guard let t = await token(refresh: attempt == 1) else { return false }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/twin"))
            req.httpMethod = "POST"
            req.timeoutInterval = 60
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            req.httpBody = try? JSONSerialization.data(withJSONObject: ["answers": answers])
            guard let (_, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { return false }
            if code == 401 && attempt == 0 { continue }
            return code == 200
        }
        return false
    }

    /// 実験機能「Society view」: 12人のシミュレーション上の人たちが下書きにどう反応するか。未検証。失敗は nil。
    func society(message: String) async -> [SocietyPerson]? {
        for attempt in 0..<2 {
            guard let t = await token(refresh: attempt == 1) else { return nil }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/society"))
            req.httpMethod = "POST"
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            req.timeoutInterval = 45
            req.httpBody = try? JSONSerialization.data(withJSONObject: ["message": String(message.prefix(500)), "context": ["lang": L10n.lang]])
            guard let (data, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { if attempt == 0 { continue }; return nil }
            if (code == 401 || code >= 500) && attempt == 0 { continue }
            guard code == 200,
                  let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let arr = obj["people"] as? [[String: Any]], arr.count == 12 else { return nil }
            let people = arr.compactMap { d -> SocietyPerson? in
                guard let w = d["who"] as? String, let s = d["says"] as? String, !s.isEmpty else { return nil }
                return SocietyPerson(who: w, says: s)
            }
            return people.count == 12 ? people : nil
        }
        return nil
    }
}

struct SocietyPerson: Identifiable { let id = UUID(); let who: String; let says: String }
