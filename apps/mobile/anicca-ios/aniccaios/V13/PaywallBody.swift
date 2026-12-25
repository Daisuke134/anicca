import SwiftUI

// 診断用の案内画面だけで使う。実際の価格と更新条件は PaywallVariantBView が Apple から読んで表示する。
struct PaywallBody: View {
    let index: Int

    var body: some View {
        VStack(spacing: 8) {
            Text(L10n.t("アニッチャは無料で使えます", "Anicca is free to use"))
                .font(.title3.bold()).multilineTextAlignment(.center).foregroundStyle(Theme.ink)
            Text(L10n.t("プランの料金と更新の条件は、次の画面で確認できます", "See plan prices and renewal terms on the next screen"))
                .font(.subheadline).foregroundStyle(Theme.grey).multilineTextAlignment(.center)
        }
        .padding(.horizontal, 24)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("v13-paywall-s\(index)")
    }
}
