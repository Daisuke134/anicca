import SwiftUI
import UIKit

/// One dock across the four destinations: Home, Interview, Future, Share.
struct MainTabsView: View {
    @ObservedObject private var account = AppState.shared
    @ObservedObject private var copy = UICopyStore.shared
    @State private var tab = 0
    @State private var showVoice = false
    @State private var keyboardVisible = false

    var body: some View {
        // TabView may ignore a parent's safeAreaInset, placing the text field
        // under the dock. Reserve distinct layout space for both hit targets.
        VStack(spacing: 0) {
            TabView(selection: $tab) {
                ChatView(showVoice: $showVoice, onGift: { tab = 4 }).id(account.chatGeneration).tag(0).toolbar(.hidden, for: .tabBar)
                InterviewHomeView().tag(1).toolbar(.hidden, for: .tabBar)
                FutureSupportView(onOpenChat: { tab = 0 }).tag(2).toolbar(.hidden, for: .tabBar)
                GrowthView().tag(4).toolbar(.hidden, for: .tabBar)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            if !keyboardVisible {
                dock.fixedSize(horizontal: false, vertical: true)
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: UIResponder.keyboardWillShowNotification)) { _ in
            keyboardVisible = true
        }
        .onReceive(NotificationCenter.default.publisher(for: UIResponder.keyboardWillHideNotification)) { _ in
            keyboardVisible = false
        }
        #if DEBUG || ANICCA_INTERNAL_VOICE
        .sheet(isPresented: $showVoice, onDismiss: { V13Analytics.tabViewed(0) }) {
            ChatVoiceSheet(showVoice: $showVoice)
        }
        #endif
        .onAppear { V13Analytics.tabViewed(tab) }
        .task { await copy.refresh() }
        .onChange(of: tab) { selected in
            V13Analytics.tabViewed(selected)
            UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
        }
    }

    private var dock: some View {
        HStack(spacing: 0) {
            item(0, "bubble.left", copy.text(UICopyIntent.tabHome, fallback: L10n.t6(ja: "ホーム", en: "Home", es: "Inicio", fr: "Accueil", de: "Start", ptBR: "Início")))
            item(1, "newspaper", copy.text(UICopyIntent.tabInterview, fallback: L10n.t6(ja: "面談", en: "Interview", es: "Entrevista", fr: "Entretien", de: "Gespräch", ptBR: "Entrevista")))
            item(2, "lightbulb", copy.text(UICopyIntent.tabFuture, fallback: L10n.t6(ja: "これから", en: "Future", es: "Futuro", fr: "Futur", de: "Zukunft", ptBR: "Futuro")))
            item(4, "square.grid.2x2", copy.text(UICopyIntent.tabShare, fallback: L10n.t6(ja: "紹介", en: "Share", es: "Invitar", fr: "Partage", de: "Teilen", ptBR: "Indicar")))
        }
        .padding(4)
        .background(.ultraThinMaterial, in: Capsule())
        .overlay(Capsule().stroke(.primary.opacity(0.10), lineWidth: 0.7))
        .shadow(color: .black.opacity(0.06), radius: 7, y: 3)
        .padding(.horizontal, 20)
        .padding(.bottom, 1)
        .background(Color(uiColor: .systemBackground))
        .accessibilityElement(children: .contain)

    }

    private func item(_ index: Int, _ icon: String, _ label: String) -> some View {
        Button { tab = index } label: {
            Image(systemName: icon)
                .font(.system(size: 21, weight: .medium))
                .foregroundStyle(Color.primary)
                .frame(maxWidth: .infinity, minHeight: 52)
                .background(Color.primary.opacity(tab == index ? 0.075 : 0), in: Capsule())
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(label)
        .accessibilityAddTraits(tab == index ? .isSelected : [])
        .accessibilityIdentifier("v13-tab-\(index)")
    }
}

/// 面談タブのランディング。アニッチャが面談の意味を説明し、大きなボタンで面談を始める。
/// 実際の質問フローは InterviewView (全画面カバー)。
struct InterviewHomeView: View {
    @EnvironmentObject private var state: OnboardingState
    @ObservedObject private var copy = UICopyStore.shared
    @State private var showInterview = false

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            // タブは何度も開く画面なので待機 (呼吸) だけ。大きな動きは達成の瞬間に取っておく。
            MascotView(expression: "excited", height: 120)
                .accessibilityIdentifier("v13-ivtab-mascot")
            Text(copy.text(UICopyIntent.interviewTitle, fallback: L10n.t6(
                    ja: "面談で、わたしはもっとあなたを知れる", en: "Interviews help me know you better",
                    es: "Con una entrevista puedo conocerte mejor", fr: "Un entretien m’aide à mieux te connaître",
                    de: "Im Gespräch lerne ich dich besser kennen", ptBR: "A entrevista me ajuda a conhecer você melhor")))
                .padding(.top, 8)
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(copy.text(UICopyIntent.interviewSubtitle, fallback: L10n.t6(
                    ja: "5問までの短い面談。いつでも閉じられるよ。", en: "A short interview with up to five questions. You can close it whenever you want.",
                    es: "Una entrevista breve de hasta cinco preguntas. Puedes cerrarla cuando quieras.",
                    fr: "Un entretien court, avec cinq questions au maximum. Tu peux le fermer quand tu veux.",
                    de: "Ein kurzes Gespräch mit bis zu fünf Fragen. Du kannst es jederzeit schließen.",
                    ptBR: "Uma entrevista rápida, com até cinco perguntas. Você pode sair quando quiser.")))
                .font(.subheadline)
                .foregroundStyle(Theme.grey)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
                .padding(.top, 8)
            Spacer()
            Button { showInterview = true } label: { Text(copy.text(UICopyIntent.interviewStart, fallback: L10n.t6(
                    ja: "面談をはじめる", en: "Start interview", es: "Empezar la entrevista",
                    fr: "Commencer l’entretien", de: "Gespräch beginnen", ptBR: "Começar a entrevista"))) }
                .buttonStyle(ChunkyButtonStyle())
                .frame(maxWidth: .infinity, minHeight: 52)
                .padding(.horizontal, 24)
                .padding(.bottom, 32)
                .accessibilityIdentifier("v13-ivtab-start")
        }
        .background(Theme.bg.ignoresSafeArea())
        .task { await copy.refresh() }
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
    @ObservedObject private var copy = UICopyStore.shared

    var body: some View {
        VStack(spacing: 0) {
            Spacer()
            Text(copy.text(UICopyIntent.growthTitle, fallback: L10n.t6(
                    ja: "アニッチャを友だちに紹介する", en: "Share Anicca with a friend",
                    es: "Comparte Anicca con un amigo", fr: "Partage Anicca avec un proche",
                    de: "Teile Anicca mit Freunden", ptBR: "Compartilhe a Anicca com um amigo")))
                .font(.title2.bold())
                .multilineTextAlignment(.center)
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 24)
            Text(copy.text(UICopyIntent.growthSubtitle, fallback: L10n.t6(
                    ja: "朝が変わるきっかけを、大切な人にも", en: "Better mornings, for someone you care about",
                    es: "Mejores mañanas para alguien que te importa", fr: "De plus belles matinées pour quelqu’un qui compte pour toi",
                    de: "Ein besserer Start in den Tag für jemanden, der dir wichtig ist", ptBR: "Manhãs melhores para quem é importante para você")))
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
                Text(copy.text(UICopyIntent.growthShare, fallback: L10n.t6(
                        ja: "紹介リンクを送る", en: "Send invite link",
                        es: "Enviar enlace de invitación", fr: "Envoyer le lien d’invitation",
                        de: "Einladungslink senden", ptBR: "Enviar link de convite")))
                    .frame(maxWidth: .infinity, minHeight: 52)
            }
            .buttonStyle(ChunkyButtonStyle())
            .padding(.horizontal, 24)
            .padding(.bottom, 32)
            .accessibilityIdentifier("v13-growth-share")
        }
        .background(Theme.bg.ignoresSafeArea())
        .task { await copy.refresh() }
        // 同上: v13-growth-share を潰さないようコンテナには付けない
    }
}
