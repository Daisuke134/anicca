import SwiftUI
import StoreKit
import RevenueCat

// MARK: - Rating Pre-Prompt (restored 2026-11-15)

/// The in-onboarding review step, restored on the user's direct order:
/// this form earned 48 App Store reviews and its removal (ca146d243,
/// replaced by a 3-open-day policy) is superseded. Placement is the
/// compliance-critical part: never on the first screen — Honne 1.0.7
/// was rejected under Guideline 5.6.3 for asking at first launch — but
/// inside onboarding, immediately after the value moment (the first
/// personalized words). OnboardingFlowView presents it after the first
/// intervention and before the feed.
struct RatingPrePromptStepView: View {
    let next: () -> Void
    @State private var awaitingReview = false

    var body: some View {
        VStack(spacing: 24) {
            Spacer()
            Text(String(localized: "onboarding_rating_title"))
                .font(.system(size: 28, weight: .bold))
                .multilineTextAlignment(.center)
                .foregroundStyle(AppTheme.Colors.label)
                .padding(.horizontal, 24)

            HStack(spacing: 4) {
                ForEach(0..<5) { _ in
                    Image(systemName: "star.fill")
                        .font(.system(size: 36))
                        .foregroundStyle(.yellow)
                }
            }

            Spacer()

            Button {
                AnalyticsManager.shared.track(.ratingPromptYesTapped)
                requestStoreReview()
            } label: {
                Text(String(localized: "rating_cta"))
                    .font(.system(size: 18, weight: .semibold))
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity).frame(height: 56)
                    .background(AppTheme.Colors.accent)
                    .clipShape(RoundedRectangle(cornerRadius: 28))
            }
            .accessibilityIdentifier("onboarding-rating-continue")
            .padding(.horizontal, 24)
            .padding(.bottom, 48)
        }
        .background(AppBackground())
        .onAppear { AnalyticsManager.shared.track(.ratingPromptShown) }
        .onReceive(NotificationCenter.default.publisher(
            for: UIApplication.didBecomeActiveNotification
        )) { _ in
            if awaitingReview {
                awaitingReview = false
                next()
            }
        }
    }

    private func requestStoreReview() {
        let launchArguments = ProcessInfo.processInfo.arguments
        // UI tests verify the step itself; the system dialog is Apple's
        // and cannot be driven by Maestro. "-uiTesting" is the living-
        // home E2E convention; the historical checks are kept alongside.
        if launchArguments.contains("UITESTING") || launchArguments.contains("-UITESTING")
            || launchArguments.contains("-uiTesting") {
            next()
            return
        }

        AnalyticsManager.shared.track(.ratingStoreReviewRequested)
        awaitingReview = true
        if let scene = UIApplication.shared.connectedScenes
            .first(where: { $0.activationState == .foregroundActive }) as? UIWindowScene {
            SKStoreReviewController.requestReview(in: scene)
        }
        // Fallback: system may suppress dialog (3x/year limit) or simulator
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
            if self.awaitingReview {
                self.awaitingReview = false
                self.next()
            }
        }
    }
}

// MARK: - Optional Paywall

struct PaywallFlowContainer: View {
    let onPurchaseSuccess: (CustomerInfo) -> Void
    let onDismiss: () -> Void
    let flowID: String
    @State private var step: PaywallStep = .planSelection
    /// Plans first (2026-12-19 P0): the paywall opens on the real RevenueCat plan
    /// cards so products load and are selectable on arrival. The former intro
    /// steps (Premium/Free entry, compare, 3-day trial reminder) sat in front of
    /// the plans; production users left there and no product load was recorded.
    /// The first run and the elder's own invitation open on the path instead
    /// (2026-12-25, owner: follow Duolingo). `paywallStage` counts where people leave.
    @State private var stage: V13Analytics.PaywallStage
    @State private var didDismiss = false
    @State private var checkedAccess = false
    @State private var isPurchasing = false
    @State private var trialDays: Int?
    /// お試しがいま始まった人にだけ、いつ何が起きるかを1枚見せてから進む。
    @State private var begun: (trial: PaywallBegunStepView.Trial, info: CustomerInfo?)?
    @EnvironmentObject private var appState: AppState

    init(onPurchaseSuccess: @escaping (CustomerInfo) -> Void, onDismiss: @escaping () -> Void,
         flowID: String = "onboarding", plansFirst: Bool = true) {
        self.onPurchaseSuccess = onPurchaseSuccess
        self.onDismiss = onDismiss
        self.flowID = flowID
        _stage = State(initialValue: plansFirst ? .plans : .entry)
        #if DEBUG || ELDER_SCENES
        // 通しテストの写真用。買わずに、お試しが始まった直後の1枚を見せる。
        if UserDefaults.standard.string(forKey: "elderScene") == "begun" {
            _begun = State(initialValue: (.init(start: Date(), end: Date().addingTimeInterval(7 * 86_400)), nil))
        }
        #endif
    }

    private func dismissPaywall(_ by: V13Analytics.PaywallDismissal) {
        guard !isPurchasing else { return }
        guard flowID.hasPrefix("v13-") else { return onDismiss() }
        guard !didDismiss else { return }
        didDismiss = true
        V13Analytics.paywallStage(stage, flowID: flowID, by: by)
        onDismiss()
    }

    var body: some View {
        if flowID.hasPrefix("v13-") && !checkedAccess && begun == nil {
            VStack {
                ProgressView()
                // No offer has been displayed yet. Leaving must not count as declining a plan.
                Button(ui("d.free")) {
                    guard !didDismiss else { return }
                    didDismiss = true
                    onDismiss()
                }
                    .frame(minHeight: 44)
            }
            .task {
                let refreshed = await SubscriptionManager.shared.refreshCustomerInfo()
                guard !Task.isCancelled, !didDismiss else { return }
                guard PaywallPresentationPolicy.shouldPresent(
                    refreshedIsEntitled: refreshed, cachedIsEntitled: appState.subscriptionInfo.isEntitled
                ) else {
                    didDismiss = true
                    onDismiss()
                    return
                }
                checkedAccess = true
                if flowID == "v13-onboarding" { V13Analytics.onboardingPaywallArrived() }
            }
        } else {
            content
        }
    }

    private var content: some View {
        ZStack(alignment: .topTrailing) {
            AppBackground()

            if let begun {
                PaywallBegunStepView(trial: begun.trial) {
                    if let info = begun.info { onPurchaseSuccess(info) } else { onDismiss() }
                }
                .onAppear { V13Analytics.paywallStage(.begun, flowID: flowID) }
                .transition(.opacity)
            } else { switch step {
            case .primer:
                PaywallPrimerStepView(next: { step = .planSelection })
                    .transition(.opacity)
            case .planSelection where stage == .entry:
                PaywallEntryStepView(trialDays: trialDays, onPremium: { stage = .compare }, onFree: { dismissPaywall(.free) })
                    .onAppear { V13Analytics.paywallStage(.entry, flowID: flowID) }.transition(.opacity)
            case .planSelection where stage == .compare:
                PaywallCompareStepView(next: { stage = trialDays == nil ? .plans : .reminder }, onFree: { dismissPaywall(.free) })
                    .onAppear { V13Analytics.paywallStage(.compare, flowID: flowID) }.transition(.opacity)
            case .planSelection where stage == .reminder:
                PaywallReminderStepView(trialDays: trialDays ?? PaywallIntro.noticeDays, next: { stage = .plans }, onFree: { dismissPaywall(.free) })
                    .onAppear { V13Analytics.paywallStage(.reminder, flowID: flowID) }.transition(.opacity)
            case .planSelection:
                PaywallVariantBView(
                    variant: "b",
                    onPurchaseSuccess: { info in
                        if let trial = PaywallBegunStepView.Trial(info) { begun = (trial, info) } else { onPurchaseSuccess(info) }
                    },
                    onDismiss: { dismissPaywall(.free) },
                    flowID: flowID,
                    onRestored: onPurchaseSuccess,
                    isPurchasing: $isPurchasing
                )
                    .onAppear { V13Analytics.paywallStage(.plans, flowID: flowID) }
                .transition(.opacity)
            } }

            if begun == nil, PaywallGateVariant.showsCloseButton(
                flowID: flowID,
                variant: PaywallGateVariant.resolve(offeringIdentifier: appState.cachedOffering?.identifier)
            ) {
                Button(action: { dismissPaywall(.close) }) {
                    Image(systemName: "xmark")
                        .font(.system(size: 17, weight: .semibold))
                        .foregroundStyle(ElderInk.words)
                        .frame(width: 44, height: 44)
                        .contentShape(Rectangle())
                        .accessibilityIdentifier("paywall-close-button")
                        .accessibilityLabel(Text(String(localized: "common_close")))
                }
                .buttonStyle(PressScaleButtonStyle())
                .disabled(isPurchasing)
                .accessibilityIdentifier("paywall-close-button")
                .accessibilityLabel(Text(String(localized: "common_close")))
                .padding(.trailing, 12)
                .padding(.top, 8)
            }
        }
        // Primer -> plan selection is on-screen movement: cross-fade with
        // the shared motion token instead of teleporting (AUDIT §8).
        .interactiveDismissDisabled(isPurchasing)
        .animation(AppMotion.move, value: step)
        .animation(AppMotion.move, value: stage)
        .animation(AppMotion.move, value: begun?.trial)
        // Start the real RevenueCat offering fetch as soon as the paywall
        // container appears, so the plan cards are ready when they render.
        .task {
            _ = await SubscriptionManager.shared.refreshOfferings()
            if stage != .plans { trialDays = await PaywallIntro.trialDays(in: appState.cachedOffering) }
        }
        .analyticsScreen(.paywall, flowID: flowID)
    }
}
