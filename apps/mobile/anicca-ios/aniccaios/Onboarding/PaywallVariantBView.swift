import SwiftUI
import Mixpanel
import RevenueCat
import StoreKit
import UIKit

/// The price, the last of the four Duolingo steps (choose, compare, reminder, price), in the
/// elder's room. Shape follows the approved sample 「長老と歩く道」: annual selected first, the
/// real free days in the title, and "stay free" at the same size as "start".
struct PaywallVariantBView: View {
    let variant: String
    let onPurchaseSuccess: (CustomerInfo) -> Void
    let onDismiss: () -> Void
    var flowID: String = "onboarding"
    /// 復元は、新しく始めた人と分ける。渡さなければ、買った時と同じ。
    var onRestored: ((CustomerInfo) -> Void)?

    @EnvironmentObject private var appState: AppState
    @Environment(\.scenePhase) private var scenePhase
    @State private var seenDisclosures = Set<PaywallDisclosure>()
    @State private var selectedPackage: Package?
    @State private var isPurchasing = false
    @State private var awaitingVerification = false
    @State private var errorMessage: String?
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

    /// Free days the store really gives this person for the selected plan. Never written in code.
    private var trialDays: Int? {
        guard hasTrialEligibility, let period = freeTrialDiscount?.subscriptionPeriod else { return nil }
        switch period.unit {
        case .day: return period.value
        case .week: return period.value * 7
        case .month: return period.value * 30
        case .year: return period.value * 365
        @unknown default: return nil
        }
    }

    var body: some View {
        ViewThatFits(in: .vertical) {
            paywallContent.fixedSize(horizontal: false, vertical: true)
            ScrollView { paywallContent }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(PaywallLook.ground.ignoresSafeArea())
        .environment(\.colorScheme, .dark)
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
        return PaywallDisclosure(product: package.storeProduct.productIdentifier,
                                 offering: offering.identifier, hasTrial: freeTrialDiscount(for: package) != nil,
                                 presentation: trialPresentation(for: package),
                                 price: package.storeProduct.price, currency: package.storeProduct.currencyCode,
                                 frame: proxy[anchor],
                                 viewport: CGRect(origin: .zero, size: proxy.size),
                                 active: scenePhase == .active, covered: isPurchasing)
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
            if loadFailed { ElderFace(face: "blink").frame(width: 170, height: 200).accessibilityHidden(true) }
            Text(loadFailed ? String(localized: "paywall_b_load_failed") : title)
                .font(ElderFont.title)
                .foregroundStyle(ElderInk.words)
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityAddTraits(.isHeader)
                .accessibilityIdentifier(loadFailed ? "paywall-load-failed" : "paywall-title")
            if packages.isEmpty {
                loadingContent
            } else if let package = selectedPackage ?? featuredPackages.first ?? packages.first {
                planCards
                Text(disclosure(for: package))
                    .font(ElderFont.small)
                    .foregroundStyle(ElderInk.words)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
                    .accessibilityIdentifier("paywall-billing-disclosure")
                    .anchorPreference(key: DisclosureBounds.self, value: .bounds) { $0 }
            }
            ctaSection
            legalLinks
        }
        .padding(.horizontal, AstryxTokens.space.s5)
        .padding(.top, AstryxTokens.space.s12)
        .padding(.bottom, 16)
    }

    private var title: String {
        guard let days = trialDays, let product = selectedPackage?.storeProduct else { return String(localized: "paywall_b_title") }
        let d = PaywallIntro.spelled(days), zero = product.priceFormatter?.string(from: 0) ?? "0"
        return L10n.t6(ko: "\(d)일 동안 \(zero)", ja: "\(d)日間は、\(zero)", en: "\(d) days, \(zero)", es: "\(d) días, \(zero)",
                       fr: "\(d) jours, \(zero)", de: "\(d) Tage, \(zero)", ptBR: "\(d) dias, \(zero)")
    }

    private var ctaTitle: String {
        if selectedPackage?.packageType == .lifetime { return String(localized: "paywall_cta_lifetime") }
        guard let days = trialDays else { return String(localized: "paywall_plan_cta_subscribe") }
        let d = PaywallIntro.spelled(days)
        return L10n.t6(ko: "\(d)일 무료로 시작하기", ja: "\(d)日間、無料ではじめる", en: "Start \(d) days free", es: "Empezar \(d) días gratis",
                       fr: "Commencer \(d) jours gratuits", de: "\(d) Tage kostenlos starten", ptBR: "Começar \(d) dias grátis")
    }

    private var loadFailed: Bool {
        PaywallLoadRecovery.shouldOfferRetry(packagesEmpty: packages.isEmpty, elapsed: showReloadAfterTimeout ? PaywallLoadRecovery.retryDelay : 0)
    }

    private var loadingContent: some View {
        VStack(spacing: AstryxTokens.space.s4) {
            if loadFailed {
                ElderCard(title: L10n.t6(ko: "인터넷 연결을 확인하고 다시 한 번", ja: "電波を確かめて、もう一度", en: "Check your connection", es: "Revisa tu conexión",
                                         fr: "Vérifie ta connexion", de: "Prüfe deine Verbindung", ptBR: "Verifique sua conexão"),
                          detail: L10n.t6(ko: "평소의 수행은 이대로 할 수 있습니다.", ja: "いつもの修行は、このままできます。", en: "Your daily practice still works.", es: "Tu práctica diaria sigue funcionando.",
                                          fr: "Ta pratique de chaque jour marche toujours.", de: "Deine tägliche Übung geht weiter.", ptBR: "Sua prática diária continua funcionando."))
                Button {
                    showReloadAfterTimeout = false
                    Task {
                        let loaded = await refreshStorefrontEligibility()
                        trackOfferingLoadResult(loaded)
                        showReloadAfterTimeout = true
                    }
                } label: {
                    Text(String(localized: "paywall_b_retry"))
                }
                .buttonStyle(PaywallButtonStyle())
                .accessibilityIdentifier("paywall-load-retry")
            } else {
                Text(L10n.t6(ko: "가격을 물어보고 올게.", ja: "値段を、聞いてくるね。", en: "Let me ask for the price.", es: "Voy a preguntar el precio.",
                             fr: "Je vais demander le prix.", de: "Ich frage nach dem Preis.", ptBR: "Vou perguntar o preço."))
                    .font(ElderFont.label)
                    .foregroundStyle(ElderInk.words)
                    .multilineTextAlignment(.center)
                    .accessibilityIdentifier("paywall-loading")
            }
        }
        .padding(.vertical, AstryxTokens.space.s4)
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
        .foregroundStyle(PaywallLook.glow)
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
        VStack(spacing: AstryxTokens.space.s4) {
            if let errorMessage {
                Text(errorMessage)
                    .font(.caption)
                    .foregroundStyle(PaywallLook.glow)
                    .fixedSize(horizontal: false, vertical: true)
            }
            if !loadFailed {
                Button { purchase() } label: {
                    Group {
                        if isPurchasing {
                            ProgressView().tint(ElderInk.onLamp)
                        } else {
                            Text(ctaTitle).fixedSize(horizontal: false, vertical: true)
                        }
                    }
                }
                .buttonStyle(PaywallButtonStyle())
                .disabled(selectedPackage == nil || isPurchasing || awaitingVerification)
                .opacity(selectedPackage == nil ? 0.45 : 1)
                .accessibilityIdentifier("paywall-plan-cta")
            }
            Button(ui("d.free"), action: onDismiss)
                .buttonStyle(PaywallButtonStyle(free: true))
                .disabled(isPurchasing)
                .accessibilityIdentifier("paywall-stay-free")
        }
    }

    /// Annual is one large card. Other visible plans unfold under it.
    private var planCards: some View {
        VStack(spacing: 10) {
            ForEach(featuredPackages, id: \.identifier) { package in
                planButton(package)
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
                    .foregroundStyle(PaywallLook.glow)
                    .frame(maxWidth: .infinity, minHeight: 44)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .disabled(isPurchasing)
                .accessibilityIdentifier("paywall-other-plans")
                if otherPlansExpanded {
                    ForEach(foldedPackages, id: \.identifier) { package in
                        planButton(package)
                    }
                }
            }
        }
        // No identifier on this container: the cards' own identifiers
        // are the E2E contract and nothing may shadow them.
    }

    private func planButton(_ package: Package) -> some View {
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
                isSelected: selectedPackage?.identifier == package.identifier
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

    /// 左に期間、右に値段、下にひと月あたり。見本のカードと同じ。
    private func offerCard(package: Package, isSelected: Bool) -> some View {
        let shape = RoundedRectangle(cornerRadius: AstryxTokens.radius.container)
        return VStack(alignment: .leading, spacing: AstryxTokens.space.s1) {
            HStack(alignment: .firstTextBaseline) {
                Text(planLength(for: package)).font(ElderFont.count)
                Spacer(minLength: AstryxTokens.space.s2)
                Text(package.localizedPriceString)
                    .font(ElderFont.label)
                    .accessibilityIdentifier("paywall-billed-amount")
            }
            if let equivalent = monthlyEquivalent(for: package) {
                Text(equivalent)
                    .font(ElderFont.small)
                    .foregroundStyle(PaywallLook.glow)
                    .accessibilityIdentifier("paywall-monthly-equivalent")
            }
        }
        .fixedSize(horizontal: false, vertical: true)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(AstryxTokens.space.s4)
        .foregroundStyle(ElderInk.words)
        .background(shape.fill(isSelected ? ElderInk.lamp.opacity(0.18) : PaywallLook.card))
        .overlay { if isSelected { shape.strokeBorder(ElderInk.lamp, lineWidth: 3) } }
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }

    private func planLength(for package: Package) -> String {
        guard package.packageType != .lifetime, let period = package.storeProduct.subscriptionPeriod else { return localizedPlanTitle(for: package) }
        return periodDescription(period)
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
        let days = package.identifier == selectedPackage?.identifier ? trialDays : nil
        // 無料の日がないと分かった人にだけ「今日から」と言う。まだ確かめている間は言わない。
        let today = days == nil && trialPresentation(for: package) == .none
        if L10n.lang == "ja" {
            return (days.map { "\($0 + 1)日目から、" } ?? (today ? "今日から、" : "")) + "\(planLength(for: package))ごとに\(package.localizedPriceString)。自動で更新。いつでも止められます。"
        }
        let renewal = String(format: NSLocalizedString("paywall_subscription_disclosure", comment: ""), billedAmount(for: package))
        guard let day = days.map({ $0 + 1 }) else {
            return (today ? L10n.t6(ko: "오늘부터 ", ja: "", en: "From today: ", es: "Desde hoy: ", fr: "À partir d’aujourd’hui : ", de: "Ab heute: ", ptBR: "A partir de hoje: ") : "") + renewal
        }
        return L10n.t6(ko: "\(day)일째부터 ", ja: "", en: "From day \(day): ", es: "Desde el día \(day): ", fr: "À partir du jour \(day) : ",
                       de: "Ab Tag \(day): ", ptBR: "A partir do dia \(day): ") + renewal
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
        return L10n.t6(ko: "한 달에 \(price)", ja: "ひと月あたり\(price)", en: "\(price) a month", es: "\(price) al mes",
                       fr: "\(price) par mois", de: "\(price) im Monat", ptBR: "\(price) por mês")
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
    private func refreshStorefrontEligibility() async -> Bool? {
        while !Task.isCancelled {
            let currentStorefront = await Storefront.current
            let countryCode = currentStorefront?.countryCode
            appState.recordStorefrontCountryCode(countryCode)
            let revision = appState.storefrontRevision

            _ = await SubscriptionManager.shared.refreshOfferings()
            let latestStorefront = await Storefront.current
            appState.recordStorefrontCountryCode(latestStorefront?.countryCode)
            guard PaywallOfferingSelection.isUnchangedStorefrontRevision(
                startingRevision: revision,
                currentRevision: appState.storefrontRevision
            ) else { continue }
            guard latestStorefront?.countryCode.uppercased() == countryCode?.uppercased() else {
                continue
            }
            return !packages.isEmpty
        }
        return nil
    }

    @MainActor
    private func trackOfferingLoadResult(_ loaded: Bool?) {
        guard let loaded else { return }
        let result = loaded ? "loaded" : "unavailable"
        guard trackedOfferingLoadOutcomes.insert(result).inserted else { return }
        AnalyticsManager.shared.track(.onboardingPaywallOfferingLoadResult, properties: ["result": result, "flow_id": flowID])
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
        guard !isPurchasing, !awaitingVerification, let package = selectedPackage else { return }
        guard let purchaseOwner = SubscriptionManager.shared.purchaseOwner else {
            errorMessage = String(localized: "paywall_b_load_failed")
            return
        }
        let isLifetimePackage = package.packageType == .lifetime
        let purchaseStorefrontRevision = appState.storefrontRevision
        isPurchasing = true
        errorMessage = nil

        let attemptID = UUID()
        let tappedTrial = trialPresentation(for: package)
        let tappedOffering = offering?.identifier
        AnalyticsManager.shared.trackPurchasePreflight(
            productID: package.storeProduct.productIdentifier, flowID: flowID, attemptID: attemptID
        )
        Task { @MainActor in
            let refreshed = await SubscriptionManager.shared.refreshCustomerInfo()
            let currentStorefront = isLifetimePackage ? await Storefront.current : nil
            guard purchaseOwner == SubscriptionManager.shared.purchaseOwner else {
                isPurchasing = false
                return
            }
            guard refreshed != true && appState.shouldShowPaywall else {
                isPurchasing = false
                AnalyticsManager.shared.trackPurchasePreflight(
                    productID: package.storeProduct.productIdentifier, flowID: flowID,
                    attemptID: attemptID, blockedReason: "access_already_granted"
                )
                onDismiss()
                return
            }
            let currentPackages = appState.cachedOffering?.availablePackages ?? []
            let revisionIsCurrent = PaywallOfferingSelection.isUnchangedStorefrontRevision(
                startingRevision: purchaseStorefrontRevision,
                currentRevision: appState.storefrontRevision
            )
            let storefrontIsCurrent = !isLifetimePackage || (
                revisionIsCurrent && PaywallStorefrontEligibility.sameStorefront(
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
                let countriesKnown = currentStorefront?.countryCode.isEmpty == false && appState.currentStorefrontCountryCode?.isEmpty == false
                let storefrontChanged = !revisionIsCurrent || (countriesKnown && !storefrontIsCurrent)
                let reason = !packageIsCurrent ? "package_changed"
                    : (storefrontChanged ? "storefront_changed" : "storefront_unverified")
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
                AnalyticsManager.shared.trackPurchaseStarted(package: package, offeringID: tappedOffering, flowID: flowID, attemptID: attemptID, trialPresentation: tappedTrial)
                let result = try await Purchases.shared.purchase(package: package)
                guard purchaseOwner == SubscriptionManager.shared.purchaseOwner else {
                    isPurchasing = false
                    return
                }
                if !result.userCancelled {
                    isPurchasing = false
                    switch AnalyticsManager.shared.observePurchase(package: package, transaction: result.transaction, customerInfo: result.customerInfo, flowID: flowID, attemptID: attemptID) {
                    case .confirmed:
                        onPurchaseSuccess(result.customerInfo)
                    case .existingAccess:
                        (onRestored ?? onPurchaseSuccess)(result.customerInfo)
                    case .unverified:
                        awaitingVerification = true
                        errorMessage = String(localized: "paywall_b_purchase_failed")
                    }
                } else {
                    AnalyticsManager.shared.trackPurchaseResult("cancelled", productID: package.storeProduct.productIdentifier, flowID: flowID, attemptID: attemptID)
                    isPurchasing = false
                    errorMessage = notCharged
                }
            } catch {
                isPurchasing = false
                guard purchaseOwner == SubscriptionManager.shared.purchaseOwner else { return }
                if let rcError = error as? RevenueCat.ErrorCode,
                   rcError == .purchaseCancelledError {
                    AnalyticsManager.shared.trackPurchaseResult("cancelled", productID: package.storeProduct.productIdentifier, flowID: flowID, attemptID: attemptID)
                    errorMessage = notCharged
                } else {
                    AnalyticsManager.shared.trackPurchaseResult(
                        "failed",
                        productID: package.storeProduct.productIdentifier,
                        flowID: flowID, attemptID: attemptID,
                        errorCode: String((error as NSError).code)
                    )
                    errorMessage = String(localized: "paywall_b_purchase_failed")
                }
            }
        }
    }

    private var notCharged: String {
        L10n.t6(ko: "결제되지 않았습니다.", ja: "支払いは、していません。", en: "You have not been charged.", es: "No se te ha cobrado nada.",
                fr: "Tu n’as pas été débité.", de: "Es wurde nichts berechnet.", ptBR: "Nada foi cobrado.")
    }

    private func restorePurchases() {
        guard !isPurchasing else { return }
        guard let purchaseOwner = SubscriptionManager.shared.purchaseOwner else {
            errorMessage = String(localized: "paywall_b_restore_failed")
            return
        }
        isPurchasing = true
        errorMessage = nil
        AnalyticsManager.shared.trackRestoreStarted(source: "paywall", flowID: flowID)
        Task {
            do {
                let customerInfo = try await Purchases.shared.restorePurchases()
                await MainActor.run {
                    isPurchasing = false
                    guard purchaseOwner == SubscriptionManager.shared.purchaseOwner else { return }
                    let restored = SubscriptionInfo(info: customerInfo).isEntitled
                    AnalyticsManager.shared.trackRestoreResult(restored ? "restored" : "no_entitlement", source: "paywall", flowID: flowID)
                    if restored {
                        (onRestored ?? onPurchaseSuccess)(customerInfo)
                    } else {
                        errorMessage = String(localized: "paywall_b_restore_empty")
                    }
                }
            } catch {
                await MainActor.run {
                    isPurchasing = false
                    guard purchaseOwner == SubscriptionManager.shared.purchaseOwner else { return }
                    AnalyticsManager.shared.trackRestoreResult(
                        "failed",
                        source: "paywall",
                        flowID: flowID,
                        errorCode: String((error as NSError).code)
                    )
                    errorMessage = String(localized: "paywall_b_restore_failed")
                }
            }
        }
    }
}
