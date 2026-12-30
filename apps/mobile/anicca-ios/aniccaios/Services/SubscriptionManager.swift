import RevenueCat
import Foundation
import AdSupport
import StoreKit

@MainActor
final class SubscriptionManager: NSObject {
    static let shared = SubscriptionManager()
    private static let aniccaFallbackOfferingIdentifier = "anicca_variant_b"
    private var offerings: Offerings?
    private var offeringsRefreshGeneration = 0
    private(set) var isConfigured = false

    private override init() {
        super.init()
    }

    func configure() {
        // UIテストモード時はRevenueCat初期化をスキップ（CIシミュレータでApple IDダイアログを防止）
        let launchArguments = ProcessInfo.processInfo.arguments
        if launchArguments.contains("UITESTING") || launchArguments.contains("-UITESTING") {
            print("[RevenueCat] Skipped - UI testing mode")
            return
        }

        Purchases.logLevel = .info // .debugから変更（JWS tokenの長いログを抑制）
        let apiKey = AppConfig.revenueCatAPIKey
        
        // V2/StoreKit 2対応のシンプル構成
        // entitlementVerificationMode: .informational は推奨設定（検証結果を情報として提供）
        // 言語設定は自動検出されるため明示的な設定は不要
        Purchases.configure(
            with: Configuration.Builder(withAPIKey: apiKey)
                .with(entitlementVerificationMode: .informational)
                .build()
        )
        
        Purchases.shared.delegate = self

        // 起動直後にSDKキャッシュのOfferingをAppStateへプリロード
        if let cached = Purchases.shared.cachedOfferings,
           let preloaded = Self.resolveAniccaOffering(from: cached) {
            print("[SubscriptionManager] Pre-loading cached Anicca offering: \(preloaded.identifier)")
            AppState.shared.updateOffering(preloaded)
        }
        
        isConfigured = true

        // 登録時のキャッシュと以後の更新は PurchasesDelegate で一度だけ反映する。
        Task { await self.refreshOfferings() }
    }

    var purchaseOwner: SubscriptionOwner? {
        isConfigured ? syncContext.owner : nil
    }

    private var syncContext: SubscriptionSyncContext {
        let owner = SubscriptionOwner(session: AppState.shared.chatGeneration, appUserID: Purchases.shared.appUserID)
        return SubscriptionSyncContext(owner: owner, subscription: AppState.shared.subscriptionInfo)
    }

    func handleLogin(appUserId: String) async {
        guard isConfigured else { return }
        if Purchases.shared.appUserID != appUserId {
            _ = try? await Purchases.shared.logIn(appUserId)
        }
        await refreshOfferings()
    }
    
    func handleLogout() async {
        guard isConfigured else { return }
        // 匿名ユーザーの場合はログアウト不要
        guard !Purchases.shared.isAnonymous else {
            print("[RevenueCat] Skipping logout for anonymous user")
            return
        }
        _ = try? await Purchases.shared.logOut()
    }
    
    private static func resolveAniccaOffering(from offerings: Offerings) -> Offering? {
        PaywallOfferingSelection.resolve(
            current: offerings.current,
            all: offerings.all,
            fallbackIdentifier: aniccaFallbackOfferingIdentifier,
            isUsableForAnicca: { offering in
                let packages = offering.availablePackages
                return PaywallOfferingSelection.isUsableAnicca(
                    productIdentifiers: packages.map { $0.storeProduct.productIdentifier },
                    hasAnnualOrMonthlyPackage: packages.contains { $0.packageType == .annual || $0.packageType == .monthly }
                )
            },
            identifier: { offering in offering.identifier }
        )
    }

    @discardableResult
    func refreshOfferings() async -> Bool {
        guard isConfigured else { return false }
        offeringsRefreshGeneration += 1
        let requestID = offeringsRefreshGeneration
        AppState.shared.updateOffering(AppState.shared.cachedOffering)
        let requestStorefrontCountryCode = (await Storefront.current)?.countryCode
        AppState.shared.recordStorefrontCountryCode(requestStorefrontCountryCode)
        let requestStorefrontRevision = AppState.shared.storefrontRevision
        do {
            let result = try await Purchases.shared.offerings()
            let latestStorefrontCountryCode = (await Storefront.current)?.countryCode
            AppState.shared.recordStorefrontCountryCode(latestStorefrontCountryCode)
            guard PaywallOfferingSelection.isLatestRefresh(
                requestID: requestID,
                currentRequestID: offeringsRefreshGeneration
            ) else { return false }
            guard PaywallOfferingSelection.isUnchangedStorefrontRevision(
                startingRevision: requestStorefrontRevision,
                currentRevision: AppState.shared.storefrontRevision
            ) else { return false }
            guard PaywallStorefrontEligibility.sameStorefront(
                first: requestStorefrontCountryCode,
                second: latestStorefrontCountryCode
            ) else { return false }

            let aniccaOffering = Self.resolveAniccaOffering(from: result)
            print("[SubscriptionManager] Offerings loaded: current=\(result.current?.identifier ?? "nil"), selected=\(aniccaOffering?.identifier ?? "nil"), all=\(result.all.keys.joined(separator: ", "))")
            offerings = result
            AppState.shared.updateOffering(aniccaOffering, storefrontCountryCode: aniccaOffering == nil ? nil : requestStorefrontCountryCode)
            return aniccaOffering != nil
        } catch {
            guard PaywallOfferingSelection.isLatestRefresh(
                requestID: requestID,
                currentRequestID: offeringsRefreshGeneration
            ) else { return false }
            // Keep existing cached offering on error, but its storefront remains unverified.
            if AppState.shared.cachedOffering == nil {
                AppState.shared.updateOffering(nil)
            }
            return false
        }
    }

    func refreshCustomerInfo() async -> Bool? {
        guard isConfigured else { return nil }
        let initial = syncContext
        do {
            let customerInfo = try await Purchases.shared.customerInfo(fetchPolicy: .fetchCurrent)
            guard initial.canApplyCustomerInfo(to: syncContext) else { return nil }
            let subscription = SubscriptionInfo(info: customerInfo)
            AppState.shared.updateSubscriptionInfo(subscription)
            return subscription.isEntitled
        } catch {
            print("[SubscriptionManager] CustomerInfo refresh failed")
            return nil
        }
    }
    
    func syncNow() async {
        guard isConfigured else { return }
        let initial = syncContext
        // 1) 端末側の領収書同期
        do {
            _ = try await Purchases.shared.syncPurchases()
        } catch {
            print("[SubscriptionManager] syncPurchases failed: \(error)")
        }
        
        guard initial.owner == syncContext.owner else { return }
        // 2) サーバーへ契約の再取得を依頼する。利用量を返さない追加GETは不要。
        // 重要(1.6.3): "通常状態ユーザー（= ほぼ全員）" でもサーバがPro/Freeを判定できるようにする。
        // - RevenueCatの購読状態は端末内では分かるが、APNs配信量はサーバが決めるため、サーバ側SSOT(user_subscriptions)の更新が必要。
        // - ここでは Sign in with Apple の userId ではなく、RevenueCatの appUserID を SSOT の鍵として送る。
        //   backendは device-id から profileId(UUID) を解決して user_subscriptions(user_id=profileId) を更新する。
        let deviceId = AppState.shared.resolveDeviceId()
        let revenueCatAppUserId = initial.owner.appUserID.trimmingCharacters(in: .whitespacesAndNewlines)
        let userIdHeader = revenueCatAppUserId.isEmpty ? deviceId : revenueCatAppUserId

        var request = URLRequest(url: AppConfig.proxyBaseURL.appendingPathComponent("billing/revenuecat/sync"))
        request.httpMethod = "POST"
        request.timeoutInterval = 10.0 // 10秒でタイムアウト
        request.setValue(deviceId, forHTTPHeaderField: "device-id")
        request.setValue(userIdHeader, forHTTPHeaderField: "user-id")
        
        do {
            let (_, response) = try await NetworkSessionManager.shared.session.data(for: request)
            guard let httpResponse = response as? HTTPURLResponse else {
                print("[SubscriptionManager] Invalid response type")
                return
            }
            
            if !(200..<300).contains(httpResponse.statusCode) {
                print("[SubscriptionManager] Sync failed with status: \(httpResponse.statusCode)")
            }
        } catch {
            print("[SubscriptionManager] Sync error: \(error.localizedDescription)")
            // エラーでも続行（オフライン時など）
        }
    }
}

extension SubscriptionManager: PurchasesDelegate {
    func purchases(_ purchases: Purchases, receivedUpdated customerInfo: CustomerInfo) {
        // RevenueCat can enqueue this callback just before an account change.
        guard purchases.cachedCustomerInfo == customerInfo else { return }
        // 受信と保存の間で別のアカウントに切り替わる隙間を作らない。
        RenewalNotice.update(customerInfo)
        AppState.shared.updateSubscriptionInfo(from: customerInfo)

        // CustomerInfo also changes on restore, refresh and renewal. It is not a purchase.
        let owner = syncContext.owner
        Task { @MainActor in
            // The purchase UI can write the same receipt again before this task runs.
            guard owner == self.syncContext.owner else { return }
            await self.syncNow()
        }
    }

    // 追加: アプリ内課金のプロモーション対応（ベストプラクティス）
    func purchases(_ purchases: Purchases, readyForPromotedProduct product: StoreProduct, purchase: @escaping StartPurchaseBlock) {
        let initial = syncContext
        purchase { _, info, _, _ in
            guard let info else { return }
            Task { @MainActor in
                guard initial.canApplyCustomerInfo(to: self.syncContext) else { return }
                AppState.shared.updateSubscriptionInfo(from: info)
            }
        }
    }
}

@MainActor
extension SubscriptionInfo {
    init(info: CustomerInfo) {
        let entitlement = info.entitlements[AppConfig.revenueCatEntitlementId]

        let isActive = entitlement?.isActiveInCurrentEnvironment == true
        let plan: Plan = isActive ? .pro : .free
        let graceEnd = entitlement.flatMap { grant -> Date? in
            guard isActive,
                  let subscription = info.subscriptionsByProductIdentifier[grant.productIdentifier],
                  subscription.isSandbox == grant.isSandbox,
                  let end = subscription.gracePeriodExpiresDate,
                  end > Date(), end > (grant.expirationDate ?? .distantPast) else { return nil }
            return end
        }

        let productId = entitlement?.productIdentifier
        let offering = AppState.shared.cachedOffering
        let package = offering?
            .availablePackages
            .first(where: { $0.storeProduct.productIdentifier == productId })

        let mappedName: String? = {
            switch productId {
            case "ai.anicca.app.ios.monthly":
                return NSLocalizedString("subscription_plan_monthly", comment: "")
            default:
                return nil
            }
        }()

        let willRenew = entitlement?.willRenew ?? false
        let permanentGrant = entitlement.map { grant in
            grant.expirationDate == nil && (
                grant.productIdentifier == "ai.anicca.app.ios.lifetime" ||
                grant.store == .promotional ||
                info.nonSubscriptions.contains { $0.productIdentifier == grant.productIdentifier }
            )
        } ?? false
        let statusString = graceEnd != nil ? "in_grace_period" : Self.accessStatus(
            isActive: isActive, isTrial: entitlement?.periodType == .trial,
            willRenew: willRenew, expiresAt: entitlement?.expirationDate, permanentGrant: permanentGrant
        )
        self.init(
            plan: plan,
            status: statusString,
            currentPeriodEnd: graceEnd ?? entitlement?.expirationDate,
            managementURL: info.managementURL,
            lastSyncedAt: .now,
            productIdentifier: productId,
            // OS言語に合わせたローカライズを優先（4.0対策: アプリの現在のローカライズに合わせる）
            // mappedNameはNSLocalizedStringでOS言語に応じて適切に翻訳される
            planDisplayName: mappedName ?? package?.storeProduct.localizedTitle,
            priceDescription: package?.localizedPriceString,
            monthlyUsageLimit: nil,
            monthlyUsageRemaining: nil,
            monthlyUsageCount: nil,
            willRenew: willRenew
        )
    }
}
