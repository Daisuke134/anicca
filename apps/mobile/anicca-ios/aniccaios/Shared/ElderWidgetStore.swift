import Foundation
import WidgetKit

/// 時計の下とホーム画面の小さな表示へ、今日の数だけを渡す。読む側は AniccaWidget/WidgetShared.swift。
enum ElderWidgetStore {
    static func save(day: String, aware: Int, deeds: Int, days: Int, in store: UserDefaults = AppGroup.userDefaults) {
        let next: [String: Any] = ["day": day, "aware": aware, "deeds": deeds, "days": days]
        if let last = store.dictionary(forKey: "elder.widget"), NSDictionary(dictionary: last).isEqual(to: next) { return }
        store.set(next, forKey: "elder.widget")
        WidgetCenter.shared.reloadTimelines(ofKind: "AniccaWidget")
    }
}
