import Foundation
import SwiftUI
import Mixpanel
import StoreKit
import OSLog
import RevenueCat

/// アプリ全体のアナリティクスを管理するシングルトン
/// Jake Mor's Tip #1: "Most important metric is App Install → Paywall View"
@MainActor
final class AnalyticsManager {
    static let shared = AnalyticsManager()
    private let logger = Logger(subsystem: "com.anicca.ios", category: "Analytics")
    private let purchaseObservations = PurchaseObservationLedger()
    private var sessionID: String { screenVisits.sessionID }
    private var screenVisits = ScreenVisitLedger()
    private var onboardingAbandonment = OnboardingAbandonmentTracker()

    /// Missing legacy/sender metadata is explicit, never a fabricated propensity.
    func trackInterventionDelivered(deliveryId: String, messageId: String, candidateIDs: [String]?, assignedProbability: Double?, source: String, at date: Date, attemptID: UUID? = nil) {
        var payload = Self.interventionDeliveryProperties(
            deliveryId: deliveryId, messageId: messageId, candidateIDs: candidateIDs,
            assignedProbability: assignedProbability, source: source, at: date
        )
        if let attemptID { payload["attempt_id"] = attemptID.uuidString }
        track(.interventionDelivered, properties: payload)
    }

    static func interventionDeliveryProperties(deliveryId: String, messageId: String, candidateIDs: [String]?, assignedProbability: Double?, source: String, at date: Date) -> [String: MixpanelType] {
        var properties: [String: MixpanelType] = [
            "delivery_id": deliveryId, "message_id": messageId,
            "candidate_ids": candidateIDs ?? [], "source": source,
            "delivered_at": Int(date.timeIntervalSince1970 * 1_000),
        ]
        if let assignedProbability, assignedProbability.isFinite,
           assignedProbability > 0, assignedProbability <= 1 {
            properties["assigned_probability"] = assignedProbability
        }
        properties["assignment_metadata_available"] = candidateIDs?.contains(messageId) == true && properties["assigned_probability"] != nil
        return properties
    }

    private var verifiedStore: String?
    private var identifiedID: String?
    private var launchEvents: [(AnalyticsEvent, [String: MixpanelType], PlanPermission?)]?

    // Kept in memory only. Never put account or permission metadata in the event.
    private struct PlanPermission: Equatable {
        let owner: ChatClient.Owner
        let generation: UUID
        let revision: UUID?
    }

    private static func planPermission(_ properties: [String: MixpanelType]) -> PlanPermission? {
        guard let owner = ChatClient.currentOwner(), DailyWordPlan.current?.own == nil else { return nil }
        let memory = ElderMemory.load(for: owner), today = ElderRecord.dayKey()
        guard let plan = ElderPath.planned(memory, on: today, lang: L10n.lang),
              plan.isFit, plan.day == today, plan.planID == (properties["plan_id"] as? String) else { return nil }
        return PlanPermission(owner: owner, generation: AppState.shared.chatGeneration, revision: memory.lotRevision)
    }

    private static func needsStore(_ event: AnalyticsEvent, _ p: [String: MixpanelType]) -> Bool {
        event == .elderPlan || event == .elderOffer || event == .elderPractice || event == .elderAnswer || p["plan_id"] != nil
    }

    static let elderBuildResolved = Notification.Name("anicca.elder.buildResolved")
    private(set) var checkingElderBuild = false

    private var validationCandidate: String? {
        #if DEBUG || targetEnvironment(simulator)
        return nil
        #else
        return Self.elderTrialSHA(Bundle.main.infoDictionary ?? [:])
        #endif
    }

    func beginLaunchMeasurement() {
        checkingElderBuild = validationCandidate != nil
        launchEvents = []
    }

    func resolveStoreEnvironment() async {
        defer {
            if checkingElderBuild {
                checkingElderBuild = false
                NotificationCenter.default.post(name: Self.elderBuildResolved, object: nil)
            }
        }
        defer { flushLaunchEvents() }
        #if !DEBUG && !targetEnvironment(simulator)
        guard #available(iOS 16.0, *),
              let result = try? await AppTransaction.shared,
              case .verified(let transaction) = result else { return }
        if transaction.environment == .production { verifiedStore = "production" }
        if transaction.environment == .sandbox { verifiedStore = "sandbox" }
        if transaction.environment == .production {
            firstDownloadDay = Self.downloadDay(transaction.originalPurchaseDate)
        }
        #endif
    }

    private static let testerAccount = "analytics.ranTestBuild"
    private var firstDownloadDay: String?
    private lazy var ranTestBuild = KeychainService.load(account: Self.testerAccount) != nil

    /// Apple keeps the first download date across reinstalls and updates, so it tells a new person from a returning one.
    static func downloadDay(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = TimeZone(identifier: "UTC")
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter.string(from: date)
    }

    static func audience(ranTestBuild: Bool, firstDownloadDay: String?) -> [String: MixpanelType] {
        var values: [String: MixpanelType] = ["ran_test_build": ranTestBuild]
        if let firstDownloadDay { values["first_download_day"] = firstDownloadDay }
        return values
    }

    /// A phone that once ran a TestFlight or review build stays marked after it moves to the App Store build.
    private func rememberTestBuild(_ environment: String) {
        guard environment == "sandbox", !ranTestBuild else { return }
        ranTestBuild = true
        try? KeychainService.save(Data([1]), account: Self.testerAccount)
    }

    static func analyticsEnvironment(receiptName: String?, verifiedStore: String?, simulator: Bool) -> String {
        if simulator { return "simulator" }
        if receiptName == "sandboxReceipt" || verifiedStore == "sandbox" { return "sandbox" }
        return verifiedStore == "production" ? "production" : "unknown"
    }

    static func validationSHA(environment: String, value: Any?) -> String? {
        guard environment == "simulator" || environment == "sandbox",
              let sha = value as? String, sha.utf8.count == 40,
              sha.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else { return nil }
        return sha
    }

    /// 一般のTestFlightにもSHAが入る。参加者向けの一つの署名済みビルドに限る。
    static func elderTrialSHA(_ info: [String: Any]) -> String? {
        guard let sha = validationSHA(environment: "sandbox", value: info["AniccaValidationSHA"]),
              let version = info["CFBundleShortVersionString"] as? String,
              let build = info["CFBundleVersion"] as? String,
              !version.isEmpty, !build.isEmpty,
              info["AniccaElderReliefTrial"] as? String == "\(version):\(build):\(sha)" else { return nil }
        return sha
    }

    /// 振り返りの試験は、Appleが検証したサンドボックスと指定の版がそろった時だけ。
    var elderTestBuild: String? {
        guard verifiedStore == "sandbox", let candidate = validationCandidate,
              case let .member(owner)? = ChatClient.currentOwner(),
              identifiedID == owner, Mixpanel.mainInstance().distinctId == owner else { return nil }
        return candidate
    }

    private var context: [String: MixpanelType] {
        #if targetEnvironment(simulator)
        let simulator = true
        #else
        let simulator = false
        #endif
        let environment = Self.analyticsEnvironment(
            receiptName: Bundle.main.appStoreReceiptURL?.lastPathComponent,
            verifiedStore: verifiedStore,
            simulator: simulator
        )
        var values: [String: MixpanelType] = [
            "app_id": "ai.anicca.app.ios",
            "app_version": AppConfig.appVersion,
            "app_build": Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "unknown",
            "app_environment": environment,
            "flow_version": "adaptive-onboarding-v2",
            "session_id": sessionID,
            "language": AppState.shared.effectiveLanguage.rawValue,
            "locale": Locale.current.identifier,
            "device_region_code": Locale.current.region?.identifier ?? "unknown",
            "storefront_country_code": AppState.shared.currentStorefrontCountryCode ?? "unknown",
        ]
        rememberTestBuild(environment)
        values.merge(Self.audience(ranTestBuild: ranTestBuild, firstDownloadDay: firstDownloadDay)) { _, new in new }
        if let sha = Self.validationSHA(environment: environment, value: Bundle.main.object(forInfoDictionaryKey: "AniccaValidationSHA")) {
            values["validation_sha"] = sha
        }
        return values
    }
    
    private init() {}
    
    // MARK: - Configuration
    
    func configure() {
        let token = AppConfig.mixpanelToken
        // trackAutomaticEvents: false (公式推奨 - クライアントサイドの自動イベントは信頼性が低い)
        Mixpanel.initialize(token: token, trackAutomaticEvents: false)
        
        // イベントpayloadを端末ログへ出力しない。
        Mixpanel.mainInstance().loggingEnabled = false
        
        logger.info("Mixpanel initialized")
    }
    
    /// ユーザーIDを設定（ログイン時に呼び出し）
    func identify(userId: String) {
        flushLaunchEvents()
        identifiedID = userId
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
        flushLaunchEvents()
        identifiedID = nil
        Mixpanel.mainInstance().reset()
        screenVisits.resetSession()
        logger.info("Mixpanel reset")
    }
    
    // MARK: - Event Tracking
    
    /// 汎用イベントトラッキング
    func track(_ event: AnalyticsEvent, properties: [String: MixpanelType]? = nil) {
        var merged = properties ?? [:]
        merged.removeValue(forKey: "validation_sha")
        merged.merge(context) { _, contextValue in contextValue }
        if (merged["flow"] as? String) == "v13" ||
            (merged["flow_id"] as? String)?.hasPrefix("v13-") == true {
            merged["flow_version"] = "v13"
        }
        // Linked offers and starts reuse their own event ID. Results refer to a different event.
        let link = event == .elderOffer ? "exposure_id" : event == .elderScene ? "practice_id" : nil
        merged["event_id"] = link.flatMap { merged[$0] as? String } ?? UUID().uuidString
        merged["event_timestamp"] = Int(Date().timeIntervalSince1970 * 1_000)
        var permission: PlanPermission?
        if event == .elderPlan || merged["plan_id"] != nil {
            guard let current = Self.planPermission(merged) else { return }
            permission = current
        }
        if let count = launchEvents?.count, count >= 32, Self.needsStore(event, merged) { return }
        if let count = launchEvents?.count, count < 32, Self.isLaunchMeasurement(event, merged) {
            // The SDK otherwise records the time of the flush, which can be seconds later.
            merged["time"] = merged["event_timestamp"]
            launchEvents?.append((event, merged, permission))
            return
        }
        if Self.needsStore(event, merged), merged["app_environment"] as? String == "unknown" { return }
        if event == .elderMilestone, merged["app_environment"] as? String == "unknown" { return }
        Mixpanel.mainInstance().track(event: event.rawValue, properties: merged)
        logger.debug("Tracked event: \(event.rawValue, privacy: .public)")
    }

    private static func isLaunchMeasurement(_ event: AnalyticsEvent, _ p: [String: MixpanelType]) -> Bool {
        if event == .interventionDelivered { return p["source"] as? String == "v13_chat" }
        guard p["flow_version"] as? String == "v13" else { return false }
        if event == .elderMilestone { return p["app_environment"] as? String == "unknown" }
        switch event {
        case .firstObservedOpen, .onboardingStarted, .onboardingStepViewed, .onboardingStepCompleted,
             .onboardingCompleted, .onboardingPaywallArrived, .screenViewed, .screenExited,
             .paywallStageViewed, .onboardingPaywallDismissedFree,
             .elderShareTapped, .elderSharePresented, .elderShareCompleted,
             .elderPlan, .elderOffer, .elderPractice, .elderAnswer, .elderScene, .elderWork, .elderLastCall, .elderLastCallDrawn,
             .talkTabOpened, .sessionStarted, .sessionCompleted, .chatAttemptStarted, .chatAttemptFinished,
             .chatReplyLatency, .chatReplyFailed, .chatLimitShown, .chatLimitPlansTapped:
            return true
        default: return false
        }
    }

    private func flushLaunchEvents() {
        guard let pending = launchEvents else { return }
        launchEvents = nil
        let store = context
        for (event, original, permission) in pending {
            if Self.needsStore(event, original), store["app_environment"] as? String == "unknown" { continue }
            if let permission, Self.planPermission(original) != permission { continue }
            var properties = original
            properties["app_environment"] = store["app_environment"]
            properties["validation_sha"] = store["validation_sha"]
            properties["ran_test_build"] = store["ran_test_build"]
            properties["first_download_day"] = store["first_download_day"]
            if event == .elderMilestone, store["app_environment"] as? String == "unknown" { continue }
            if event == .firstObservedOpen {
                guard let environment = store["app_environment"] as? String, environment != "unknown" else { continue }
                UserDefaults.standard.set(true, forKey: V13Analytics.firstObservedOpenKey)
            }
            Mixpanel.mainInstance().track(event: event.rawValue, properties: properties)
        }
    }

    func trackScreenViewed(screenID: AnalyticsScreenID, flowID: String, screenInstanceID: String = UUID().uuidString) {
        let enteredAt = Date()
        let entry = screenVisits.enter(
            screenID: screenID.rawValue,
            screenInstanceID: screenInstanceID,
            flowID: flowID,
            at: enteredAt
        )
        guard case .entered(let previousExit) = entry else { return }
        if let previousExit { trackScreenExit(previousExit) }

        recordScreenView(screenID: screenID.rawValue, flowID: flowID, screenInstanceID: screenInstanceID)
    }

    private func recordScreenView(screenID: String, flowID: String, screenInstanceID: String) {
        let properties: [String: MixpanelType] = [
            "screen_id": screenID,
            "screen_instance_id": screenInstanceID,
            "flow_id": flowID,
            "flow_version": "adaptive-onboarding-v2",
        ]
        track(.screenViewed, properties: properties)
        if screenID == AnalyticsScreenID.paywall.rawValue {
            track(.paywallShown, properties: properties)
            updateSKANConversionValue(2)
        }
    }

    func trackScreenViewedIfNeeded(screenID: AnalyticsScreenID, flowID: String) {
        guard screenVisits.currentVisit?.screenID != screenID.rawValue
                || screenVisits.currentVisit?.flowID != flowID else { return }
        trackScreenViewed(screenID: screenID, flowID: flowID)
    }

    func trackScreenExited(nextScreenID: String, screenInstanceID: String? = nil) {
        guard let exit = screenVisits.exit(
            nextScreenID: nextScreenID,
            screenInstanceID: screenInstanceID,
            at: Date()
        ) else { return }
        trackScreenExit(exit)
    }

    private func trackScreenExit(_ exit: ScreenVisitLedger.Exit) {
        track(.screenExited, properties: [
            "screen_id": exit.screenID,
            "screen_instance_id": exit.screenInstanceID,
            "flow_id": exit.flowID,
            "next_screen_id": exit.nextScreenID,
            "observed_duration_ms": exit.observedDurationMS,
        ])
    }

    // MARK: - Onboarding funnel (answer-carrying completion + abandonment)

    /// Arms the abandonment tracker for the step that just became visible.
    /// Called from OnboardingFlowView.recordStepView alongside the
    /// existing step-viewed events.
    func noteOnboardingStepViewed(step: OnboardingStep, flowID: String) {
        onboardingAbandonment.beginStep(
            stepID: AnalyticsScreenID.onboarding(step).rawValue,
            stepIndex: step.rawValue,
            flowID: flowID
        )
    }

    /// `onboarding_step_completed` with the step's answer attached.
    ///
    /// Every step view saves its answer into `AppState.personalizationProfile`
    /// *before* calling `next()`, so the profile read here already holds the
    /// answer for the completing step. The payload carries `answer_ids`
    /// (selected choice IDs from the snapshot vocabulary — a birth date is
    /// only ever the kind token `date_provided`, the free-text name only
    /// `provided` / `unknown`) and the same IDs are set as a Mixpanel user
    /// property, so the funnel can be broken down by answer and joined to
    /// paywall / purchase outcomes per person.
    func trackOnboardingStepCompleted(step: OnboardingStep, profile: PersonalizationProfile, flowID: String = "onboarding") {
        let screenID = AnalyticsScreenID.onboarding(step)
        let payload = OnboardingAnalytics.stepCompletedPayload(
            step: step, screenID: screenID.rawValue, flowID: flowID, profile: profile)
        track(.onboardingStepCompleted, properties: [
            "step_id": payload.stepID,
            "step_index": payload.stepIndex,
            "flow_id": payload.flowID,
            "answer_ids": payload.answerIDs,
            "answer_axis": payload.answerAxis,
        ])
        for property in OnboardingAnalytics.userProperties(for: step, profile: profile) {
            setUserProperty(property.key, value: property.answerIDs)
        }
        onboardingAbandonment.markCompleted()
    }

    /// `onboarding_step_abandoned`, sent exactly once per step visit when
    /// the app leaves the foreground with onboarding unfinished.
    ///
    /// Wired from both lifecycle surfaces so neither is a single point of
    /// failure — OnboardingFlowView's `scenePhase` change and
    /// AppDelegate's `applicationDidEnterBackground` — and the tracker
    /// dedupes the two firings of the same transition. Termination is
    /// covered by the background firing: iOS gives no reliable
    /// will-terminate callback for a suspended app, so the background
    /// event is the deterministic abandonment point.
    /// Returns true when an event was actually sent (for tests / logs).
    @discardableResult
    func trackOnboardingAbandonedIfNeeded() -> Bool {
        guard let payload = onboardingAbandonment.abandonmentPayloadIfNeeded() else { return false }
        track(.onboardingStepAbandoned, properties: [
            "step_id": payload.stepID,
            "step_index": payload.stepIndex,
            "flow_id": payload.flowID,
        ])
        // The process may be suspended right after backgrounding; flush so
        // the abandon event is not left sitting in the on-device queue.
        Mixpanel.mainInstance().flush()
        return true
    }

    /// Backgrounding is not a user exit; keep the screen so foreground can start a fresh visit.
    func suspendCurrentScreenVisit() {
        screenVisits.suspend()
    }

    func resumeCurrentScreenVisit() {
        guard let visit = screenVisits.resume(at: Date(), screenInstanceID: UUID().uuidString) else { return }
        recordScreenView(screenID: visit.screenID, flowID: visit.flowID, screenInstanceID: visit.screenInstanceID)
    }

    // MARK: - Convenience Methods

    /// トライアル開始
    func trackTrialStarted(productId: String, flowID: String, attemptID: UUID) {
        track(.trialStarted, properties: [
            "product_id": productId,
            "flow_id": flowID,
            "purchase_attempt_id": attemptID.uuidString,
        ])
    }

    func trackPurchasePreflight(productID: String, flowID: String, attemptID: UUID, blockedReason: String? = nil) {
        var properties: [String: MixpanelType] = [
            "product_id": productID,
            "flow_id": flowID,
            "purchase_attempt_id": attemptID.uuidString,
        ]
        if let blockedReason {
            properties["reason"] = blockedReason
            track(.purchaseBlocked, properties: properties)
        } else {
            track(.purchaseRequested, properties: properties)
        }
    }

    /// 購入開始。product_id だけでは分析側で「どのプランのカードが押されたか」を
    /// 即座に読めなかった (2026-11-10 ファネル分析の計装欠陥) ため、パッケージ・
    /// プラン種別・オファリング・トライアル有無を明示プロパティとして併記する。
    func trackPurchaseStarted(package: Package, offeringID: String?, flowID: String, attemptID: UUID, trialPresentation: PaywallTrialPresentation?) {
        var properties: [String: MixpanelType] = [
            "product_id": package.storeProduct.productIdentifier,
            "package_id": package.identifier,
            "plan_name": Self.planName(for: package.packageType),
            "offering_id": offeringID ?? "unknown",
            "has_trial": package.storeProduct.introductoryDiscount?.paymentMode == .freeTrial,
            "trial_presentation": trialPresentation?.rawValue ?? "unknown",
            "flow_id": flowID,
            "purchase_attempt_id": attemptID.uuidString,
        ]
        if let billing = PaywallDisclosure.billingPrice(package.storeProduct.price, currency: package.storeProduct.currencyCode) {
            properties["price_micros"] = billing.micros
            properties["currency_code"] = billing.code
        }
        track(.purchaseStarted, properties: properties)
    }

    /// プラン種別を分析で読める安定した文字列にする。
    static func planName(for packageType: PackageType) -> String {
        switch packageType {
        case .annual: return "annual"
        case .monthly: return "monthly"
        case .weekly: return "weekly"
        case .lifetime: return "lifetime"
        case .sixMonth: return "six_month"
        case .threeMonth: return "three_month"
        case .twoMonth: return "two_month"
        case .custom: return "custom"
        default: return "unknown"
        }
    }

    /// RevenueCat Experiment の露出。割当 Offering が確定し、そのゲートで
    /// ペイウォールが実際に表示された時点で1回だけ発火する。
    /// これまで AnalyticsEvent に対応する送信呼び出しが存在せず、
    /// HARD-PAYWALL-20261108 の A/B 判定が Mixpanel 側で不能だった。
    func trackExperimentExposure(offeringIdentifier: String?, gateVariant: PaywallGateVariant, flowID: String) {
        track(.experimentExposure, properties: [
            "experiment_id": PaywallGateVariant.experimentIdentifier,
            "variant": gateVariant.rawValue,
            "offering_id": offeringIdentifier ?? "unknown",
            "paywall_gate_variant": gateVariant.rawValue,
            "flow_id": flowID,
        ])
        Purchases.shared.trackCustomPaywallImpression()
    }

    func trackPurchaseResult(_ result: String, productID: String, flowID: String, attemptID: UUID, errorCode: String? = nil) {
        var properties: [String: MixpanelType] = [
            "product_id": productID,
            "result": result,
            "flow_id": flowID,
            "purchase_attempt_id": attemptID.uuidString,
        ]
        if let errorCode { properties["error_code"] = errorCode }
        track(.purchaseResult, properties: properties)
    }

    func trackRestoreStarted(source: String, flowID: String) {
        track(.restoreStarted, properties: ["source": source, "flow_id": flowID])
    }

    func trackRestoreResult(_ result: String, source: String, flowID: String, errorCode: String? = nil) {
        var properties: [String: MixpanelType] = ["result": result, "flow_id": flowID]
        properties["source"] = source
        if let errorCode { properties["error_code"] = errorCode }
        track(.restoreResult, properties: properties)
    }
    
    /// 購入完了
    func observePurchase(package: Package, transaction: StoreTransaction?, customerInfo: CustomerInfo, flowID: String, attemptID: UUID) {
        guard purchaseObservations.record(transaction?.transactionIdentifier) else {
            trackPurchaseResult("unverified", productID: package.storeProduct.productIdentifier,
                                flowID: flowID, attemptID: attemptID)
            return
        }
        let entitlement = customerInfo.entitlements[AppConfig.revenueCatEntitlementId]
        let matchesProduct = entitlement?.productIdentifier == package.storeProduct.productIdentifier
        let isActive = matchesProduct && entitlement?.isActive == true
        let isTrial = isActive && entitlement?.periodType == .trial
        var properties: [String: MixpanelType] = [
            "product_id": package.storeProduct.productIdentifier,
            "result": "success",
            "entitlement_state": isTrial ? "trial" : (isActive ? "active" : "unknown"),
            "flow_id": flowID,
            "purchase_attempt_id": attemptID.uuidString,
        ]
        if let currency = package.storeProduct.currencyCode { properties["currency"] = currency }

        track(.purchaseResult, properties: properties)
        if flowID == "onboarding" || flowID == "legacy_paywall" || flowID == "v13-onboarding" {
            track(.onboardingPaywallPurchased, properties: ["flow_id": flowID])
        }
        if isTrial { trackTrialStarted(productId: package.storeProduct.productIdentifier, flowID: flowID, attemptID: attemptID) }
        // Actual amounts/renewals/refunds are reconciled from RevenueCat and Apple.
        updateSKANConversionValue(3)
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
    case firstObservedOpen = "first_observed_open"
    case paywallStageViewed = "paywall_stage_viewed"
    case chatLimitShown = "chat_limit_shown"
    case chatLimitPlansTapped = "chat_limit_plans_tapped"
    case chatAttemptStarted = "chat_attempt_started"
    case chatAttemptFinished = "chat_attempt_finished"
    case screenViewed = "screen_viewed"
    case screenExited = "screen_exited"
    case firstAffirmationViewed = "first_affirmation_viewed"
    case personalizationApplied = "personalization_applied"
    case affirmationViewed = "affirmation_viewed"
    case affirmationDisplayEnded = "affirmation_display_ended"
    case affirmationLiked = "affirmation_liked"
    case affirmationUnliked = "affirmation_unliked"
    case screenshotShareOpened = "screenshot_share_opened"
    case screenshotShareCompleted = "screenshot_share_completed"
    case affirmationShared = "affirmation_shared"
    case notificationOpened = "notification_opened"
    case notificationReceived = "notification_received"
    case notificationRegistrationResult = "notification_registration_result"
    case notificationDestinationResolved = "notification_destination_resolved"
    case notificationPermissionRequested = "notification_permission_requested"
    case notificationPermissionResult = "notification_permission_result"
    case notificationPrimingViewed = "notification_priming_viewed"
    case interventionDelivered = "intervention_delivered"
    case nudgeDecisionMade = "nudge_decision_made"
    case purchaseRequested = "purchase_requested"
    case purchaseBlocked = "purchase_blocked"
    case purchaseStarted = "purchase_started"
    case purchaseResult = "purchase_result"
    case restoreStarted = "restore_started"
    case restoreResult = "restore_result"
    case experimentExposure = "experiment_exposure"
    case productSelected = "product_selected"
    // App
    case appOpened = "app_opened"

    // Onboarding funnel (v3 — spec-185 Bible-compliant 20-step)
    case onboardingPaywallArrived = "onboarding_paywall_arrived"
    case elderMilestone = "elder_milestone"
    case elderScene = "elder_scene_viewed"
    case elderOffer = "elder_offer"
    case elderBell = "elder_bell"
    case elderBellDrawn = "elder_bell_drawn"
    case elderLastCall = "elder_last_call"
    case elderLastCallDrawn = "elder_last_call_drawn"
    case elderPlan = "elder_plan"
    case elderShareTapped = "elder_share_tapped"
    case elderSharePresented = "elder_share_presented"
    case elderShareCompleted = "elder_share_completed"
    case elderPractice = "elder_practice"
    case elderWork = "elder_work"
    case elderAnswer = "elder_answer"
    case onboardingStarted = "onboarding_started"
    case onboardingStepCompleted = "onboarding_step_completed"
    case onboardingStepViewed = "onboarding_step_viewed"
    case onboardingStepAbandoned = "onboarding_step_abandoned"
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
    case paywallDisclosureVisible = "paywall_disclosure_visible"
    case paywallOtherPlansExpanded = "paywall_other_plans_expanded"
    case paywallPrimerViewed = "paywall_primer_viewed"
    case paywallPlanSelectionViewed = "paywall_plan_selection_viewed"
    case onboardingPaywallCustomerInfoResult = "onboarding_paywall_customer_info_result"
    case onboardingPaywallOfferingLoadResult = "onboarding_paywall_offering_load_result"
    case onboardingPaywallPurchased = "onboarding_paywall_purchased"
    case onboardingPaywallDismissedFree = "onboarding_paywall_dismissed_free"

    // Subscription
    case trialStarted = "trial_started"
    case trialCancelled = "trial_cancelled"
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

    // Chat reliability (V13): a silent spinner is a bug, so failures and reply latency are measured.
    case chatReplyLatency = "chat_reply_latency"
    case chatReplyFailed = "chat_reply_failed"

    // Nudge
    case nudgeTapped = "nudge_tapped"
    case nudgeIgnored = "nudge_ignored"
    case nudgePositiveFeedback = "nudge_positive_feedback"
    case nudgeNegativeFeedback = "nudge_negative_feedback"
    case nudgeScheduled = "nudge_scheduled"
}

enum AnalyticsScreenID: String, CaseIterable {
    case v13Home = "v13.home"
    case v13Chat = "v13.chat"
    case v13Interview = "v13.interview"
    case v13Practice = "v13.practice"
    case v13Goals = "v13.goals"
    case v13Growth = "v13.growth"
    case v13Menu = "v13.menu"
    case v13Voice = "v13.voice"
    case v13Consent = "v13.consent"
    case onboardingFocusCategories = "onboarding.focus_categories"
    case onboardingMicroPreview = "onboarding.micro_preview"
    case onboardingThemeChoice = "onboarding.theme_choice"
    case onboardingIconChoice = "onboarding.icon_choice"
    case onboardingWidgetPreview = "onboarding.widget_preview"
    case onboardingWelcome = "onboarding.welcome"
    case onboardingGoal = "onboarding.goal"
    case onboardingName = "onboarding.name"
    case onboardingBirthContext = "onboarding.birth_context"
    case onboardingMoodBaseline = "onboarding.mood_baseline"
    case onboardingBeliefThemes = "onboarding.belief_themes"
    case onboardingTone = "onboarding.tone"
    case onboardingLifeContext = "onboarding.life_context"
    case onboardingRoutineAnchors = "onboarding.routine_anchors"
    case onboardingPriorAttempts = "onboarding.prior_attempts"
    case onboardingStartReason = "onboarding.start_reason"
    case onboardingQuietHours = "onboarding.quiet_hours"
    case onboardingStressTrigger = "onboarding.stress_trigger"
    case onboardingAnxietyTarget = "onboarding.anxiety_target"
    case onboardingSelfCriticism = "onboarding.self_criticism"
    case onboardingAvoidanceTask = "onboarding.avoidance_task"
    case onboardingSleepReason = "onboarding.sleep_reason"
    case onboardingBedtime = "onboarding.bedtime"
    case onboardingWakeTime = "onboarding.wake_time"
    case onboardingPriorHelpfulness = "onboarding.prior_helpfulness"
    case onboardingPainPoints = "onboarding.pain_points"
    case onboardingStruggleFrequency = "onboarding.struggle_frequency"
    case onboardingReminderSchedule = "onboarding.reminder_schedule"
    case onboardingProcessing = "onboarding.processing"
    case onboardingFirstAffirmation = "onboarding.first_affirmation"
    case onboardingComparison = "onboarding.comparison"
    case onboardingNotifications = "onboarding.notifications"
    case paywall = "paywall"
    case retentionOffer = "paywall.retention_offer"
    case feed = "feed"
    case feedCollections = "feed.collections"
    case feedSaved = "feed.saved"
    case feedReminders = "feed.reminders"
    case feedThemes = "feed.themes"
    case feedSettings = "feed.settings"
    case settingsSubscription = "settings.subscription"

    static func onboarding(_ step: OnboardingStep) -> AnalyticsScreenID {
        switch step {
        case .focusCategories: return .onboardingFocusCategories
        case .microPreview: return .onboardingMicroPreview
        case .themeChoice: return .onboardingThemeChoice
        case .iconChoice: return .onboardingIconChoice
        case .widgetPreview: return .onboardingWidgetPreview
        case .paywall: return .paywall
        case .welcome: return .onboardingWelcome
        case .goal: return .onboardingGoal
        case .name: return .onboardingName
        case .birthContext: return .onboardingBirthContext
        case .moodBaseline: return .onboardingMoodBaseline
        case .beliefThemes: return .onboardingBeliefThemes
        case .tone: return .onboardingTone
        case .lifeContext: return .onboardingLifeContext
        case .routineAnchors: return .onboardingRoutineAnchors
        case .priorAttempts: return .onboardingPriorAttempts
        case .startReason: return .onboardingStartReason
        case .quietHours: return .onboardingQuietHours
        case .stressTrigger: return .onboardingStressTrigger
        case .anxietyTarget: return .onboardingAnxietyTarget
        case .selfCriticism: return .onboardingSelfCriticism
        case .avoidanceTask: return .onboardingAvoidanceTask
        case .sleepReason: return .onboardingSleepReason
        case .bedtime: return .onboardingBedtime
        case .wakeTime: return .onboardingWakeTime
        case .priorHelpfulness: return .onboardingPriorHelpfulness
        case .painPoints: return .onboardingPainPoints
        case .struggleFreq: return .onboardingStruggleFrequency
        case .nudgeTimes: return .onboardingReminderSchedule
        case .processing: return .onboardingProcessing
        case .planReveal: return .onboardingFirstAffirmation
        case .comparison: return .onboardingComparison
        case .notifications: return .onboardingNotifications
        }
    }
}

private struct AnalyticsScreenModifier: ViewModifier {
    let screenID: AnalyticsScreenID
    let flowID: String

    func body(content: Content) -> some View {
        content.onAppear {
            AnalyticsManager.shared.trackScreenViewedIfNeeded(screenID: screenID, flowID: flowID)
        }
    }
}

extension View {
    func analyticsScreen(_ screenID: AnalyticsScreenID, flowID: String) -> some View {
        modifier(AnalyticsScreenModifier(screenID: screenID, flowID: flowID))
    }
}
