import SwiftUI
import UserNotifications

/// Paywall intro flow (1.12.1): entry (Premium / Free) -> free vs Premium table -> trial-end reminder day -> plan cards.
/// Structure follows the winners (Duolingo: choose, compare, reminder, plans; close = stay free). Copy and art are Anicca's own.
enum PaywallIntro {
    /// Days before the end of the 3-day trial at which the reminder fires.
    static let trialDays = 3

    static func reminderDate(daysBefore: Int, from now: Date = Date(), calendar: Calendar = .current) -> Date {
        calendar.date(byAdding: .day, value: trialDays - daysBefore, to: now) ?? now
    }

    static func scheduleReminder(daysBefore: Int) {
        let center = UNUserNotificationCenter.current()
        let content = UNMutableNotificationContent()
        content.title = L10n.t("トライアルがまもなく終わります", "Your free trial ends soon")
        content.body = L10n.t("続けない場合は、設定からいつでも解約できます。", "If you don't want to continue, you can cancel anytime in Settings.")
        content.sound = .default
        var fire = Calendar.current.dateComponents([.year, .month, .day], from: reminderDate(daysBefore: daysBefore))
        fire.hour = 10
        let trigger = UNCalendarNotificationTrigger(dateMatching: fire, repeats: false)
        center.removePendingNotificationRequests(withIdentifiers: ["paywall-trial-reminder"])
        center.add(UNNotificationRequest(identifier: "paywall-trial-reminder", content: content, trigger: trigger))
    }

    static func dayLabel(daysBefore: Int) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: L10n.lang == "ja" ? "ja_JP" : "en_US")
        f.setLocalizedDateFormatFromTemplate("MMMd")
        return f.string(from: reminderDate(daysBefore: daysBefore))
    }
}

private struct IntroScaffold<Content: View>: View {
    let mascot: String
    let title: String
    let cta: String
    let ctaID: String
    let action: () -> Void
    @ViewBuilder var content: Content

    var body: some View {
        VStack(spacing: 16) {
            Spacer().frame(height: 36)
            Image("v13-" + mascot).resizable().scaledToFit().frame(height: 120)
                .accessibilityHidden(true)
            Text(title)
                .font(.system(size: 24, weight: .bold, design: .rounded))
                .foregroundStyle(Theme.ink)
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 24)
            content
            Spacer(minLength: 8)
            Button(action: action) {
                Text(cta).font(.system(size: 17, weight: .bold)).frame(maxWidth: .infinity).frame(height: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .accessibilityIdentifier(ctaID)
            .padding(.horizontal, 24)
            .padding(.bottom, 24)
        }
    }
}

struct PaywallEntryStepView: View {
    enum Choice { case premium, free }
    @State private var choice: Choice = .premium
    let onPremium: () -> Void
    let onFree: () -> Void

    var body: some View {
        VStack(spacing: 16) {
            Spacer().frame(height: 36)
            HStack(alignment: .center, spacing: 12) {
                Image("v13-happy").resizable().scaledToFit().frame(width: 84, height: 84).accessibilityHidden(true)
                Text(L10n.t("どう始めますか?", "How shall we start?"))
                    .font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
                    .padding(14)
                    .background(RoundedRectangle(cornerRadius: 14).fill(.white))
                    .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.edge, lineWidth: 2))
            }.padding(.horizontal, 24)
            option(.premium, title: L10n.t("プレミアム", "Premium"), sub: L10n.t("アニッチャと、1日5通を超えて話せる", "Keep talking with Anicca beyond 5 messages a day"),
                   badge: L10n.t("おすすめ", "BEST VALUE"), id: "paywall-entry-premium")
            option(.free, title: L10n.t("無料で使う", "Use for free"), sub: L10n.t("短い質問・1日5通のチャット・小さな毎日のゴール", "Short questions, 5 messages a day, small daily goals"),
                   badge: nil, id: "paywall-entry-free")
            Spacer()
            Button {
                choice == .premium ? onPremium() : onFree()
            } label: {
                Text(L10n.t("続ける", "Continue")).font(.system(size: 17, weight: .bold)).frame(maxWidth: .infinity).frame(height: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .accessibilityIdentifier("paywall-entry-continue")
            .padding(.horizontal, 24).padding(.bottom, 24)
        }
    }

    private func option(_ c: Choice, title: String, sub: String, badge: String?, id: String) -> some View {
        let selected = choice == c
        return Button { choice = c } label: {
            VStack(alignment: .leading, spacing: 6) {
                Text(title).font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
                Text(sub).font(.system(size: 13)).foregroundStyle(Theme.grey)
            }
            .frame(maxWidth: .infinity, alignment: .leading).padding(18)
            .background(RoundedRectangle(cornerRadius: 16).fill(selected ? Theme.green.opacity(0.12) : .white))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(selected ? Theme.green : Theme.edge, lineWidth: selected ? 3 : 2))
            .overlay(alignment: .topTrailing) {
                if let badge {
                    Text(badge).font(.system(size: 12, weight: .bold)).foregroundStyle(.white)
                        .padding(.horizontal, 10).padding(.vertical, 4).background(Capsule().fill(Theme.green)).offset(x: -8, y: -12)
                }
            }
        }
        .buttonStyle(.plain).accessibilityIdentifier(id).padding(.horizontal, 24)
    }
}

struct PaywallCompareStepView: View {
    let next: () -> Void
    private let rows: [(String, String, String)] = [
        (L10n.t("アニッチャとのチャット", "Chat with Anicca"), L10n.t("5通/日", "5/day"), L10n.t("無制限", "Unlimited")),
        (L10n.t("短い質問", "Short questions"), "✓", "✓"),
        (L10n.t("小さな毎日のゴール", "Small daily goals"), "✓", "✓"),
    ]

    var body: some View {
        IntroScaffold(mascot: "excited",
                      title: L10n.t("プレミアムで、アニッチャと\nもっと話せます", "With Premium, keep talking\nwith Anicca"),
                      cta: L10n.t("続ける", "Continue"), ctaID: "paywall-compare-continue", action: next) {
            VStack(spacing: 0) {
                HStack {
                    Spacer()
                    Text(L10n.t("無料", "FREE")).font(.system(size: 13, weight: .bold)).foregroundStyle(Theme.grey).frame(width: 70)
                    Text(L10n.t("プレミアム", "Premium")).font(.system(size: 13, weight: .bold)).foregroundStyle(Theme.green).frame(width: 86)
                }.padding(.vertical, 10)
                ForEach(Array(rows.enumerated()), id: \.offset) { _, r in
                    HStack {
                        Text(r.0).font(.system(size: 14)).foregroundStyle(Theme.ink)
                        Spacer()
                        Text(r.1).font(.system(size: 14)).foregroundStyle(Theme.grey).frame(width: 70)
                        Text(r.2).font(.system(size: r.2 == "✓" ? 18 : 13, weight: .bold)).foregroundStyle(Theme.green).frame(width: 86).minimumScaleFactor(0.7).lineLimit(1)
                    }.padding(.vertical, 14)
                }
            }.padding(.horizontal, 24)
        }
    }
}

struct PaywallReminderStepView: View {
    let next: () -> Void
    @State private var daysBefore = 2

    var body: some View {
        IntroScaffold(mascot: "canonical",
                      title: L10n.t("トライアル終了前に\nいつお知らせしますか?", "When should we remind you\nbefore your trial ends?"),
                      cta: L10n.t("3日間 無料で始める", "Start my 3 free days"), ctaID: "paywall-reminder-continue",
                      action: {
                          PaywallIntro.scheduleReminder(daysBefore: daysBefore)
                          next()
                      }) {
            VStack(spacing: 12) {
                row(2, L10n.t("2日前", "2 days before"))
                row(1, L10n.t("1日前", "1 day before"))
                Text(L10n.t("解約は簡単。ペナルティや手数料はありません。", "Easy to cancel. No penalties or fees."))
                    .font(.system(size: 13)).foregroundStyle(Theme.grey).padding(.top, 8)
            }.padding(.horizontal, 24)
        }
    }

    private func row(_ d: Int, _ label: String) -> some View {
        let selected = daysBefore == d
        return Button { daysBefore = d } label: {
            HStack {
                Text(label).font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
                Spacer()
                Text(PaywallIntro.dayLabel(daysBefore: d)).font(.system(size: 17, weight: .bold)).foregroundStyle(Theme.ink)
            }
            .padding(18)
            .background(RoundedRectangle(cornerRadius: 16).fill(selected ? Theme.green.opacity(0.12) : .white))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(selected ? Theme.green : Theme.edge, lineWidth: selected ? 3 : 2))
        }
        .buttonStyle(.plain).accessibilityIdentifier("paywall-reminder-\(d)")
    }
}
