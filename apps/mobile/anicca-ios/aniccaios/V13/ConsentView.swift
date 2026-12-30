import SwiftUI
import UserNotifications

/// AIへの送信の同意(ガイドライン 5.1.2)。1.13.0 はAIへ何も送らないので、同意の画面も出さない。
/// 送る機能を戻す時は、先に同意の画面を戻す。同意が無い限り、送信のコードは動かない。
enum ConsentStore {
    static let key = "anicca.ai.consent.v1"
    private static let revisionKey = key + ".revision"
    static var agreed: Bool { UserDefaults.standard.bool(forKey: key) }

    /// Discard a late previously-authorized read even if consent was granted again.
    /// This session marker contains no answer, profile, or account ID.
    static func revision(_ defaults: UserDefaults = .standard) -> String {
        defaults.string(forKey: revisionKey) ?? "legacy"
    }

    static func agree(_ defaults: UserDefaults = .standard) {
        if !defaults.bool(forKey: key) { defaults.set(UUID().uuidString, forKey: revisionKey) }
        defaults.set(true, forKey: key)
    }
    /// メニューから同意を取り消したとき用(次に開いたとき同意画面に戻る)
    static func revoke(_ defaults: UserDefaults = .standard) {
        defaults.removeObject(forKey: key)
        defaults.set(UUID().uuidString, forKey: revisionKey)
    }
}
