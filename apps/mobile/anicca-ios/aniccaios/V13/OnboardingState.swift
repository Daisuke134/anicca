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
    @Published var habits: [InferredHabit] = [] { didSet { save() } }        // server-inferred habit ontology

    private struct Snapshot: Codable {
        var step: Int
        var points: Int
        var answers: [String: [String]]
        var texts: [String: String]
        var habits: [InferredHabit]?
    }

    init() {
        if let data = UserDefaults.standard.data(forKey: Self.storeKey),
           let s = try? JSONDecoder().decode(Snapshot.self, from: data) {
            step = max(0, s.step)
            points = s.points
            answers = s.answers
            texts = s.texts
            habits = s.habits ?? []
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
        let s = Snapshot(step: step, points: points, answers: answers, texts: texts, habits: habits)
        if let data = try? JSONEncoder().encode(s) {
            UserDefaults.standard.set(data, forKey: Self.storeKey)
        }
    }

    var name: String { texts["name"] ?? "" }
    var goal: String { texts["goal"] ?? "" }
    var sleepTitle: String? {
        answers["sleep"]?.first.flatMap { id in
            OnboardingConfig.diagnosticSteps.compactMap { step in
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


/// 通知許可とAI同意があれば、まだ発言していない本人にも朝夜の枠を予約する。
/// 反応記録は従来どおり研究データへの同意がある場合だけ DecisionRecorder に渡す。
enum ReminderPlanner {
    static let idPrefix = "anicca-d"
    static let logKey = "v13.reaction.log"
    nonisolated private static let windowDays = 5

    // 既存の呼び出し形式は保つが、ロック画面に自由入力を挿入しない。
    static func morningPool(name _: String, goal _: String) -> [String] {
        [L10n.t6(ja: "今、何をしていますか？ よければ、ひと呼吸だけ感じてみませんか。",
                 en: "What are you doing right now? If you like, feel one breath.",
                 es: "¿Qué haces ahora? Si quieres, siente una sola respiración.",
                 fr: "Que fais-tu en ce moment ? Si tu veux, sens l’air entrer et sortir une fois.",
                 de: "Was machst du gerade? Wenn du magst, spür einen einzigen Atemzug.",
                 ptBR: "O que você está fazendo agora? Se quiser, sinta uma só respiração.")]
    }

    static func eveningPool(name _: String, goal _: String) -> [String] {
        [L10n.t6(ja: "浮かんだ考えを、追いかけずに見送ってみませんか。",
                 en: "When a thought comes up, would you like to let it pass without following it?",
                 es: "Si surge un pensamiento, ¿te gustaría dejarlo pasar sin seguirlo?",
                 fr: "Si une pensée surgit, veux-tu la laisser passer sans la suivre ?",
                 de: "Wenn ein Gedanke auftaucht, magst du ihn vorbeiziehen lassen, ohne ihm zu folgen?",
                 ptBR: "Se surgir um pensamento, que tal deixar que ele passe sem ir atrás dele?")]
    }

    struct Schedule: Codable, Equatable {
        var paused = false
        var lastUse: Date?
        var proactive: Date?
        var reserved: [Date] = []

        private static func key(_ owner: String) -> String {
            "v13.reminders." + DecisionRecordBuilder.sha256Hex(owner)
        }

        static func load(for owner: String, in defaults: UserDefaults = .standard) -> Schedule {
            guard let data = defaults.data(forKey: key(owner)) else { return Schedule() }
            return (try? JSONDecoder().decode(Schedule.self, from: data)) ?? Schedule(paused: true)
        }

        func save(for owner: String, in defaults: UserDefaults = .standard) {
            if let data = try? JSONEncoder().encode(self) { defaults.set(data, forKey: Self.key(owner)) }
        }

        mutating func conversation(at now: Date) {
            lastUse = now
            reserved = []
        }

        mutating func setPaused(_ stop: Bool, at now: Date) {
            paused = stop
            if !stop { conversation(at: now) }
        }

        func fireDates(now: Date, calendar: Calendar, authorized: Bool, aiConsent: Bool,
                       days: Int = windowDays) -> [Date] {
            guard authorized, aiConsent, !paused, days > 0 else { return [] }
            let quiet = [lastUse, proactive].compactMap { $0 }
            guard quiet.allSatisfy({ $0 <= now }) else { return [] }
            // 予約時刻の経過は追加の通知を控えるためだけに使う。配信実績にはしない。
            let elapsed = reserved.filter { $0 <= now }
            var result: [Date] = []
            for offset in 0..<min(days, windowDays) {
                let count = elapsed.count + result.count
                guard count < 2, let day = calendar.date(byAdding: .day, value: offset, to: now) else { break }
                guard !(quiet + elapsed).contains(where: { calendar.isDate(day, inSameDayAs: $0) }) else { continue }
                let hour = count == 0 && (offset > 0 || calendar.component(.hour, from: now) < 8) ? 8 : 20
                if let fire = calendar.date(bySettingHour: hour, minute: 0, second: 0, of: day),
                   fire > now, calendar.isDate(day, inSameDayAs: fire) { result.append(fire) }
            }
            return result
        }
    }

    @MainActor static var isPaused: Bool {
        guard ConsentStore.agreed, let owner = DecisionRecorder.shared.account() else { return true }
        return Schedule.load(for: owner).paused
    }

    @MainActor static func recordConversation() {
        update { $0.conversation(at: Date()) }
    }

    @MainActor static func recordProactiveMessage() {
        update { $0.proactive = Date() }
    }

    @MainActor static func setPaused(_ paused: Bool) {
        if paused, let owner = DecisionRecorder.shared.account() {
            UserDefaults.standard.removeObject(forKey: chatReturnKey(owner))
        }
        update { $0.setPaused(paused, at: Date()) }
    }

    @MainActor private static func update(_ change: (inout Schedule) -> Void) {
        if let owner = DecisionRecorder.shared.account() {
            var plan = Schedule.load(for: owner)
            change(&plan)
            plan.save(for: owner)
        }
        // 停止直後にバックグラウンドへ移っても、既知の予約は次のTaskを待たずに取り消す。
        let activeIDs = activeRequests.map(\.identifier)
        if !activeIDs.isEmpty {
            UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: activeIDs)
        }
        scheduleNextDays()
    }

    // MARK: - Notification center
    static func owns(_ id: String) -> Bool {
        guard id.hasPrefix(idPrefix + "m") || id.hasPrefix(idPrefix + "e") else { return false }
        return UUID(uuidString: String(id.dropFirst(idPrefix.count + 1))) != nil
    }

    static func pendingIDs(in identifiers: [String]) -> [String] {
        identifiers.filter { owns($0) }
    }

    static let openChat = Notification.Name("v13.reminder.openChat")

    // 研究への参加に関係なく、予約に成功した本人だけが通知から戻れる。
    private static func chatReturnKey(_ owner: String) -> String {
        "v13.reminderChat." + DecisionRecordBuilder.sha256Hex(owner)
    }

    @MainActor static func rememberChatReturn(_ id: String, owner: String) {
        let key = chatReturnKey(owner)
        var ids = UserDefaults.standard.stringArray(forKey: key) ?? []
        ids.append(ConsentStore.revision() + "." + id)
        UserDefaults.standard.set(Array(ids.suffix(16)), forKey: key)
    }

    @MainActor static func forgetCancelled(_ requests: [UNNotificationRequest], remaining: [String], owner: String) {
        // 即時取消の対象には配信済みも含まれる。予定時刻を過ぎたものは残す。
        let cancelled = requests.compactMap { request -> String? in
            guard owns(request.identifier), !remaining.contains(request.identifier),
                  let trigger = request.trigger as? UNCalendarNotificationTrigger,
                  let fire = trigger.nextTriggerDate(), fire > Date() else { return nil }
            return ConsentStore.revision() + "." + request.identifier
        }
        let key = chatReturnKey(owner)
        guard !cancelled.isEmpty, var ids = UserDefaults.standard.stringArray(forKey: key) else { return }
        ids.removeAll { cancelled.contains($0) }
        UserDefaults.standard.set(ids, forKey: key)
    }

    @MainActor static func consumeChatReturn(_ id: String) -> Bool {
        guard owns(id), ConsentStore.agreed, let owner = DecisionRecorder.shared.account(),
              !Schedule.load(for: owner).paused else { return false }
        let key = chatReturnKey(owner)
        guard var ids = UserDefaults.standard.stringArray(forKey: key),
              let index = ids.firstIndex(of: ConsentStore.revision() + "." + id) else { return false }
        ids.remove(at: index)
        UserDefaults.standard.set(ids, forKey: key)
        return true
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

    @MainActor private static var activeRequests: [UNNotificationRequest] = []
    @MainActor private static var requestedBatch: (Int, DecisionRecorder.SurveyPermission?)?
    @MainActor private static var replacing = false

    // アカウント変更だけでは新しい本人の予約を作らず、チャット表示を待つ。
    @MainActor private static let observer = AppState.shared.$authStatus.removeDuplicates().dropFirst()
        .map { _ in 0 }
        .merge(with: NotificationCenter.default.publisher(for: .NSSystemTimeZoneDidChange).map { _ in windowDays })
        .merge(with: NotificationCenter.default.publisher(for: UserDefaults.didChangeNotification, object: UserDefaults.standard)
            .receive(on: DispatchQueue.main)
            .map { _ in ConsentStore.agreed }.removeDuplicates().filter { !$0 }.map { _ in 0 })
        .sink { scheduleNextDays(days: $0) }

    nonisolated static func scheduleNextDays(days: Int = windowDays, name _: String = "", goal _: String = "") {
        Task { @MainActor in
            _ = observer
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
            let expectedOwner = DecisionRecorder.shared.account()
            let revision = ConsentStore.revision()
            let pending = await center.pendingNotificationRequests()
            let ours = pendingIDs(in: pending.map(\.identifier))
            if !ours.isEmpty { center.removePendingNotificationRequests(withIdentifiers: ours) }
            if let owner = expectedOwner, !ours.isEmpty || !activeRequests.isEmpty {
                let remaining = ours.isEmpty ? pending : await center.pendingNotificationRequests()
                forgetCancelled(pending + activeRequests, remaining: remaining.map(\.identifier), owner: owner)
            }
            let settings = await center.notificationSettings()
            guard requestedBatch == nil, let owner = expectedOwner, owner == DecisionRecorder.shared.account(),
                  revision == ConsentStore.revision() else { continue }
            let calendar = Calendar.current
            let now = Date()
            var plan = Schedule.load(for: owner)
            plan.reserved.removeAll { $0 > now }
            let dates = plan.fireDates(now: now, calendar: calendar,
                                       authorized: settings.authorizationStatus == .authorized,
                                       aiConsent: ConsentStore.agreed, days: count)
            plan.save(for: owner)
            let requests = dates.map { request(for: $0, calendar: calendar) }
            activeRequests = requests
            let activeIDs = requests.map(\.identifier)
            DecisionRecorder.shared.bindReminders(activeIDs, replacing: ours, permission: permission)
            for (fire, notification) in zip(dates, requests) {
                guard requestedBatch == nil, DecisionRecorder.shared.account() == owner,
                      ConsentStore.agreed, revision == ConsentStore.revision() else { break }
                guard fire > Date() else { continue }
                do { try await center.add(notification) } catch { continue }
                guard requestedBatch == nil, DecisionRecorder.shared.account() == owner,
                      ConsentStore.agreed, revision == ConsentStore.revision(),
                      Schedule.load(for: owner) == plan else {
                    center.removePendingNotificationRequests(withIdentifiers: [notification.identifier])
                    break
                }
                plan.reserved.append(fire)
                plan.save(for: owner)
                rememberChatReturn(notification.identifier, owner: owner)
            }
        }
    }

    /// アプリを開いたとき: 配信済みの通知を反応ログに記録する。record には (通知ID, 配信時刻, 30分以内に開いたか) を渡す。
    static func logDeliveredOnOpen(record: @escaping (String, Date, Bool) -> Void) {
        let center = UNUserNotificationCenter.current()
        center.getDeliveredNotifications { delivered in
            let ours = delivered.filter { owns($0.request.identifier) }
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
