import Foundation

/// 端末に残すのは、どの節目まで見せたか、質問・購入案内を出した日、送った問いの番号と送った時のIDだけ。答えは残さない。
struct ElderRelief: Codable, Equatable {
    private var lastMilestone = 0
    private var shownDay: String?
    var moneyDay: String?
    /// 本人が「送ってよい」を押した問い → その時のID。取り消す時に使う。
    private var sent: [String: String]?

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

    var hasSent: Bool { sent?.isEmpty == false }

    func sent(as id: String) -> [String] { (sent ?? [:]).filter { $0.value == id }.keys.sorted() }

    mutating func recordSent(_ question: String, as id: String) { sent = (sent ?? [:]).merging([question: id]) { _, new in new } }

    mutating func forgetSent(as id: String) { sent = sent?.filter { $0.value != id } }

    enum Answer: String, CaseIterable {
        case lighter, little, same, heavier
    }

    /// 画面内だけの状態。答えずに閉じた時も、次のタップは受け取らない。
    struct Response {
        private(set) var answer: Answer?
        private(set) var isClosed = false
        private(set) var isSettled = false

        mutating func submit(_ choice: Answer?) -> Bool {
            guard !isClosed else { return false }
            isClosed = true
            answer = choice
            return true
        }

        /// 「送ってよい」を押した時だけ、送る答えを一度だけ返す。聞いた後にIDが変わっていたら返さない。
        mutating func settle(send: Bool, offeredID: String?, currentID: String?) -> Answer? {
            guard let answer, !isSettled else { return nil }
            isSettled = true
            return send && offeredID != nil && offeredID == currentID ? answer : nil
        }
    }
}
