import Foundation

/// 端末内の任意の練習。前の画面が別の本人や新しく始めた記録を上書きしないよう、保存前に読み直す。
@MainActor
struct OnePracticeStore {
    enum State: Equatable {
        case unavailable, damaged, ready(OnePractice.Goal), active(OnePractice)
        case pausePending, erasePending
    }

    enum EraseTarget: Codable, Equatable {
        case practice(UUID), damaged(String)
    }

    // 目標や回答の写しは残さない。休止した時刻だけは再試行しても進めない。
    struct Stop: Codable, Equatable {
        let target: EraseTarget
        let pausedAt: Date?    // 消去なら nil
    }

    private var damagedKey: String?
    private var displayedStop: Stop?

    var eraseTarget: EraseTarget? {
        guard current else { return nil }
        switch snapshot {
        case .active(let practice): return .practice(practice.id)
        case .damaged: return damagedKey.map { .damaged($0) }
        default: return nil
        }
    }

    private var pending: Stop? {
        guard let key, let target = eraseTarget else { return nil }
        guard let data = PracticeLog.unsavedStops[key] ?? defaults.data(forKey: key + ".stopping") else { return nil }
        if let stop = try? JSONDecoder().decode(Stop.self, from: data) {
            return stop.target == target ? stop : nil
        }
        // 本人の一括消去が失敗した場合は、その時に残った保存内容とだけ照合する。
        guard let saved = defaults.object(forKey: key), let fingerprint = PracticeLog.practiceFingerprint(saved),
              data == Data(fingerprint.utf8) else { return nil }
        return Stop(target: target, pausedAt: nil)
    }

    private mutating func block(_ stop: Stop, key: String) {
        displayedStop = stop
        guard let data = try? JSONEncoder().encode(stop) else { return }
        PracticeLog.saveStop(data, key: key, defaults: defaults)
        notify()
    }

    private mutating func clearStop(_ key: String) {
        PracticeLog.unsavedStops[key] = nil
        defaults.removeObject(forKey: key + ".stopping")
        displayedStop = pending
        notify()
    }

    private func notify() {
        DispatchQueue.main.async { NotificationCenter.default.post(name: PracticeLog.onePracticeChanged, object: nil) }
    }

    private var snapshot: State = .unavailable
    private var current: Bool {
        generation == AppState.shared.chatGeneration && key != nil && key == Self.currentKey()
    }
    var stopToRetry: Stop? { current ? (displayedStop ?? pending) : nil }

    var state: State {
        guard current else { return .unavailable }
        guard let stop = stopToRetry else { return snapshot }
        return stop.pausedAt == nil ? .erasePending : .pausePending
    }
    private let defaults: UserDefaults
    private let generation: UUID
    private let key: String?

    private static func currentKey() -> String? {
        PracticeLog.storageKey(for: ChatClient.currentOwner()).map { $0 + PracticeLog.onePracticeSuffix }
    }

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        generation = AppState.shared.chatGeneration
        key = Self.currentKey()
        reload()
    }

    mutating func reload() {
        defer { displayedStop = pending }
        damagedKey = nil
        guard current, let key else {
            snapshot = .unavailable
            return
        }
        guard let saved = defaults.object(forKey: key) else {
            let last = ElderMemory.load(for: ChatClient.currentOwner(), defaults: defaults).hardPrecept
            snapshot = .ready(last == "cloud" ? .alcohol : .aware)
            return
        }
        guard let data = saved as? Data,
              let practice = try? JSONDecoder().decode(OnePractice.self, from: data), practice.isValid else {
            // 同じ人の別の壊れた記録にも古い消去確認を使わない。元データは複製しない。
            damagedKey = PracticeLog.practiceFingerprint(saved)
            snapshot = .damaged
            return
        }
        snapshot = .active(practice)
    }

    private mutating func unchangedKey() -> String? {
        let previous = state
        reload()
        return state == previous && state != .unavailable ? key : nil
    }

    mutating func start(_ goal: OnePractice.Goal, now: Date) {
        guard let key = unchangedKey(), state == .ready(goal) else { return }
        save(OnePractice(goal: goal, now: now), key: key)
    }

    mutating func markShown(id: UUID, day: Int, now: Date, onFailure: () -> Void) {
        reload()
        guard let key, case .active(var practice) = state,
              practice.markShown(id: id, day: day, now: now) else { return }
        if !save(practice, key: key) { onFailure() }
    }

    @discardableResult
    mutating func update(_ change: (inout OnePractice) -> Bool) -> Bool {
        let previous = state
        reload()
        guard let key, case .active(let seen) = previous, case .active(var practice) = state,
              practice.id == seen.id else { return false }
        let original = practice.id, wasPaused = practice.paused, unchanged = practice == seen
        guard change(&practice), practice.id == original,
              unchanged || (!wasPaused && practice.paused) else { return false }
        if save(practice, key: key) { return true }
        if !wasPaused, practice.paused, eraseTarget == .practice(original) {
            block(Stop(target: .practice(original), pausedAt: practice.updatedAt), key: key)
        }
        return false
    }

    @discardableResult
    private mutating func save(_ practice: OnePractice, key: String) -> Bool {
        guard current, practice.isValid, let data = try? JSONEncoder().encode(practice) else { return false }
        defaults.set(data, forKey: key)
        reload()
        let persisted = current && snapshot == .active(practice)
        if persisted { notify() }
        return persisted
    }

    mutating func erase(confirmed target: EraseTarget?) {
        reload()
        guard let target, let key, eraseTarget == target else { return }
        defaults.removeObject(forKey: key)
        reload()
        if case .ready = snapshot {
            clearStop(key)
        } else if eraseTarget == target {
            block(Stop(target: target, pausedAt: nil), key: key)
        }
    }

    mutating func retryStop(confirmed requested: Stop?) {
        reload()
        guard let key, let stop = pending, stop == requested else { return }
        guard let at = stop.pausedAt else {
            erase(confirmed: stop.target)
            return
        }
        guard case .active(var practice) = snapshot,
              practice.paused || practice.setPaused(true, id: practice.id, now: at) else { return }
        if save(practice, key: key) { clearStop(key) }
    }
}
