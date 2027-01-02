import Combine
import Foundation

/// Owner-scoped persistence for Sit Together and Friend Streak (Buddhist edition).
/// Mirrors OnePracticeStore & PracticeLog: scoped per owner, guarded by chatGeneration,
/// synced automatically with PracticeLog completions, and erased on account deletion.
@MainActor
final class SanghaStore: ObservableObject {
    @Published private(set) var board: FriendStreakBoard?
    @Published private(set) var myDoneToday: Bool = false

    private let defaults: UserDefaults
    private var generation: UUID
    private var key: String?
    private var cancellables: Set<AnyCancellable> = []

    static func storageKey(for owner: ChatClient.Owner?) -> String? {
        PracticeLog.storageKey(for: owner).map { $0 + PracticeLog.sanghaSuffix }
    }

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        self.generation = AppState.shared.chatGeneration
        self.key = Self.storageKey(for: ChatClient.currentOwner())
        reload()

        NotificationCenter.default.publisher(for: PracticeLog.changed)
            .receive(on: DispatchQueue.main)
            .sink { [weak self] _ in self?.syncFromPracticeLog() }
            .store(in: &cancellables)

        NotificationCenter.default.publisher(for: PracticeLog.sanghaChanged)
            .receive(on: DispatchQueue.main)
            .sink { [weak self] _ in self?.reload() }
            .store(in: &cancellables)
    }

    func reload(owner: ChatClient.Owner? = nil,
                currentGeneration: UUID? = nil,
                today: String? = nil) {
        let activeOwner = owner ?? ChatClient.currentOwner()
        let activeGeneration = currentGeneration ?? AppState.shared.chatGeneration
        let activeToday = today ?? ElderRecord.dayKey()
        generation = activeGeneration
        key = Self.storageKey(for: activeOwner)
        guard let key else {
            board = nil
            myDoneToday = false
            return
        }

        var loaded: FriendStreakBoard
        if let data = defaults.data(forKey: key),
           let decoded = try? JSONDecoder().decode(FriendStreakBoard.self, from: data) {
            loaded = decoded
        } else {
            loaded = FriendStreakBoard(myCode: FriendStreakBoard.generateCode())
            persist(loaded, forKey: key, notify: false)
        }

        let doneToday = Self.readDoneToday(owner: activeOwner, generation: activeGeneration, defaults: defaults, today: activeToday)
        myDoneToday = doneToday
        if doneToday {
            let before = loaded
            loaded.recordMyPractice(day: activeToday)
            if loaded != before {
                persist(loaded, forKey: key, notify: false)
            }
        }
        board = loaded
    }

    func syncFromPracticeLog(today: String? = nil) {
        let activeToday = today ?? ElderRecord.dayKey()
        guard let key, var current = board, generation == AppState.shared.chatGeneration else {
            reload(today: activeToday)
            return
        }
        let doneToday = Self.readDoneToday(owner: ChatClient.currentOwner(), generation: generation, defaults: defaults, today: activeToday)
        myDoneToday = doneToday
        guard doneToday else { return }
        let before = current
        current.recordMyPractice(day: activeToday)
        if current != before {
            board = current
            persist(current, forKey: key, notify: false)
        }
    }

    @discardableResult
    func addOrUpdateFriend(rawCode: String, name: String = "", friendDoneDay: String? = nil, today: String? = nil) -> FriendStreakBoard.AddResult {
        let activeToday = today ?? ElderRecord.dayKey()
        guard let key, var current = board else { return .invalidCode }
        let result = current.addOrUpdateFriend(
            rawCode: rawCode,
            name: name,
            friendDoneDay: friendDoneDay,
            myDoneDay: myDoneToday ? activeToday : nil
        )
        switch result {
        case .added, .updated:
            board = current
            persist(current, forKey: key, notify: true)
        case .invalidCode, .selfCode, .full:
            break
        }
        return result
    }

    @discardableResult
    func importLink(_ link: SanghaLink, today: String? = nil) -> FriendStreakBoard.AddResult? {
        guard case let .friendInvite(code, name, day, done) = link else { return nil }
        return addOrUpdateFriend(rawCode: code, name: name, friendDoneDay: done ? day : nil, today: today ?? ElderRecord.dayKey())
    }

    func recordFriendPractice(code: String, day: String? = nil) {
        let activeDay = day ?? ElderRecord.dayKey()
        guard let key, var current = board else { return }
        if current.recordFriendPractice(code: code, day: activeDay) {
            board = current
            persist(current, forKey: key, notify: true)
        }
    }

    func markRejoiced(code: String, day: String? = nil) {
        let activeDay = day ?? ElderRecord.dayKey()
        guard let key, var current = board else { return }
        if current.markRejoiced(code: code, day: activeDay) {
            board = current
            persist(current, forKey: key, notify: true)
        }
    }

    func markNudged(code: String, day: String? = nil) {
        let activeDay = day ?? ElderRecord.dayKey()
        guard let key, var current = board else { return }
        if current.markNudged(code: code, day: activeDay) {
            board = current
            persist(current, forKey: key, notify: true)
        }
    }

    func removeFriend(code: String) {
        guard let key, var current = board else { return }
        if current.removeFriend(code: code) {
            board = current
            persist(current, forKey: key, notify: true)
        }
    }

    func recordTogetherSit(day: String? = nil) {
        let activeDay = day ?? ElderRecord.dayKey()
        guard let key, var current = board else { return }
        current.recordTogetherSit(day: activeDay)
        myDoneToday = true
        board = current
        persist(current, forKey: key, notify: true)
    }

    func updateMyName(_ name: String) {
        guard let key, var current = board else { return }
        current.myName = FriendStreakBoard.sanitizeName(name)
        board = current
        persist(current, forKey: key, notify: true)
    }

    private func persist(_ value: FriendStreakBoard, forKey key: String, notify: Bool) {
        guard let data = try? JSONEncoder().encode(value) else { return }
        defaults.set(data, forKey: key)
        if notify {
            DispatchQueue.main.async {
                NotificationCenter.default.post(name: PracticeLog.sanghaChanged, object: nil)
            }
        }
    }

    private static func readDoneToday(owner: ChatClient.Owner?, generation: UUID, defaults: UserDefaults, today: String) -> Bool {
        guard let log = PracticeLog(owner: owner, generation: generation, defaults: defaults) else { return false }
        return PracticeProgress(days: log.days, today: today).practice.doneToday
    }
}
