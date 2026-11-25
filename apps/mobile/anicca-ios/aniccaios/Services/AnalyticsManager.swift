import Foundation
import Mixpanel
import PostHog
import StoreKit
import OSLog

/// アプリ全体のアナリティクスを管理するシングルトン
/// Jake Mor's Tip #1: "Most important metric is App Install → Paywall View"
@MainActor
final class AnalyticsManager {
    static let shared = AnalyticsManager()
    private let logger = Logger(subsystem: "com.anicca.ios", category: "Analytics")
    
    private init() {}
    
    // MARK: - Configuration
    
    func configure() {
        let token = AppConfig.mixpanelToken
        // Shared spec (kpi-churn-event-spec-2026-11-11 §3.2): never
        // initialize with an empty token, and register the app_id /
        // app_environment super properties on every event so per-app
        // and production-only aggregation keeps working. This mirrors
        // the shared AnalyticsManager already shipped in STUDIO CHERIE
        // (rp47-cherie-wt). Until this fix, Anicca's own manager sent
        // events with no app_id / app_environment at all, while the
        // shipped builds and the other family apps do attach them —
        // rebuilding from this source would have silently broken the
        // production funnel filters (Issue #46 aggregation default).
        guard !token.isEmpty else {
            logger.error("Mixpanel token is empty — analytics disabled")
            return
        }
        // trackAutomaticEvents: false (公式推奨 - クライアントサイドの自動イベントは信頼性が低い)
        Mixpanel.initialize(token: token, trackAutomaticEvents: false)

        let instance = Mixpanel.mainInstance()
        instance.registerSuperProperties([
            "app_id": Bundle.main.bundleIdentifier ?? "ai.anicca.app.ios",
            "app_environment": Self.appEnvironment,
            "app_version": Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "unknown",
            "build": Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "unknown",
            "platform": "ios",
            "os_version": Self.osVersion,
            "language": Locale.preferredLanguages.first ?? Locale.current.identifier,
            "country": (Locale.current as NSLocale).object(forKey: .countryCode) as? String ?? "unknown",
        ])

        // ログを常時有効化（Debug/Release両方でイベント送信を確認可能）
        instance.loggingEnabled = true

        logger.info("Mixpanel initialized")
    }

    /// Spec §3.2 environment derivation (same rule as the shared
    /// family AnalyticsManager): simulator / sandbox / production,
    /// derived from the App Store receipt.
    static var appEnvironment: String {
        #if targetEnvironment(simulator)
        return "simulator"
        #else
        return Bundle.main.appStoreReceiptURL?.lastPathComponent == "sandboxReceipt" ? "sandbox" : "production"
        #endif
    }

    private static var osVersion: String {
        let v = ProcessInfo.processInfo.operatingSystemVersion
        return "\(v.majorVersion).\(v.minorVersion).\(v.patchVersion)"
    }
    
    /// ユーザーIDを設定（ログイン時に呼び出し）
    func identify(userId: String) {
        Mixpanel.mainInstance().identify(distinctId: userId)
        logger.info("Mixpanel identified user: \(userId, privacy: .private(mask: .hash))")
    }
    
    /// ユーザープロファイル情報を設定
    func setUserProperties(_ properties: [String: MixpanelType]) {
        Mixpanel.mainInstance().people.set(properties: properties)
    }
    
    /// 単一のユーザープロパティを設定
    /// - Parameters:
    ///   - key: プロパティキー（例: "acquisition_source", "gender"）
    ///   - value: プロパティ値
    func setUserProperty(_ key: String, value: MixpanelType) {
        Mixpanel.mainInstance().people.set(properties: [key: value])
        logger.debug("Set user property: \(key, privacy: .public)")
    }
    
    /// ログアウト時にリセット
    func reset() {
        Mixpanel.mainInstance().reset()
        logger.info("Mixpanel reset")
    }
    
    // MARK: - Event Tracking
    
    /// 汎用イベントトラッキング
    func track(_ event: AnalyticsEvent, properties: [String: MixpanelType]? = nil) {
        Mixpanel.mainInstance().track(event: event.rawValue, properties: properties)
        logger.debug("Tracked event: \(event.rawValue, privacy: .public)")
    }
    
    /// PostHog event tracking (A/B test layer — runs alongside Mixpanel)
    func trackPostHog(_ eventName: String, properties: [String: Any]? = nil) {
        PostHogSDK.shared.capture(eventName, properties: properties)
        logger.debug("PostHog captured: \(eventName, privacy: .public)")
    }

    // MARK: - Convenience Methods

    /// トライアル開始
    func trackTrialStarted(productId: String) {
        track(.trialStarted, properties: [
            "product_id": productId
        ])
    }
    
    /// 購入完了
    func trackPurchaseCompleted(productId: String, revenue: Double) {
        track(.purchaseCompleted, properties: [
            "product_id": productId,
            "revenue": revenue
        ])
        
        // Revenue tracking
        Mixpanel.mainInstance().people.trackCharge(amount: revenue)

        // Purchase は RevenueCat → Singular → TikTok SAN で自動送信（二重カウント防止）
        updateSKANConversionValue(3)
    }

    /// ペイウォール表示
    func trackPaywallViewed() {
        track(.paywallShown)
        track(.paywallPlanSelectionViewed)
        updateSKANConversionValue(2)
    }

    /// SKAdNetwork conversion value 更新
    func updateSKANConversionValue(_ value: Int) {
        if #available(iOS 16.1, *) {
            let coarse: SKAdNetwork.CoarseConversionValue = value >= 3 ? .high : value >= 1 ? .medium : .low
            SKAdNetwork.updatePostbackConversionValue(value, coarseValue: coarse) { error in
                if let error { self.logger.error("SKAN update failed: \(error.localizedDescription)") }
            }
        } else if #available(iOS 15.4, *) {
            SKAdNetwork.updatePostbackConversionValue(value) { error in
                if let error { self.logger.error("SKAN update failed: \(error.localizedDescription)") }
            }
        }
        logger.debug("SKAN conversion value updated: \(value)")
    }
    
    /// 音声セッション開始
    func trackSessionStarted(habitType: String, customHabitId: String? = nil) {
        var props: [String: MixpanelType] = ["habit_type": habitType]
        if let customId = customHabitId {
            props["custom_habit_id"] = customId
        }
        track(.sessionStarted, properties: props)
    }
    
    /// 音声セッション完了
    func trackSessionCompleted(habitType: String, durationSeconds: Int) {
        track(.sessionCompleted, properties: [
            "habit_type": habitType,
            "duration_seconds": durationSeconds
        ])
    }
}

// MARK: - Analytics Events

enum AnalyticsEvent: String {
    // App
    case appOpened = "app_opened"

    // Onboarding funnel (v3 — spec-185 Bible-compliant 20-step)
    case onboardingStarted = "onboarding_started"
    case onboardingWelcomeCompleted = "onboarding_welcome_completed"
    case onboardingStrugglesCompleted = "onboarding_struggles_completed"
    case onboardingStruggleDepthCompleted = "onboarding_struggle_depth_completed"
    case onboardingGoalsCompleted = "onboarding_goals_completed"
    case onboardingInsightCompleted = "onboarding_insight_completed"
    case onboardingValuePropCompleted = "onboarding_valueprop_completed"
    case onboardingNotificationsCompleted = "onboarding_notifications_completed"
    case onboardingCompleted = "onboarding_completed"
    case onboardingStepAdvanced = "onboarding_step_advanced"
    case onboardingStepBack = "onboarding_step_back"
    case tinderPainCardAgreed = "tinder_pain_card_agreed"
    case tinderPainCardDismissed = "tinder_pain_card_dismissed"
    case shareCompleted = "share_completed"
    case ratingPromptShown = "rating_prompt_shown"
    case ratingPromptYesTapped = "rating_prompt_yes_tapped"
    case ratingPromptNoTapped = "rating_prompt_no_tapped"
    case ratingStoreReviewRequested = "rating_store_review_requested"
    case feedbackFormSubmitted = "feedback_form_submitted"
    case feedbackFormSkipped = "feedback_form_skipped"

    // Paywall funnel
    case paywallShown = "paywall_shown"
    case paywallPrimerViewed = "paywall_primer_viewed"
    case paywallPlanSelectionViewed = "paywall_plan_selection_viewed"
    case onboardingPaywallCustomerInfoResult = "onboarding_paywall_customer_info_result"
    case onboardingPaywallOfferingLoadResult = "onboarding_paywall_offering_load_result"
    case onboardingPaywallPurchased = "onboarding_paywall_purchased"
    case onboardingPaywallDismissedFree = "onboarding_paywall_dismissed_free"

    // Subscription
    case trialStarted = "trial_started"
    case trialCancelled = "trial_cancelled"
    case purchaseCompleted = "purchase_completed"
    case subscriptionRenewed = "subscription_renewed"
    case subscriptionCancelled = "subscription_cancelled"

    // Voice Session
    case sessionStarted = "session_started"
    case sessionCompleted = "session_completed"
    case sessionFailed = "session_failed"

    // Habits
    case habitCreated = "habit_created"
    case habitDeleted = "habit_deleted"
    case habitNotificationTapped = "habit_notification_tapped"

    // Engagement
    case talkTabOpened = "talk_tab_opened"
    case settingsOpened = "settings_opened"

    // Nudge
    case nudgeTapped = "nudge_tapped"
    case nudgeIgnored = "nudge_ignored"
    case nudgePositiveFeedback = "nudge_positive_feedback"
    case nudgeNegativeFeedback = "nudge_negative_feedback"
    case nudgeScheduled = "nudge_scheduled"
}
