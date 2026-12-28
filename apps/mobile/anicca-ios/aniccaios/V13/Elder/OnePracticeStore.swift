import Foundation

/// 端末内の任意の練習。前の画面が別の本人や新しく始めた記録を上書きしないよう、保存前に読み直す。
@MainActor
struct OnePracticeStore {
    enum State: Equatable {
        case unavailable, damaged, ready(OnePractice.Goal), active(OnePractice)
    }

    private var snapshot: State = .unavailable
    private var current: Bool {
        generation == AppState.shared.chatGeneration && key != nil && key == Self.currentKey()
    }
    var state: State { current ? snapshot : .unavailable }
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

    @discardableResult
    mutating func update(_ change: (inout OnePractice) -> Bool) -> Bool {
        guard let key = unchangedKey(), case .active(var practice) = state else { return false }
        let original = practice.id
        guard change(&practice), practice.id == original else { return false }
        return save(practice, key: key)
    }

    @discardableResult
    private mutating func save(_ practice: OnePractice, key: String) -> Bool {
        guard current, practice.isValid, let data = try? JSONEncoder().encode(practice) else { return false }
        defaults.set(data, forKey: key)
        reload()
        return state == .active(practice)
    }

    mutating func erase() {
        guard let key = unchangedKey() else { return }
        defaults.removeObject(forKey: key)
        reload()
    }
}
