import Combine
import Foundation
import UIKit
import UserNotifications

final class OnboardingState: ObservableObject {
    // オンボーディングは一度きり。進行と回答を UserDefaults に保存し、再起動で最初に戻らないようにする
    private static let storeKey = "anicca.onboarding.v1"

    // 導入中のリンクは部屋に着くまで持つ。次の起動には持ち越さない。
    @Published var sevenDropsRequested = false
    @Published var pendingSanghaURL: URL?
    @Published var offering = false
    var showingOnboardingPaywall: Bool {
        let steps = OnboardingConfig.steps
        guard steps.indices.contains(step) else { return false }
        if case .paywall = steps[step].kind { return true }
        return offering
    }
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
        var flow: Int?

        /// 1.13.0 は全面リニューアル。前の版で終えた人も、長老の最初の一分から始める。答えは残す。
        static let currentFlow = 2
        var resumedStep: Int { flow == Self.currentFlow ? max(0, step) : 0 }
    }

    init() {
        if let data = UserDefaults.standard.data(forKey: Self.storeKey),
           let s = try? JSONDecoder().decode(Snapshot.self, from: data) {
            step = s.resumedStep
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
        let s = Snapshot(step: step, points: points, answers: answers, texts: texts, habits: habits,
                         flow: Snapshot.currentFlow)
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
        offering = false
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


/// 通知許可とAI同意があれば、本人が選んだ時刻に毎日のひとこと (DailyWords.swift) を予約する。
/// 反応記録は従来どおり研究データへの同意がある場合だけ DecisionRecorder に渡す。
enum ReminderPlanner {
    static let idPrefix = "anicca-d"
    static let logKey = "v13.reaction.log"
    /// アプリを開くたびに作り直す。開かない日が続けば、この日数で自然に止まる。
    nonisolated private static let windowDays = 14

    struct Schedule: Codable, Equatable {
        var paused = false
        var lastUse: Date?
        var proactive: Date?
        var reserved: [Date] = []
        /// 夜10時の最後のひとこと。前の版の記録には無いので任意。nil は「出す」。
        var lastCall: Bool?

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

        /// 選んだ時刻に毎日。現地の1日に出すのは選んだ回数まで。話した直後1時間の枠だけは控える。
        func fireDates(now: Date, calendar: Calendar, authorized: Bool,
                       minutes: [Int] = DailyWordPlan.defaults(count: 1), days: Int = windowDays) -> [Date] {
            guard authorized, !paused, days > 0 else { return [] }
            let quiet = [lastUse, proactive].compactMap { $0 }
            guard quiet.allSatisfy({ $0 <= now }) else { return [] }
            // 予約時刻の経過は追加の通知を控えるためだけに使う。配信実績にはしない。
            let elapsed = reserved.filter { $0 <= now }
            var result: [Date] = []
            for offset in 0..<min(days, windowDays) {
                guard let day = calendar.date(byAdding: .day, value: offset, to: now) else { break }
                var count = elapsed.filter { calendar.isDate($0, inSameDayAs: day) }.count
                for minute in minutes where count < minutes.count {
                    guard let fire = calendar.date(bySettingHour: minute / 60, minute: minute % 60, second: 0, of: day),
                          fire > now, calendar.isDate(day, inSameDayAs: fire),
                          !quiet.contains(where: { fire.timeIntervalSince($0) < 3600 }) else { continue }
                    result.append(fire)
                    count += 1
                }
            }
            return result
        }
    }

    @MainActor static var isPaused: Bool {
        guard let owner = DecisionRecorder.shared.account() else { return true }
        return Schedule.load(for: owner).paused
    }

    @MainActor static func recordConversation() {
        update { $0.conversation(at: Date()) }
    }

    @MainActor static func recordProactiveMessage() {
        update { $0.proactive = Date() }
    }

    @MainActor static var callsLast: Bool {
        guard let owner = DecisionRecorder.shared.account() else { return false }
        return Schedule.load(for: owner).lastCall != false
    }

    @MainActor static func setLastCall(_ on: Bool) { update { $0.lastCall = on } }

    // 通常予約の再作成中に上書きされないよう、「あとで」の識別子だけを元の鐘ごとに持つ。
    @MainActor private static var laterBySource: [String: (id: String, fire: Date)] = [:]

    @MainActor static func setPaused(_ paused: Bool) {
        if paused, !laterBySource.isEmpty {
            let ids = laterBySource.values.map { $0.id }
            laterBySource.removeAll()
            UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: ids)
        }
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
    /// 本人が押した通知の文。チャットに長老の発言として残し、「どういう意味？」と続けて聞けるようにする。
    @MainActor static var openedWord: String?
    @MainActor static var openedID: String?

    /// 通知の識別子に入っているUUIDを、そのままチャットの発言の番号に使う。同じ通知を二度書かないため。
    static func messageID(_ id: String) -> UUID? {
        owns(id) ? UUID(uuidString: String(id.dropFirst(idPrefix.count + 1))) : nil
    }

    /// いまの本人に、いまの同意のもとで予約した通知か。consumeChatReturn と違い、印は使い切らない。
    @MainActor static func isMine(_ id: String) -> Bool {
        guard owns(id), let owner = DecisionRecorder.shared.account(),
              !Schedule.load(for: owner).paused else { return false }
        return (UserDefaults.standard.stringArray(forKey: chatReturnKey(owner)) ?? [])
            .contains(ConsentStore.revision() + "." + id)
    }

    // 研究への参加に関係なく、予約に成功した本人だけが通知から戻れる。
    private static func chatReturnKey(_ owner: String) -> String {
        "v13.reminderChat." + DecisionRecordBuilder.sha256Hex(owner)
    }

    @MainActor static func rememberChatReturn(_ id: String, owner: String) {
        let key = chatReturnKey(owner)
        var ids = UserDefaults.standard.stringArray(forKey: key) ?? []
        ids.append(ConsentStore.revision() + "." + id)
        UserDefaults.standard.set(Array(ids.suffix(64)), forKey: key)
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
        guard owns(id), let owner = DecisionRecorder.shared.account(),
              !Schedule.load(for: owner).paused else { return false }
        let key = chatReturnKey(owner)
        guard var ids = UserDefaults.standard.stringArray(forKey: key),
              let index = ids.firstIndex(of: ConsentStore.revision() + "." + id) else { return false }
        ids.remove(at: index)
        UserDefaults.standard.set(ids, forKey: key)
        return true
    }

    static func request(for fire: Date, calendar: Calendar, word: DailyWord, title: String = "", work: ElderCall.Work? = nil) -> UNNotificationRequest {
        var components = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire)
        components.calendar = calendar
        components.timeZone = calendar.timeZone
        let morning = (components.hour ?? 0) < 12
        let content = UNMutableNotificationContent()
        content.title = title.isEmpty ? L10n.t("アニッチャ", "Anicca", ko: "아니짜") : title
        content.body = word.text
        content.sound = bellSound
        content.categoryIdentifier = category(for: word, work: work)
        if let work { content.userInfo = [workKey: work.rawValue] }
        let trigger = UNCalendarNotificationTrigger(dateMatching: components, repeats: false)
        // DecisionRecorder がこのIDを配信ごとの識別子として使う。同じ時刻でも端末間で共有しない。
        let id = idPrefix + (morning ? "m" : "e") + UUID().uuidString
        return UNNotificationRequest(identifier: id, content: content, trigger: trigger)
    }

    /// 長老の鐘。
    static let bellSound = UNNotificationSound(named: UNNotificationSoundName("elder_bell.caf"))
    static let bellCategory = "ELDER_BELL"
    /// 善いことの知らせ。「やってみる」で、善いことの画面が開く。
    static let deedCategory = "ELDER_DEED"
    /// 離れた人への声かけ。「ただいま」と「通知を減らす」。三十日からは「ただいま」だけ。
    static let awayCategory = "ELDER_AWAY", lateAwayCategory = "ELDER_AWAY_LATE"
    enum BellAction: String {
        case noticed = "ELDER_NOTICED", later = "ELDER_LATER", show = "ELDER_SHOW", back = "ELDER_BACK", fewer = "ELDER_FEWER"
        /// アプリを開いて、つづきをする。
        var opens: Bool { self == .show || self == .back }
    }

    /// 題で言ったワーク。押した時に、そのまま始める。
    static let workKey = "work"
    @MainActor static var openedWork: ElderCall.Work?

    private static func category(for word: DailyWord, work: ElderCall.Work?) -> String {
        switch word.theme {
        case "away": return awayCategory
        case "away.late": return lateAwayCategory
        default: return work?.opensApp == true || word.id.contains("nudge.") ? deedCategory : bellCategory
        }
    }

    /// 開いた通知は、離れた人への声かけだったか。
    @MainActor static var openedAway = false
    /// アプリを使っている時に出た知らせを押した。
    @MainActor static var openedInUse = false

    /// 「通知を減らす」。次の声かけを一回とばす。帰ってくれば、予約は作り直される。
    @MainActor private static func skipNextAway() async {
        let center = UNUserNotificationCenter.current()
        let next = await center.pendingNotificationRequests()
            .filter { owns($0.identifier) && $0.content.categoryIdentifier.hasPrefix(awayCategory) }
            .compactMap { request in (request.trigger as? UNCalendarNotificationTrigger)?.nextTriggerDate().map { (id: request.identifier, at: $0) } }
            .min { $0.at < $1.at }
        if let next { center.removePendingNotificationRequests(withIdentifiers: [next.id]) }
    }

    /// 開かない日が続いた人への声かけ。離れるほど間をあけ、月に一度を、一年つづける。開けば予約は作り直される。
    /// 時刻を自分で決めた人には、その人の一つ目の時刻で、修行した人には、その時刻で届ける。
    static func awayRequests(after now: Date, minute: Int, own: Bool, calendar: Calendar) -> [(Date, UNNotificationRequest)] {
        ElderPath.away.compactMap { away in
            let minute = own ? minute : away.minute ?? minute
            guard let line = ElderScript.notice(away.id),
                  let day = calendar.date(byAdding: .day, value: away.day, to: now),
                  let fire = calendar.date(bySettingHour: minute / 60, minute: minute % 60, second: 0, of: day) else { return nil }
            return (fire, request(for: fire, calendar: calendar, word: word(line, theme: away.day >= 30 ? "away.late" : "away"),
                                  title: away.day >= 14 ? "" : ElderScript.ui("call.away"),
                                  work: away.day >= 14 ? nil : .minute))
        }
    }

    /// つらくなりやすい時刻の、次の一回。本人が自分で二日以上、近い時刻に「いま、つらい」を開いた時だけ。
    @MainActor static func hardRequest(after now: Date, memory: ElderMemory, calendar: Calendar) -> (Date, UNNotificationRequest)? {
        guard let minute = ElderPath.hardHour(memory, on: ElderRecord.dayKey(now)), let line = ElderScript.notice("hard.hour") else { return nil }
        // いま開いている人を、すぐには呼ばない。
        let fire = (0...1).compactMap { offset in
            calendar.date(byAdding: .day, value: offset, to: now).flatMap { calendar.date(bySettingHour: minute / 60, minute: minute % 60, second: 0, of: $0) }
        }.first { $0.timeIntervalSince(now) >= 3600 }
        return fire.map { ($0, request(for: $0, calendar: calendar, word: word(line, theme: "hard"), title: ElderScript.ui("call.away"), work: .hard)) }
    }

    private static let lastCallKey = "v13.lastCall.id"

    /// 通知のボタンから起きた時も、アプリがすぐ眠る前に取り消せるよう、番号を残しておく。
    @MainActor static func cancelLastCall() {
        guard let id = UserDefaults.standard.string(forKey: lastCallKey) else { return }
        UNUserNotificationCenter.current().removePendingNotificationRequests(withIdentifiers: [id])
        UserDefaults.standard.removeObject(forKey: lastCallKey)
        // 修行した日は、その晩の声をかけない。まだ来ていない声は結果を残さない。
        let now = Date()
        ElderRecord.remember { $0.lastCalls = ($0.lastCalls ?? []).filter { $0.at <= now } }
    }

    /// 前の日に修行した人の、修行の時刻の文。その日でなければ nil で、いつもの文になる。
    @MainActor static func seat(for bell: ElderPath.Bell?, on fire: Date, memory: ElderMemory) -> DailyWord? {
        guard bell?.why == .practice, ElderPath.seatIsOpen(memory, on: ElderRecord.dayKey(fire)) else { return nil }
        let sat = memory.practised?.minute ?? 0
        return ElderScript.notice(sat < 720 ? "seat.am" : sat >= 1020 ? "seat.pm" : "seat").map { word($0, theme: "seat") }
    }

    /// その日の説法につながる鐘の文。
    @MainActor static func menu(on fire: Date, memory: ElderMemory, last: Int?) -> DailyWord? {
        let time = Calendar.current.dateComponents([.hour, .minute], from: fire)
        return ElderPath.menuBell(memory, on: ElderRecord.dayKey(fire), today: ElderRecord.dayKey(),
                                  minute: (time.hour ?? 0) * 60 + (time.minute ?? 0), last: last ?? 0).flatMap { id in
            spokenWords.first { $0.id == id } ?? ElderScript.notice(id).map { word($0, theme: "menu") }
        }
    }

    static let spokenWords = spoken(DailyWord.all, lines: ElderScript.lines) { ElderVoice.url($0) != nil }

    /// 鐘で届けてよい言葉。押して開いたら長老が声で言うので、録音のある物だけ。「毎日のひとこと」の録音がない言語では、台本の、声のある短い言葉を届ける。
    static func spoken(_ all: [DailyWord], lines: [String: ElderLine], recorded: (String) -> Bool) -> [DailyWord] {
        let voiced = all.filter { recorded("word." + $0.id) }
        return voiced.isEmpty ? ElderScript.calls.compactMap { lines[$0] }.filter { recorded($0.id) }.map { word($0, theme: "call") } : voiced
    }

    private static func word(_ line: ElderLine, theme: String) -> DailyWord {
        DailyWord(id: line.id, theme: theme, ref: line.ref, ja: line.ja, en: line.en, es: line.es, fr: line.fr, de: line.de, ptBR: line.ptBR, ko: line.ko)
    }

    private static func word(_ line: LastCallLine) -> DailyWord {
        DailyWord(id: line.id, theme: "last", ref: "", ja: line.ja, en: line.en, es: line.es, fr: line.fr, de: line.de, ptBR: line.ptBR, ko: line.ko)
    }

    /// 通知のボタン。「いま、気づいた」はアプリを開かずに記録し、「あとで」は一時間後にもう一度鳴らす。
    @MainActor static func answerBell(_ action: BellAction?, id: String, text: String, title: String = "", work: ElderCall.Work? = nil, deliveredAt: Date) async {
        guard isMine(id), let owner = DecisionRecorder.shared.account() else { return }
        if action == .fewer { return await skipNextAway() }
        let calendar = Calendar.current
        if action == .later {
            let words = DailyWord(id: id, theme: "later", ref: "", ja: text, en: text, es: text, fr: text, de: text, ptBR: text, ko: text)
            let now = Date()
            laterBySource = laterBySource.filter { $0.value.fire > now }
            guard !Task.isCancelled, laterBySource[id] == nil else { return }
            let fire = now.addingTimeInterval(3600)
            let again = request(for: fire, calendar: calendar, word: words, title: title, work: work)
            laterBySource[id] = (again.identifier, fire)
            var kept = false
            defer {
                if !kept, laterBySource[id]?.id == again.identifier { laterBySource[id] = nil }
            }
            let center = UNUserNotificationCenter.current()
            let generation = AppState.shared.chatGeneration, revision = ConsentStore.revision()
            do { try await center.add(again) } catch { return }
            // OSの追加待ちの間に休止や本人の変更があれば、新しい予約だけを取り消す。
            guard !Task.isCancelled, generation == AppState.shared.chatGeneration,
                  revision == ConsentStore.revision(), DecisionRecorder.shared.account() == owner,
                  laterBySource[id]?.id == again.identifier, isMine(id) else {
                center.removePendingNotificationRequests(withIdentifiers: [again.identifier])
                return
            }
            kept = true
            rememberChatReturn(again.identifier, owner: owner)
            return
        }
        let minute = calendar.component(.hour, from: deliveredAt) * 60 + calendar.component(.minute, from: deliveredAt)
        ElderRecord.remember { $0.answer(deliveredAt, minute: minute) }
        guard action == .noticed else { return }
        if ElderRecord.practice({ $0.aware = min(999, ($0.aware ?? 0) + 1) }) { ElderRecord.rememberMoment(own: false) }
        V13Analytics.practiced(.aware, by: "bell")
        // 開かずに答える人の鐘が、止まらないように作り直す。答え終わるとアプリはすぐ眠るので、入れ終わるまで待つ。
        await replace(days: windowDays)
    }

    struct DeliveredWord: Equatable {
        let id: UUID
        let text: String
        let date: Date
    }

    /// 押されないまま通知センターに残っている自分の通知。古い順で、多くても直近7件。
    @MainActor static func deliveredWords() async -> [DeliveredWord] {
        let delivered = await UNUserNotificationCenter.current().deliveredNotifications()
        return Array(delivered.compactMap { notification -> DeliveredWord? in
            guard isMine(notification.request.identifier),
                  let id = messageID(notification.request.identifier) else { return nil }
            return DeliveredWord(id: id, text: notification.request.content.body, date: notification.date)
        }.sorted { $0.date < $1.date }.suffix(7))
    }

    @MainActor private static var activeRequests: [UNNotificationRequest] = []
    @MainActor private static var requestedBatch: (Int, DecisionRecorder.SurveyPermission?)?
    @MainActor private static var replacing = false

    // アカウントが変わっても、いまの本人の鐘を作り直す。前は0日で予約を消すだけだったので、
    // 起動後に認証状態が変わると、次にホームへ来るまで鐘が一つも残らなかった。
    @MainActor private static let observer = AppState.shared.$authStatus.removeDuplicates().dropFirst()
        .map { _ in windowDays }
        .merge(with: NotificationCenter.default.publisher(for: .NSSystemTimeZoneDidChange).map { _ in windowDays })
        .sink { scheduleNextDays(days: $0) }

    nonisolated static func scheduleNextDays(days: Int = windowDays, name _: String = "", goal _: String = "") {
        Task { @MainActor in
            _ = observer
            await replace(days: days)
            await ElderBefore.plan()
            ElderRecord.askPlan()
        }
    }

    /// つらい日の再予約では新たな AI 計画を求めない。許可・休止・本人の設定は通常どおり。
    @MainActor static func replanBells(for owner: ChatClient.Owner) {
        Task { @MainActor in
            guard owner == ChatClient.currentOwner() else { return }
            await replace(days: windowDays)
        }
    }

    // 予約は、消してから入れ直す。その途中でアプリが眠ると、鐘が一つも残らない。入れ終わるまで、iPhoneに待ってもらう。
    @MainActor private static var awake = UIBackgroundTaskIdentifier.invalid

    @MainActor private static func letSleep() {
        guard awake != .invalid else { return }
        UIApplication.shared.endBackgroundTask(awake)
        awake = .invalid
    }

    /// 複数の呼び出しが重なっても、最後の予約処理で旧版を含む自分の予約だけを置き換える。
    @MainActor private static func replace(days: Int) async {
        requestedBatch = (days, DecisionRecorder.shared.surveyPermission)
        guard !replacing else { return }
        replacing = true
        awake = UIApplication.shared.beginBackgroundTask(withName: "elder-bells") { MainActor.assumeIsolated { letSleep() } }
        defer {
            replacing = false
            letSleep()
        }
        let center = UNUserNotificationCenter.current()
        while let (count, permission) = requestedBatch {
            requestedBatch = nil
            let expectedOwner = DecisionRecorder.shared.account()
            let revision = ConsentStore.revision()
            let pending = await center.pendingNotificationRequests()
            let ours = pendingIDs(in: pending.map(\.identifier))
            // 本人がまだ決まらない間（サインイン中など）は、前の予約を消さずに残す。
            guard expectedOwner != nil else { continue }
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
            plan.reserved.removeAll { $0 > now || now.timeIntervalSince($0) > 172_800 }
            // 本人が時刻を決めていれば、そのまま。決めていなければ、修行した時刻と返事から長老が決める。
            let saved = DailyWordPlan.load(for: owner)
            let person = ChatClient.currentOwner()
            var memory = ElderMemory.load(for: person)
            memory.countSilent(plan.reserved, now: now) { calendar.component(.hour, from: $0) * 60 + calendar.component(.minute, from: $0) }
            memory.settle(usual: DailyWordPlan.usual)
            let results = memory.takeRung(now: now, activeStarts: ElderRecord.activeStarts)
            let lastResults = memory.takeLastCalls(now: now, activeStarts: ElderRecord.activeStarts)
            memory.save(for: person)
            if !results.isEmpty {
                let stored = ElderMemory.load(for: person)
                for bell in results {
                    if bell.lot != nil {
                        guard let person, person == ChatClient.currentOwner(),
                              stored.draws == memory.draws, stored.rung == memory.rung,
                              stored.comparable(bell) else { continue }
                    }
                    V13Analytics.bell(bell)
                }
            }
            for call in lastResults { V13Analytics.lastCall(call) }
            let words = DailyWordPlan.effective(saved: saved, memory: memory)
            let elder = saved?.own == nil ? ElderPath.bells(memory, usual: DailyWordPlan.usual).filter { !$0.why.silent } : []
            var rung: [String: ElderMemory.Rung] = [:]
            let authorized = [.authorized, .provisional, .ephemeral].contains(settings.authorizationStatus)
            let bellDays = saved?.own == nil ? min(count, ElderPath.bellDays) : count
            // AIの長老が考えた日は、その時刻と文で鳴らす。ほかの日は、いつもの決まり。
            func planned(_ date: Date) -> ElderPlan? {
                saved?.own == nil ? ElderPath.planned(memory, on: ElderRecord.dayKey(date), lang: L10n.lang) : nil
            }
            let dates = (plan.fireDates(now: now, calendar: calendar, authorized: authorized,
                                        minutes: words.minutes, days: bellDays).filter { planned($0) == nil }
                + plan.fireDates(now: now, calendar: calendar, authorized: authorized,
                                 minutes: memory.plan.map { ElderPath.planMinutes($0, usual: DailyWordPlan.usual) } ?? [], days: min(2, bellDays)).filter { planned($0) != nil }).sorted()
            plan.save(for: owner)
            let seed = DailyWordPlan.seed(for: owner)
            // 来ない日も、前に修行した時刻の30分前（23時間半ごと）。まだ修行していない人だけ、みんなと同じ時刻。
            let personal = saved?.own == nil ? memory.practised.map { ElderPath.practiceBell($0.minute) } : nil
            // 時刻を自分で決めた人にも、来ない日の声かけは届ける。同じ時刻の鐘は、声かけに替える。
            let calls: [(Date, UNNotificationRequest)] = authorized && !plan.paused && count > 0
                ? awayRequests(after: now, minute: personal ?? words.minutes.first ?? 480, own: saved?.own != nil || personal != nil, calendar: calendar)
                    + (hardRequest(after: now, memory: memory, calendar: calendar).map { [$0] } ?? []) : []
            let practice = ElderRecord.current.practice
            var held: [ElderMemory.Rung] = [], initial: [ElderMemory.Rung] = [], fresh: Set<String> = []
            var plannedLots = Set<String>()
            let bells = dates.compactMap { (fire: Date) -> (Date, UNNotificationRequest)? in
                // 来ない日の声かけと、つらい時の声かけのそばでは、いつもの鐘を休ませる。
                guard !calls.contains(where: { abs($0.0.timeIntervalSince(fire)) < 5400 }) else { return nil }
                let minute = calendar.component(.hour, from: fire) * 60 + calendar.component(.minute, from: fire)
                let middle = saved?.own == nil && minute != words.minutes.first && minute != words.minutes.last
                let noon = middle && minute < DailyWordPlan.eveningStart
                // AIの長老が考えた日も、長くあく所には、いつもの鐘が入る。その鐘には、いつもの言葉を使う。
                let made = planned(fire)
                let plannedWord: DailyWord? = made?.bells.first(where: { $0.minute == minute }).map { DailyWord.planned($0.text) }
                // 夕方は、すわって一日をおろす。今日の修行がすんだ人には、気づきの言葉だけ。
                let dusk = middle && !noon && plannedWord == nil
                let rested = dusk && practice.doneToday && calendar.isDate(fire, inSameDayAs: now)
                let day = Int((calendar.startOfDay(for: fire).timeIntervalSinceReferenceDate / 86_400).rounded())
                // 火曜の昼は、ひと口目。ほかの日の昼は、気づきの問いと、その日の話につながる文を、一日おきに。
                let bites = ElderPath.bites(weekday: calendar.component(.weekday, from: fire))
                let bellID: String? = noon ? (bites ? "bell.taste" : ElderPath.noonBell(day: day, place: memory.place)) : nil
                let bell: ElderLine? = bellID.flatMap { ElderScript.notice($0) }
                let near = (calendar.dateComponents([.day], from: calendar.startOfDay(for: now), to: fire).day ?? 0) < ElderPath.lotDays
                // 説法の続きは、今日と明日だけ。先の日まで同じ一行をくり返さない。
                let today = saved?.own == nil && made == nil && !dusk && near ? menu(on: fire, memory: memory, last: words.minutes.last) : nil
                let hook = today?.id.contains("sermon.") == true ? today : nil
                let placed = (made.map { ElderPath.bells(memory, usual: [], plan: $0) } ?? elder).first { $0.minute == minute }
                let recall: DailyWord? = hook?.id.hasPrefix("recall.") == true ? hook : nil
                let preferred: DailyWord? = plannedWord ?? recall ?? seat(for: placed, on: fire, memory: memory)
                let evening: DailyWord? = dusk && !rested ? ElderScript.notice("home.dusk").map { word($0, theme: "bell") } : nil
                let chosen: DailyWord? = preferred ?? hook ?? evening ?? bell.map { word($0, theme: "bell") }
                guard let line = chosen ?? today ?? words.word(at: fire, calendar: calendar, seed: seed, in: spokenWords) else { return nil }
                let work = rested ? ElderCall.Work.aware : ElderCall.work(line.id, hour: minute / 60)
                let notification = request(for: fire, calendar: calendar, word: line,
                                           title: ElderCall.title(work, on: fire, now: now, practice: practice, calendar: calendar),
                                           work: work)
                let date = ElderRecord.dayKey(fire)
                let drawn = placed == nil || !near ? nil : memory.draw(on: date)
                let kept = ElderPath.opensGap(minute, in: made.map { ElderPath.planMinutes($0, usual: DailyWordPlan.usual) } ?? words.minutes)
                let lot = placed.flatMap { drawn?.draw.lot($0.slot, hard: memory.hardDay == date, kept: kept) }
                // 自分で選んだ時刻とテーマは、サーバーへ送らない約束。時刻を選んだ人の鐘は測らず、選んだテーマの文は番号を伏せる。
                if let placed, memory.hardDay != date || lot != nil {
                    rung[notification.identifier] = .init(at: fire, kind: placed.why == .practice ? "practice" : "usual",
                                                          text: line.theme == saved?.theme.rawValue ? "theme" : line.id,
                                                          minute: minute, why: placed.why.rawValue, lot: lot)
                }
                if drawn?.new == true { fresh.insert(date) }
                if let lot, let bell = rung[notification.identifier] {
                    let unique = plannedLots.insert(lot.id).inserted
                    if memory.register(bell, on: date, firstPlan: fresh.contains(date), duplicate: !unique) {
                        initial.append(bell)
                    }
                }
                // くじで休んだ鐘は予約しない。返事のない鐘としても数えない。修行したかは、鳴らした鐘と同じように見る。
                guard lot?.sent != false else {
                    rung[notification.identifier].map { held.append($0) }
                    return nil
                }
                return (fire, notification)
            }
            memory.excludeUnplanned(after: now, keeping: plannedLots)
            let draws = memory.draws
            ElderRecord.remember {
                $0.draws = draws
                $0.appendRung(held, activeStarts: ElderRecord.activeStarts)
            }
            // 保存を確認できないときは送らない。予約の成否や端末への到達とは別。
            if !initial.isEmpty, let person, person == ChatClient.currentOwner() {
                let savedDraws = ElderMemory.load(for: person)
                for bell in initial where savedDraws.comparable(bell) {
                    V13Analytics.bellDrawn(bell)
                }
            }
            let lastAt = (authorized && !plan.paused && count > 0 && plan.lastCall != false
                ? ElderPath.lastCall(now: now, doneToday: practice.doneToday,
                                     quiet: [plan.lastUse, plan.proactive, calls.first { $0.1.content.userInfo[workKey] as? String == ElderCall.Work.hard.rawValue }?.0].compactMap { $0 }, bells: words.minutes, calendar: calendar) : nil)
            let lastDrawn: (day: String, fire: Date, draw: ElderMemory.LastDraw, new: Bool)? = lastAt.map { fire in
                let day = ElderRecord.dayKey(fire)
                let drawn = memory.lastCallDraw(on: day, hard: memory.hardDay == day)
                return (day: day, fire: fire, draw: drawn.draw, new: drawn.new)
            }
            // 夜10時のひとことのくじは、同意した人だけ記録する。
            let lastRung: (rung: ElderMemory.Rung, sendDrawn: Bool)? = lastDrawn.flatMap { item in
                guard memory.lots == true else { return nil }
                let sendDrawn = item.new || item.draw.lotRecorded != true
                if sendDrawn { memory.lastDraws?[item.day]?.lotRecorded = true }
                let minute = calendar.component(.hour, from: item.fire) * 60 + calendar.component(.minute, from: item.fire)
                let rung = ElderMemory.Rung(at: item.fire, kind: "last", text: item.draw.line, minute: minute, why: "last",
                                            lot: .init(id: item.draw.id, sent: true, chance: item.draw.chance))
                return (rung: rung, sendDrawn: sendDrawn)
            }
            if lastDrawn != nil {
                let draws = memory.lastDraws, shown = memory.lastShown, order = memory.lastOrder
                ElderRecord.remember { $0.lastDraws = draws; $0.lastShown = shown; $0.lastOrder = order }
            }
            if let lastRung = lastRung, lastRung.sendDrawn { V13Analytics.lastCallDrawn(lastRung.rung) }
            let last: (Date, UNNotificationRequest)? = lastDrawn.flatMap { item in
                let line = ElderLastCall.line(item.draw.line).map(word) ?? ElderScript.notice("last").map { word($0, theme: "last") }
                return line.map { (item.fire, request(for: item.fire, calendar: calendar, word: $0, title: ElderScript.ui("call.last"))) }
            }
            // iPhoneが預かる予約は64まで。あふれると、来ない日の声かけが消える。更新の知らせの分も空けておく。
            let kept = bells.prefix(max(0, 59 - calls.count)) + calls + (last.map { [$0] } ?? [])
            // 近い鐘から入れる。途中で止まっても、今日の鐘は残る。
            let planned = kept.sorted { $0.0 < $1.0 }
            let requests = planned.map { $0.1 }
            activeRequests = requests
            let activeIDs = requests.map(\.identifier)
            DecisionRecorder.shared.bindReminders(activeIDs, replacing: ours, permission: permission)
            for (fire, notification) in planned {
                guard requestedBatch == nil, DecisionRecorder.shared.account() == owner,
                      revision == ConsentStore.revision() else { break }
                guard fire > Date() else { continue }
                do { try await center.add(notification) } catch { continue }
                guard requestedBatch == nil, DecisionRecorder.shared.account() == owner,
                      revision == ConsentStore.revision(),
                      Schedule.load(for: owner) == plan else {
                    center.removePendingNotificationRequests(withIdentifiers: [notification.identifier])
                    break
                }
                if notification.identifier == last?.1.identifier {
                    // 朝昼晩の鐘ではないので、返事のない鐘としては数えない。
                    UserDefaults.standard.set(notification.identifier, forKey: lastCallKey)
                    if let lastRung = lastRung {
                        ElderRecord.remember { memory in
                            var call = lastRung.rung
                            guard memory.lots == true, let day = lastDrawn?.day,
                                  memory.lastDraws?[day]?.id == call.lot?.id,
                                  !(memory.lastCalls ?? []).contains(where: { $0.at == call.at }) else { return }
                            let unfinished = ElderRecord.activeStarts.filter(call.includes).count
                            if unfinished > 0 { call.unfinished = unfinished }
                            memory.lastCalls = (memory.lastCalls ?? []) + [call]
                        }
                    }
                } else {
                    plan.reserved.append(fire)
                    if let bell = rung[notification.identifier] {
                        ElderRecord.remember { $0.appendRung([bell], activeStarts: ElderRecord.activeStarts) }
                    }
                }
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
