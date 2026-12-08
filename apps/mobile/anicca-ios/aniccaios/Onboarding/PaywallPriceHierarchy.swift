import CryptoKit
import Foundation

/// Paywall price-hierarchy test (anicca-ops #1588). One change only:
/// arm `monthly_first` shows the monthly plan first and large, the annual plan
/// below it smaller. Plans, prices, trial, terms and default selection are the same.
enum PaywallPriceHierarchyArm: String {
    case control
    case monthlyFirst = "monthly_first"
}

enum PaywallPriceHierarchyExperiment {
    /// Off by default: every user gets `control`. Turning the test on is a
    /// separate reviewed change that needs the owner's ship decision.
    static let isEnabled = false

    /// 50/50 by a stable hash of the RevenueCat anonymous user id. Japanese UI only.
    static func arm(appUserID: String?, languageCode: String?, enabled: Bool = isEnabled) -> PaywallPriceHierarchyArm {
        guard enabled, languageCode == "ja",
              let id = appUserID, !id.isEmpty else { return .control }
        let digest = SHA256.hash(data: Data(("paywall-price-hierarchy-v1|" + id).utf8))
        return (digest.first ?? 0) % 2 == 0 ? .control : .monthlyFirst
    }

    /// Moves the monthly plan to the front for `monthly_first`; other orders are untouched.
    static func arranged<Plan>(_ featured: [Plan], arm: PaywallPriceHierarchyArm, isMonthly: (Plan) -> Bool) -> [Plan] {
        guard arm == .monthlyFirst, let monthly = featured.first(where: isMonthly) else { return featured }
        return [monthly] + featured.filter { !isMonthly($0) }
    }

    /// Which plan gets the large card.
    static func isProminent(isMonthly: Bool, isAnnual: Bool, arm: PaywallPriceHierarchyArm) -> Bool {
        arm == .monthlyFirst ? isMonthly : isAnnual
    }
}
