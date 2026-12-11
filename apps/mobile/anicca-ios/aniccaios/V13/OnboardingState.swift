import Combine
import Foundation
import UserNotifications

final class OnboardingState: ObservableObject {
    // オンボーディングは一度きり。進行と回答を UserDefaults に保存し、再起動で最初に戻らないようにする
    private static let storeKey = "anicca.onboarding.v1"

    @Published var step = 0 { didSet { save() } }
    @Published var points = 0 { didSet { save() } }
    @Published var answers: [String: [String]] = [:] { didSet { save() } }   // choice(multi対応)
    @Published var texts: [String: String] = [:] { didSet { save() } }       // input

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

    /// 保存済みのオンボーディング回答 (選択肢 ID だけ)。画面の外 (通知のタップなど) で判断の状態ハッシュを作るのに使う。
    static func storedAnswers(_ defaults: UserDefaults = .standard) -> [String: [String]] {
        guard let data = defaults.data(forKey: storeKey),
              let s = try? JSONDecoder().decode(Snapshot.self, from: data) else { return [:] }
        return s.answers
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
/// 反応記録: 配信と、配信から30分以内にアプリを開いたかを端末のログに残し、研究データへの同意があれば
/// DecisionRecorder (POST /manager/decision-records) に判断+結果として渡す (anicca#9758)。
enum ReminderPlanner {
    static let idPrefix = "anicca-d"
    static let logKey = "v13.reaction.log"
    /// 夜(20:00)の文面プール。ゴールがあれば絡める(Duolingo型の事前作成プール+個人化)。
    static func eveningPool(name: String, goal: String) -> [String] {
        var p = [L10n.t("今夜は、ちょっと話さない?", "How about a short chat tonight?"),
                 L10n.t("きょうの気分、聞かせて", "Tell me how today felt"),
                 L10n.t("布団に入る前に、ひとこと話そう", "Say a few words before bed"),
                 L10n.t("アニッチャだよ。きょうはどうだった?", "It's Anicca. How was today?")]
        if !goal.isEmpty { p.append(L10n.t("「\(goal)」、きょうはどうだった?", "How did \"\(goal)\" go today?")) }
        return p
    }
    /// 朝(08:00)の文面プール。
    static func morningPool(name: String, goal: String) -> [String] {
        var p = [L10n.t("おはよう。きょうも、ひとこと話そう", "Good morning. Let's talk a little today"),
                 L10n.t("きょうの気分、はじめに聞かせて", "Tell me how you feel to start the day")]
        if !goal.isEmpty { p.append(L10n.t("きょうの「\(goal)」、いっしょにやろう", "Let's do \"\(goal)\" together today")) }
        return p
    }

    /// 朝(08:00)と夜(20:00)の1日2回。端末だけで動くローカル通知(無料)。名前・ゴールは端末内でのみ使う。
    static func scheduleNextDays(days: Int = 7, name: String = "", goal: String = "") {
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
                    content.body = pool[(k + Int.random(in: 0..<pool.count)) % pool.count]
                    content.sound = .default
                    let trigger = UNCalendarNotificationTrigger(dateMatching: comps, repeats: false)
                    let id = "\(idPrefix)\(tag)\(UUID().uuidString)"
                    center.add(UNNotificationRequest(identifier: id, content: content, trigger: trigger))
                }
            }
        }
    }

    /// アプリを開いたとき: 配信済みの通知を反応ログに記録する。record には (通知ID, 配信時刻, 30分以内に開いたか) を渡す。
    static func logDeliveredOnOpen(record: @escaping (String, Date, Bool) -> Void) {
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
                let opened = Date().timeIntervalSince(n.date) <= 1800
                if opened { log.append("\(iso.string(from: Date())) app_opened \(id)") }
                record(id, n.date, opened)
            }
            UserDefaults.standard.set(Array(log.suffix(200)), forKey: logKey)
            center.removeDeliveredNotifications(withIdentifiers: ours.map { $0.request.identifier })
        }
    }
}
