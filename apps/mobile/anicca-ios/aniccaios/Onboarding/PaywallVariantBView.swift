import SwiftUI
import Mixpanel
import RevenueCat
import StoreKit
import UIKit

/// Finch layout: annual (highlighted, selected by default, free-trial line)
/// and monthly are on the first screen. Weekly and lifetime stay in
/// `anicca_variant_b` and unfold behind "Other plans".
struct PaywallVariantBView: View {
    let variant: String
    let onPurchaseSuccess: (CustomerInfo) -> Void
    let onDismiss: () -> Void
    var flowID: String = "onboarding"

    @EnvironmentObject private var appState: AppState
    @Environment(\.scenePhase) private var scenePhase
    @State private var seenDisclosures = Set<PaywallDisclosure>()
    @State private var selectedPackage: Package?
    @State private var isPurchasing = false
    @State private var errorMessage: String?
    @State private var hasShownRetention = false
    @State private var didAcceptRetention = false
    @State private var showRetention = false
    @State private var showReloadAfterTimeout = false
    @State private var trackedOfferingLoadOutcomes: Set<String> = []
    @State private var eligibility: [String: IntroEligibility] = [:]
    @State private var otherPlansExpanded = false

    private var offering: Offering? { appState.cachedOffering }
    private var packages: [Package] {
        let available = offering?.availablePackages ?? []
        guard PaywallStorefrontEligibility.includesLifetime(
            countryCode: appState.currentStorefrontCountryCode,
            offeringCountryCode: appState.cachedOfferingStorefrontCountryCode
        ) else {
            return available.filter { $0.packageType != .lifetime }
        }
        return available
    }

    private func freeTrialDiscount(for package: Package?) -> StoreProductDiscount? {
        guard let discount = package?.storeProduct.introductoryDiscount,
              discount.paymentMode == .freeTrial else { return nil }
        return discount
    }

    private var freeTrialDiscount: StoreProductDiscount? {
        freeTrialDiscount(for: selectedPackage)
    }

    private func trialPresentation(for package: Package) -> PaywallTrialPresentation {
        let isEligible: Bool?
        switch eligibility[package.storeProduct.productIdentifier]?.status {
        case .eligible: isEligible = true
        case .ineligible, .noIntroOfferExists: isEligible = false
        default: isEligible = nil
        }
        return PaywallTrialPresentation.resolve(
            hasFreeTrial: freeTrialDiscount(for: package) != nil,
            isEligible: isEligible
        )
    }

    private var hasTrialEligibility: Bool {
        selectedPackage.map { trialPresentation(for: $0) == .eligible } ?? false
    }

    private var trialEndDate: Date? {
        guard hasTrialEligibility, let period = freeTrialDiscount?.subscriptionPeriod else { return nil }
        return Calendar.current.date(byAdding: dateComponents(for: period), to: Date())
    }

    var body: some View {
        ViewThatFits(in: .vertical) {
            paywallContent.fixedSize(horizontal: false, vertical: true)
            ScrollView { paywallContent }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(AppBackground())
        .overlayPreferenceValue(DisclosureBounds.self) { anchor in
            GeometryReader { proxy in
                let item = visibleDisclosure(anchor, in: proxy)
                Color.clear
                    .onAppear { recordDisclosure(item) }
                    .onChange(of: item) { recordDisclosure($0) }
            }
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
        .onAppear {
            synchronizePackageSelection()
        }
        .onChange(of: packages.map { ObjectIdentifier($0) }) { _ in
            synchronizePackageSelection()
        }
        .task(id: packages.map { ObjectIdentifier($0) }) {
            await refreshTrialEligibility()
        }
        .task {
            let storefrontUpdates = AsyncStream<Void> { continuation in
                let updatesTask = Task { @MainActor in
                    for await storefront in Storefront.updates {
                        AppState.shared.recordStorefrontCountryCode(storefront.countryCode)
                        continuation.yield(())
                    }
                    continuation.finish()
                }
                continuation.onTermination = { _ in updatesTask.cancel() }
            }
            var updatesIterator = storefrontUpdates.makeAsyncIterator()
            await Task.yield()
            let initialLoad = await refreshStorefrontEligibility()
            trackOfferingLoadResult(initialLoad)
            while await updatesIterator.next() != nil {
                let updatedLoad = await refreshStorefrontEligibility()
                trackOfferingLoadResult(updatedLoad)
            }
        }
        .sheet(isPresented: $showRetention, onDismiss: {
            if !didAcceptRetention {
                AnalyticsManager.shared.trackScreenViewed(screenID: .paywall, flowID: flowID)
            }
        }) {
            RetentionOfferSheet(flowID: flowID) { customerInfo in
                didAcceptRetention = true
                showRetention = false
                onPurchaseSuccess(customerInfo)
            }
        }
    }

    private struct DisclosureBounds: PreferenceKey {
        static var defaultValue: Anchor<CGRect>? { nil }
        static func reduce(value: inout Anchor<CGRect>?, nextValue: () -> Anchor<CGRect>?) {
            if let next = nextValue() { value = next }
        }
    }

    private func visibleDisclosure(_ anchor: Anchor<CGRect>?, in proxy: GeometryProxy) -> PaywallDisclosure? {
        guard let anchor, let package = selectedPackage, let offering,
              PaywallPackageSelection.containsCurrentInstance(package, in: packages) else { return nil }
        let trial = freeTrialDiscount(for: package)
        return PaywallDisclosure(product: package.storeProduct.productIdentifier,
                                 offering: offering.identifier, hasTrial: trial != nil,
                                 presentation: trialPresentation(for: package),
                                 lifetime: package.packageType == .lifetime,
                                 billingPeriod: package.storeProduct.subscriptionPeriod.map { periodDescription($0) },
                                 trialDuration: trial.map { periodDescription($0.subscriptionPeriod) },
                                 localizedPrice: package.localizedPriceString,
                                 price: package.storeProduct.price, currency: package.storeProduct.currencyCode,
                                 frame: proxy[anchor],
                                 viewport: CGRect(origin: .zero, size: proxy.size),
                                 active: scenePhase == .active, covered: showRetention || isPurchasing)
    }

    private func recordDisclosure(_ item: PaywallDisclosure?) {
        guard let item, seenDisclosures.insert(item).inserted else { return }
        var properties: [String: MixpanelType] = [
            "flow_id": flowID, "offering_id": item.offering, "product_id": item.product,
            "has_trial": item.hasTrial, "trial_presentation": item.presentation.rawValue,
        ]
        if let amount = item.priceMicros, let currency = item.currencyCode {
            properties["price_micros"] = amount
            properties["currency_code"] = currency
        }
        AnalyticsManager.shared.track(.paywallDisclosureVisible, properties: properties)
    }

    private var paywallContent: some View {
        VStack(spacing: 12) {
            Image("v13-happy").resizable().scaledToFit().frame(height: 96).accessibilityHidden(true)
            Text(String(localized: "paywall_b_title"))
                .font(.system(.title2, design: .serif))
                .foregroundStyle(AppTheme.Colors.label)
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityAddTraits(.isHeader)

            VStack(alignment: .leading, spacing: 6) {
                featureRow(String(localized: "soft_paywall_free_benefit"))
                featureRow(String(localized: "soft_paywall_premium_benefit"))
            }

            if packages.isEmpty {
                loadingContent
            } else if let package = selectedPackage {
                planCards
                if let end = trialEndDate {
                    trialTimeline(end: end, package: package)
                }
                Text(disclosure(for: package))
                    .font(.footnote)
                    .foregroundStyle(AppTheme.Colors.label)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
                    .accessibilityIdentifier("paywall-billing-disclosure")
                    .anchorPreference(key: DisclosureBounds.self, value: .bounds) { $0 }
                ctaSection
            }
            legalLinks
        }
        .padding(.horizontal, 24)
        .padding(.top, 48)
        .padding(.bottom, 16)
    }

    private var loadingContent: some View {
        VStack(spacing: 12) {
            ProgressView()
            if PaywallLoadRecovery.shouldOfferRetry(packagesEmpty: packages.isEmpty, elapsed: showReloadAfterTimeout ? PaywallLoadRecovery.retryDelay : 0) {
                Text(String(localized: "paywall_b_load_failed"))
                    .accessibilityIdentifier("paywall-load-failed")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
                Button {
                    Task {
                        let loaded = await refreshStorefrontEligibility()
                        trackOfferingLoadResult(loaded)
                    }
                } label: {
                    Text(String(localized: "paywall_b_retry"))
                        .frame(minHeight: 44)
                        .contentShape(Rectangle())
                        .accessibilityIdentifier("paywall-load-retry")
                }
                .buttonStyle(PressScaleButtonStyle())
                .font(.headline)
                .accessibilityIdentifier("paywall-load-retry")
            }
        }
        .padding(.vertical, 24)
        .onAppear { scheduleReloadTimeout() }
    }

    private var legalLinks: some View {
        ViewThatFits(in: .horizontal) {
            HStack(spacing: 16) {
                restoreButton
                termsLinks
            }
            VStack(spacing: 4) {
                restoreButton
                termsLinks
            }
        }
        .font(.footnote)
        .foregroundStyle(AppTheme.Colors.accent)
    }

    private var restoreButton: some View {
        Button { restorePurchases() } label: {
            Text(String(localized: "paywall_plan_restore"))
                .frame(minHeight: 44)
                .contentShape(Rectangle())
        }
            .buttonStyle(PressScaleButtonStyle())
            .disabled(isPurchasing)
            .accessibilityIdentifier("paywall-restore")
    }

    private var termsLinks: some View {
        HStack(spacing: 8) {
            Link(String(localized: "paywall_plan_terms"), destination: AppConfig.termsURL)
                .frame(minHeight: 44)
            Text("·")
            Link(String(localized: "paywall_plan_privacy"), destination: AppConfig.privacyURL)
                .frame(minHeight: 44)
        }
    }

    private var ctaSection: some View {
        VStack(spacing: 8) {
            if let errorMessage {
                Text(errorMessage)
                    .font(.caption)
                    .foregroundStyle(.red)
                    .fixedSize(horizontal: false, vertical: true)
            }
            Button { purchase() } label: {
                Group {
                    if isPurchasing {
                        ProgressView().tint(.white)
                    } else {
                        Text(String(localized: selectedPackage?.packageType == .lifetime
                            ? "paywall_cta_lifetime"
                            : (hasTrialEligibility ? "paywall_b_cta_trial" : "paywall_plan_cta_subscribe")))
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
                .font(.headline)
                .frame(maxWidth: .infinity, minHeight: 52)
                .contentShape(Rectangle())
            }
            .buttonStyle(ChunkyButtonStyle())
            .disabled(selectedPackage == nil || isPurchasing)
            .accessibilityIdentifier("paywall-plan-cta")
            Text(NSLocalizedString(PaywallTrustLine.localizationKey(trialEligible: hasTrialEligibility), comment: ""))
                .font(.footnote)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityIdentifier("paywall-trust-line")
        }
    }

    /// Annual is one large card. Other visible plans unfold under it.
    private var planCards: some View {
        VStack(spacing: 10) {
            ForEach(featuredPackages, id: \.identifier) { package in
                planButton(package, prominent: package.packageType == .annual)
            }
            if !foldedPackages.isEmpty {
                Button {
                    otherPlansExpanded.toggle()
                    if otherPlansExpanded {
                        AnalyticsManager.shared.track(.paywallOtherPlansExpanded, properties: [
                            "offering_id": offering?.identifier ?? "unknown",
                            "source": "paywall",
                        ])
                    }
                } label: {
                    HStack(spacing: 4) {
                        Text(String(localized: "paywall_other_plans"))
                        Image(systemName: otherPlansExpanded ? "chevron.up" : "chevron.down")
                            .font(.caption2.weight(.semibold))
                            .accessibilityHidden(true)
                    }
                    .font(.footnote)
                    .foregroundStyle(AppTheme.Colors.accent)
                    .frame(maxWidth: .infinity, minHeight: 44)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .disabled(isPurchasing)
                .accessibilityIdentifier("paywall-other-plans")
                if otherPlansExpanded {
                    ForEach(foldedPackages, id: \.identifier) { package in
                        planButton(package, prominent: false)
                    }
                }
            }
        }
        // No identifier on this container: the cards' own identifiers
        // are the E2E contract and nothing may shadow them.
    }

    private func planButton(_ package: Package, prominent: Bool) -> some View {
        Button {
            // Selection feedback while a value changes (Apple HIG, Playing haptics).
            UISelectionFeedbackGenerator().selectionChanged()
            selectedPackage = package
            AnalyticsManager.shared.track(.productSelected, properties: [
                "flow_id": flowID,
                "product_id": package.storeProduct.productIdentifier,
                "offering_id": offering?.identifier ?? "unknown",
                "source": "paywall",
            ])
        } label: {
            offerCard(
                package: package,
                isSelected: selectedPackage?.identifier == package.identifier,
                prominent: prominent
            )
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .disabled(isPurchasing)
        .accessibilityIdentifier("paywall-plan-\(Self.planIdentifierName(for: package.packageType))")
    }

    /// Stable accessibility-identifier suffix for a plan card.
    /// `PackageType.rawValue` is an Int in RevenueCat (lifetime 0,
    /// annual 1, monthly 5, weekly 6), so interpolating it produced
    /// `paywall-plan-1` etc. and the E2E flows could not address the
    /// cards by name — build-830 E2E runs 43664427417 and 43667965841
    /// both failed on `paywall-plan-annual` while the hierarchy dump
    /// showed all four cards on screen with numeric ids.
    static func planIdentifierName(for packageType: PackageType) -> String {
        switch packageType {
        case .annual: return "annual"
        case .monthly: return "monthly"
        case .weekly: return "weekly"
        case .lifetime: return "lifetime"
        case .sixMonth: return "six-month"
        case .threeMonth: return "three-month"
        case .twoMonth: return "two-month"
        case .custom: return "custom"
        default: return "other"
        }
    }

    /// Plans still for sale, in display order: annual (highlighted,
    /// default, free trial), monthly, then weekly and lifetime.
    /// The first screen shows `featuredPackages` (annual and monthly).
    private var orderedPackages: [Package] {
        let visible = packages.filter {
            PaywallPlanDisplay.isVisible(planName: Self.planIdentifierName(for: $0.packageType))
        }
        return PaywallPlanOrdering.ordered(visible) {
            PaywallPlanDisplay.rank(planName: Self.planIdentifierName(for: $0.packageType))
        }
    }

    private func isPrimaryPlan(_ package: Package) -> Bool {
        PaywallPlanDisplay.isPrimary(planName: Self.planIdentifierName(for: package.packageType))
    }

    private var featuredPackages: [Package] {
        PaywallPlanPresentation.featured(orderedPackages) { isPrimaryPlan($0) }
    }

    private var foldedPackages: [Package] {
        PaywallPlanPresentation.folded(orderedPackages) { isPrimaryPlan($0) }
    }

    private func offerCard(package: Package, isSelected: Bool, prominent: Bool) -> some View {
        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 6) {
                if package.packageType == .annual {
                    // The one highlighted plan (RevenueCat best practice:
                    // highlight a single plan with its badge).
                    Text(String(localized: "paywall_plan_yearly_badge"))
                        .font(.caption2.weight(.bold))
                        .foregroundStyle(.white)
                        .padding(.horizontal, 8)
                        .padding(.vertical, 3)
                        .background(AppTheme.Colors.accent, in: Capsule())
                        .accessibilityIdentifier("paywall-plan-badge-best-value")
                }
                Text(localizedPlanTitle(for: package))
                    .font(.subheadline)
                Text(billedAmount(for: package))
                    .font(.system(prominent ? .title : .title2, design: .serif).weight(.semibold))
                    .fixedSize(horizontal: false, vertical: true)
                    .accessibilityIdentifier("paywall-billed-amount")
                if let equivalent = monthlyEquivalent(for: package) {
                    Text(equivalent)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                        .accessibilityIdentifier("paywall-monthly-equivalent")
                }
                if trialPresentation(for: package) == .eligible,
                   let trial = freeTrialDiscount(for: package) {
                    Text(String(format: NSLocalizedString("paywall_trial_duration", comment: ""), periodDescription(trial.subscriptionPeriod)))
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(AppTheme.Colors.accent)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            Image(systemName: isSelected ? "checkmark.circle.fill" : "circle")
                .foregroundStyle(AppTheme.Colors.accent)
                .accessibilityHidden(true)
        }
        .padding(prominent ? 22 : 16)
        .foregroundStyle(AppTheme.Colors.label)
        .selectionCard(isSelected: isSelected)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }

    private func featureRow(_ text: String) -> some View {
        HStack(alignment: .top, spacing: 10) {
            Image(systemName: "checkmark.circle.fill")
                .foregroundStyle(AppTheme.Colors.accent)
            Text(text)
                .foregroundStyle(AppTheme.Colors.label)
                .fixedSize(horizontal: false, vertical: true)
        }
        .font(.footnote)
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func trialTimeline(end: Date, package: Package) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            trialTimelineRow(date: Date(), detail: String(localized: "paywall_trial_starts_short"))
            trialTimelineRow(date: end, detail: billedAmount(for: package))
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(AppTheme.Colors.cardBackground.opacity(0.8))
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .accessibilityIdentifier("paywall-trial-timeline")
    }

    private func trialTimelineRow(date: Date, detail: String) -> some View {
        ViewThatFits(in: .horizontal) {
            HStack(alignment: .firstTextBaseline, spacing: 12) {
                Text(date, style: .date).fontWeight(.semibold)
                Text(detail)
            }
            VStack(alignment: .leading, spacing: 2) {
                Text(date, style: .date).fontWeight(.semibold)
                Text(detail)
            }
        }
        .font(.caption)
        .foregroundStyle(AppTheme.Colors.label)
        .fixedSize(horizontal: false, vertical: true)
    }

    private func billedAmount(for package: Package) -> String {
        if package.packageType == .lifetime {
            return String(format: NSLocalizedString("paywall_billing_once", comment: ""), package.localizedPriceString)
        }
        guard let period = package.storeProduct.subscriptionPeriod else { return package.localizedPriceString }
        return String(format: NSLocalizedString("paywall_billing_period", comment: ""), package.localizedPriceString, periodDescription(period))
    }

    private func disclosure(for package: Package) -> String {
        guard package.packageType != .lifetime else {
            return String(format: NSLocalizedString("paywall_lifetime_disclosure", comment: ""), package.localizedPriceString)
        }
        if let trial = freeTrialDiscount(for: package) {
            switch trialPresentation(for: package) {
            case .eligible:
                return String(format: NSLocalizedString("paywall_trial_disclosure", comment: ""), periodDescription(trial.subscriptionPeriod), billedAmount(for: package))
            case .conditional:
                return String(format: NSLocalizedString("paywall_conditional_trial_disclosure", comment: ""), periodDescription(trial.subscriptionPeriod), billedAmount(for: package))
            case .none:
                break
            }
        }
        return String(format: NSLocalizedString("paywall_subscription_disclosure", comment: ""), billedAmount(for: package))
    }

    private func monthlyEquivalent(for package: Package) -> String? {
        guard package.packageType == .annual,
              let period = package.storeProduct.subscriptionPeriod,
              period.unit == .year, period.value > 0 else { return nil }
        let formatter = NumberFormatter()
        formatter.numberStyle = .currency
        formatter.locale = Locale.current
        formatter.currencyCode = package.storeProduct.currencyCode
        let monthlyPrice = package.storeProduct.price / Decimal(period.value * 12)
        guard let price = formatter.string(from: monthlyPrice as NSDecimalNumber) else { return nil }
        return String(format: NSLocalizedString("paywall_monthly_equivalent", comment: ""), price)
    }

    private func periodDescription(_ period: RevenueCat.SubscriptionPeriod) -> String {
        let formatter = DateComponentsFormatter()
        formatter.unitsStyle = .full
        formatter.maximumUnitCount = 1
        return formatter.string(from: dateComponents(for: period)) ?? ""
    }

    private func dateComponents(for period: RevenueCat.SubscriptionPeriod) -> DateComponents {
        var components = DateComponents()
        switch period.unit {
        case .day: components.day = period.value
        case .week: components.weekOfMonth = period.value
        case .month: components.month = period.value
        case .year: components.year = period.value
        @unknown default: break
        }
        return components
    }

    private func localizedPlanTitle(for package: Package) -> String {
        switch package.packageType {
        case .annual: return String(localized: "paywall_b_plan_yearly")
        case .monthly: return String(localized: "paywall_b_plan_monthly")
        case .weekly: return String(localized: "paywall_b_plan_weekly")
        case .lifetime: return String(localized: "paywall_b_plan_lifetime")
        default: return package.storeProduct.localizedTitle
        }
    }

    @MainActor
    private func refreshTrialEligibility() async {
        eligibility = [:]
        let productIDs = packages.map { $0.storeProduct.productIdentifier }
        guard !productIDs.isEmpty else { return }
        let result = await Purchases.shared.checkTrialOrIntroDiscountEligibility(productIdentifiers: productIDs)
        guard !Task.isCancelled else { return }
        eligibility = result
    }

    @MainActor
    private func refreshStorefrontEligibility() async -> (available: Bool, refreshed: Bool)? {
        while !Task.isCancelled {
            let currentStorefront = await Storefront.current
            let countryCode = currentStorefront?.countryCode
            appState.recordStorefrontCountryCode(countryCode)
            let revision = appState.storefrontRevision

            let refreshed = await SubscriptionManager.shared.refreshOfferings()
            let latestStorefront = await Storefront.current
            appState.recordStorefrontCountryCode(latestStorefront?.countryCode)
            guard PaywallOfferingSelection.isUnchangedStorefrontRevision(
                startingRevision: revision,
                currentRevision: appState.storefrontRevision
            ) else { continue }
            guard latestStorefront?.countryCode.uppercased() == countryCode?.uppercased() else {
                continue
            }
            return (available: !packages.isEmpty, refreshed: refreshed)
        }
        return nil
    }

    @MainActor
    private func trackOfferingLoadResult(_ loaded: (available: Bool, refreshed: Bool)?) {
        guard let loaded else { return }
        let result = loaded.available ? "loaded" : "unavailable"
        let key = result + (loaded.refreshed ? ".resolved" : ".unconfirmed")
        guard trackedOfferingLoadOutcomes.insert(key).inserted else { return }
        AnalyticsManager.shared.track(.onboardingPaywallOfferingLoadResult, properties: ["result": result, "flow_id": flowID, "refresh_succeeded": loaded.refreshed])
    }

    // MARK: - Actions

    private func synchronizePackageSelection() {
        selectedPackage = PaywallPackageSelection.resolve(
            packages: packages,
            selectedID: selectedPackage?.id,
            isAnnual: { $0.packageType == .annual },
            isMonthly: { $0.packageType == .monthly }
        )
    }

    private func scheduleReloadTimeout() {
        let delay = PaywallLoadRecovery.retryDelay
        DispatchQueue.main.asyncAfter(deadline: .now() + delay) {
            if PaywallLoadRecovery.shouldOfferRetry(packagesEmpty: packages.isEmpty, elapsed: delay) {
                showReloadAfterTimeout = true
            }
            Task {
                let loaded = await refreshStorefrontEligibility()
                trackOfferingLoadResult(loaded)
            }
        }
    }

    private func purchase() {
        guard !isPurchasing, let package = selectedPackage else { return }
        let isLifetimePackage = package.packageType == .lifetime
        let purchaseStorefrontRevision = appState.storefrontRevision
        isPurchasing = true
        errorMessage = nil

        let attemptID = UUID()
        AnalyticsManager.shared.trackPurchasePreflight(
            productID: package.storeProduct.productIdentifier, flowID: flowID, attemptID: attemptID
        )
        Task { @MainActor in
            let currentStorefront = isLifetimePackage ? await Storefront.current : nil
            let currentPackages = appState.cachedOffering?.availablePackages ?? []
            let storefrontIsCurrent = !isLifetimePackage || (
                PaywallOfferingSelection.isUnchangedStorefrontRevision(
                    startingRevision: purchaseStorefrontRevision,
                    currentRevision: appState.storefrontRevision
                ) && PaywallStorefrontEligibility.sameStorefront(
                    first: currentStorefront?.countryCode,
                    second: appState.currentStorefrontCountryCode
                )
            )
            let packageIsCurrent = PaywallPackageSelection.containsCurrentInstance(package, in: currentPackages)
            let canPurchase = storefrontIsCurrent && PaywallStorefrontEligibility.allowsPurchase(
                packageIsLifetime: isLifetimePackage,
                packageIsCurrent: packageIsCurrent,
                countryCode: currentStorefront?.countryCode,
                offeringCountryCode: appState.cachedOfferingStorefrontCountryCode
            )
            guard canPurchase else {
                let reason = !packageIsCurrent ? "package_changed"
                    : (storefrontIsCurrent ? "storefront_unverified" : "storefront_changed")
                AnalyticsManager.shared.trackPurchasePreflight(
                    productID: package.storeProduct.productIdentifier, flowID: flowID,
                    attemptID: attemptID, blockedReason: reason
                )
                isPurchasing = false
                if isLifetimePackage {
                    appState.recordStorefrontCountryCode(currentStorefront?.countryCode)
                }
                synchronizePackageSelection()
                await refreshStorefrontEligibility()
                return
            }

            do {
                AnalyticsManager.shared.trackPurchaseStarted(package: package, offeringID: offering?.identifier, flowID: flowID, attemptID: attemptID, trialPresentation: trialPresentation(for: package))
                let result = try await Purchases.shared.purchase(package: package)
                if !result.userCancelled {
                    AnalyticsManager.shared.observePurchase(package: package, transaction: result.transaction, customerInfo: result.customerInfo, flowID: flowID, attemptID: attemptID)
                    isPurchasing = false
                    onPurchaseSuccess(result.customerInfo)
                } else {
                    AnalyticsManager.shared.trackPurchaseResult("cancelled", productID: package.storeProduct.productIdentifier, flowID: flowID, attemptID: attemptID)
                    isPurchasing = false
                    if !hasShownRetention {
                        hasShownRetention = true
                        showRetention = true
                    }
                }
            } catch {
                isPurchasing = false
                if let rcError = error as? RevenueCat.ErrorCode,
                   rcError == .purchaseCancelledError {
                    AnalyticsManager.shared.trackPurchaseResult("cancelled", productID: package.storeProduct.productIdentifier, flowID: flowID, attemptID: attemptID)
                    if !hasShownRetention {
                        hasShownRetention = true
                        showRetention = true
                    }
                } else {
                    AnalyticsManager.shared.trackPurchaseResult(
                        "failed",
                        productID: package.storeProduct.productIdentifier,
                        flowID: flowID, attemptID: attemptID,
                        errorCode: String((error as NSError).code)
                    )
                    errorMessage = error.localizedDescription
                }
            }
        }
    }

    private func restorePurchases() {
        isPurchasing = true
        errorMessage = nil
        AnalyticsManager.shared.trackRestoreStarted(source: "paywall", flowID: flowID)
        Task {
            do {
                let customerInfo = try await Purchases.shared.restorePurchases()
                await MainActor.run {
                    isPurchasing = false
                    let restored = customerInfo.entitlements[AppConfig.revenueCatEntitlementId]?.isActive == true
                    AnalyticsManager.shared.trackRestoreResult(restored ? "restored" : "no_entitlement", source: "paywall", flowID: flowID)
                    if restored {
                        onPurchaseSuccess(customerInfo)
                    }
                }
            } catch {
                await MainActor.run {
                    isPurchasing = false
                    AnalyticsManager.shared.trackRestoreResult(
                        "failed",
                        source: "paywall",
                        flowID: flowID,
                        errorCode: String((error as NSError).code)
                    )
                    errorMessage = error.localizedDescription
                }
            }
        }
    }
}
