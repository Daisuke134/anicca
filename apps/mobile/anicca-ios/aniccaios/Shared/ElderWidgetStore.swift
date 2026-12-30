import Foundation
#if canImport(WidgetKit)
import WidgetKit
#endif

/// 時計の下とホーム画面の小さな表示へ、今日の数とつづく日だけを渡す。読む側は AniccaWidget/ElderCounts.swift。
enum ElderWidgetStore {
    static func save(day: String, aware: Int, deeds: Int, days: Int, practice: PracticeProgress.Streak,
                     in store: UserDefaults = AppGroup.userDefaults) {
        let next: [String: Any] = ["day": day, "aware": aware, "deeds": deeds, "days": days,
                                   "row": practice.current, "done": practice.doneToday, "stands": practice.stands]
        if let last = store.dictionary(forKey: "elder.widget"), NSDictionary(dictionary: last).isEqual(to: next) { return }
        store.set(next, forKey: "elder.widget")
        #if canImport(WidgetKit)
        WidgetCenter.shared.reloadTimelines(ofKind: "AniccaWidget")
        #endif
    }
}
