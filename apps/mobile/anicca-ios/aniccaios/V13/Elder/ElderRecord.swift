import ActivityKit
import Combine
import Foundation

/// 今日の記録と、長老が覚えたこと。記録は PracticeLog、覚えたことは ElderMemory に、どちらもこの端末に置く。押した答えと修行の種類は計測にも送る。
@MainActor
final class ElderRecord: ObservableObject {
    @Published private(set) var days: [String: PracticeLog.Day] = [:]
    @Published private(set) var memory = ElderMemory()

    private var subscription: AnyCancellable?

    init() {
        reload()
        subscription = NotificationCenter.default.publisher(for: PracticeLog.changed)
            .sink { [weak self] _ in Task { @MainActor in self?.reload(ifChanged: true) } }
    }

    static func dayKey(_ date: Date = Date()) -> String { PracticeView.dayFormat.string(from: date) }

    func reload(ifChanged: Bool = false) {
        let stored = Self.log()?.days ?? [:]
        let personal = ElderMemory.load(for: ChatClient.currentOwner())
        // PracticeLog can post a change even if the write did not stick.
        if ifChanged, stored == days, personal == memory { return }
        days = stored
        #if DEBUG || ELDER_SCENES
        // 通しテストの写真用。いまの記録を四日前へずらし、あいだがあいた人の水がめを見せる。保存はしない。
        if UserDefaults.standard.string(forKey: "elderScene") == "broken" {
            days = Dictionary(days.compactMap { key, day in
                PracticeView.dayFormat.date(from: key)
                    .flatMap { Calendar.current.date(byAdding: .day, value: -4, to: $0) }
                    .map { (Self.dayKey($0), day) }
            }, uniquingKeysWith: { first, _ in first })
        }
        // 十二日つづけた人。mend は三日あいて今日ひとつした人、rest は昨日だけ休んだ人、island は今日がまだの人。seven は七日目。
        let made = ["mend": [0] + Array(4...15), "rest": [0] + Array(2...12), "seven": Array(0...6), "island": Array(1...12)][UserDefaults.standard.string(forKey: "elderScene") ?? ""]
        if let made {
            days = Dictionary(uniqueKeysWithValues: made.compactMap { back in
                Calendar.current.date(byAdding: .day, value: -back, to: Date()).map { date in
                    var day = PracticeLog.Day()
                    day.aware = 1
                    return (Self.dayKey(date), day)
                }
            })
        }
        #endif
        memory = personal
        Self.showOutside(days)
    }

    private static func showOutside(_ days: [String: PracticeLog.Day]) {
        let key = dayKey(), today = days[key] ?? .init()
        let progress = PracticeProgress(days: days, today: key)
        ElderWidgetStore.save(day: key, aware: today.aware ?? 0, deeds: today.deeds ?? 0, days: progress.practiceDays,
                              practice: progress.practice)
        showRow(progress.practice, on: key)
    }

    /// カメラの横とロック画面の、つづく日。修行したら消す。
    private static func showRow(_ practice: PracticeProgress.Streak, on day: String) {
        if practice.doneToday || practice.current == 0 {
            Task { for row in Activity<ElderRowAttributes>.activities { await row.end(nil, dismissalPolicy: .immediate) } }
            return
        }
        let key = "v13.elder.rowShown"
        var hour = Calendar.current.component(.hour, from: Date())
        var shown = UserDefaults.standard.string(forKey: key) == day
        #if DEBUG || ELDER_SCENES
        if UserDefaults.standard.string(forKey: "elderScene") == "island" { hour = 20; shown = !Activity<ElderRowAttributes>.activities.isEmpty }
        #endif
        guard ElderPath.showsRow(row: practice.current, doneToday: false, hour: hour, shown: shown),
              ActivityAuthorizationInfo().areActivitiesEnabled else { return }
        let days = practice.current
        let title = L10n.t6(ja: "\(days)日、つづいているね", en: days == 1 ? "1 day in a row" : "\(days) days in a row",
                            es: days == 1 ? "1 día seguido" : "\(days) días seguidos", fr: days == 1 ? "1 jour de suite" : "\(days) jours de suite",
                            de: days == 1 ? "1 Tag in Folge" : "\(days) Tage in Folge", ptBR: days == 1 ? "1 dia seguido" : "\(days) dias seguidos")
        let line = L10n.t6(ja: "今日の一滴は、まだ。息をひとつ、しにおいで。", en: "No drop yet today. Come and take one breath.",
                           es: "Hoy aún no hay gota. Ven a respirar una vez.", fr: "Pas encore de goutte aujourd’hui. Viens respirer une fois.",
                           de: "Heute noch kein Tropfen. Komm, nimm einen Atemzug.", ptBR: "Ainda sem gota hoje. Venha respirar uma vez.")
        let midnight = Calendar.current.date(byAdding: .day, value: 1, to: Calendar.current.startOfDay(for: Date()))
        // 前の日の表示が残っていたら、先に消す。アプリを開いていない時は出せないので、出せた日だけ覚える。
        let old = Activity<ElderRowAttributes>.activities
        Task { for row in old { await row.end(nil, dismissalPolicy: .immediate) } }
        if (try? Activity.request(attributes: ElderRowAttributes(title: title, line: line),
                                  content: .init(state: .init(days: days), staleDate: midnight))) != nil {
            UserDefaults.standard.set(day, forKey: key)
        }
    }

    private static func log() -> PracticeLog? {
        PracticeLog(owner: ChatClient.currentOwner(), generation: AppState.shared.chatGeneration)
    }

    var day: PracticeLog.Day { days[Self.dayKey()] ?? .init() }

    var today: ElderPath.Today {
        ElderPath.Today(aware: day.aware ?? 0, minutes: day.minutes ?? 0, deeds: day.deeds ?? 0,
                        mirrored: (0..<5).allSatisfy { day.precepts[$0] != nil },
                        heard: memory.sermonDay == Self.dayKey())
    }

    var progress: PracticeProgress { PracticeProgress(days: days, today: Self.dayKey()) }

    static var current: PracticeProgress { PracticeProgress(days: log()?.days ?? [:], today: dayKey()) }

    static var marks: [ElderPath.Mark] {
        let days = log()?.days ?? [:], progress = current
        return ElderPath.marks(practiceDays: progress.practiceDays, longest: progress.practice.longest,
                               aware: days.values.reduce(0) { $0 + ($1.aware ?? 0) })
    }

    /// 記録を一つ足す。通知のボタンからも、画面からも、ここを通る。
    @discardableResult
    static func practice(manualBellOn date: String? = nil, _ change: (inout PracticeLog.Day) -> Void) -> Bool {
        // PracticeLog treats a non-Data value as an absent log.
        if date != nil, let key = PracticeLog.storageKey(for: ChatClient.currentOwner()),
           let value = UserDefaults.standard.object(forKey: key), !(value is Data) { return false }
        guard var log = log() else { return false }
        let key = date ?? dayKey()
        var day = log.days[key] ?? .init()
        if date != nil, (day.aware ?? 0) >= 999 { return false }
        change(&day)
        log.save(day, for: key, current: AppState.shared.chatGeneration)
        // The manual bell needs a persisted notice before it can count or offer a sit.
        if date != nil, Self.log()?.days[key] != day { return false }
        showOutside(log.days)
        // Rescheduling reads and writes ElderMemory. Leave an unreadable record intact.
        if date != nil, ElderMemory.read(for: ChatClient.currentOwner()) == nil { return true }
        // 修行した日に、夜10時の声をかけない。先に取り消してから、次の日の分を作り直す。
        ReminderPlanner.cancelLastCall()
        ReminderPlanner.scheduleNextDays()
        return true
    }

    /// 修行を一つ終えた。「気づいた」のほかは、時刻も覚えて次の鐘に使う。`seconds` は座った・歩いた長さで、始めた時刻を出すため。
    static func practised(_ kind: V13Analytics.Practice, seconds: Int = 0, as sitting: String? = nil) {
        V13Analytics.practiced(kind)
        let start = Date().addingTimeInterval(-Double(seconds))
        let time = Calendar.current.dateComponents([.hour, .minute], from: start)
        let name = sitting.map { ["rest": "lie", "just": "open"][$0] ?? $0 } ?? (kind == .mirror ? "precepts" : kind.rawValue)
        remember { $0.practise(at: start, day: dayKey(start), minute: (time.hour ?? 0) * 60 + (time.minute ?? 0), sat: kind == .sit, kind: name, minutes: max(kind == .sit || kind == .walk ? 1 : 0, seconds / 60)) }
        ReminderPlanner.scheduleNextDays()
    }

    private static var asking = false

    /// AIの長老に、明日までの一日を考えてもらう。まかせると言った人だけ、一日一度。返事がなければ、いつもの決まりのまま。
    static func askPlan() {
        let owner = ChatClient.currentOwner(), today = dayKey(), lang = L10n.lang
        let memory = ElderMemory.load(for: owner)
        guard !asking, memory.asksPlan(on: today), DailyWordPlan.current?.own == nil, owner != nil, let base = ManagerConfig.baseURL else { return }
        #if targetEnvironment(simulator)
        guard ProcessInfo.processInfo.environment["V13_MANAGER_BASE_URL"] != "offline-screens" else { return }
        #endif
        let practice = current
        let kept = ElderPath.week(ending: today).compactMap { log()?.days[$0]?.precepts }.filter { !$0.isEmpty }.map { $0.values.filter { $0 }.count }
        let known = memory.known(language: lang, day: dayNumber(memory), precepts: kept, utcOffset: TimeZone.current.secondsFromGMT() / 60)
        asking = true
        Task { @MainActor in
            defer { asking = false }
            let answer = await ChatClient(baseURL: base).elderPlan(known)
            // つながらなかった時だけ、次に開いた時にもう一度たずねる。待つ間に、まかせるのをやめた人には使わない。
            guard case let .answered(made) = answer, ChatClient.currentOwner() == owner,
                  ElderMemory.load(for: owner).asksPlan(on: today) else { return }
            remember {
                $0.planAsked = today
                guard var made, made.isFit else { return }
                made.day = today
                made.lang = lang
                $0.plan = made
            }
            guard let made, made.isFit else { return }
            V13Analytics.planned(made, practiceDays: practice.practiceDays)
            ReminderPlanner.scheduleNextDays()
        }
    }

    static func remember(_ change: (inout ElderMemory) -> Void) {
        let owner = ChatClient.currentOwner()
        var memory = ElderMemory.load(for: owner)
        change(&memory)
        memory.save(for: owner)
    }

    func practice(_ change: (inout PracticeLog.Day) -> Void) {
        Self.practice(change)
        reload()
    }

    func remember(_ change: (inout ElderMemory) -> Void) {
        Self.remember(change)
        reload()
    }

    func rememberBell(_ change: (inout ElderMemory) -> Void) {
        guard let owner = ChatClient.currentOwner(), var saved = ElderMemory.read(for: owner) else { return }
        change(&saved)
        saved.save(for: owner)
        memory = ElderMemory.load(for: owner)
    }

    @discardableResult
    func notice(on date: String? = nil) -> Bool {
        let recorded = Self.practice(manualBellOn: date) { $0.aware = min(999, ($0.aware ?? 0) + 1) }
        if recorded || date == nil { reload() }
        return recorded
    }

    func sat(seconds: Int) {
        var minutes = 0
        let key = Self.dayKey()
        remember { minutes = $0.addSit(seconds: seconds, on: key) }
        if minutes > 0 { practice { $0.minutes = PracticeCheckIn.adding(minutes, to: $0.minutes) } }
    }

    /// 開いた日を残し、最後に来た日から何日空いたかを返す。
    func arrive() -> Int {
        let key = Self.dayKey()
        let missed = ElderPath.missed(from: memory.lastDay, to: key)
        if memory.lastDay != key || memory.firstDay == nil {
            remember {
                $0.lastDay = key
                if $0.firstDay == nil { $0.firstDay = key }
                $0.came(on: key)
            }
        }
        return missed
    }

    /// 歩きはじめてから何日目か。始めた日が1日目。
    var dayNumber: Int { Self.dayNumber(memory) }

    private static func dayNumber(_ memory: ElderMemory) -> Int {
        ElderPath.missed(from: memory.firstDay, to: dayKey()) + (memory.firstDay == dayKey() ? 1 : 2)
    }
}

extension ElderMemory {
    private static func key(_ owner: ChatClient.Owner?) -> String? {
        PracticeLog.storageKey(for: owner).map { $0 + ".elder" }
    }

    static func load(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) -> ElderMemory {
        read(for: owner, defaults: defaults) ?? ElderMemory()
    }

    fileprivate static func read(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) -> ElderMemory? {
        guard let key = key(owner) else { return nil }
        guard let value = defaults.object(forKey: key) else { return ElderMemory() }
        guard let data = value as? Data else { return nil }
        return try? JSONDecoder().decode(ElderMemory.self, from: data)
    }

    func save(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) {
        guard let key = Self.key(owner), let data = try? JSONEncoder().encode(self) else { return }
        defaults.set(data, forKey: key)
    }

    static func erase(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) {
        if let key = key(owner) { defaults.removeObject(forKey: key) }
    }
}
