import Foundation

// Manager との契約(#1385 追記B 2026-12-05 00:50 のモデル担当案に合わせる)。
// 場面 -> 候補生成 -> 反応予測(p_pred) -> 最良選択 -> 配信 -> 結果記録。
// 配信ID(delivery_id)は 決定ログ・APNsペイロード・結果 の全段で同じ値を使う。

struct ManagerCandidate: Codable, Equatable {
    let id: String
    let kind: String?          // text / image / card / question / none
    let text: String?
    let imageTag: String?      // 承認済み画像ライブラリのタグ(生成はしない)
    let pPred: Double?         // 校正済みの反応確率。画面には出さない
    enum CodingKeys: String, CodingKey { case id, kind, text, imageTag = "image_tag", pPred = "p_pred" }
}

struct ManagerDecision: Codable, Equatable {
    let deliveryId: String
    let candidates: [ManagerCandidate]
    let chosenId: String
    let assignedProbability: Double?
    let policyVersion: String
    let backend: String
    let generatedAt: String
    enum CodingKeys: String, CodingKey {
        case deliveryId = "delivery_id", candidates, chosenId = "chosen_id"
        case assignedProbability = "assigned_probability", policyVersion = "policy_version"
        case backend, generatedAt = "generated_at"
    }
    var chosen: ManagerCandidate? { candidates.first { $0.id == chosenId } }
    /// 送らない選択(no-send)。kind == "none" の候補が選ばれたら何も出さない。
    var isNoSend: Bool { chosen == nil || chosen?.kind == "none" }
}

/// 決定の入力。v13 の回答から作る(個人情報は含めない: 名前は送らない)。
struct ManagerScene: Codable, Equatable {
    let channel: String        // "chat" | "push"
    let localTime: String      // ISO8601
    let timeZone: String
    let ageBand: String?
    let sleep: String?
    let morning: String?
    let mood: String?
    let goalText: String?
    enum CodingKeys: String, CodingKey {
        case channel, localTime = "local_time", timeZone = "time_zone"
        case ageBand = "age_band", sleep, morning, mood, goalText = "goal_text"
    }
}

struct ManagerOutcome: Codable, Equatable {
    let deliveryId: String
    let event: String          // delivered | opened | replied | goal_done | mood_next_day
    let value: String?         // 内容そのものは送らない(目標文などは値に入れない)
    let observedAt: String     // サーバーは observed_at を要求する(at は旧名)
    var twinLearningConsent: Bool? = nil   // 同意トグルがオンの時だけ true(#1385/#9674)
    enum CodingKeys: String, CodingKey { case deliveryId = "delivery_id", event, value, observedAt = "observed_at", twinLearningConsent = "twin_learning_consent" }
}
