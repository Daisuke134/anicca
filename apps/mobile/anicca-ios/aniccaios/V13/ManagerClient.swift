import Foundation

// アプリ側の呼び出し口。アプリの応答・介入は Manager の決定で動く(オーナー 00:35)。
// 失敗・遅延・不正な出力のときは何も送らない(no-send)。固定文でごまかさない。
protocol ManagerClient {
    func decide(_ scene: ManagerScene) async -> ManagerDecision?
    func record(_ outcome: ManagerOutcome) async
}

/// 結線確認用のスタブ(モデル担当のスタブと同じ固定候補)。本番の判断ではない。
struct StubManagerClient: ManagerClient {
    func decide(_ scene: ManagerScene) async -> ManagerDecision? {
        let id = "stub-" + UUID().uuidString
        return ManagerDecision(
            deliveryId: id,
            candidates: [
                ManagerCandidate(id: "c1", kind: "text", text: "今日もここにいるよ", imageTag: nil, pPred: nil),
                ManagerCandidate(id: "c0", kind: "none", text: nil, imageTag: nil, pPred: nil)
            ],
            chosenId: "c1", assignedProbability: nil,
            policyVersion: "stub-0", backend: "stub",
            generatedAt: ISO8601DateFormatter().string(from: Date()))
    }
    func record(_ outcome: ManagerOutcome) async {}
}

/// HTTP 版。baseURL は ManagerConfig で設定(未設定なら呼ばない)。サービス認証のトークンはアプリに置かない:
/// アプリは自社の中継(認証つき)だけを呼ぶ。応答 8 秒で打ち切り。
struct HTTPManagerClient: ManagerClient {
    let baseURL: URL
    var session: URLSession = .shared

    func decide(_ scene: ManagerScene) async -> ManagerDecision? {
        var req = URLRequest(url: baseURL.appendingPathComponent("manager/decide"))
        req.httpMethod = "POST"
        req.timeoutInterval = 8
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        guard let body = try? JSONEncoder().encode(scene) else { return nil }
        req.httpBody = body
        guard let (data, resp) = try? await session.data(for: req),
              (resp as? HTTPURLResponse)?.statusCode == 200,
              let d = try? JSONDecoder().decode(ManagerDecision.self, from: data),
              !d.deliveryId.isEmpty, d.candidates.contains(where: { $0.id == d.chosenId })
        else { return nil }   // 契約違反も no-send
        return d
    }

    /// 結果送信は中継の認証が要る(本番は無認証だと401)。チャットと同じ匿名ゲストトークンを使い、
    /// 401のときだけトークンを更新して1回やり直す。送れないことは画面に出さない(no-sendのまま)。
    func record(_ outcome: ManagerOutcome) async {
        var outcome = outcome
        // ツイン学習の同意がオンの時だけフラグを載せる(メニューのトグルと同じキー)
        if UserDefaults.standard.bool(forKey: "anicca.twin.learning.v1") { outcome.twinLearningConsent = true }
        for attempt in 0..<2 {
            guard let t = await ChatClient(baseURL: baseURL).token(refresh: attempt == 1) else { return }
            var req = URLRequest(url: baseURL.appendingPathComponent("manager/outcomes"))
            req.httpMethod = "POST"
            req.timeoutInterval = 8
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue("Bearer " + t, forHTTPHeaderField: "Authorization")
            req.httpBody = try? JSONEncoder().encode(outcome)
            guard let (_, resp) = try? await session.data(for: req),
                  let code = (resp as? HTTPURLResponse)?.statusCode else { return }
            if code == 401 && attempt == 0 { continue }
            return
        }
    }
}

enum ManagerConfig {
    /// 暫定: staging の中継に接続。本番URLが決まったら差し替える。
    /// V13専用の中継URL。既存の proxyBaseURL(auth/apple, realtime)とは分ける。
    /// 未設定(nil)のときはチャットは呼び出さず、画面は「つながらない」と正直に表示する。URL確定後にここへ設定する。
    static var defaultURLString: String? = "https://anicca-relay.onrender.com/api"
    static var baseURL: URL? {
        if let e = ProcessInfo.processInfo.environment["V13_MANAGER_BASE_URL"], let u = URL(string: e) { return u }
        if let s = defaultURLString, let u = URL(string: s) { return u }
        return nil
    }
    static func make() -> ManagerClient? {
        guard let u = baseURL else { return nil }
        return HTTPManagerClient(baseURL: u)
    }
}
