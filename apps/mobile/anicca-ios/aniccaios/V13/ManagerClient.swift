import Foundation

// アプリ側の呼び出し口。アプリの応答・介入は Manager の決定で動く(オーナー 00:35)。
// 失敗・遅延・不正な出力のときは何も送らない(no-send)。固定文でごまかさない。
protocol ManagerClient {
    func decide(_ scene: ManagerScene) async -> ManagerDecision?
}
// 介入の結果の記録は DecisionRecorder (POST /manager/decision-records、研究データへの同意制) に一本化した (anicca#9758)。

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
}

enum ManagerConfig {
    /// The release app authenticates against production. Never forward that identity to a QA relay.
    static let defaultURLString = "https://anicca-production.up.railway.app/api"
    static var baseURL: URL? {
        if let override = ProcessInfo.processInfo.environment["V13_MANAGER_BASE_URL"],
           override != defaultURLString { return nil }
        return URL(string: defaultURLString)
    }
    static func make() -> ManagerClient? {
        guard let u = baseURL else { return nil }
        return HTTPManagerClient(baseURL: u)
    }
}
