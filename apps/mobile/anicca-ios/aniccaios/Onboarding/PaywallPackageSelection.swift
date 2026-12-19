import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// Reconciles a paywall choice against the latest available package instances.
/// Kept independent of RevenueCat so selection can be tested without StoreKit.
enum PaywallPackageSelection {
    static func resolve<Candidate: Identifiable>(
        packages: [Candidate],
        selectedID: Candidate.ID?,
        isAnnual: (Candidate) -> Bool,
        isMonthly: (Candidate) -> Bool
    ) -> Candidate? {
        if let selectedID,
           let current = packages.first(where: { $0.id == selectedID }) {
            return current
        }

        return packages.first(where: isAnnual) ?? packages.first(where: isMonthly)
    }

    static func containsCurrentInstance<Candidate: AnyObject>(_ candidate: Candidate, in candidates: [Candidate]) -> Bool {
        candidates.contains { $0 === candidate }
    }
}

/// Stable display ordering for paywall plan cards (Issue #9356: every plan
/// on sale is visible on the first screen). Lower rank sorts first; equal
/// ranks keep the offering's own order.
enum PaywallPlanOrdering {
    static func ordered<Candidate>(_ candidates: [Candidate], rank: (Candidate) -> Int) -> [Candidate] {
        candidates.enumerated()
            .sorted { lhs, rhs in
                let leftRank = rank(lhs.element)
                let rightRank = rank(rhs.element)
                if leftRank != rightRank { return leftRank < rightRank }
                return lhs.offset < rhs.offset
            }
            .map(\.element)
    }
}

/// Fails closed unless both the App Store region and its refreshed offering are known.
enum PaywallStorefrontEligibility {
    static func sameStorefront(first: String?, second: String?) -> Bool {
        first?.uppercased() == second?.uppercased()
    }

    static func includesLifetime(countryCode: String?, offeringCountryCode: String?) -> Bool {
        guard let countryCode, let offeringCountryCode else { return false }
        let currentCountry = countryCode.uppercased()
        return offeringCountryCode.uppercased() == currentCountry
    }

    static func allowsPurchase(
        packageIsLifetime: Bool,
        packageIsCurrent: Bool,
        countryCode: String?,
        offeringCountryCode: String?
    ) -> Bool {
        packageIsCurrent && (!packageIsLifetime || includesLifetime(
            countryCode: countryCode,
            offeringCountryCode: offeringCountryCode
        ))
    }
}


/// Soft entry applies even while RevenueCat still assigns the retired hard offering.
/// Keep historical identifiers for offering selection and analytics compatibility.
enum PaywallGateVariant: String, Equatable {
    case soft
    case hard

    static let hardOfferingIdentifier = "anicca_variant_b_hard"
    static let experimentIdentifier = "HARD-PAYWALL-20261108"

    static func resolve(offeringIdentifier: String?) -> PaywallGateVariant { .soft }

    static func showsCloseButton(flowID: String, variant: PaywallGateVariant) -> Bool { true }
}

enum PaywallOfferingSelection {
    static func isLatestRefresh(requestID: Int, currentRequestID: Int) -> Bool {
        requestID == currentRequestID
    }

    static func isUnchangedStorefrontRevision(startingRevision: Int, currentRevision: Int) -> Bool {
        startingRevision == currentRevision
    }

    static func resolve<Offering>(
        current: Offering?,
        all: [String: Offering],
        fallbackIdentifier: String,
        isUsableForAnicca: (Offering) -> Bool,
        identifier: (Offering) -> String
    ) -> Offering? {
        // A running RevenueCat Experiment delivers the assigned offering as
        // `current`. When that assignment is one of the experiment
        // offerings (control or treatment), it must win over the configured
        // fallback so the A/B split actually reaches the plan screen.
        if let current, isUsableForAnicca(current) {
            let currentIdentifier = identifier(current)
            if currentIdentifier == fallbackIdentifier
                || currentIdentifier == PaywallGateVariant.hardOfferingIdentifier {
                return current
            }
        }
        // The app's plan screen must include its configured Lifetime product,
        // even when the shared current offering points at legacy subscriptions.
        if let configured = all[fallbackIdentifier], isUsableForAnicca(configured) {
            return configured
        }
        if let current, isUsableForAnicca(current) {
            return current
        }
        return nil
    }

    static func isUsableAnicca(productIdentifiers: [String], hasAnnualOrMonthlyPackage: Bool) -> Bool {
        guard hasAnnualOrMonthlyPackage, !productIdentifiers.isEmpty else { return false }
        return productIdentifiers.allSatisfy { $0.hasPrefix("ai.anicca.app.ios.") }
    }
}

/// Finch layout (the category winner): annual is highlighted and selected
/// by default, with its free-trial line, and monthly sits on the same
/// screen. Weekly and lifetime stay inside `anicca_variant_b` and unfold
/// behind "Other plans". Packages from any other app are not shown.
enum PaywallPlanDisplay {
    static func isVisible(planName: String) -> Bool {
        // 1.12.1 (owner 2026-12-07, "follow the winners", "remove lifetime"): two plans,
        // annual (default, with free trial) and monthly. Weekly and lifetime stay in the
        // offering but are not shown.
        planName == "annual" || planName == "monthly"
    }

    /// Plans on the first screen (same pair as the visible plans).
    static func isPrimary(planName: String) -> Bool {
        planName == "annual" || planName == "monthly"
    }

    static func rank(planName: String) -> Int {
        switch planName {
        case "annual": return 0
        case "monthly": return 1
        default: return 3
        }
    }
}

/// First screen is the Finch pair (annual + monthly). Every other visible
/// package stays purchasable and keeps its order behind "Other plans".
/// With no primary package, nothing is folded.
enum PaywallPlanPresentation {
    static func featured<Candidate>(_ candidates: [Candidate], isPrimary: (Candidate) -> Bool) -> [Candidate] {
        let primary = candidates.filter(isPrimary)
        return primary.isEmpty ? candidates : primary
    }

    static func folded<Candidate>(_ candidates: [Candidate], isPrimary: (Candidate) -> Bool) -> [Candidate] {
        guard candidates.contains(where: isPrimary) else { return [] }
        return candidates.filter { !isPrimary($0) }
    }
}

/// Empty offerings must not trap the user. After the wait, the paywall
/// offers a retry; the close button stays available the whole time.
enum PaywallLoadRecovery {
    static let retryDelay: Double = 5

    static func shouldOfferRetry(packagesEmpty: Bool, elapsed: Double) -> Bool {
        packagesEmpty && elapsed >= retryDelay
    }
}

/// One reassurance line under the purchase button. "No payment now" is
/// promised only after this package's free trial is confirmed eligible.
enum PaywallTrustLine {
    static let noPaymentNowAndCancelKey = "paywall_no_payment_now_cancel"
    static let cancelAnytimeKey = "paywall_cancel_anytime_settings"

    static func localizationKey(trialEligible: Bool) -> String {
        trialEligible ? noPaymentNowAndCancelKey : cancelAnytimeKey
    }
}

/// Whether the paywall may be presented at all (user rule, 2026-11-15:
/// a user who already pays never sees a paywall; everyone else does).
/// This is the single decision point every paywall entry uses, mirroring
/// the documented defaults of Superwall and RevenueCat: read the
/// entitlement before presenting, and present only to non-subscribers.
/// When the cached state may be stale, a live refresh decides; a failed
/// refresh falls back to the cached state rather than guessing.
enum PaywallPresentationPolicy {
    static func shouldPresent(isEntitled: Bool) -> Bool { !isEntitled }

    static func shouldPresent(refreshedIsEntitled: Bool?, cachedIsEntitled: Bool) -> Bool {
        if let refreshedIsEntitled { return shouldPresent(isEntitled: refreshedIsEntitled) }
        return shouldPresent(isEntitled: cachedIsEntitled)
    }
}

/// Unknown eligibility may describe the offer conditionally, but must not promise a free purchase.
enum PaywallTrialPresentation: String, Equatable {
    case none
    case conditional
    case eligible

    static func resolve(hasFreeTrial: Bool, isEligible: Bool?) -> Self {
        guard hasFreeTrial else { return .none }
        switch isEligible {
        case .some(true): return .eligible
        case .some(false): return .none
        case .none: return .conditional
        }
    }
}

/// Geometry decides visibility, never identity. Scrolling the same disclosure must not recount it.
struct PaywallDisclosure: Hashable {
    let product: String
    let offering: String
    let hasTrial: Bool
    let presentation: PaywallTrialPresentation
    let priceMicros: Int?
    let currencyCode: String?

    // Keep the regular billed amount exact across StoreKit, JSON and the query engine.
    private static func micros(_ amount: Decimal) -> Int? {
        guard !amount.isNaN, amount > 0, amount <= Decimal(9007199254740991) / 1000000 else { return nil }
        let scaled = amount * 1000000
        let integer = NSDecimalNumber(decimal: scaled).intValue
        return Decimal(integer) == scaled ? integer : nil
    }

    init?(product: String, offering: String, hasTrial: Bool, presentation: PaywallTrialPresentation,
          lifetime: Bool, billingPeriod: String?, trialDuration: String?,
          localizedPrice: String, price: Decimal, currency: String?, frame: CGRect, viewport: CGRect, active: Bool, covered: Bool) {
        func present(_ text: String?) -> Bool {
            text?.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty == false
        }
        guard present(localizedPrice),
              lifetime ? !hasTrial : present(billingPeriod),
              presentation == .none || (hasTrial && present(trialDuration)),
              active, !covered, !frame.isEmpty, !viewport.isEmpty, viewport.contains(frame) else { return nil }
        self.product = product
        self.offering = offering
        self.hasTrial = hasTrial
        self.presentation = presentation
        let amount = Self.micros(price)
        let validCurrency: String? = currency.flatMap { code in
            code.utf8.count == 3 && code.utf8.allSatisfy { (65...90).contains($0) }
                && code != "XXX" && code != "XTS" ? code : nil
        }
        self.priceMicros = validCurrency == nil ? nil : amount
        self.currencyCode = amount == nil ? nil : validCurrency
    }
}
