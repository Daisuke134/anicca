import Foundation

/// 端末に残すのは、どの節目まで見せたかと、質問・購入案内を出した日だけ。
struct ElderRelief: Codable, Equatable {
    private var lastMilestone = 0
    private var shownDay: String?
    var moneyDay: String?

    func due(day: Int, worry: String?, today: String, hardDay: String?) -> Int? {
        guard day >= 7, worry != nil, today != hardDay, today != shownDay, today != moneyDay else { return nil }
        let milestone = day >= 30 ? 30 : 7
        return milestone > lastMilestone ? milestone : nil
    }

    /// 表示の直前に、選んだ時点から日付や状態が変わっていないか確かめる。
    mutating func claim(_ milestone: Int, day: Int, worry: String?, today: String, hardDay: String?) -> Bool {
        guard due(day: day, worry: worry, today: today, hardDay: hardDay) == milestone else { return false }
        lastMilestone = milestone
        shownDay = today
        return true
    }

    func avoidsMoney(on today: String) -> Bool { shownDay == today }

    enum Answer: String, CaseIterable {
        case lighter, little, same, heavier
    }

    /// 画面内だけの状態。答えずに閉じた時も、次のタップは受け取らない。
    struct Response {
        private(set) var answer: Answer?
        private(set) var isClosed = false

        func shareable(optedIn: Bool, offeredBuild: String?, currentBuild: String?) -> Bool {
            optedIn && answer != nil && offeredBuild != nil && offeredBuild == currentBuild
        }

        mutating func submit(_ choice: Answer?) -> Bool {
            guard !isClosed else { return false }
            isClosed = true
            answer = choice
            return true
        }
    }
}
