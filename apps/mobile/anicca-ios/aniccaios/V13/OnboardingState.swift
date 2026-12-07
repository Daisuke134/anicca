import Foundation
import UserNotifications

@Observable
final class OnboardingState {
    // オンボーディングは一度きり。進行と回答を UserDefaults に保存し、再起動で最初に戻らないようにする
    private static let storeKey = "anicca.onboarding.v1"

    var step = 0 { didSet { save() } }
    var points = 0 { didSet { save() } }
    var answers: [String: [String]] = [:] { didSet { save() } }   // choice(multi対応)
    var texts: [String: String] = [:] { didSet { save() } }       // input

    private struct Snapshot: Codable {
        var step: Int
        var points: Int
        var answers: [String: [String]]
        var texts: [String: String]
    }

    init() {
        if let data = UserDefaults.standard.data(forKey: Self.storeKey),
           let s = try? JSONDecoder().decode(Snapshot.self, from: data) {
            step = max(0, s.step)
            points = s.points
            answers = s.answers
            texts = s.texts
        }
        jumpToPaywallForScreenshotIfNeeded()
    }

    /// `--screenshot-paywall` opens the real RevenueCat paywall without
    /// tapping through every question. StoreKit prices still come from the
    /// scheme configuration (`Anicca.storekit`) when the test launches the app.
    func jumpToPaywallForScreenshotIfNeeded() {
        let args = ProcessInfo.processInfo.arguments
        guard args.contains("--screenshot-paywall") || args.contains("-screenshot-paywall") else { return }
        guard let index = OnboardingConfig.steps.firstIndex(where: { step in
            if case .paywall = step.kind { return true }
            return false
        }) else { return }
        step = index
    }

    private func save() {
        let s = Snapshot(step: step, points: points, answers: answers, texts: texts)
        if let data = try? JSONEncoder().encode(s) {
            UserDefaults.standard.set(data, forKey: Self.storeKey)
        }
    }

    var name: String { texts["name"] ?? "" }
    var goal: String { texts["goal"] ?? "" }
    var sleepTitle: String? {
        answers["sleep"]?.first.flatMap { id in
            OnboardingConfig.steps.compactMap { step in
                if case .choice(let key, _, _, let opts) = step.kind, key == "sleep" {
                    return opts.first { $0.id == id }?.title
                }
                return nil
            }.first
        }
    }

    func advance() {
        points += 10
        step += 1
    }

    func requestNotificationPermission() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { granted, _ in
            if granted { ReminderPlanner.scheduleNextDays(name: self.name, goal: self.goal) }
            DispatchQueue.main.async { self.advance() }
        }
    }
}


/// 通知許可後のローカル通知(7日分)。文面は事前作成のプールから日ごとに選ぶ(Duolingo型)。
/// 反応記録: 配信(delivered)とアプリを開いた(app_opened、配信から30分以内)を端末のログに残し、Managerへも送る。
enum ReminderPlanner {
    static let idPrefix = "anicca-d"
    static let logKey = "v13.reaction.log"
    /// 夜(20:00)の文面プール。勝者の型を一対一で写す(出典は各行)。ゴールなどユーザーが入力した自由文は通知に入れない
    /// (Duolingo公式ブログ2020: 差し込みは学習言語とストリークだけ。Finchの取得文面にもユーザー入力文はない)。
    /// 出典: Finch(https://github.com/Daisuke134/anicca-ops/issues/1532)のペットの気づかい文面。感情が先、頼みごとは後、罪悪感なし。
    static func eveningPool(name: String, goal: String) -> [String] {
        return [L10n.t("アニッチャはいい気分だよ。きょうはどんな一日だった?", "I'm feeling good! How did your day go?"),      // Finch "I'm feeling good! How did your day go?"
                L10n.t("話したくなったら、ここにいるよ。", "I'm here if you need someone."),                                     // Finch "I'm here if you need someone."
                L10n.t("きみのこと、考えてた。", "Thinking of you."),                                                            // Finch "Thinking of you."
                L10n.t("きみは、アニッチャにとって大切だよ。", "You matter to me.")]                                              // Finch "You matter to me."
    }
    /// ストリークが途切れそうな夜(今夜まだ話していない・連続1日以上)に今夜の1本だけ差し替える。通知の数は増やさない。
    /// 出典: Duolingo(https://github.com/Daisuke134/anicca-ops/issues/1531)ストリーク保護の文面、Lilyの
    /// "Hey. It's Lily. It would be a bummer to lose that 2 day streak. Just saying."(一人称のキャラ、数字は連続日数)。
    static func streakRiskText(streak: Int) -> String {
        return L10n.t("ねえ、アニッチャだよ。\(streak)日つづいてるのに、途切れたら寂しいな。言ってみただけ。",
                      "Hey. It's Anicca. It would be a bummer to lose that \(streak) day streak. Just saying.")
    }
    /// 朝(08:00)の文面プール。出典: Finch のペットのできごと "Baby Pancake just woke up. Pancake is waiting for you"(#1532)。
    static func morningPool(name: String, goal: String) -> [String] {
        return [L10n.t("アニッチャが起きたよ。きみを待ってる。", "Anicca just woke up. Anicca is waiting for you."),
                L10n.t("アニッチャは、あったかい気分だよ。きみはどう?", "I'm feeling love. How are you feeling?")]   // Finch "I'm feeling love. How are you feeling?"
    }

    /// 朝(08:00)と夜(20:00)の1日2回。端末だけで動くローカル通知(無料)。名前・ゴールは端末内でのみ使う。
    static func scheduleNextDays(days: Int = 7, name: String = "", goal: String = "", streak: Int = 0, talkedToday: Bool = true) {
        let center = UNUserNotificationCenter.current()
        center.getPendingNotificationRequests { pending in
            center.removePendingNotificationRequests(withIdentifiers: pending.map(\.identifier).filter { $0.hasPrefix(idPrefix) })
            let evening = eveningPool(name: name, goal: goal)
            let morning = morningPool(name: name, goal: goal)
            for k in 0..<days {
                guard let day = Calendar.current.date(byAdding: .day, value: k, to: Date()) else { continue }
                let comps0 = Calendar.current.dateComponents([.year, .month, .day], from: day)
                for (hour, pool, tag) in [(8, morning, "m"), (20, evening, "e")] {
                    var comps = comps0
                    comps.hour = hour; comps.minute = 0
                    if let fire = Calendar.current.date(from: comps), fire <= Date() { continue }
                    let content = UNMutableNotificationContent()
                    content.title = L10n.t("アニッチャ", "Anicca")
                    content.body = (tag == "e" && k == 0 && streak >= 1 && !talkedToday) ? streakRiskText(streak: streak) : pool[(k + Int.random(in: 0..<pool.count)) % pool.count]
                    content.sound = .default
                    let trigger = UNCalendarNotificationTrigger(dateMatching: comps, repeats: false)
                    let id = "\(idPrefix)\(tag)\(UUID().uuidString)"
                    center.add(UNNotificationRequest(identifier: id, content: content, trigger: trigger))
                }
            }
        }
    }

    /// アプリを開いたとき: 配信済みの通知を反応ログに記録する(delivered と、30分以内なら app_opened)。
    static func logDeliveredOnOpen(record: @escaping (String, String) -> Void) {
        let center = UNUserNotificationCenter.current()
        center.getDeliveredNotifications { delivered in
            let ours = delivered.filter { $0.request.identifier.hasPrefix(idPrefix) }
            guard !ours.isEmpty else { return }
            var log = UserDefaults.standard.stringArray(forKey: logKey) ?? []
            let iso = ISO8601DateFormatter()
            for n in ours {
                let id = n.request.identifier
                if log.contains(where: { $0.contains(id) }) { continue }
                log.append("\(iso.string(from: n.date)) delivered \(id)")
                record(id, "notification_delivered")
                if Date().timeIntervalSince(n.date) <= 1800 {
                    log.append("\(iso.string(from: Date())) app_opened \(id)")
                    record(id, "app_opened")
                }
            }
            UserDefaults.standard.set(Array(log.suffix(200)), forKey: logKey)
            center.removeDeliveredNotifications(withIdentifiers: ours.map { $0.request.identifier })
        }
    }
}
