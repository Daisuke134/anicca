// SubscriptionInfoTests.swift
// Hard Paywall + Monthly + Free Trial - Unit Tests
// TDD: RED Phase

import XCTest
@testable import aniccaios

final class SubscriptionInfoTests: XCTestCase {

    // MARK: - isActiveSubscriber Tests

    func test_isActiveSubscriber_whenActive_returnsTrue() {
        let info = SubscriptionInfo(
            plan: .pro,
            status: "active",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: true
        )
        XCTAssertTrue(info.isActiveSubscriber)
    }

    func test_isActiveSubscriber_whenTrialing_returnsTrue() {
        let info = SubscriptionInfo(
            plan: .pro,
            status: "trialing",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: true
        )
        XCTAssertTrue(info.isActiveSubscriber)
    }

    func test_nonRenewingPaidAndTrialAccessEndsAtTheStoredDeadline() {
        for status in ["canceled", "trialing", "in_grace_period"] {
            var info = SubscriptionInfo.free
            info.plan = .pro
            info.status = status
            info.willRenew = false
            for end: Date? in [.distantFuture, .now, .distantPast, nil] {
                info.currentPeriodEnd = end
                let expected = end == .distantFuture
                XCTAssertEqual(info.isEntitled, expected)
                XCTAssertEqual(info.isActiveSubscriber, expected)
                XCTAssertEqual(info.shouldShowPaywall, !expected)
                XCTAssertEqual(info.isSubscriptionExpiredOrCanceled, !expected)
            }
            info.currentPeriodEnd = .distantFuture
            info.plan = .free
            XCTAssertFalse(info.isEntitled)
            XCTAssertFalse(info.isActiveSubscriber)
        }
    }

    func test_statusFromAnActiveGrantDependsOnThePeriodNotTheProductName() {
        XCTAssertEqual(SubscriptionInfo.accessStatus(isActive: true, isTrial: false, willRenew: false, expiresAt: nil), "canceled")
        XCTAssertEqual(SubscriptionInfo.accessStatus(isActive: true, isTrial: false, willRenew: false, expiresAt: nil, permanentGrant: true), "active")
        XCTAssertEqual(SubscriptionInfo.accessStatus(isActive: true, isTrial: false, willRenew: false, expiresAt: .distantPast, permanentGrant: true), "canceled")
        XCTAssertEqual(SubscriptionInfo.accessStatus(isActive: true, isTrial: false, willRenew: false, expiresAt: .distantFuture), "canceled")
        XCTAssertEqual(SubscriptionInfo.accessStatus(isActive: true, isTrial: true, willRenew: false, expiresAt: nil), "trialing")
        XCTAssertEqual(SubscriptionInfo.accessStatus(isActive: false, isTrial: false, willRenew: true, expiresAt: nil), "expired")
    }

    func test_nonRenewingLifetimeStillHasAccessWithoutDeadline() {
        var info = SubscriptionInfo.free
        info.plan = .pro
        info.status = "active"
        info.willRenew = false
        info.productIdentifier = "ai.anicca.app.ios.lifetime"
        XCTAssertTrue(info.isEntitled)
        XCTAssertTrue(info.isActiveSubscriber)
    }

    func test_usageIsRetainedOnlyForTheSameAccountProductAndPeriod() {
        let session = UUID()
        let owner = SubscriptionOwner(session: session, appUserID: "a")
        var stored = SubscriptionInfo.free
        stored.plan = .pro
        stored.status = "active"
        stored.productIdentifier = "monthly"
        stored.currentPeriodEnd = .distantFuture
        stored.monthlyUsageLimit = 80
        stored.monthlyUsageRemaining = 77
        stored.monthlyUsageCount = 3

        var incoming = stored
        incoming.monthlyUsageLimit = nil
        incoming.monthlyUsageRemaining = nil
        incoming.monthlyUsageCount = nil
        incoming.lastSyncedAt = .now
        incoming.willRenew = false
        incoming.status = "canceled"
        func receiving(_ info: SubscriptionInfo, previous: SubscriptionOwner?) -> SubscriptionInfo {
            SubscriptionSyncContext(owner: owner, subscription: info)
                .preservingUsage(from: stored, previousOwner: previous)
        }

        let retained = receiving(incoming, previous: owner)
        XCTAssertEqual(retained.monthlyUsageLimit, 80)
        XCTAssertEqual(retained.monthlyUsageRemaining, 77)
        XCTAssertEqual(retained.monthlyUsageCount, 3)
        XCTAssertEqual(retained.status, "canceled")
        XCTAssertEqual(retained.lastSyncedAt, incoming.lastSyncedAt)
        XCTAssertEqual(receiving(incoming, previous: nil), incoming)
        XCTAssertEqual(receiving(incoming, previous: SubscriptionOwner(session: UUID(), appUserID: "a")), incoming)
        XCTAssertEqual(receiving(incoming, previous: SubscriptionOwner(session: session, appUserID: "b")), incoming)
        var changed = incoming
        changed.currentPeriodEnd = .now
        XCTAssertEqual(receiving(changed, previous: owner), changed)
        changed = incoming
        changed.productIdentifier = "yearly"
        XCTAssertEqual(receiving(changed, previous: owner), changed)
        changed = incoming
        changed.plan = .free
        XCTAssertEqual(receiving(changed, previous: owner), changed)
        changed = incoming
        changed.monthlyUsageCount = 9
        XCTAssertEqual(receiving(changed, previous: owner), changed)
    }

    func test_customerRefreshAcceptsUsageChangesButNotNewEntitlementsOrAccounts() {
        let session = UUID()
        let initial = SubscriptionSyncContext(owner: SubscriptionOwner(session: session, appUserID: "a"), subscription: .free)
        func accepts(_ info: SubscriptionInfo, sessionID: UUID, user: String = "a") -> Bool {
            initial.canApplyCustomerInfo(to: SubscriptionSyncContext(
                owner: SubscriptionOwner(session: sessionID, appUserID: user), subscription: info))
        }
        var updated = SubscriptionInfo.free
        updated.monthlyUsageRemaining = 10
        XCTAssertTrue(accepts(updated, sessionID: session))
        XCTAssertFalse(accepts(updated, sessionID: UUID()))
        XCTAssertFalse(accepts(updated, sessionID: session, user: "b"))
        updated.plan = .pro
        updated.status = "active"
        XCTAssertFalse(accepts(updated, sessionID: session))
        updated = .free
        updated.lastSyncedAt = .distantFuture
        XCTAssertFalse(accepts(updated, sessionID: session))
    }

    func test_isActiveSubscriber_whenCanceled_returnsFalse() {
        let info = SubscriptionInfo(
            plan: .pro,
            status: "canceled",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: false
        )
        XCTAssertFalse(info.isActiveSubscriber)
    }

    func test_isActiveSubscriber_whenProExpired_returnsFalse() {
        // plan=.pro でも status="expired" ならブロック
        let info = SubscriptionInfo(
            plan: .pro,
            status: "expired",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertFalse(info.isActiveSubscriber)
    }

    func test_isActiveSubscriber_whenProUnknownStatus_returnsFalse() {
        // fail-close: 未知のステータスはブロック
        let info = SubscriptionInfo(
            plan: .pro,
            status: "some_unknown_status",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertFalse(info.isActiveSubscriber)
    }

    func test_isActiveSubscriber_whenGracePlanWithGraceStatus_returnsTrue() {
        let info = SubscriptionInfo(
            plan: .grace,
            status: "grace",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertTrue(info.isActiveSubscriber)
    }

    func test_isActiveSubscriber_whenGracePlanWithExpiredStatus_returnsFalse() {
        // fail-close: .grace でも status が allowlist 外ならブロック
        let info = SubscriptionInfo(
            plan: .grace,
            status: "expired",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertFalse(info.isActiveSubscriber)
    }

    func test_isActiveSubscriber_whenProWithGraceStatus_returnsTrue() {
        // 後方互換: plan=.pro, status=in_grace_period のケース
        let info = SubscriptionInfo(
            plan: .pro,
            status: "in_grace_period",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertTrue(info.isActiveSubscriber)
    }

    // MARK: - isSubscriptionExpiredOrCanceled Tests

    func test_isExpiredOrCanceled_whenExpired_returnsTrue() {
        let info = SubscriptionInfo(
            plan: .pro,
            status: "expired",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertTrue(info.isSubscriptionExpiredOrCanceled)
    }

    func test_isExpiredOrCanceled_whenFree_returnsTrue() {
        let info = SubscriptionInfo.free
        XCTAssertTrue(info.isSubscriptionExpiredOrCanceled)
    }

    func test_isExpiredOrCanceled_whenCanceled_returnsTrue() {
        let info = SubscriptionInfo(
            plan: .pro,
            status: "canceled",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: false
        )
        XCTAssertTrue(info.isSubscriptionExpiredOrCanceled)
    }

    func test_isExpiredOrCanceled_whenActive_returnsFalse() {
        let info = SubscriptionInfo(
            plan: .pro,
            status: "active",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: true
        )
        XCTAssertFalse(info.isSubscriptionExpiredOrCanceled)
    }

    func test_isExpiredOrCanceled_whenTrialing_returnsFalse() {
        let info = SubscriptionInfo(
            plan: .pro,
            status: "trialing",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: true
        )
        XCTAssertFalse(info.isSubscriptionExpiredOrCanceled)
    }

    func test_isExpiredOrCanceled_whenGracePlanWithGraceStatus_returnsFalse() {
        let info = SubscriptionInfo(
            plan: .grace,
            status: "grace",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertFalse(info.isSubscriptionExpiredOrCanceled)
    }

    func test_isExpiredOrCanceled_whenProWithGraceStatus_returnsFalse() {
        // 後方互換: plan=.pro, status=billing_issue のケース
        let info = SubscriptionInfo(
            plan: .pro,
            status: "billing_issue",
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertFalse(info.isSubscriptionExpiredOrCanceled)
    }

    func test_isExpiredOrCanceled_whenFreeWithGraceStatus_returnsTrue() {
        // セキュリティ: plan=.free は status に関わらず常にブロック
        let info = SubscriptionInfo(
            plan: .free,
            status: "billing_issue",  // grace 系ステータスでも free ならブロック
            currentPeriodEnd: nil,
            managementURL: nil,
            lastSyncedAt: .now,
            productIdentifier: nil,
            planDisplayName: nil,
            priceDescription: nil,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: nil
        )
        XCTAssertTrue(info.isSubscriptionExpiredOrCanceled)
    }
}
