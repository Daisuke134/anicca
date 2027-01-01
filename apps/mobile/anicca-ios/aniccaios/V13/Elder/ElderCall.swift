import Foundation

/// 通知の題。何日目か、今日の分がまだか、何分でできるかを、その人の記録から言う。
/// 手本はDuolingoの「まだ今日の分がない。続いている日をのばそう」。おどしや、うその締め切りは書かない。
enum ElderCall {
    /// 今日か、今日すませた人の明日だけ、何日目かが分かる。先の日は、来なかった日で変わるので言わない。
    static func day(on fire: Date, now: Date, practice: PracticeProgress.Streak, calendar: Calendar) -> Int? {
        if calendar.isDate(fire, inSameDayAs: now) { return practice.doneToday ? practice.current : practice.current + 1 }
        guard practice.doneToday, let tomorrow = calendar.date(byAdding: .day, value: 1, to: now),
              calendar.isDate(fire, inSameDayAs: tomorrow) else { return nil }
        return practice.current + 1
    }

    /// 題の番号。昼は、いつもの「気づきの鐘」。
    static func key(on fire: Date, now: Date, practice: PracticeProgress.Streak, calendar: Calendar) -> String {
        if practice.doneToday, calendar.isDate(fire, inSameDayAs: now) { return "call.done" }
        let hour = calendar.component(.hour, from: fire)
        let part = hour < 11 ? "morning" : hour < 17 ? "noon" : "evening"
        guard part != "noon", let day = day(on: fire, now: now, practice: practice, calendar: calendar), day > 1 else { return "call." + part }
        return "call.\(part).day"
    }

    static func title(on fire: Date, now: Date, practice: PracticeProgress.Streak, calendar: Calendar) -> String {
        let day = day(on: fire, now: now, practice: practice, calendar: calendar) ?? 0
        return ElderScript.ui(key(on: fire, now: now, practice: practice, calendar: calendar)).replacingOccurrences(of: "{day}", with: String(day))
    }
}
