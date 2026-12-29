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
        let title = L10n.t6(ko: "\(days)일째 이어 오고 있구나", ja: "\(days)日、つづいているね", en: days == 1 ? "1 day in a row" : "\(days) days in a row",
                            es: days == 1 ? "1 día seguido" : "\(days) días seguidos", fr: days == 1 ? "1 jour de suite" : "\(days) jours de suite",
                            de: days == 1 ? "1 Tag in Folge" : "\(days) Tage in Folge", ptBR: days == 1 ? "1 dia seguido" : "\(days) dias seguidos")
        let line = L10n.t6(ko: "오늘의 한 방울은 아직이구나. 와서 숨 한 번 쉬렴.", ja: "今日の一滴は、まだ。息をひとつ、しにおいで。", en: "No drop yet today. Come and take one breath.",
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
                        mirrored: ElderPath.keptIfComplete(day.precepts) != nil,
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
    static func practice(manualBellOn date: String? = nil, on dateKey: String? = nil, _ change: (inout PracticeLog.Day) -> Void) -> Bool {
        guard var log = log() else { return false }
        let key = date ?? dateKey ?? dayKey()
        let latest = max(key, log.days.keys.max() ?? key)
        let before = PracticeProgress(days: log.days, today: latest)
        let sevenKey = ElderMemory.sevenKey(for: ChatClient.currentOwner())
        var day = log.days[key] ?? .init()
        if date != nil, (day.aware ?? 0) >= 999 { return false }
        change(&day)
        guard log.save(day, for: key, current: AppState.shared.chatGeneration) else { return false }
        recordedSermonPractice(on: key)
        // 過去日への追記でつなぎ直しが外れても、すでに届いた七日は忘れない。
        if latest > key, before.practice.longest >= 7, let sevenKey {
            UserDefaults.standard.set(true, forKey: sevenKey)
        }
        let after = PracticeProgress(days: log.days, today: key)
        if let milestone = after.milestone(since: before, onLatestDay: latest == key),
           let sevenKey, milestone != .firstSeven || !UserDefaults.standard.bool(forKey: sevenKey),
           Self.log()?.days == log.days {
            V13Analytics.milestone(milestone)
        }
        showOutside(log.days)
        // 今日の修行を保存したら夜10時の声を止める。読めない記憶から翌日の鐘を作り直さない。
        let canSchedule = ElderMemory.read(for: ChatClient.currentOwner()) != nil
        if canSchedule || (date == nil && key == dayKey()) { ReminderPlanner.cancelLastCall() }
        if canSchedule { ReminderPlanner.scheduleNextDays() }
        return true
    }

    /// 休止や画面復帰があっても、終了時刻から開始を推定しない。識別子と開始時刻は保存・送信しない。
    private struct Sitting {
        let at: Date
        let owner: ChatClient.Owner
        let generation: UUID
    }
    private static var running: [UUID: Sitting] = [:]

    static func beginSitting(at date: Date = Date()) -> UUID? {
        guard let owner = ChatClient.currentOwner() else { return nil }
        let id = UUID()
        running[id] = Sitting(at: date, owner: owner, generation: AppState.shared.chatGeneration)
        remember { $0.beginSitting(at: date) }
        return id
    }

    static var activeStarts: [Date] {
        let owner = ChatClient.currentOwner(), generation = AppState.shared.chatGeneration
        return running.values.compactMap { $0.owner == owner && $0.generation == generation ? $0.at : nil }
    }

    static func endSitting(_ id: UUID?, seconds: Int) -> Date? {
        guard let id, let session = running.removeValue(forKey: id),
              session.owner == ChatClient.currentOwner(), session.generation == AppState.shared.chatGeneration else { return nil }
        if seconds < 30 { remember { $0.cancelSitting(at: session.at) } }
        return session.at
    }

    /// 修行を一つ終えた。「気づいた」のほかは、時刻も覚えて次の鐘に使う。座る・歩くときは実際に始めた時刻を渡す。
    static func practised(_ kind: V13Analytics.Practice, seconds: Int = 0, minutes: Int = 0, as sitting: String? = nil, start: Date = Date()) {
        V13Analytics.practiced(kind)
        let time = Calendar.current.dateComponents([.hour, .minute], from: start)
        let name = sitting.map { ["rest": "lie", "just": "open"][$0] ?? $0 } ?? (kind == .mirror ? "precepts" : kind.rawValue)
        let saved = updateMemory {
            $0.practise(at: start, day: dayKey(start), minute: (time.hour ?? 0) * 60 + (time.minute ?? 0),
                        sat: kind == .sit, kind: name, minutes: minutes)
        }
        if saved {
            if kind == .sit || kind == .walk {
                recordedSermonPractice(on: dayKey(start), session: (start, seconds, kind == .walk))
            }
            ReminderPlanner.scheduleNextDays()
        }
    }

    static func choosePlan() {
        guard !asking, let owner = ChatClient.currentOwner() else { return }
        let memory = ElderMemory.load(for: owner)
        guard memory.lots == true else { return }
        // 以前の日次の委任だけでは週の記録を送らない。
        guard let consent = memory.weekConsent else { askPlan(); return }
        guard let revision = memory.lotRevision, let joined = memory.weekJoined, dayKey() > joined else { return }
        #if targetEnvironment(simulator)
        guard ProcessInfo.processInfo.environment["V13_MANAGER_BASE_URL"] != "offline-screens" else { return }
        #endif
        let day = dayKey(), language = L10n.lang, generation = AppState.shared.chatGeneration
        if let failed = unsavedPlan, failed.generation == generation, failed.day == day { return }
        let offset = TimeZone.current.secondsFromGMT() / 60
        guard let base = ManagerConfig.baseURL, let worry = memory.worry, memory.planAsked != day,
              let requested = ElderWeek(day: day, language: language, consent: true,
                                        automatic: DailyWordPlan.current?.own == nil, hard: memory.hardDay == day),
              let days = log()?.days else { return }
        let retry = memory.weekStart == day && memory.weekLanguage == language &&
            memory.weekRetry == true && memory.weekReply == nil
        if let start = memory.weekStart, !retry, start > day || ElderPath.week(ending: day).contains(start) { return }
        guard let body = requested.request(worry: worry, utcOffset: offset, practice: { date in
            let item = days[date]
            return (item?.minutes, item?.deeds, item?.precepts ?? [:])
        }) else { return }

        // 保存を確認してから送る。通信が切れたときだけ同じ日の再取得を一度許す。
        guard updateMemory({
            $0.weekStart = day
            $0.weekLanguage = language
            $0.weekRetry = !retry
            $0.weekReply = nil
            $0.plan = nil
        }) else { return }
        let permitted: @MainActor () -> Bool = {
            guard ChatClient.currentOwner() == owner, AppState.shared.chatGeneration == generation,
                  dayKey() == day, L10n.lang == language, DailyWordPlan.current?.own == nil,
                  TimeZone.current.secondsFromGMT() / 60 == offset else { return false }
            let now = ElderMemory.load(for: owner)
            return now.lots == true && now.lotRevision == revision && now.weekConsent == consent &&
                now.weekStart == day && now.weekLanguage == language && now.worry == worry &&
                now.hardDay != day && now.planAsked != day
        }
        asking = true
        Task { @MainActor in
            defer { asking = false }
            let answer = await ChatClient(baseURL: base).requestElderPlan(body, for: owner, permitted: permitted)
            guard case let .answered(reply) = answer, permitted(),
                  let current = ElderWeek(day: dayKey(), language: L10n.lang, consent: true,
                                          automatic: DailyWordPlan.current?.own == nil, hard: false) else { return }
            guard updateMemory({
                $0.weekRetry = false
                if let reply, current.accepts(reply, requested: requested, sermons: ElderPath.sermons) {
                    $0.weekReply = reply
                }
            }) else {
                unsavedPlan = (generation, day)
                return
            }
        }
    }

    private static var asking = false
    // 返事を保存できなくても、その日の一度は使った。本人の情報や返事は残さない。
    private static var unsavedPlan: (generation: UUID, day: String)?

    /// AIの長老に、明日までの一日を考えてもらう。まかせると言った人だけ、一日一度。返事がなければ、いつもの決まりのまま。
    static func askPlan() {
        let owner = ChatClient.currentOwner(), today = dayKey(), lang = L10n.lang
        let memory = ElderMemory.load(for: owner)
        guard !asking, memory.asksPlan(on: today), DailyWordPlan.current?.own == nil, let owner, let base = ManagerConfig.baseURL else { return }
        #if targetEnvironment(simulator)
        guard ProcessInfo.processInfo.environment["V13_MANAGER_BASE_URL"] != "offline-screens" else { return }
        #endif
        let practice = current
        let days = log()?.days ?? [:]
        let kept = ElderPath.week(ending: today).compactMap { day in
            ElderPath.keptIfComplete(days[day]?.precepts ?? [:])
        }
        let known = memory.known(language: lang, day: dayNumber(memory), precepts: kept, utcOffset: TimeZone.current.secondsFromGMT() / 60)
        // 認証待ちの間に一度取り消して再びまかせた場合も、古い依頼は送らない。
        let generation = AppState.shared.chatGeneration, revision = memory.lotRevision
        if let failed = unsavedPlan, failed.generation == generation, failed.day == today { return }
        let permitted: @MainActor () -> Bool = {
            guard ChatClient.currentOwner() == owner, AppState.shared.chatGeneration == generation,
                  dayKey() == today, DailyWordPlan.current?.own == nil else { return false }
            let now = ElderMemory.load(for: owner)
            return now.lotRevision == revision && now.asksPlan(on: today)
        }
        asking = true
        Task { @MainActor in
            defer { asking = false }
            let answer = await ChatClient(baseURL: base).elderPlan(known, for: owner, permitted: permitted)
            guard case let .answered(made) = answer, permitted() else { return }
            guard updateMemory({
                $0.planAsked = today
                guard var made, made.isFit else { return }
                made.day = today
                made.lang = lang
                $0.plan = made
            }) else {
                unsavedPlan = (generation, today)
                return
            }
            unsavedPlan = nil
            guard let made, made.isFit else { return }
            V13Analytics.planned(made, practiceDays: practice.practiceDays)
            ReminderPlanner.scheduleNextDays()
        }
    }

    static func remember(_ change: (inout ElderMemory) -> Void) {
        _ = updateMemory(change)
    }

    private static func updateMemory(_ change: (inout ElderMemory) -> Void) -> Bool {
        guard let owner = ChatClient.currentOwner(), var memory = ElderMemory.read(for: owner) else { return false }
        let previous = memory.hardDay
        change(&memory)
        guard memory.save(for: owner) else { return false }
        if let day = memory.hardDay, day != previous, day == dayKey() {
            ReminderPlanner.replanBells(for: owner)
        }
        return true
    }

    func practice(on key: String? = nil, _ change: (inout PracticeLog.Day) -> Void) {
        if Self.practice(on: key, change) { reload() }
    }

    func remember(_ change: (inout ElderMemory) -> Void) {
        if Self.updateMemory(change) { reload() }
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
        if recorded { reload() }
        return recorded
    }

    /// 日誌を更新し、長老の履歴に加算する分を返す。
    func sat(seconds: Int) -> Int {
        var minutes = (journal: 0, history: 0)
        let key = Self.dayKey()
        let saved = Self.updateMemory { minutes = $0.addSit(seconds: seconds, on: key) }
        if saved {
            // 日誌の確認までは外部の表示を更新しない。
            memory = ElderMemory.load(for: ChatClient.currentOwner())
        } else {
            // 以前の端数が保存先に残る。次回も同じ端数を使わないよう、今回は確かな分だけを足す。
            let whole = max(0, seconds) / 60
            minutes = (whole, whole)
        }
        if minutes.journal > 0 {
            practice(on: key) { $0.minutes = PracticeCheckIn.adding(minutes.journal, to: $0.minutes) }
        }
        return minutes.history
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
        guard let practice = PracticeLog.storageKey(for: owner),
              finishPendingErase(practice, defaults: defaults) else { return nil }
        let key = practice + ".elder"
        var memory = ElderMemory()
        if let value = defaults.object(forKey: key) {
            guard let data = value as? Data,
                  let decoded = try? JSONDecoder().decode(ElderMemory.self, from: data) else { return nil }
            memory = decoded
        }
        // 取り消し前の記録が残っても、応答を待っていた依頼や古いくじには使わない。
        if stops.contains(key) || defaults.object(forKey: key + ".withdrawn") != nil {
            if memory.lots != false { memory.lots = false }
            memory.plan = nil
        }
        return memory
    }

    // 予備の停止印も書けない間は、この起動中だけ本人別に止める。日誌と同じ照合用の鍵だけを持つ。
    private final class Stops: @unchecked Sendable {
        private let lock = NSLock()
        private var keys: Set<String> = []
        func contains(_ key: String) -> Bool {
            lock.lock()
            defer { lock.unlock() }
            return keys.contains(key)
        }
        func set(_ key: String, _ stopped: Bool) {
            lock.lock()
            defer { lock.unlock() }
            if stopped { keys.insert(key) } else { keys.remove(key) }
        }
    }
    private static let stops = Stops()
    private static let pendingErases = Stops()
    private static let eraseMarker = Data([2]) // [1] は委任の取り消しだけ。

    /// 本人が選んだときだけ委任を変える。解除の保存が失敗しても、次の送信は止める。
    @discardableResult
    static func setDelegation(_ allow: Bool, for owner: ChatClient.Owner?, weekly: Bool? = nil,
                              day: String? = nil, defaults: UserDefaults = .standard) -> Bool {
        guard let key = key(owner) else { return false }
        let marker = key + ".withdrawn"
        if var memory = read(for: owner, defaults: defaults) {
            memory.lots = allow
            if allow, weekly == true, memory.weekConsent == nil {
                guard let day else { return false }
                memory.setWeek(day)
            } else if weekly == false, memory.weekConsent != nil {
                memory.setWeek(nil)
            }
            if !allow { memory.plan = nil }
            if memory.write(key, defaults: defaults) {
                if defaults.object(forKey: marker) != nil {
                    defaults.removeObject(forKey: marker)
                    guard defaults.object(forKey: marker) == nil else { return false }
                }
                stops.set(key, false)
                return true
            }
        }
        if (!allow || weekly == false) && !pendingErases.contains(key) {
            stops.set(key, true)
            defaults.set(Data([1]), forKey: marker)
        }
        return false
    }

    @discardableResult
    func save(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) -> Bool {
        // 通知の計画など、表示用の初期値を受け取った経路からも上書きしない。
        guard let key = Self.key(owner), let current = Self.read(for: owner, defaults: defaults) else { return false }
        // 取り消し前に読み込んだ写しから古い委任を復活させない。
        guard lots == current.lots, weekConsent == current.weekConsent,
              lots != true || lotRevision == current.lotRevision else { return false }
        return write(key, defaults: defaults)
    }

    private func write(_ key: String, defaults: UserDefaults) -> Bool {
        guard let data = try? JSONEncoder().encode(self) else { return false }
        defaults.set(data, forKey: key)
        return defaults.data(forKey: key) == data
    }

    fileprivate static func sevenKey(for owner: ChatClient.Owner?) -> String? {
        PracticeLog.storageKey(for: owner).map { $0 + ".reachedSeven" }
    }

    static func finishPendingErase(_ practice: String, defaults: UserDefaults) -> Bool {
        let key = practice + ".elder"
        guard pendingErases.contains(key) || defaults.data(forKey: key + ".withdrawn") == eraseMarker
        else { return true }
        return clearMemory(practice, defaults)
    }

    private static func clearMemory(_ practice: String, _ defaults: UserDefaults) -> Bool {
        let key = practice + ".elder", marker = key + ".withdrawn"
        let keys = [practice, practice + ".closed", practice + ".reachedSeven", key]
        // 一つでも削除できなければ、その本人の日誌と委任の両方を再利用しない。
        pendingErases.set(key, true)
        defaults.set(eraseMarker, forKey: marker)
        for item in keys where defaults.object(forKey: item) != nil { defaults.removeObject(forKey: item) }
        guard keys.allSatisfy({ defaults.object(forKey: $0) == nil }) else { return false }
        defaults.removeObject(forKey: marker)
        guard defaults.object(forKey: marker) == nil else { return false }
        pendingErases.set(key, false)
        stops.set(key, false)
        return true
    }

    static func erase(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) {
        if let practice = PracticeLog.storageKey(for: owner) { _ = clearMemory(practice, defaults) }
    }
}
