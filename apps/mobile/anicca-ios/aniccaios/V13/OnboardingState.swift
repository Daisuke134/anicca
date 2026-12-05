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
        guard let data = UserDefaults.standard.data(forKey: Self.storeKey),
              let s = try? JSONDecoder().decode(Snapshot.self, from: data) else { return }
        step = max(0, s.step)
        points = s.points
        answers = s.answers
        texts = s.texts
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
            if granted { ReminderPlanner.scheduleNextDays() }
            DispatchQueue.main.async { self.advance() }
        }
    }
}


/// 通知許可後のローカル通知(7日分)。文面は事前作成のプールから日ごとに選ぶ(Duolingo型)。
/// 反応記録: 配信(delivered)とアプリを開いた(app_opened、配信から30分以内)を端末のログに残し、Managerへも送る。
enum ReminderPlanner {
    static let idPrefix = "anicca-d"
    static let logKey = "v13.reaction.log"
    static var pool: [String] {
        [L10n.t("今夜は、ちょっと話さない?", "How about a short chat tonight?"),
         L10n.t("きょうの気分、聞かせて", "Tell me how today felt"),
         L10n.t("布団に入る前に、ひとこと話そう", "Say a few words before bed"),
         L10n.t("アニッチャだよ。きょうはどうだった?", "It's Anicca. How was today?")]
    }

    static func scheduleNextDays(days: Int = 7) {
        let center = UNUserNotificationCenter.current()
        center.getPendingNotificationRequests { pending in
            center.removePendingNotificationRequests(withIdentifiers: pending.map(\.identifier).filter { $0.hasPrefix(idPrefix) })
            for k in 0..<days {
                guard let day = Calendar.current.date(byAdding: .day, value: k, to: Date()) else { continue }
                var comps = Calendar.current.dateComponents([.year, .month, .day], from: day)
                comps.hour = 20; comps.minute = 0
                if let fire = Calendar.current.date(from: comps), fire <= Date() { continue }
                let content = UNMutableNotificationContent()
                content.title = L10n.t("アニッチャ", "Anicca")
                content.body = pool[(k + Int.random(in: 0..<pool.count)) % pool.count]
                content.sound = .default
                let trigger = UNCalendarNotificationTrigger(dateMatching: comps, repeats: false)
                let id = "\(idPrefix)\(UUID().uuidString)"
                center.add(UNNotificationRequest(identifier: id, content: content, trigger: trigger))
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
