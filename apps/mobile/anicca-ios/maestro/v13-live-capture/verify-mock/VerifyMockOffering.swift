// VERIFICATION-ONLY. Never part of the product build: apply.sh copies this file into the app target inside a CI job
// (anicca-v13-live-capture with paywall_mock=yes) and the job's checkout is discarded afterwards.
// Purpose: the CI simulator cannot fetch StoreKit products, so the paywall stays on a spinner. This installs an offering
// built from RevenueCat's own TestStoreProduct so the screenshot shows the real PaywallVariantBView layout.
// The prices below are the ones RevenueCat reports for the approved products (US $14.99 / $59.99, JP 1,500 / 6,000 yen).
// Trial eligibility is NOT faked (Apple decides it on a device); the 3-day trial shows as the conditional line.
import Foundation
import RevenueCat

@MainActor
enum VerifyMockOffering {
    static func install() -> Bool {
        let ja = L10n.lang == "ja"
        let locale = Locale(identifier: ja ? "ja_JP" : "en_US")
        let cur = ja ? "JPY" : "USD"
        let trial = TestStoreProductDiscount(
            identifier: "verify-trial", price: 0, localizedPriceString: ja ? "無料" : "Free",
            paymentMode: .freeTrial, subscriptionPeriod: .init(value: 3, unit: .day),
            numberOfPeriods: 1, type: .introductory)
        func product(_ id: String, _ title: String, _ price: Decimal, _ str: String, _ period: SubscriptionPeriod, trial: Bool) -> StoreProduct {
            TestStoreProduct(
                localizedTitle: title, price: price, currencyCode: cur, localizedPriceString: str,
                productIdentifier: id, productType: .autoRenewableSubscription, localizedDescription: title,
                subscriptionGroupIdentifier: "verify-group", subscriptionPeriod: period,
                introductoryDiscount: trial ? trial_ : nil, locale: locale).toStoreProduct()
        }
        let trial_ = trial
        let monthly = product("ai.anicca.app.ios.monthly.b", "Monthly", ja ? 1500 : 14.99, ja ? "¥1,500" : "$14.99", .init(value: 1, unit: .month), trial: false)
        let yearly = product("ai.anicca.app.ios.yearly.b", "Yearly", ja ? 6000 : 59.99, ja ? "¥6,000" : "$59.99", .init(value: 1, unit: .year), trial: true)
        let id = "anicca_variant_b"
        let pkgs = [
            Package(identifier: "$rc_monthly", packageType: .monthly, storeProduct: monthly, offeringIdentifier: id, webCheckoutUrl: nil),
            Package(identifier: "$rc_annual", packageType: .annual, storeProduct: yearly, offeringIdentifier: id, webCheckoutUrl: nil),
        ]
        AppState.shared.updateOffering(
            Offering(identifier: id, serverDescription: "verification-only mock", availablePackages: pkgs, webCheckoutUrl: nil),
            storefrontCountryCode: nil)
        return true
    }
}
