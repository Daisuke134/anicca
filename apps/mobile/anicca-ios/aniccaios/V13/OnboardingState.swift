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

    @MainActor func advance() {
        let count = OnboardingConfig.steps.count
        guard step < count else { return }
        let completed = step
        points += 10
        step += 1
        // The final transition removes OnboardingView before it can observe the change.
        V13Analytics.onboardingStepCompleted(completed)
        if step == count { V13Analytics.onboardingCompleted() }
    }

    private var notificationRequestPending = false

    private var isNotificationStep: Bool {
        let steps = OnboardingConfig.steps
        guard steps.indices.contains(step), case .notification = steps[step].kind else { return false }
        return true
    }

    @MainActor func skipNotificationPermission() {
        guard isNotificationStep else { return }
        advance()
    }

    @MainActor func requestNotificationPermission() {
        guard isNotificationStep, !notificationRequestPending else { return }
        notificationRequestPending = true
        let requestedStep = step
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { [weak self] granted, _ in
            DispatchQueue.main.async {
                guard let self, self.notificationRequestPending else { return }
                self.notificationRequestPending = false
                guard self.step == requestedStep, self.isNotificationStep else { return }
                if granted { ReminderPlanner.scheduleNextDays(name: self.name, goal: self.goal) }
                self.advance()
            }
        }
    }
}


/// 許可に加えて本人の利用がある場合だけ、朝夜の時刻を端末内に予約する。
/// 反応記録は従来どおり研究データへの同意がある場合だけ DecisionRecorder に渡す。
enum ReminderPlanner {
    static let idPrefix = "anicca-d"
    static let logKey = "v13.reaction.log"
    nonisolated private static let windowDays = 5

    // 既存の呼び出し形式は保つが、ロック画面に自由入力を挿入しない。
    static func morningPool(name _: String, goal _: String) -> [String] {
        [L10n.t6(ja: "おはよう。ひと息ついてみる？", en: "Good morning. A moment to pause?",
                 es: "Buenos días. ¿Hacemos una pausa?", fr: "Bonjour. Une petite pause ?",
                 de: "Guten Morgen. Lust auf eine kurze Pause?", ptBR: "Bom dia. Que tal uma pausa?")]
    }

    static func eveningPool(name _: String, goal _: String) -> [String] {
        [L10n.t6(ja: "今夜、話したくなったらここにいるよ。", en: "I'm here if you'd like to talk tonight.",
                 es: "Aquí estoy si te apetece hablar esta noche.", fr: "Je suis là si tu veux parler ce soir.",
                 de: "Wenn du heute Abend reden möchtest, bin ich da.",
                 ptBR: "Estou aqui se quiser conversar hoje à noite.")]
    }

    // ChatView と VoiceDuet は送信時にこの日別カウンタを更新する。開封や画面表示は含めない。
    private static func latestUse(now: Date, calendar: Calendar, defaults: UserDefaults) -> Date? {
        let day = DateFormatter()
        day.locale = Locale(identifier: "en_US_POSIX")
        day.timeZone = calendar.timeZone
        day.dateFormat = "yyyy-MM-dd"
        let today = calendar.startOfDay(for: now)
        for offset in 0..<windowDays {
            guard let date = calendar.date(byAdding: .day, value: -offset, to: today) else { continue }
            if defaults.integer(forKey: "v13.chat.quota." + day.string(from: date)) > 0 { return date }
        }
        return nil
    }

    static func fireDates(now: Date, calendar: Calendar, defaults: UserDefaults,
                          authorized: Bool, days: Int = windowDays) -> [Date] {
        // 時刻は保存されないため利用日を1日目と数える。開き直しても期限は動かさない。
        guard authorized, days > 0,
              let used = latestUse(now: now, calendar: calendar, defaults: defaults),
              let cutoff = calendar.date(byAdding: .day, value: windowDays, to: used) else { return [] }
        var result: [Date] = []
        for offset in 0..<min(days, windowDays) {
            guard let date = calendar.date(byAdding: .day, value: offset, to: now) else { continue }
            for hour in [8, 20] {
                guard let fire = calendar.date(bySettingHour: hour, minute: 0, second: 0, of: date),
                      fire > now, fire < cutoff else { continue }
                result.append(fire)
            }
        }
        return result
    }

    // MARK: - Notification center
    static func pendingIDs(in identifiers: [String]) -> [String] {
        identifiers.filter { $0.hasPrefix(idPrefix) }
    }

    static func request(for fire: Date, calendar: Calendar) -> UNNotificationRequest {
        var components = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire)
        components.calendar = calendar
        components.timeZone = calendar.timeZone
        let morning = components.hour == 8
        let content = UNMutableNotificationContent()
        content.title = L10n.t("アニッチャ", "Anicca")
        content.body = morning ? morningPool(name: "", goal: "")[0] : eveningPool(name: "", goal: "")[0]
        content.sound = .default
        let trigger = UNCalendarNotificationTrigger(dateMatching: components, repeats: false)
        // DecisionRecorder がこのIDを配信ごとの識別子として使う。同じ時刻でも端末間で共有しない。
        let id = idPrefix + (morning ? "m" : "e") + UUID().uuidString
        return UNNotificationRequest(identifier: id, content: content, trigger: trigger)
    }

    @MainActor private static var observedUse: Date?
    @MainActor private static var requestedBatch: (Int, DecisionRecorder.SurveyPermission?)?
    @MainActor private static var replacing = false

    // 初回送信は画面の表示後。利用日が変わった時だけ再予約し、同日の書き込みには反応しない。
    @MainActor private static let observer = NotificationCenter.default.addObserver(
        forName: UserDefaults.didChangeNotification, object: UserDefaults.standard, queue: nil
    ) { _ in
        Task { @MainActor in
            let used = latestUse(now: Date(), calendar: .current, defaults: .standard)
            guard used != observedUse else { return }
            observedUse = used
            await replace(days: windowDays)
        }
    }

    nonisolated static func scheduleNextDays(days: Int = windowDays, name _: String = "", goal _: String = "") {
        Task { @MainActor in
            _ = observer
            observedUse = latestUse(now: Date(), calendar: .current, defaults: .standard)
            await replace(days: days)
        }
    }

    /// 複数の呼び出しが重なっても、最後の予約処理で旧版を含む自分の予約だけを置き換える。
    @MainActor private static func replace(days: Int) async {
        requestedBatch = (days, DecisionRecorder.shared.surveyPermission)
        guard !replacing else { return }
        replacing = true
        defer { replacing = false }
        let center = UNUserNotificationCenter.current()
        while let (count, permission) = requestedBatch {
            requestedBatch = nil
            let pending = await center.pendingNotificationRequests()
            let ours = pendingIDs(in: pending.map(\.identifier))
            if !ours.isEmpty { center.removePendingNotificationRequests(withIdentifiers: ours) }
            let settings = await center.notificationSettings()
            let calendar = Calendar.current
            let dates = fireDates(now: Date(), calendar: calendar, defaults: .standard,
                                  authorized: settings.authorizationStatus == .authorized, days: count)
            let requests = dates.map { request(for: $0, calendar: calendar) }
            DecisionRecorder.shared.bindReminders(requests.map(\.identifier), replacing: ours, permission: permission)
            for (fire, notification) in zip(dates, requests) {
                guard requestedBatch == nil else { break }
                guard fire > Date() else { continue }
                try? await center.add(notification)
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
