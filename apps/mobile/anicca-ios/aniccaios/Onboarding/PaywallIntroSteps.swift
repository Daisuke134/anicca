import RevenueCat
import SwiftUI
import UserNotifications

/// 深い修行の案内: 入口（ためす・無料のまま）→ 無料との表 → 終わる前に知らせる日 → 値段。
/// 順番は Duolingo と同じ。どこで閉じても、無料のまま続けられる。
enum PaywallIntro {
    /// 終わる何日前に知らせるか。
    static let noticeDays = 2

    static func date(after days: Int, from now: Date = Date(), calendar: Calendar = .current) -> Date {
        calendar.date(byAdding: .day, value: days, to: now) ?? now
    }

    static func dayLabel(after days: Int, from now: Date = Date()) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: L10n.lang == "ja" ? "ja_JP" : L10n.lang == "en" ? "en_US" : L10n.lang)
        f.setLocalizedDateFormatFromTemplate("MMMd")
        return f.string(from: date(after: days, from: now))
    }

    /// ストアが実際にこの人へ出す無料期間の日数。出ない人、確かめられない人には nil。日数をコードに書かない。
    @MainActor static func trialDays(in offering: Offering?) async -> Int? {
        guard SubscriptionManager.shared.isConfigured else { return nil }
        let packages = [offering?.annual].compactMap { $0 } + (offering?.availablePackages ?? [])
        for package in packages {
            guard let offer = package.storeProduct.introductoryDiscount, offer.paymentMode == .freeTrial else { continue }
            let id = package.storeProduct.productIdentifier
            guard await Purchases.shared.checkTrialOrIntroDiscountEligibility(productIdentifiers: [id])[id]?.status == .eligible else { continue }
            switch offer.subscriptionPeriod.unit {
            case .day: return offer.subscriptionPeriod.value
            case .week: return offer.subscriptionPeriod.value * 7
            case .month: return offer.subscriptionPeriod.value * 30
            case .year: return offer.subscriptionPeriod.value * 365
            }
        }
        return nil
    }
}

/// お金がかかる前に、必ず知らせる。買った人の本当の期限から決めるので、買っていない人には届かない。
enum RenewalNotice {
    static let id = "paywall-trial-reminder"

    static func update(_ info: CustomerInfo) {
        let center = UNUserNotificationCenter.current()
        center.removePendingNotificationRequests(withIdentifiers: [id])
        guard let plan = info.entitlements.active.values.first, plan.willRenew, let end = plan.expirationDate else { return }
        let trial = plan.periodType == .trial
        let yearly = (plan.latestPurchaseDate.map { end.timeIntervalSince($0) } ?? 0) > 300 * 86_400
        guard trial || yearly else { return }
        let calendar = Calendar.current
        guard let day = calendar.date(byAdding: .day, value: trial ? -PaywallIntro.noticeDays : -7, to: end),
              let fire = calendar.date(bySettingHour: 10, minute: 0, second: 0, of: day), fire > Date() else { return }
        let content = UNMutableNotificationContent()
        content.title = L10n.t("アニッチャ", "Anicca")
        content.body = ElderScript.text(trial ? "offer.ending" : "offer.renew")
        content.sound = .default
        let trigger = UNCalendarNotificationTrigger(
            dateMatching: calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire), repeats: false)
        center.add(UNNotificationRequest(identifier: id, content: content, trigger: trigger))
    }
}

struct PaywallEntryStepView: View {
    /// 無料期間がある人にだけ「はじめは、お金がいらない」と言う。
    let hasTrial: Bool
    let onPremium: () -> Void
    let onFree: () -> Void

    private var line: String { hasTrial ? "offer.first" : "offer.plan" }

    var body: some View {
        ElderStage(face: "excited", text: ElderScript.text(line), note: ui("d.begin")) {
            VStack(spacing: AstryxTokens.space.s4) {
                Button(ui("d.free"), action: onFree).buttonStyle(ElderButtonStyle(quiet: true)).accessibilityIdentifier("paywall-entry-free")
                Button(ui("d.try"), action: onPremium).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("paywall-entry-continue")
            }
        }
        .task(id: line) {
            try? await Task.sleep(nanoseconds: 1_200_000_000)
            if !Task.isCancelled { ElderVoice.shared.say(line) }
        }
        .onDisappear { ElderVoice.shared.hush() }
    }
}

struct PaywallCompareStepView: View {
    let next: () -> Void

    private var rows: [(String, String, String)] {
        [(ui("d.r1"), "✓", "✓"), (ui("d.r2"), "✓", "✓"),
         (ui("d.r3"), ui("d.r3f"), ui("d.r3d")), (ui("d.r4"), ui("d.r4f"), ui("d.r4d"))]
    }

    var body: some View {
        ElderPanel(title: ui("d.table"), text: ElderScript.text("offer.compare")) {
            Grid(horizontalSpacing: AstryxTokens.space.s2, verticalSpacing: AstryxTokens.space.s4) {
                GridRow {
                    Text("").accessibilityHidden(true)
                    Text(ui("d.colfree")).foregroundStyle(ElderInk.soft)
                    Text(ui("d.coldeep")).foregroundStyle(ElderInk.lamp)
                }
                .font(AstryxTokens.font.supporting)
                ForEach(rows, id: \.0) { row in
                    GridRow {
                        Text(row.0).frame(maxWidth: .infinity, alignment: .leading)
                        Text(row.1).foregroundStyle(ElderInk.soft)
                        Text(row.2).foregroundStyle(ElderInk.lamp)
                    }
                    .font(AstryxTokens.font.label)
                    .accessibilityElement(children: .combine)
                }
            }
            .padding(AstryxTokens.space.s4)
            .background(RoundedRectangle(cornerRadius: AstryxTokens.radius.container).fill(ElderInk.veil))
        } footer: {
            Button(ui("next"), action: next).buttonStyle(ElderButtonStyle()).accessibilityIdentifier("paywall-compare-continue")
        }
        .task { ElderVoice.shared.say("offer.compare") }
        .onDisappear { ElderVoice.shared.hush() }
    }
}

struct PaywallReminderStepView: View {
    let trialDays: Int
    let next: () -> Void

    var body: some View {
        ElderPanel(title: ui("d.remind"), text: ElderScript.text("offer.remind")) {
            ElderCard(title: ui("d.today"), detail: ui("d.todaysub"), lit: true)
            if trialDays > PaywallIntro.noticeDays {
                ElderCard(title: PaywallIntro.dayLabel(after: trialDays - PaywallIntro.noticeDays), detail: ui("d.tell"))
            }
            ElderCard(title: PaywallIntro.dayLabel(after: trialDays), detail: ui("d.paid"))
        } footer: {
            Button(ui("d.price")) {
                Task {
                    // 「知らせる」と約束するので、ここで通知の許可をたずねる。
                    _ = await NotificationScheduler.shared.requestAuthorizationIfNeeded()
                    next()
                }
            }
            .buttonStyle(ElderButtonStyle())
            .accessibilityIdentifier("paywall-reminder-continue")
        }
        .task { ElderVoice.shared.say("offer.remind") }
        .onDisappear { ElderVoice.shared.hush() }
    }
}
