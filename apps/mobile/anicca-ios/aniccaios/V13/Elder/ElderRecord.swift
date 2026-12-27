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
            .sink { [weak self] _ in Task { @MainActor in self?.reload() } }
    }

    static func dayKey(_ date: Date = Date()) -> String { PracticeView.dayFormat.string(from: date) }

    func reload() {
        days = Self.log()?.days ?? [:]
        #if DEBUG || ELDER_SCENES
        // 通しテストの写真用。いまの記録を三日前へずらし、あいだがあいた人の水がめを見せる。保存はしない。
        if UserDefaults.standard.string(forKey: "elderScene") == "broken" {
            days = Dictionary(days.compactMap { key, day in
                PracticeView.dayFormat.date(from: key)
                    .flatMap { Calendar.current.date(byAdding: .day, value: -3, to: $0) }
                    .map { (Self.dayKey($0), day) }
            }, uniquingKeysWith: { first, _ in first })
        }
        // 十二日つづけて、二日あいた人。今日はもう一つした。水がめに、つなぎ直す案内が出る。
        if UserDefaults.standard.string(forKey: "elderScene") == "mend" {
            days = Dictionary(uniqueKeysWithValues: ([0] + Array(3...14)).compactMap { back in
                Calendar.current.date(byAdding: .day, value: -back, to: Date()).map { date in
                    var day = PracticeLog.Day()
                    day.aware = 1
                    return (Self.dayKey(date), day)
                }
            })
        }
        #endif
        memory = ElderMemory.load(for: ChatClient.currentOwner())
        Self.showOutside(days)
    }

    private static func showOutside(_ days: [String: PracticeLog.Day]) {
        let key = dayKey(), today = days[key] ?? .init()
        ElderWidgetStore.save(day: key, aware: today.aware ?? 0, deeds: today.deeds ?? 0,
                              days: PracticeProgress(days: days, today: key).practiceDays)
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

    /// 記録を一つ足す。通知のボタンからも、画面からも、ここを通る。
    static func practice(_ change: (inout PracticeLog.Day) -> Void) {
        guard var log = log() else { return }
        let key = dayKey()
        var day = log.days[key] ?? .init()
        change(&day)
        log.save(day, for: key, current: AppState.shared.chatGeneration)
        showOutside(log.days)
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

    func notice() { practice { $0.aware = min(999, ($0.aware ?? 0) + 1) } }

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
            }
        }
        return missed
    }

    /// 歩きはじめてから何日目か。始めた日が1日目。
    var dayNumber: Int { ElderPath.missed(from: memory.firstDay, to: Self.dayKey()) + (memory.firstDay == Self.dayKey() ? 1 : 2) }
}

extension ElderMemory {
    private static func key(_ owner: ChatClient.Owner?) -> String? {
        PracticeLog.storageKey(for: owner).map { $0 + ".elder" }
    }

    static func load(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) -> ElderMemory {
        guard let key = key(owner), let data = defaults.data(forKey: key) else { return ElderMemory() }
        return (try? JSONDecoder().decode(ElderMemory.self, from: data)) ?? ElderMemory()
    }

    func save(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) {
        guard let key = Self.key(owner), let data = try? JSONEncoder().encode(self) else { return }
        defaults.set(data, forKey: key)
    }

    static func erase(for owner: ChatClient.Owner?, defaults: UserDefaults = .standard) {
        if let key = key(owner) { defaults.removeObject(forKey: key) }
    }
}
