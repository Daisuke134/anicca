import SwiftUI

// Finch s34-37型の4連ペイウォール。価格・無料期間はIssue未決のため OnboardingConfig の変数参照。
struct PaywallBody: View {
    let index: Int

    var body: some View {
        content
            .accessibilityElement(children: .contain)
            .accessibilityIdentifier("v13-paywall-s\(index)")
    }

    @ViewBuilder
    private var content: some View {
        VStack(spacing: 14) {
            switch index {
            case 0:
                paywallHead(L10n.t("プラスを\(OnboardingConfig.freeTrialDays)日間無料で試す",
                                   "Try Anicca Plus for \(OnboardingConfig.freeTrialDays) days free"),
                            L10n.t("アニッチャは無料で使えます", "Anicca is free to use"))
            case 1:
                paywallHead(L10n.t("終了の2日前にお知らせします", "We'll send a reminder 2 days before trial ends"),
                            L10n.t("いつでも解約できます", "Free to cancel anytime"))
            case 2:
                paywallHead(L10n.t("無料トライアル開始で50%オフ", "50% OFF when you start free trial"),
                            L10n.t("1回限りのオファー!", "One-time offer!"))
            default:
                VStack(spacing: 10) {
                    Text(L10n.t("\(OnboardingConfig.freeTrialDays)日間無料トライアルを開始",
                                "Start your \(OnboardingConfig.freeTrialDays)-day FREE trial"))
                        .font(.title3.bold()).multilineTextAlignment(.center)
                    VStack(alignment: .leading, spacing: 6) {
                        Label(L10n.t("1回限りのオファー適用済み", "One-time offer applied"), systemImage: "checkmark")
                            .font(.caption).foregroundStyle(Theme.green)
                        Text("\(L10n.t("今日", "Today")): \(L10n.t("すぐ使える", "instant access"))")
                        Text("\(L10n.t("5日目", "Day 5")): \(L10n.t("終了のお知らせ", "ending reminder"))")
                        Text("\(L10n.t("\(OnboardingConfig.freeTrialDays)日目", "Day \(OnboardingConfig.freeTrialDays)")): \(L10n.t("課金開始", "charge"))")
                    }
                    .font(.subheadline)
                    HStack(spacing: 8) {
                        Text(L10n.t("年額", "Yearly")).bold()
                        Text("$\(String(format: "%.2f", OnboardingConfig.priceYearlyList))").strikethrough().foregroundStyle(Theme.grey)
                        Text("$\(String(format: "%.2f", OnboardingConfig.priceYearly))").bold()
                        Text(L10n.t("/年", "/yr")).foregroundStyle(Theme.grey)
                    }
                    .padding(10)
                    .frame(maxWidth: .infinity)
                    .background(Theme.greenBright.opacity(0.2))
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                }
                .padding(16)
                .background(Theme.card)
                .clipShape(RoundedRectangle(cornerRadius: 16))
                .shadow(color: .black.opacity(0.06), radius: 4, y: 2)
                .padding(.horizontal, 24)
            }
        }
    }

    private func paywallHead(_ title: String, _ sub: String) -> some View {
        VStack(spacing: 8) {
            Text(title).font(.title3.bold()).multilineTextAlignment(.center).foregroundStyle(Theme.ink)
            Text(sub).font(.subheadline).foregroundStyle(Theme.grey)
        }
        .padding(.horizontal, 24)
    }
}
