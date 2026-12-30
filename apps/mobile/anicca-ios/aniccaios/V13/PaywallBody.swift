import SwiftUI

// Finch s34-37型の4連ペイウォールのうち、実際に出るのは1枚目だけ。価格・無料期間はコードに書かず StoreKit から読む。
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
            // Only index 0 is produced (OnboardingConfig builds `for i in 0..<1`).
            // The old cases 1, 2 and the default branch were never reachable; the
            // default branch also printed hardcoded $69.99 / $34.99 list prices and a
            // 7-day trial that no longer exist. Prices and trial length now come from
            // StoreKit only, so they are not written here.
            paywallHead(L10n.t6(ko: "더 쓰고 싶을 때 플랜을 고를 수 있어요", ja: "もっと使いたいときに、プランを選べます",
                                en: "Choose a plan when you want more",
                                es: "Elige un plan cuando quieras más",
                                fr: "Choisis une formule quand tu veux plus",
                                de: "Wähle einen Tarif, wenn du mehr möchtest",
                                ptBR: "Escolha um plano quando quiser mais"),
                        L10n.t6(ko: "아니짜는 무료로 쓸 수 있어요", ja: "アニッチャは無料で使えます",
                                en: "Anicca is free to use",
                                es: "Anicca se puede usar gratis",
                                fr: "Anicca s’utilise gratuitement",
                                de: "Anicca ist kostenlos nutzbar",
                                ptBR: "O Anicca pode ser usado de graça"))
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
