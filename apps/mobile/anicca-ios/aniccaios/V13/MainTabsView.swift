import SwiftUI
import UIKit

/// 理想UIの3タブ骨格 (オーナー 12/8 16:44「Tab design and all — follow Finch and Duolingo」)。
/// 勝者の型に倣う: 下タブはアイコン+ラベル、選択色は Duolingo 系の明るい緑 (Theme.greenBright)、
/// 各タブに空白・プレースホルダを置かない (#1615 UI-6)。
/// ホーム=チャット (体験の中心)、面談=専用画面 (深い質問→ツイン)、グロース=紹介の導線。
struct MainTabsView: View {
    @State private var tab = 0

    var body: some View {
        TabView(selection: $tab) {
            ChatView()
                .tabItem {
                    Label(
                        L10n.t6(ja: "ホーム", en: "Home", es: "Inicio", fr: "Accueil", de: "Start", ptBR: "Início"),
                        systemImage: "message.fill"
                    )
                    // R-02: locale 非依存でタブを叩けるよう accessibility id を付ける (JA ラベル依存をなくす)
                    .accessibilityIdentifier("v13-tab-home")
                }
                .tag(0)
            InterviewHomeView()
                .tabItem {
                    Label(
                        L10n.t6(ja: "面談", en: "Interview", es: "Entrevista", fr: "Entretien", de: "Gespräch", ptBR: "Entrevista"),
                        systemImage: "questionmark.bubble.fill"
                    )
                    .accessibilityIdentifier("v13-tab-interview")
                }
                .tag(1)
            FutureSimulationView(onApplyInHome: { tab = 0 })
                .tabItem {
                    Label(
                        L10n.t6(ja: "これから", en: "Future", es: "Futuro", fr: "Futur", de: "Zukunft", ptBR: "Futuro"),
                        systemImage: "sparkles"
                    )
                    .accessibilityIdentifier("v13-tab-future")
                }
                .tag(2)
            GrowthView()
                .tabItem {
                    Label(
                        L10n.t6(ja: "グロース", en: "Growth", es: "Crecimiento", fr: "Partage", de: "Wachstum", ptBR: "Indicar"),
                        systemImage: "person.2.fill"
                    )
                    .accessibilityIdentifier("v13-tab-growth")
                }
                .tag(3)
        }
        .tint(Theme.greenBright)
        // タブ切替時にキーボードを必ず閉じる (開いたままだとタブバーを覆う不具合の修正、12/8)
        .onChange(of: tab) { _ in
            UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
        }
        .accessibilityIdentifier("v13-tabs")
    }
}

/// 面談タブのランディング。アニッチャが面談の意味を説明し、大きなボタンで面談を始める。
/// 実際の質問フローは InterviewView (全画面カバー)。
struct InterviewHomeView: View {
    @EnvironmentObject private var state: OnboardingState
    @State private var showInterview = false

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            // タブは何度も開く画面なので待機 (呼吸) だけ。大きな動きは達成の瞬間に取っておく。
            MascotView(expression: "excited", height: 120)
                .accessibilityIdentifier("v13-ivtab-mascot")
            Text(L10n.t("面談で、わたしはもっとあなたを知れる", "Interviews help me know you better"))
                .padding(.top, 8)
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(L10n.t("5問だけの短い面談。答えるほど、あなたのツインが正確になるよ", "A short 5-question interview. Every answer makes your twin more accurate"))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            Spacer()
            Button { showInterview = true } label: { Text(L10n.t("面談をはじめる", "Start interview")) }
                .buttonStyle(ChunkyButtonStyle())
                .frame(maxWidth: .infinity, minHeight: 52)
                .padding(.horizontal, 24)
                .padding(.bottom, 32)
                .accessibilityIdentifier("v13-ivtab-start")
        }
        .background(Theme.bg.ignoresSafeArea())
        .fullScreenCover(isPresented: $showInterview) {
            InterviewView()
                .environmentObject(state)
        }
        // コンテナへの accessibilityIdentifier は子要素のID(v13-ivtab-start 等)を上書きしてしまうため付けない
    }
}

/// グロース・タブ v1: 紹介の導線だけ。機能の実在しない行は置かない (#1615 UI-6)。
struct GrowthView: View {
    private let storeURL = URL(string: "https://apps.apple.com/jp/app/id6755129214")!

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            Text(L10n.t("アニッチャを友だちに紹介する", "Share Anicca with a friend"))
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(L10n.t("朝が変わるきっかけを、大切な人にも", "Better mornings, for someone you care about"))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            // モック (12/10 01:48 本人提示) と同じ、マスコット2体 (本人+友だち)。
            // 紹介カウンタは計測基盤が存在しないため置かない (実在しない数値は見せない)。
            HStack(alignment: .bottom, spacing: -18) {
                Image("v13-laughing")
                    .resizable().scaledToFit()
                    .frame(height: 92)
                    .opacity(0.85)
                Image("v13-laughing")
                    .resizable().scaledToFit()
                    .frame(height: 168)
            }
            .frame(maxWidth: .infinity)
            .padding(.top, 20)
            .accessibilityHidden(true)
            Spacer()
            ShareLink(item: storeURL) {
                Text(L10n.t("紹介リンクを送る", "Send invite link"))
                    .frame(maxWidth: .infinity, minHeight: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .padding(.horizontal, 24)
            .padding(.bottom, 32)
            .accessibilityIdentifier("v13-growth-share")
        }
        .background(Theme.bg.ignoresSafeArea())
        // 同上: v13-growth-share を潰さないようコンテナには付けない
    }
}
