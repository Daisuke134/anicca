import Foundation

/// 自動更新オフの人への確認。既存の請求前通知には触れない。
struct AnnualChoice {
    enum Stage: String { case seventh, last, expired }
    enum Answer: String { case on, stop }
    typealias Event = (name: String, properties: [String: String])

    private static let current = "ai.anicca.app.ios.yearly.b"
    let stage: Stage
    var offerProductID: String? { stage == .expired ? Self.current : nil }

    private let store: UserDefaults
    private let key: String
    private let day: Date

    /// 呼び出し側が本人の対象権利と有料期間を確認し、本人用の保存先を渡す。
    static func due(_ info: SubscriptionInfo, verifiedPaidPeriod: Bool, progress: PracticeProgress,
                    now: Date, calendar: Calendar, store: UserDefaults) -> AnnualChoice? {
        guard verifiedPaidPeriod, info.willRenew == false,
              let product = info.productIdentifier, let end = info.currentPeriodEnd else { return nil }
        let key = "v13.annualChoice.\(product).\(end.timeIntervalSince1970)"
        let day = calendar.startOfDay(for: now)
        let stage: Stage
        switch product {
        case Self.current:
            guard info.plan == .pro, info.status == "canceled", now < end else { return nil }
            if let declined = store.object(forKey: key) as? Date {
                guard declined < day, let start = calendar.date(byAdding: .day, value: -30, to: end),
                      day >= calendar.startOfDay(for: start) else { return nil }
                stage = .last
            } else {
                guard store.object(forKey: key) == nil, progress.practiceDays == 7,
                      progress.practice.doneToday else { return nil }
                stage = .seventh
            }
        case "ai.anicca.app.ios.annual":
            guard info.plan == .free, info.status == "expired", now >= end,
                  store.object(forKey: key) == nil else { return nil }
            stage = .expired
        default:
            return nil
        }
        return AnnualChoice(stage: stage, store: store, key: key, day: day)
    }

    func shown() -> Event? {
        let state = store.object(forKey: key)
        guard stage == .last ? state is Date : state == nil else { return nil }
        store.set(stage.rawValue, forKey: key)
        return ("renewal_shown", ["flow": "v13", "stage": stage.rawValue])
    }

    /// on は設定を見る意思だけ。更新や購入の成立は扱わない。
    func answer(_ answer: Answer) -> Event? {
        guard stage != .expired, store.string(forKey: key) == stage.rawValue else { return nil }
        if stage == .seventh && answer == .stop {
            store.set(day, forKey: key)
        } else {
            store.set("done", forKey: key)
        }
        return ("renewal_answered", ["flow": "v13", "stage": stage.rawValue, "answer": answer.rawValue])
    }
}
