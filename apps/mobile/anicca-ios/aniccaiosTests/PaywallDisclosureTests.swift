import XCTest
import RevenueCat
@testable import aniccaios

final class PaywallDisclosureTests: XCTestCase {
    func testFreeTrialRequiresThisProductsOfferAndConfirmedEligibility() {
        XCTAssertEqual(PaywallTrialPresentation.resolve(hasFreeTrial: true, isEligible: true), .eligible)
        XCTAssertEqual(PaywallTrialPresentation.resolve(hasFreeTrial: true, isEligible: false), .none)
    }

    func testUnknownEligibilityKeepsTheOfferConditional() {
        XCTAssertEqual(PaywallTrialPresentation.resolve(hasFreeTrial: true, isEligible: nil), .conditional)
    }

    func testLifetimeOrAnotherProductWithoutAFreeTrialCannotInheritAnAnnualTrial() {
        for eligibility in [true, false, nil] as [Bool?] {
            XCTAssertEqual(PaywallTrialPresentation.resolve(hasFreeTrial: false, isEligible: eligibility), .none)
        }
    }

    // Issue #9356: every plan is a card on the first screen, longest
    // commitment first — annual, monthly, weekly, lifetime.
    func testPlanOrderingPutsAnnualFirstAndLifetimeLast() {
        let ranks = ["annual": 0, "monthly": 1, "weekly": 2, "lifetime": 3]
        let ordered = PaywallPlanOrdering.ordered(["weekly", "lifetime", "monthly", "annual"]) { ranks[$0] ?? 4 }
        XCTAssertEqual(ordered, ["annual", "monthly", "weekly", "lifetime"])
    }

    func testPlanOrderingIsStableWithinEqualRanks() {
        let ordered = PaywallPlanOrdering.ordered(["b", "a", "c"]) { _ in 0 }
        XCTAssertEqual(ordered, ["b", "a", "c"])
    }

    // Issue #9356 E2E contract: the Maestro flows address plan cards as
    // paywall-plan-annual / -monthly / -weekly / -lifetime. PackageType's
    // rawValue is an Int, so the identifier suffix must come from the
    // explicit name mapping — never from rawValue (build-830 E2E failed
    // twice on numeric ids while all four cards were on screen).
    func testPlanIdentifierNamesMatchTheE2EContract() {
        XCTAssertEqual(PaywallVariantBView.planIdentifierName(for: .annual), "annual")
        XCTAssertEqual(PaywallVariantBView.planIdentifierName(for: .monthly), "monthly")
        XCTAssertEqual(PaywallVariantBView.planIdentifierName(for: .weekly), "weekly")
        XCTAssertEqual(PaywallVariantBView.planIdentifierName(for: .lifetime), "lifetime")
    }

    // 1.12.1 (owner 2026-12-07): annual and monthly only; weekly and lifetime stay in the
    // offering but are not shown.
    func testPaywallShowsAnnualAndMonthly() {
        XCTAssertTrue(PaywallPlanDisplay.isPrimary(planName: "annual"))
        XCTAssertTrue(PaywallPlanDisplay.isPrimary(planName: "monthly"))
        XCTAssertFalse(PaywallPlanDisplay.isPrimary(planName: "weekly"))
        XCTAssertFalse(PaywallPlanDisplay.isPrimary(planName: "lifetime"))
        XCTAssertTrue(PaywallPlanDisplay.isVisible(planName: "annual"))
        XCTAssertTrue(PaywallPlanDisplay.isVisible(planName: "monthly"))
        XCTAssertFalse(PaywallPlanDisplay.isVisible(planName: "weekly"))
        XCTAssertFalse(PaywallPlanDisplay.isVisible(planName: "lifetime"))
        XCTAssertFalse(PaywallPlanDisplay.isVisible(planName: "six-month"))
        XCTAssertFalse(PaywallPlanDisplay.isVisible(planName: "custom"))
        XCTAssertLessThan(PaywallPlanDisplay.rank(planName: "annual"), PaywallPlanDisplay.rank(planName: "monthly"))
    }

    func testFirstScreenFeaturesAnnualAndMonthlyAndFoldsTheOtherPlans() {
        let ordered = PaywallPlanOrdering.ordered(["weekly", "lifetime", "monthly", "annual"]) {
            PaywallPlanDisplay.rank(planName: $0)
        }
        XCTAssertEqual(ordered, ["annual", "monthly", "weekly", "lifetime"])
        XCTAssertEqual(
            PaywallPlanPresentation.featured(ordered) { PaywallPlanDisplay.isPrimary(planName: $0) },
            ["annual", "monthly"]
        )
        XCTAssertEqual(
            PaywallPlanPresentation.folded(ordered) { PaywallPlanDisplay.isPrimary(planName: $0) },
            ["weekly", "lifetime"]
        )
        let withoutPrimary = ["weekly", "lifetime"]
        XCTAssertEqual(
            PaywallPlanPresentation.featured(withoutPrimary) { PaywallPlanDisplay.isPrimary(planName: $0) },
            withoutPrimary
        )
        XCTAssertTrue(PaywallPlanPresentation.folded(withoutPrimary) { PaywallPlanDisplay.isPrimary(planName: $0) }.isEmpty)
        XCTAssertEqual(PaywallTrustLine.localizationKey(trialEligible: true), "paywall_no_payment_now_cancel")
        XCTAssertEqual(PaywallTrustLine.localizationKey(trialEligible: false), "paywall_cancel_anytime_settings")
        XCTAssertFalse(PaywallLoadRecovery.shouldOfferRetry(packagesEmpty: true, elapsed: 4))
        XCTAssertTrue(PaywallLoadRecovery.shouldOfferRetry(packagesEmpty: true, elapsed: 5))
        XCTAssertFalse(PaywallLoadRecovery.shouldOfferRetry(packagesEmpty: false, elapsed: 5))
    }

    // User rule (2026-11-15): a user who already pays never sees a
    // paywall; everyone else does. The live refresh decides when it
    // succeeds; the cached state is only the fallback for a failed one.
    func testPaywallPresentationPolicyHidesPaywallFromSubscribers() {
        XCTAssertFalse(PaywallPresentationPolicy.shouldPresent(isEntitled: true))
        XCTAssertTrue(PaywallPresentationPolicy.shouldPresent(isEntitled: false))
    }

    func testPaywallPresentationPolicyPrefersTheLiveRefresh() {
        XCTAssertFalse(PaywallPresentationPolicy.shouldPresent(refreshedIsEntitled: true, cachedIsEntitled: false))
        XCTAssertTrue(PaywallPresentationPolicy.shouldPresent(refreshedIsEntitled: false, cachedIsEntitled: true))
    }

    func testPaywallPresentationPolicyFallsBackToCacheWhenRefreshFails() {
        XCTAssertFalse(PaywallPresentationPolicy.shouldPresent(refreshedIsEntitled: nil, cachedIsEntitled: true))
        XCTAssertTrue(PaywallPresentationPolicy.shouldPresent(refreshedIsEntitled: nil, cachedIsEntitled: false))
    }

    // The home card states why the word is there (user rule, 2026-11-15:
    // the simulation's effect must be visible). The chosen intervention
    // and notification deliveries say they were chosen from the person's
    // answers. Unselected model candidates are never exposed as deck cards.
    func testHomeDeckCaptionKeysByOrigin() {
        let quote = Quote(id: "q1", text: "x")
        XCTAssertEqual(HomeDeckCard(quote: quote, origin: .selectedIntervention, deliveryId: nil).selectionCaptionKey, "feed_chosen_from_answers")
        XCTAssertEqual(HomeDeckCard(quote: quote, origin: .notification, deliveryId: nil).selectionCaptionKey, "feed_chosen_from_answers")
    }
}

final class PaywallPriceHierarchyTests: XCTestCase {
    func testOffByDefaultEveryoneGetsControl() {
        XCTAssertFalse(PaywallPriceHierarchyExperiment.isEnabled)
        XCTAssertEqual(PaywallPriceHierarchyExperiment.arm(appUserID: "u1", languageCode: "ja"), .control)
    }

    func testOnlyJapaneseUsersWithAnIDAreAssigned() {
        XCTAssertEqual(PaywallPriceHierarchyExperiment.arm(appUserID: "u1", languageCode: "en", enabled: true), .control)
        XCTAssertEqual(PaywallPriceHierarchyExperiment.arm(appUserID: nil, languageCode: "ja", enabled: true), .control)
        XCTAssertEqual(PaywallPriceHierarchyExperiment.arm(appUserID: "", languageCode: "ja", enabled: true), .control)
    }

    func testAssignmentIsStableAndRoughlyEven() {
        var counts: [PaywallPriceHierarchyArm: Int] = [:]
        for i in 0..<1000 {
            let id = "$RCAnonymousID:test-\(i)"
            let a = PaywallPriceHierarchyExperiment.arm(appUserID: id, languageCode: "ja", enabled: true)
            XCTAssertEqual(a, PaywallPriceHierarchyExperiment.arm(appUserID: id, languageCode: "ja", enabled: true))
            counts[a, default: 0] += 1
        }
        XCTAssertGreaterThan(counts[.control] ?? 0, 400)
        XCTAssertGreaterThan(counts[.monthlyFirst] ?? 0, 400)
    }

    func testArrangementOnlyChangesOrderAndProminence() {
        let plans = ["annual", "monthly"]
        XCTAssertEqual(PaywallPriceHierarchyExperiment.arranged(plans, arm: .control) { $0 == "monthly" }, ["annual", "monthly"])
        XCTAssertEqual(PaywallPriceHierarchyExperiment.arranged(plans, arm: .monthlyFirst) { $0 == "monthly" }, ["monthly", "annual"])
        XCTAssertTrue(PaywallPriceHierarchyExperiment.isProminent(isMonthly: true, isAnnual: false, arm: .monthlyFirst))
        XCTAssertFalse(PaywallPriceHierarchyExperiment.isProminent(isMonthly: false, isAnnual: true, arm: .monthlyFirst))
        XCTAssertTrue(PaywallPriceHierarchyExperiment.isProminent(isMonthly: false, isAnnual: true, arm: .control))
    }
}
