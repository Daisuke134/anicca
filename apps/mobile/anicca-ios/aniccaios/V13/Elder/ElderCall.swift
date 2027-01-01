import Foundation

/// 通知の題。何日目か、何のワークか、何分でできるかを、その人の記録から言う。題で言ったワークは、押すとそのまま始まる。
/// 手本はDuolingoの「まだ今日の分がない。続いている日をのばそう」。おどしや、うその締め切りは書かない。
enum ElderCall {
    /// 通知が連れてくるワーク。題と、押したあとの画面は、どちらもこれで決まる。
    enum Work: String {
        /// 今日の説法 / 長さを選んですわる / いますぐ1分すわる / 歩く / 善いこと / その場で気づく
        case talk, sit, minute, walk, deed, aware
        /// アプリを開いて始めるワーク。「気づいた」だけで終わらせない。
        var opensApp: Bool { self != .aware }
    }

    static func work(_ word: String, hour: Int) -> Work {
        let id = word.hasPrefix("ui.push.") ? String(word.dropFirst(8)) : word
        if id == "plan" || id.hasPrefix("sermon.") { return .talk }
        if id.hasPrefix("seat") { return .sit }
        if id.hasPrefix("nudge.") { return .deed }
        if id == "bell.walk" { return .walk }
        if hour < 11 { return .sit }
        return hour < 17 ? .aware : .minute
    }

    /// 今日か、今日すませた人の明日だけ、何日目かが分かる。先の日は、来なかった日で変わるので言わない。
    static func day(on fire: Date, now: Date, practice: PracticeProgress.Streak, calendar: Calendar) -> Int? {
        if calendar.isDate(fire, inSameDayAs: now) { return practice.doneToday ? practice.current : practice.current + 1 }
        guard practice.doneToday, let tomorrow = calendar.date(byAdding: .day, value: 1, to: now),
              calendar.isDate(fire, inSameDayAs: tomorrow) else { return nil }
        return practice.current + 1
    }

    /// 題の番号。
    static func key(_ work: Work, on fire: Date, now: Date, practice: PracticeProgress.Streak, calendar: Calendar) -> String {
        // 今日の分がすんだ人の夜は、もうすわらせない。ふり返るだけ。
        if work == .minute, practice.doneToday, calendar.isDate(fire, inSameDayAs: now) { return "call.done" }
        guard [.talk, .sit, .minute].contains(work), let day = day(on: fire, now: now, practice: practice, calendar: calendar), day > 1,
              !(practice.doneToday && calendar.isDate(fire, inSameDayAs: now)) else { return "call." + work.rawValue }
        return "call.\(work.rawValue).day"
    }

    static func title(_ work: Work, on fire: Date, now: Date, practice: PracticeProgress.Streak, calendar: Calendar) -> String {
        let day = day(on: fire, now: now, practice: practice, calendar: calendar) ?? 0
        return ElderScript.ui(key(work, on: fire, now: now, practice: practice, calendar: calendar)).replacingOccurrences(of: "{day}", with: String(day))
    }
}
