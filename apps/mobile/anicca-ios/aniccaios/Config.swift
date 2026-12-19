import Foundation
import OSLog

enum AppConfig {
    private static let proxyBaseKey = "ANICCA_PROXY_BASE_URL"
    private static let revenueCatAPIKeyKey = "REVENUECAT_API_KEY"
    private static let revenueCatEntitlementKey = "REVENUECAT_ENTITLEMENT_ID"
    private static let revenueCatCustomerCenterKey = "REVENUECAT_CUSTOMER_CENTER_ID"
    private static let mixpanelTokenKey = "MIXPANEL_TOKEN"
    private static let logger = Logger(subsystem: "com.anicca.ios", category: "AppConfig")

    private static func infoValue(for key: String) -> String {
        guard let raw = Bundle.main.infoDictionary?[key] as? String else {
            logger.fault("Missing Info.plist key: \(key, privacy: .public)")
            fatalError("Missing Info.plist key: \(key)")
        }

        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            logger.fault("Empty Info.plist value for key: \(key, privacy: .public)")
            fatalError("Empty Info.plist value for key: \(key)")
        }
        return trimmed
    }

    static var proxyBaseURL: URL {
        if OfflineDockCapture.enabled { return URL(string: "http://127.0.0.1:9")! }
        let value = infoValue(for: proxyBaseKey)
        guard let url = URL(string: value) else {
            logger.fault("Invalid proxy base URL: \(value, privacy: .public)")
            fatalError("Invalid proxy base URL")
        }
        return url
    }

    static var realtimeSessionURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/realtime/session")
    }
    
    static var realtimeSessionStopURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/realtime/session/stop")
    }
    
    static var appleAuthURL: URL {
        proxyBaseURL.appendingPathComponent("auth/apple")
    }
    
    static var profileSyncURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/profile")
    }

    static var accountDeletionURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/account")
    }
    
    // MARK: - PostHog (notification engagement, T1207-0945)

    /// PostHog project 327882 capture key. Unlike the keys above this one is
    /// optional: a missing value only disables the two notification-engagement
    /// events, it never crashes the app. The key is a *public* client SDK key
    /// (PostHog's own docs: project API keys are shipped inside apps), and the
    /// default is the one this product already publishes. A build overrides it
    /// with the `POSTHOG_API_KEY` Info.plist entry (`POSTHOG_API_KEY` in
    /// Configs/Production.xcconfig).
    private static let postHogAPIKeyKey = "POSTHOG_API_KEY"
    private static let postHogDefaultAPIKey = "phc_Mw4K3aByYDRuAlfe55u5OYJrTwTcwhPextZjOw8z2nw"

    static var postHogAPICaptureKey: String? {
        if OfflineDockCapture.enabled { return nil }
        let override = (Bundle.main.infoDictionary?[postHogAPIKeyKey] as? String)?
            .trimmingCharacters(in: .whitespacesAndNewlines)
        // An unsubstituted `$(INFOPLIST_KEY_POSTHOG_API_KEY)` (builds whose
        // xcconfig leaves it blank) is not a key: fall back to the default.
        if let override, !override.isEmpty, !override.hasPrefix("$(") { return override }
        return postHogDefaultAPIKey
    }

    static var revenueCatAPIKey: String { infoValue(for: revenueCatAPIKeyKey) }
    static var revenueCatEntitlementId: String { infoValue(for: revenueCatEntitlementKey) }
    static var revenueCatCustomerCenterId: String { infoValue(for: revenueCatCustomerCenterKey) }
    static var mixpanelToken: String { infoValue(for: mixpanelTokenKey) }
    static var entitlementSyncURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/entitlement")
    }

    // MARK: - v0.3 Nudge / Feeling
    static var nudgeTriggerURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/nudge/trigger")
    }

    static var nudgeFeedbackURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/nudge/feedback")
    }

    // v1.6.2: Worker-sent nudges inbox (poll + ack)
    static var nudgePendingURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/nudge/pending")
    }

    static var nudgeAckURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/nudge/ack")
    }

    static var feelingStartURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/feeling/start")
    }

    static var feelingEndURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/feeling/end")
    }

    // Phase 6: LLM生成Nudge
    static var nudgeTodayURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/nudge/today")
    }

    // 1.6.3: APNs token registration + delivery fetch
    static var pushTokenRegisterURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/push/token")
    }

    // 1.11.4: authenticated foreground activity stamp (stop 7-day-inactive nudges).
    static var pushAppOpenURL: URL {
        proxyBaseURL.appendingPathComponent("mobile/push/app-open")
    }

    static func nudgeDeliveryURL(id: String) -> URL {
        proxyBaseURL.appendingPathComponent("mobile/nudge/delivery/\(id)")
    }

    // Legal
    static let termsURL = URL(string: "https://aniccaai.com/terms")!
    static let privacyURL = URL(string: "https://aniccaai.com/privacy")!

    // v1.6.0: App version for schedule map selection
    static var appVersion: String {
        Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "1.0.0"
    }

    /// Build number, sent as `$app_build` on notification events so a PostHog read
    /// can separate two builds of the same marketing version (T1212-0945).
    static var appBuild: String {
        Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "0"
    }
}
